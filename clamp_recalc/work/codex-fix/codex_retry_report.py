#!/usr/bin/env python
"""Codex 重连/重试事件统计（只读）。

用法:
    python codex_retry_report.py [--since YYYY-MM-DD] [--cutoff "HH:MM"]

统计 ~/.codex/logs_2.sqlite 里三类事件，按 10 分钟窗口输出：
  - responses_retry：流中断后的重试（就是界面上的 "Reconnecting... n/5"）
  - capacity       ：服务端返回 "Selected model is at capacity"
  - connfail       ：连接失败 / TLS 中断 / 连接被拒绝
"""
import argparse
import datetime
import os
import sqlite3
import sys
from collections import Counter

DB = os.path.expanduser("~/.codex/logs_2.sqlite")


def load(con, since_ts):
    rows = con.execute(
        "select ts, target, feedback_log_body from logs where ts >= ? order by ts",
        (since_ts,),
    ).fetchall()
    return rows


def classify(body):
    kinds = set()
    if "responses_retry" in body or "retrying sampling request" in body:
        kinds.add("retry")
    if "at capacity" in body:
        kinds.add("capacity")
    if "Connection failed" in body or "tls handshake eof" in body or "would not accept" in body or "连接" in body and "拒绝" in body:
        kinds.add("connfail")
    return kinds


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", default=None, help="起始日期 YYYY-MM-DD，默认取库里最早一天")
    ap.add_argument("--cutoff", default=None, help="改动生效时刻 HH:MM（今天的），用于前后对照")
    args = ap.parse_args()

    if not os.path.exists(DB):
        sys.exit("找不到 %s" % DB)

    con = sqlite3.connect("file:%s?mode=ro" % DB.replace("\\", "/"), uri=True)
    lo, hi = con.execute("select min(ts), max(ts) from logs").fetchone()
    if lo is None:
        sys.exit("日志为空")

    if args.since:
        start = datetime.datetime.strptime(args.since, "%Y-%m-%d").timestamp()
    else:
        start = lo

    rows = load(con, start)
    buckets = Counter()
    totals = Counter()
    for ts, target, body in rows:
        kinds = classify(body or "")
        if not kinds:
            continue
        day = datetime.datetime.fromtimestamp(ts).strftime("%m-%d")
        hhmm = datetime.datetime.fromtimestamp(ts).strftime("%m-%d %H:%M")
        # 10 分钟窗口
        minute = int(datetime.datetime.fromtimestamp(ts).strftime("%M")) // 10 * 10
        window = "%s %02d:%02d" % (day, datetime.datetime.fromtimestamp(ts).hour, minute)
        for k in kinds:
            buckets[(window, k)] += 1
            totals[k] += 1

    print("数据库: %s" % DB)
    print("覆盖区间: %s -> %s" % (
        datetime.datetime.fromtimestamp(lo).strftime("%Y-%m-%d %H:%M"),
        datetime.datetime.fromtimestamp(hi).strftime("%Y-%m-%d %H:%M")))
    print()
    print("按 10 分钟窗口（只列有事件的窗口）:")
    print("  %-14s %6s %9s %9s" % ("窗口", "retry", "capacity", "connfail"))
    for window in sorted({w for w, _ in buckets}):
        r = buckets.get((window, "retry"), 0)
        c = buckets.get((window, "capacity"), 0)
        f = buckets.get((window, "connfail"), 0)
        print("  %-14s %6d %9d %9d" % (window, r, c, f))

    print()
    print("合计: retry=%d capacity=%d connfail=%d" % (
        totals["retry"], totals["capacity"], totals["connfail"]))

    if args.cutoff:
        today = datetime.date.today()
        hh, mm = [int(x) for x in args.cutoff.split(":")]
        cut = datetime.datetime.combine(today, datetime.time(hh, mm)).timestamp()
        before = Counter()
        after = Counter()
        for ts, target, body in rows:
            kinds = classify(body or "")
            for k in kinds:
                (before if ts < cut else after)[k] += 1
        mins_before = max((cut - start) / 60.0, 1)
        mins_after = max((hi - cut) / 60.0, 1)
        print()
        print("以 %s 为界的前后对照:" % args.cutoff)
        for k in ("retry", "capacity", "connfail"):
            print("  %-9s 前 %4d 次 (%.1f 次/小时) -> 后 %4d 次 (%.1f 次/小时)" % (
                k, before[k], before[k] / (mins_before / 60.0),
                after[k], after[k] / (mins_after / 60.0)))


if __name__ == "__main__":
    main()
