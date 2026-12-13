#!/usr/bin/env python
"""SakuraCat 节点自愈：检测 ChatGPT 连通性，坏了就自动切到可用节点。

原理：
  - 通过本地代理 (127.0.0.1:12450) 真实请求 chatgpt.com，成功 = 401 或 200
  - 失败时依次切换候选节点（Clash API 127.0.0.1:12440），每个节点实测 3 次
  - 选第一个「3 次里至少 2 次成功」的节点
  - 如果 SakuraCat 主程序没在运行，同时把 flutter.selected_node 写进 prefs（持久化）

用法：
  python node_watchdog.py            # 检查，必要时切换
  python node_watchdog.py --check    # 只检查不切换（退出码 0=正常 1=异常）
"""
import argparse
import datetime
import json
import os
import subprocess
import sys

# Windows 控制台默认 GBK，节点名里有 emoji，强制 UTF-8 输出
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:  # noqa: BLE001
    pass

API = "http://127.0.0.1:12440"
PROXY = "http://127.0.0.1:12450"
GROUP = "节点选择"
TEST_URL = "https://chatgpt.com/backend-api/me"
PREFS = os.path.expandvars(
    r"%APPDATA%\SakuraCat\SakuraCat\shared_preferences.json"
)
LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "node-switch.log")
CANDIDATES = [
    "🇸🇬|新加坡-IEPL 02",
    "🇸🇬|新加坡-进阶IEPL 02",
    "🇯🇵|日本原生-IEPL 02",
    "🇸🇬|新加坡-IEPL 01",
    "🇯🇵|日本-IEPL 01",
]


def log(msg):
    line = "%s  %s" % (datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), msg)
    print(line)
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except OSError:
        pass


def curl_probe(times=3, timeout=12):
    ok = 0
    for _ in range(times):
        try:
            out = subprocess.run(
                ["curl", "-sS", "-o", os.devnull, "-x", PROXY,
                 "-w", "%{http_code}", "--max-time", str(timeout), TEST_URL],
                capture_output=True, text=True, timeout=timeout + 5,
            ).stdout.strip()
        except Exception:
            out = "000"
        if out in ("401", "200"):
            ok += 1
    return ok


def api(path, payload=None):
    import urllib.parse
    import urllib.request
    url = API + path
    if payload is None:
        with urllib.request.urlopen(url, timeout=8) as r:
            return json.load(r)
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode(),
        method="PUT", headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=8):
        return None


def current_node():
    d = api("/proxies")
    return d["proxies"][GROUP]["now"]


def select(node):
    import urllib.parse
    api("/proxies/" + urllib.parse.quote(GROUP), {"name": node})


def sakura_running():
    try:
        out = subprocess.run(
            ["tasklist", "/FI", "IMAGENAME eq com.sakuracat.app.exe"],
            capture_output=True, text=True, timeout=10,
        ).stdout
        return "com.sakuracat.app.exe" in out
    except Exception:
        return False


def persist(node):
    """把节点写回 SakuraCat 的 prefs。

    App 正在运行时它自己也有一份内存状态，可能在退出时回写覆盖；
    所以这里总是尽力写入，被覆盖了下一轮 watchdog 会再纠正一次。
    """
    running = sakura_running()
    try:
        with open(PREFS, encoding="utf-8") as f:
            d = json.load(f)
        old = d.get("flutter.selected_node")
        if old == node:
            log("prefs 已是 %r，无需改动" % node)
            return True
        d["flutter.selected_node"] = node
        with open(PREFS, "w", encoding="utf-8", newline="\n") as f:
            json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
        log("prefs 已持久化: %r -> %r%s" % (
            old, node, "（SakuraCat 正在运行，可能被它回写）" if running else ""))
        return True
    except Exception as exc:  # noqa: BLE001
        log("prefs 写入失败: %s" % exc)
        return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="只检查不切换")
    args = ap.parse_args()

    try:
        node = current_node()
    except Exception as exc:  # noqa: BLE001
        log("连不上 Clash API: %s" % exc)
        return 2

    ok = curl_probe()
    log("当前节点 %s 探测 %d/3" % (node, ok))
    if ok >= 2:
        # 健康时也把当前节点同步进 prefs，避免 App 重启回到旧节点
        persist(node)
        return 0
    if args.check:
        return 1

    for cand in CANDIDATES:
        if cand == node:
            continue
        try:
            select(cand)
        except Exception as exc:  # noqa: BLE001
            log("切换 %s 失败: %s" % (cand, exc))
            continue
        score = curl_probe()
        log("尝试 %s -> %d/3" % (cand, score))
        if score >= 2:
            log("已切换到 %s" % cand)
            persist(cand)
            return 0

    log("所有候选节点都不可用，保持原样")
    return 3


if __name__ == "__main__":
    sys.exit(main())
