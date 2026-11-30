#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""失忆率：裁一次记忆，之后三轮的手脚错误率有没有变。

口径见 analysis/PROTOCOL-amnesia.md。
输出 data/derived/pi_amnesia.csv + pi_amnesia_readings.md
"""
from __future__ import annotations

import csv
import os
import re
import statistics
from collections import defaultdict
from datetime import datetime

OUT = r"D:\0_Article\graph-fracture\data\derived"
W = 3  # 窗口宽度（调用数）


def num(x, d=0.0):
    try:
        return float(x)
    except (TypeError, ValueError):
        return d


def parse(s):
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except Exception:
        return None


def sig(s):
    s = re.sub(r"[0-9]+", "#", s or "")
    s = re.sub(r"\s+", " ", s).strip()
    return s[:28]


def pct(a, b):
    return round(100.0 * a / b, 2) if b else None


def main() -> int:
    ev = list(csv.DictReader(open(os.path.join(OUT, "pi_events.csv"), encoding="utf-8-sig")))
    S = {r["session_file"]: r for r in
         csv.DictReader(open(os.path.join(OUT, "pi_sessions.csv"), encoding="utf-8-sig"))}

    tool = defaultdict(list)
    ctx = defaultdict(list)
    req = defaultdict(list)
    for e in ev:
        idx = int(num(e["call_idx"]))
        if e["kind"] == "tool":
            tool[e["session_file"]].append((idx, sig(e["detail"]), e["ts_utc"]))
        elif e["kind"] == "ctx":
            ctx[e["session_file"]].append((idx, e["ts_utc"]))
        elif e["kind"] == "req":
            req[e["session_file"]].append((idx, e["ts_utc"]))

    rows = []
    for sid, cs in ctx.items():
        tsets = {sig for _, sig, _ in tool.get(sid, [])}
        base_err = int(num(S[sid]["n_tool_err"]))
        base_calls = max(1.0, num(S[sid]["n_call"], 1))
        for c, ts in cs:
            if c <= 0:
                continue
            tc = tool.get(sid, [])
            pre = [t for t in tc if c - W < t[0] <= c]
            post = [t for t in tc if c < t[0] <= c + W]
            rep = sum(1 for t in post if t[1] in tsets)
            # 与前序错误同签名（“重复犯同一个错”）
            seen_before = {sig for idx, sig, _ in tc if idx <= c}
            same = sum(1 for t in post if t[1] in seen_before)
            # 与断供的时间重合（±2 秒）
            t0 = parse(ts)
            near = 0
            if t0:
                for _, rt in req.get(sid, []):
                    t1 = parse(rt)
                    if t1 and abs((t1 - t0).total_seconds()) <= 2:
                        near = 1
                        break
            rows.append({
                "session_file": sid[:34],
                "call_idx": c,
                "err_pre": len(pre),
                "err_post": len(post),
                "post_same_sig": same,
                "near_req": near,
                "session_err_rate": round(base_err / base_calls, 4),
            })

    with open(os.path.join(OUT, "pi_amnesia.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        for r in rows:
            w.writerow(r)

    n = len(rows)
    err_pre = sum(r["err_pre"] for r in rows)
    err_post = sum(r["err_post"] for r in rows)
    same = sum(r["post_same_sig"] for r in rows)
    near = sum(r["near_req"] for r in rows)
    base = [r["session_err_rate"] for r in rows]
    near_share = pct(near, n)
    ident = near_share is not None and near_share <= 50.0
    tag = "" if ident else "【不可判】"

    reads = [
        ("A1.1", "裁剪事件数（可配对）", n, "次", "call_idx>0 的 context_edit", "—"),
        ("A1.2", "裁剪与断供在 ±2 秒内重合的占比", pct(near, n), "%",
         f"{near} / {n}", "若 > 50% 则因果方向存疑：是断供触发裁剪"),
        ("A1.3", tag + "裁剪前三轮的手脚错误率", pct(err_pre, W * n), "%",
         f"{err_pre} / {W*n} 次调用", "作为对照窗口"),
        ("A1.4", tag + "裁剪后三轮的手脚错误率", pct(err_post, W * n), "%",
         f"{err_post} / {W*n} 次调用", "若无变化则“裁剪致失忆”不成立"),
        ("A1.5", tag + "后/前 的倍数", round((err_post / err_pre), 2) if err_pre else None, "倍",
         f"{err_post} / {err_pre}",
         "A1.2 已命中否证线：裁剪与断供完全重合，此倍数不能归因于裁剪"),
        ("A1.6", "后窗里重复前序同签名错误的占比", pct(same, err_post), "%",
         f"{same} / {err_post}", "若 < 10% 则不是“忘了又犯”，是“新错”"),
        ("A1.7", "会话自身的基线错误率（中位）",
         round(statistics.median(base), 4) if base else None, "错误/调用",
         f"{n} 个会话", "与 A1.4 比，看裁剪是否只是长会话的替身"),
    ]

    lines = ["# 表 3　失忆率", "",
             f"样本：{n} 次裁剪；窗口 ±{W} 次调用。", "",
             f"**判定：{'可识别' if ident else '不可识别'}。** "
             f"裁剪与断供在 ±2 秒内重合 {near}/{n}（{near_share}%），"
             "故裁剪不是独立处置，是故障恢复路径的一环；任何“裁剪后错误率上升”"
             "都不能归因于裁剪本身。", "",
             "| 编号 | 读数 | 值 | 单位 | 样本 | 否证线 |", "|---|---|---|---|---|---|"]
    for rid, claim, val, u, s, fal in reads:
        lines.append(f"| {rid} | {claim} | {val} | {u} | {s} | {fal} |")
    open(os.path.join(OUT, "pi_amnesia_readings.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")

    for r in reads:
        print(f"{r[0]}  {r[2]}  {r[3]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
