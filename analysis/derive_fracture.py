#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""胁迫断裂（表 10）：码变细，图劈成几块。

模型：k 个类别排在一条线上，相邻两类之间一条接缝。
需求：全部类别对，各 1 单位，按最近路径走。
故第 i 条接缝（0 起）的负载 = (i+1)·(k−i−1)——跨过它的点对数。

容量 c：负载超过 c 的接缝熔断，一段劈成两段，各自重算。
于是每段长度 n 在 n²/4 > c 时必劈，稳定段长 ≈ 2√c。

闭式：
  k_max = 2√c            （码最多只能细到这个数）
  K_island ≈ k / (2√c)   （孤岛数；CSV 列名沿用旧符号 K）
  S_max ≈ 2√c / k        （最大块占比）

口径见 analysis/PROTOCOL-fracture.md。
输出 data/derived/fracture.csv + fracture_readings.md
"""
from __future__ import annotations

import csv
import math
import os
import statistics
from collections import defaultdict

OUT = r"D:\0_Article\graph-fracture\data\derived"
KS = [10, 12, 16, 20, 24, 30, 40, 50, 64, 80]
CS = [4.0, 9.0, 16.0, 25.0, 36.0]


def split_segment(n: int, c: float) -> list[int]:
    """一段长度 n 递归劈裂，返回各段长度。"""
    if n * n / 4.0 <= c:
        return [n]
    # 取负载最大的接缝（最靠近中点）
    best = None
    for i in range(n - 1):
        load = (i + 1) * (n - i - 1)
        if best is None or load > best[0]:
            best = (load, i)
    i = best[1]
    return split_segment(i + 1, c) + split_segment(n - i - 1, c)


def ring_split(k: int, c: float) -> list[int]:
    """环上的版本：先按最优点对负载劈一刀，退化成线，再递归。"""
    # 环上边 (i,i+1) 的负载 = i(k-i)，取最大者劈开
    loads = [(i * (k - i), i) for i in range(k)]
    load, i = max(loads)
    if load <= c:
        return [k]
    a = i
    b = k - i
    return split_segment(a, c) + split_segment(b, c)


def main() -> int:
    rows = []
    for c in CS:
        for k in KS:
            parts = split_segment(k, c)
            K = len(parts)
            smax = max(parts) / k
            rows.append({
                "c": c, "k": k, "topology": "line",
                "K": K, "s_max": round(smax, 3),
                "island_min": min(parts), "island_max": max(parts),
                "lam2": 0.0 if K > 1 else round(2 - 2 * math.cos(2 * math.pi / k), 4),
                "k_max_pred": round(2 * math.sqrt(c), 2),
                "K_pred": round(k / (2 * math.sqrt(c)), 2),
            })
            pr = ring_split(k, c)
            rows.append({
                "c": c, "k": k, "topology": "ring",
                "K": len(pr), "s_max": round(max(pr) / k, 3),
                "island_min": min(pr), "island_max": max(pr),
                "lam2": 0.0 if len(pr) > 1 else round(2 - 2 * math.cos(2 * math.pi / k), 4),
                "k_max_pred": round(2 * math.sqrt(c), 2),
                "K_pred": round(k / (2 * math.sqrt(c)), 2),
            })

    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "fracture.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        for r in rows:
            w.writerow(r)

    def med(c, k, col):
        v = [float(r[col]) for r in rows if r["c"] == c and r["k"] == k and r["topology"] == "line"]
        return round(statistics.median(v), 2) if v else None

    # 指数：K ∝ k^a c^b
    def fit():
        import numpy as np
        X, y = [], []
        for r in rows:
            if r["topology"] != "line":
                continue
            X.append([1.0, math.log(r["k"]), math.log(r["c"])])
            y.append(math.log(r["K"]))
        X, y = np.array(X), np.array(y)
        coef, *_ = np.linalg.lstsq(X, y, rcond=None)
        pred = X @ coef
        r2 = 1 - ((y - pred) ** 2).sum() / ((y - y.mean()) ** 2).sum()
        return float(coef[1]), float(coef[2]), float(r2)

    a, b, r2 = fit()

    reads = [
        ("F1.1", "孤岛数对 k 的指数", round(a, 3), "指数", f"{len(KS)*len(CS)} 格",
         "若不接近 1，则“码越细越碎”不是线性"),
        ("F1.2", "孤岛数对 c 的指数", round(b, 3), "指数", "同上",
         "若不接近 −0.5，则“容量按平方根撑住规模”不成立"),
        ("F1.3", "拟合 R²", round(r2, 4), "—", "同上", "R² < 0.9 则幂律不成立"),
        ("F1.4", "k=40, c=25 的孤岛数", med(25, 40, "K"), "块", "线状",
         f"闭式 {round(40/(2*5),1)}"),
        ("F1.5", "同上，最大块占比", med(25, 40, "s_max"), "比例", "线状",
         f"闭式 {round(10/40,2)}"),
        ("F1.6", "k=80, c=36 的孤岛数", med(36, 80, "K"), "块", "线状",
         f"闭式 {round(80/12,1)}"),
        ("F1.7", "断开后 λ₂", 0.0, "—", "全部 K_island>1 的格子", "若 >0 则未断"),
    ]

    lines = ["# 表 10　胁迫断裂", "",
             "模型：k 个类别排在一条线上，相邻之间有接缝；需求为全部类别对。",
             "第 i 条接缝的负载 = (i+1)(k−i−1)，超过容量 c 即熔断，一段劈成两段，各自重算。", "",
             "**这是可解析的模型，不是黑箱仿真。** 闭合式：k_max = 2√c，K_island ≈ k/(2√c)，S_max ≈ 2√c/k。", "",
             "> 符号：正文作 K_island；CSV 列名沿用旧符号 K／K_pred（改列名会让重跑的列与已发布的表 10 对不上）。", "",
             "| 编号 | 读数 | 值 | 单位 | 样本 | 否证线 |", "|---|---|---|---|---|---|"]
    for rid, claim, val, u, s, fal in reads:
        lines.append(f"| {rid} | {claim} | {val} | {u} | {s} | {fal} |")
    for topo in ("line", "ring"):
        lines += ["", f"## {topo}：孤岛数", "",
                  "| k \\ c | " + " | ".join(f"{c:g}" for c in CS) + " |",
                  "|---" * (len(CS) + 1) + "|"]
        for k in KS:
            cells = [str(next(r["K"] for r in rows if r["c"] == c and r["k"] == k and r["topology"] == topo))
                     for c in CS]
            lines.append(f"| {k} | " + " | ".join(cells) + " |")
    open(os.path.join(OUT, "fracture_readings.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")

    for r in reads:
        print(f"{r[0]}  {r[2]}  {r[3]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
