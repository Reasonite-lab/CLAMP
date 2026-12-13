#!/usr/bin/env python
"""逐个测试代理出口候选节点：切过去 -> 真实 HTTPS 请求 3 次 -> 记录成功率/耗时 -> 选最优。

用法: python pick_node.py            # 测默认候选并切到最优
      python pick_node.py --restore  # 直接恢复 rollback-node.txt 里的出口
"""
import json
import sys
import time
import urllib.parse
import urllib.request

BASE = "http://127.0.0.1:12440"
GROUP = "节点选择"
TEST_URL = "https://chatgpt.com/backend-api/me"
CANDIDATES = [
    "🇰🇷|韩国家宽-IEPL 03",  # 当前在用的，作基准
    "🇰🇷|韩国家宽-IEPL 01",
    "🇰🇷|韩国家宽-IEPL 02",
    "🇯🇵|日本原生-IEPL 02",
    "🇸🇬|新加坡-IEPL 02",
    "🇺🇸|美国-IEPL 01",
]


def api_get(path):
    with urllib.request.urlopen(BASE + path, timeout=15) as r:
        return json.load(r)


def select(node):
    req = urllib.request.Request(
        BASE + "/proxies/" + urllib.parse.quote(GROUP),
        data=json.dumps({"name": node}).encode(),
        method="PUT",
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=10) as r:
        return r.status


def probe(times=3):
    """通过本地代理做真实请求，返回 (成功次数, 耗时列表, 错误样例)"""
    import http.client
    import ssl
    ok, times_s, err = 0, [], ""
    proxy = urllib.parse.urlparse("http://127.0.0.1:12450")
    for _ in range(times):
        t0 = time.time()
        try:
            conn = http.client.HTTPSConnection(
                "chatgpt.com", 443, timeout=15,
                context=ssl.create_default_context(),
            )
            # 通过代理隧道
            conn.set_tunnel(proxy.hostname, proxy.port)
            conn.request("GET", "/backend-api/me")
            resp = conn.getresponse()
            resp.read()
            code = resp.status
            conn.close()
            if code in (401, 200):
                ok += 1
                times_s.append(round(time.time() - t0, 2))
            else:
                err = "HTTP %s" % code
        except Exception as exc:  # noqa: BLE001
            err = "%s: %s" % (type(exc).__name__, exc)
        time.sleep(0.3)
    return ok, times_s, err


def main():
    if "--restore" in sys.argv:
        prev = open("rollback-node.txt", encoding="utf-8").read().splitlines()[0].split(": ", 1)[1]
        print("恢复出口:", prev, "->", select(prev))
        return

    results = []
    for node in CANDIDATES:
        select(node)
        time.sleep(1.0)
        ok, times_s, err = probe()
        score = (ok, -sum(times_s) if times_s else -999)
        results.append((score, node, ok, times_s, err))
        print("%-28s ok=%d/3 times=%s %s" % (node, ok, times_s, err))

    results.sort(reverse=True)
    best = results[0]
    print()
    print("最优:", best[1], "ok=%d/3" % best[2], best[3])
    select(best[1])
    print("已切到:", api_get("/proxies")["proxies"][GROUP]["now"])


if __name__ == "__main__":
    main()
