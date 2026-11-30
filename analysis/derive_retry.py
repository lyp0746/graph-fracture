#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""重试的等待与时间代价（表 5）：断供不花钱，花的是时间。

口径：
  一次重试周期 = 两次相邻断供的时间戳之差（读日志顺序：上一次失败读完 → 等待 → 下一次失败读完）
  等待 = 周期 − 下一次调用自身的耗时
输出 data/derived/pi_retry.csv + pi_retry_readings.md
"""
from __future__ import annotations

import csv
import os
import statistics
from collections import defaultdict
from datetime import datetime

OUT = r"D:\0_Article\graph-fracture\data\derived"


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


def pct(a, b):
    return round(100.0 * a / b, 2) if b else None


def q(v, p):
    v = sorted(v)
    return v[min(len(v) - 1, int(len(v) * p))] if v else None


def spearman(xs, ys):
    import numpy as np
    if len(xs) < 3:
        return None
    rx = np.argsort(np.argsort(xs))
    ry = np.argsort(np.argsort(ys))
    return float(np.corrcoef(rx, ry)[0, 1])


def main() -> int:
    ev = list(csv.DictReader(open(os.path.join(OUT, "pi_events.csv"), encoding="utf-8-sig")))
    calls = list(csv.DictReader(open(os.path.join(OUT, "pi_calls.csv"), encoding="utf-8-sig")))
    sess = {r["session_file"]: r for r in
            csv.DictReader(open(os.path.join(OUT, "pi_sessions.csv"), encoding="utf-8-sig"))}

    dur = {}
    for c in calls:
        dur[(c["session_file"], int(num(c["call_idx"])))] = num(c["duration_ms"]) / 1000.0

    req = defaultdict(list)
    for e in ev:
        if e["kind"] == "req":
            req[e["session_file"]].append((int(num(e["call_idx"])), e["ts_utc"]))

    rows = []
    for sid, rs in req.items():
        rs.sort()
        for (i1, t1), (i2, t2) in zip(rs, rs[1:]):
            if i2 - i1 != 1:
                continue
            d1, d2 = parse(t1), parse(t2)
            if not (d1 and d2):
                continue
            gap = (d2 - d1).total_seconds()
            own = dur.get((sid, i2), 0.0)
            rows.append({
                "session_file": sid[:34],
                "call_idx": i2,
                "gap_s": round(gap, 1),
                "own_duration_s": round(own, 1),
                "wait_s": round(gap - own, 1),
                "attempt": i2 - rs[0][0] + 1,
            })

    if rows:
        with open(os.path.join(OUT, "pi_retry.csv"), "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            for r in rows:
                w.writerow(r)

    waits = [r["wait_s"] for r in rows]
    gaps = [r["gap_s"] for r in rows]
    own = [r["own_duration_s"] for r in rows]

    # 活跃时间 = 所有调用自身耗时之和；墙钟跨度含闲置，不用它做分母
    active = sum(dur.values())
    own_err = sum(dur.get((sid, i), 0.0) for sid, rs in req.items() for i, _ in rs)
    # 等待求和时把 10 分钟以上的间隔当“会话隔夜/闲置”，不记入重试等待
    capped = sum(min(w, 600.0) for w in waits)
    n_idle = sum(1 for w in waits if w > 600)
    share_own = pct(own_err, active) if active else None
    share_wait = pct(capped, active) if active else None

    # 退避趋势：每个会话内 wait 与尝试序号的相关
    sps = []
    bys = defaultdict(list)
    for r in rows:
        bys[r["session_file"]].append(r)
    for sid, rs in bys.items():
        rs.sort(key=lambda r: r["attempt"])
        if len(rs) >= 4:
            v = spearman([r["attempt"] for r in rs], [r["wait_s"] for r in rs])
            if v is not None:
                sps.append(v)

    reads = [
        ("W1.1", "重试周期的等待（中位）", round(statistics.median(waits), 1) if waits else None, "秒",
         f"{len(waits)} 个相邻断供对", "若 < 1 秒则是即时重试，无退避"),
        ("W1.2", "等待（p90）", round(q(waits, 0.9), 1) if waits else None, "秒", "同上", "—"),
        ("W1.3", "即时重试（等待 < 1 秒）占比", pct(sum(1 for w in waits if w < 1), len(waits)), "%",
         f"{sum(1 for w in waits if w < 1)} / {len(waits)}", "若 > 50% 则“退避”不成立"),
        ("W1.4", "重试周期里，失败调用自身耗时占比（中位）",
         round(statistics.median([o / g * 100 for o, g in zip(own, gaps) if g > 0]), 1) if rows else None, "%",
         f"{len(rows)} 对", "若 > 90% 则等待可忽略"),
        ("W1.5", "等待随尝试次数递增的会话占比（ρ>0）",
         pct(sum(1 for x in sps if x > 0), len(sps)), "%",
         f"{len(sps)} 个会话（≥4 次连断）", "若 ≈50% 则退避策略不一致"),
        ("W1.6", "断供调用自身耗时 ÷ 活跃时间", share_own, "%",
         f"{round(own_err/3600,2)} 小时 / {round(active/3600,1)} 小时",
         "若 < 1% 则时间代价可忽略"),
        ("W1.7", "重试等待 ÷ 活跃时间（单次封顶 10 分钟）", share_wait, "%",
         f"{round(capped/3600,2)} 小时 / {round(active/3600,1)} 小时",
         "若 < 0.5% 则“退避”可忽略"),
        ("W1.8", "被剔除的隔夜间隔（>10 分钟）", n_idle, "个",
         f"最长 {round(max(waits)/3600,1) if waits else 0} 小时", "—"),
    ]

    lines = ["# 表 5　重试的等待与时间代价", "",
             f"样本：{len(rows)} 个相邻断供对（call_idx 连续）。", "",
             "| 编号 | 读数 | 值 | 单位 | 样本 | 否证线 |", "|---|---|---|---|---|---|"]
    for rid, claim, val, u, s, fal in reads:
        lines.append(f"| {rid} | {claim} | {val} | {u} | {s} | {fal} |")
    lines += ["", "## 等待的分布（秒）", "", "| 区间 | 次数 |", "|---|---|"]
    for a, b in [(0, 1), (1, 10), (10, 60), (60, 180), (180, 600), (600, 10 ** 9)]:
        c = sum(1 for w in waits if a <= w < b)
        lab = f"{a}–{b}" if b < 10 ** 9 else f"≥{a}"
        lines.append(f"| {lab} | {c} |")
    open(os.path.join(OUT, "pi_retry_readings.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")

    for r in reads:
        print(f"{r[0]}  {r[2]}  {r[3]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
