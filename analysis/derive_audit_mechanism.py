#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""第 26 章枢纽：三条律的联合分布、m′ 的机制、预算—池子相图（表 41、表 42）。

四组读数：

A. 暗流长度的分布 L（每条暗流走过几条暗边）与它的均值 μ、方差 σ²。
B. 混合检出律：D(x) = E[1 − (1−x)^L]，x = n/P。与单一指数 1 − (1−x)^m′ 比，
   反解 m′(x)，看它随 x 怎么走（这是"m′ 不是常数"的第二層原因）。
C. 暗边的共用率：总命中次数 ÷ 暗边条数，用来检验"重叠解释"。
D. 相图边界：n/P 的三个区间与"拦住九成"所需的 n。

输入：derive_audit.build（同表 9 的树与捷径）。
输出 data/derived/audit_mechanism.csv、audit_phase.csv + audit_mechanism_readings.md
"""
from __future__ import annotations

import csv
import math
import os
import statistics as st
from collections import Counter

import derive_audit as A

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "..", "data", "derived")
QS = [0.01, 0.03, 0.06]
SEEDS = 5
XS = [0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95]


def mixture_detect(lengths, x):
    return sum(1.0 - (1.0 - x) ** L for L in lengths) / len(lengths)


def main() -> int:
    rows, phase = [], []
    summary = {}
    for q in QS:
        lengths, incidences, edge_hits = [], 0, Counter()
        for s in range(SEEDS):
            dark_paths, realized, dark_edges, zero_book, potential = A.build(q, s)
            for p in dark_paths:
                lengths.append(len(p))
                incidences += len(p)
                for e in p:
                    edge_hits[e] += 1
        mu = st.mean(lengths)
        var = st.pvariance(lengths)
        shown = sum(edge_hits.values())
        summary[q] = (mu, var, len(lengths), len(edge_hits), shown, incidences)
        for x in XS:
            det = mixture_detect(lengths, x)
            single = 1 - (1 - x) ** mu
            m_fit = math.log(1 - det) / math.log(1 - x) if x < 1 else float("nan")
            m_single = math.log(1 - single) / math.log(1 - x)
            rows.append({"q": q, "x": x, "mean_L": round(mu, 3), "var_L": round(var, 3),
                         "detect_mix": round(det, 4), "detect_single": round(single, 4),
                         "m_fit": round(m_fit, 3), "m_at_mean": round(m_single, 3)})
    with open(os.path.join(D, "audit_mechanism.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    def x_for(lengths, target=0.9):
        lo, hi = 0.0, 1.0
        for _ in range(80):
            mid = (lo + hi) / 2
            if mixture_detect(lengths, mid) < target:
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2

    len_by_q = {}
    for q in QS:
        ls = []
        for s_ in range(SEEDS):
            dp, *_ = A.build(q, s_)
            ls += [len(p) for p in dp]
        len_by_q[q] = ls
    n90_mix = {q: x_for(len_by_q[q]) for q in QS}

    # 相图：以 m′=1.5 为代表，三区的边界
    for P in (104, 2100):
        for n in (5, 20, 50, 100, 200, 500, 1000, 2000):
            x = n / P
            det = 1 - (1 - min(x, 1.0)) ** 1.5
            phase.append({"pool": P, "n": n, "x": round(x, 4),
                          "detect": round(det, 4),
                          "n_for_90": round(P * (1 - 0.1 ** (1 / 1.5)), 1)})
    with open(os.path.join(D, "audit_phase.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(phase[0].keys()))
        w.writeheader()
        w.writerows(phase)

    md = ["# 表 42　m′ 的机制：混合长度与覆盖率\n",
          "数据 `audit_mechanism.csv`；脚本 `derive_audit_mechanism.py`（读 `derive_audit.build`，同表 9 的树）。",
          "级：**C（合成树）**。\n",
          "| q | 暗流条数（5 种子） | 均值 μ | 方差 σ² | 暗边条数 | 总命中 | 每条暗边被用 |",
          "|---|---|---|---|---|---|---|"]
    for q in QS:
        mu, var, nflow, nedge, shown, inc = summary[q]
        md.append(f"| {q*100:.0f}% | {nflow} | {mu:.2f} | {var:.2f} | {nedge} | {shown} | {shown/nedge:.0f} 次 |")
    md.append("\n## 一　混合检出率与反解指数\n")
    md.append("| q | x | 混合 D(x) | 单一指数（μ） | 反解 m′(x) |")
    md.append("|---|---|---|---|---|")
    for r in rows:
        if round(r["x"], 2) in (0.1, 0.3, 0.5, 0.7, 0.9):
            md.append(f"| {r['q']*100:.0f}% | {r['x']:.2f} | {r['detect_mix']*100:.1f}% | "
                      f"{r['detect_single']*100:.1f}% | **{r['m_fit']:.2f}** |")
    md.append("\n## 一b　查九成所需覆盖率\n")
    md.append("| q | 混合模型 x90 | 单一指数（μ）x90 | 实测（表 9） |")
    md.append("|---|---|---|---|")
    for q in QS:
        mu = summary[q][0]
        md.append(f"| {q*100:.0f}% | {n90_mix[q]:.3f} | {1-0.1**(1/mu):.3f} | "
                  f"{'0.885（U 池）' if q==0.01 else '—'} |")
    md.append("\n## 二　相图边界（m′ = 1.5）\n")
    md.append("| 池 P | n | x = n/P | 检出 | 查九成所需 n |")
    md.append("|---|---|---|---|---|")
    for r in phase:
        md.append(f"| {r['pool']} | {r['n']} | {r['x']:.3f} | {r['detect']*100:.1f}% | {r['n_for_90']:.0f} |")
    with open(os.path.join(D, "audit_mechanism_readings.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    for q in QS:
        mu, var, nflow, nedge, shown, inc = summary[q]
        print(q, round(mu, 2), round(var, 2), nflow, nedge, round(shown / nedge, 1))
    print("x90", {q: round(v, 3) for q, v in n90_mix.items()})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
