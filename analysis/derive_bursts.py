#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""连击形状：断一次，跟着断几次、隔多久、断在会话的哪个位置。

口径：
  连击 = 一串 call_idx 递增 1 的 req 事件。
  断点位置 = 该串第一次断供的 call_idx / 该会话总调用数。
输出 data/derived/pi_bursts.csv + pi_bursts_readings.md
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


def main() -> int:
    ev = list(csv.DictReader(open(os.path.join(OUT, "pi_events.csv"), encoding="utf-8-sig")))
    sess = {r["session_file"]: r for r in
            csv.DictReader(open(os.path.join(OUT, "pi_sessions.csv"), encoding="utf-8-sig"))}

    by = defaultdict(list)
    for e in ev:
        if e["kind"] == "req":
            by[e["session_file"]].append(e)

    bursts = []
    for sid, rs in by.items():
        rs.sort(key=lambda r: int(num(r["call_idx"])))
        i = 0
        while i < len(rs):
            j = i
            while (j + 1 < len(rs) and int(num(rs[j + 1]["call_idx"])) - int(num(rs[j]["call_idx"])) <= 1):
                j += 1
            run = rs[i:j + 1]
            t0, t1 = parse(run[0]["ts_utc"]), parse(run[-1]["ts_utc"])
            gaps = []
            for a, b in zip(run, run[1:]):
                ta, tb = parse(a["ts_utc"]), parse(b["ts_utc"])
                if ta and tb:
                    gaps.append((tb - ta).total_seconds())
            total_calls = num(sess[sid]["n_call"], 1)
            bursts.append({
                "session_file": sid[:34],
                "start_call": int(num(run[0]["call_idx"])),
                "size": len(run),
                "pos_frac": round(int(num(run[0]["call_idx"])) / total_calls, 3) if total_calls else "",
                "span_s": round((t1 - t0).total_seconds(), 1) if (t0 and t1) else "",
                "gap_in_s": round(statistics.mean(gaps), 1) if gaps else "",
                "reason": run[0]["detail"][:30],
            })
            i = j + 1

    with open(os.path.join(OUT, "pi_bursts.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(bursts[0].keys()))
        w.writeheader()
        for b in bursts:
            w.writerow(b)

    sizes = [b["size"] for b in bursts]
    multi = [b for b in bursts if b["size"] >= 2]
    spans = [b["span_s"] for b in multi if b["span_s"] != ""]
    gaps = [b["gap_in_s"] for b in multi if b["gap_in_s"] != ""]
    pos = [b["pos_frac"] for b in bursts if b["pos_frac"] != ""]

    singles = sum(1 for s in sizes if s == 1)
    reads = [
        ("B1.1", "连击串数 / 断供总数", f"{len(bursts)} / {sum(sizes)}", "串 / 次",
         "平均一串断几次", "若平均 ≈ 1 则“连击”不成立"),
        ("B1.2", "单发断供占比", pct(singles, len(bursts)), "%",
         f"{singles} / {len(bursts)} 串", "若 > 80% 则断裂是单发的"),
        ("B1.3", "最长一串", max(sizes) if sizes else None, "次",
         f"中位 {statistics.median(sizes) if sizes else 0}", "—"),
        ("B1.4", "串内两次断的间隔（中位）", round(statistics.median(gaps), 1) if gaps else None, "秒",
         f"{len(gaps)} 个间隔（仅多断串）", "若中位 > 60 秒则是慢失败，不是脆断"),
        ("B1.5", "整串持续时间（中位）", round(statistics.median(spans), 1) if spans else None, "秒",
         f"{len(spans)} 个多断串", "若中位 > 120 秒则“一串”概念失效"),
        ("B1.6", "首个断点的位置（中位）", round(statistics.median(pos), 3) if pos else None, "会话进度",
         f"{len(pos)} 串", "若中位 < 0.1 则断在开头"),
    ]

    lines = ["# 表 2　连击形状", "",
             f"样本：{len(bursts)} 串、{sum(sizes)} 次断供；每串＝call_idx 连续递增的一串 req 错误。", "",
             "| 编号 | 读数 | 值 | 单位 | 样本 | 否证线 |", "|---|---|---|---|---|---|"]
    for rid, claim, val, u, s, fal in reads:
        lines.append(f"| {rid} | {claim} | {val} | {u} | {s} | {fal} |")
    lines += ["", "## 串长分布", "", "| 串长 | 串数 |", "|---|---|"]
    from collections import Counter
    for k in sorted(Counter(sizes)):
        lines.append(f"| {k} | {Counter(sizes)[k]} |")
    lines += ["", "## 首断位置分布（按会话进度）", "", "| 区间 | 串数 |", "|---|---|"]
    bins = [(0, .1), (.1, .3), (.3, .5), (.5, .7), (.7, .9), (.9, 1.01)]
    for a, b in bins:
        c = sum(1 for p in pos if a <= p < b)
        lines.append(f"| {a:.0%}–{b:.0%} | {c} |")
    open(os.path.join(OUT, "pi_bursts_readings.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")

    for r in reads:
        print(f"{r[0]}  {r[2]}  {r[3]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
