#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把表 7 与表 10 焊在一起：断岛数对容量的指数，应当等于 −1/α。

表 7 给的是等周指数 α：跨割需求 ∝ N^α（稠密 1.96，稀疏 1.00）。
若接缝负载按 N^α 长、容量是 c，则稳定段长 n ∝ c^(1/α)，孤岛数 K_island ∝ c^(−1/α)。
本脚本用同一套劈裂模型，把需求换成"每格 κ 个随机伙伴"，测 K_island 对 c 的双对数斜率：

    κ = 全部      → 稠密，α=2，预测 −0.50
    κ = 1,2,3,6   → 稀疏，α=1，预测 −1.00

同时直接测 α：把 k 取大，看中缝负载怎么随 k 长。

输出 data/derived/sparse_fracture.csv + sparse_fracture_readings.md
"""
from __future__ import annotations

import csv
import math
import os
import random
import statistics

import numpy as np

OUT = os.path.join(os.path.dirname(__file__), "..", "data", "derived")
KS = [100, 200, 400, 800]
CS = [4, 9, 16, 25, 36, 49, 64]
KAPPAS = ["dense", 1, 2, 3, 6]
SEEDS = 5


def demand_pairs(k: int, kappa, rng: random.Random):
    """返回按 a<b 排好的点对数组。dense = 全对全。"""
    if kappa == "dense":
        a, b = np.triu_indices(k, 1)
        return np.stack([a, b], axis=1)
    pairs = set()
    for u in range(k):
        targets = rng.sample([v for v in range(k) if v != u], min(kappa, k - 1))
        for v in targets:
            pairs.add((u, v) if u < v else (v, u))
    return np.array(sorted(pairs), dtype=np.int64) if pairs else np.zeros((0, 2), dtype=np.int64)


def seam_loads(pairs: np.ndarray, lo: int, hi: int):
    """段 [lo,hi) 内每条缝的负载；缝 i 指 i 与 i+1 之间。

    load[i] = #{pairs: a ≤ i < b}。用差分 + 前缀和，O(pairs + n)。
    """
    n = hi - lo
    if n <= 1:
        return np.zeros(0)
    inside = pairs[(pairs[:, 0] >= lo) & (pairs[:, 1] < hi)]
    a = inside[:, 0] - lo
    b = inside[:, 1] - lo
    diff = np.bincount(a, minlength=n) - np.bincount(b, minlength=n)
    return np.cumsum(diff)[: n - 1]


def split(lo, hi, pairs, c, out, kappa, rng, local):
    loads = seam_loads(pairs, lo, hi)
    if loads.size == 0 or loads.max() <= c:
        out.append(hi - lo)
        return
    i = lo + int(np.argmax(loads))
    if local and kappa != "dense":
        # 各岛重新配伙伴：段内重新生成 κ 个随机伙伴
        sub = demand_pairs(hi - lo, kappa, rng) + lo
        left = sub[sub[:, 1] <= i]
        right = sub[sub[:, 0] >= i + 1]
        split(lo, i + 1, left, c, out, kappa, rng, local)
        split(i + 1, hi, right, c, out, kappa, rng, local)
    else:
        split(lo, i + 1, pairs, c, out, kappa, rng, local)
        split(i + 1, hi, pairs, c, out, kappa, rng, local)


def run(k, kappa, c, seed, local=True):
    rng = random.Random(seed * 7919 + k)
    pairs = demand_pairs(k, kappa, rng)
    out = []
    split(0, k, pairs, c, out, kappa, rng, local)
    return len(out), pairs


def fit(ys, c=CS):
    xs = [math.log(v) for v in c]
    ly = [math.log(max(v, 1e-9)) for v in ys]
    mx, my = sum(xs) / len(xs), sum(ly) / len(ly)
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ly)) / sum((x - mx) ** 2 for x in xs)
    ss = sum((y - my) ** 2 for y in ly)
    se = sum((y - my - b * (x - mx)) ** 2 for x, y in zip(xs, ly))
    return b, (1 - se / ss if ss else float("nan"))


def main() -> int:
    rows = []
    for local in (True, False):
        for kappa in KAPPAS:
            if not local and kappa == "dense":
                continue          # 稠密两种口径相同
            for k in KS:
                for c in CS:
                    Ks = [run(k, kappa, c, s, local)[0] for s in range(SEEDS)]
                    rows.append({"mode": "local" if local else "global",
                                 "kappa": kappa, "k": k, "c": c, "K": statistics.median(Ks)})

    # 等周指数：中缝负载对 k
    for kappa in KAPPAS:
        alphas = []
        kk = (200, 400, 800, 1600)
        for k in kk:
            vals = []
            for s in range(SEEDS):
                _, pairs = run(k, kappa, 10 ** 9, s, True)   # 不劈，只为拿负载
                loads = seam_loads(pairs, 0, k)
                vals.append(loads[k // 2 - 1] if loads.size else 0)
            alphas.append(statistics.median(vals))
        rows.append({"mode": "alpha", "kappa": kappa, "k": "alpha", "c": "",
                     "K": round(fit(alphas, kk)[0], 3)})

    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "sparse_fracture.csv")
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    L = ["# 表 22　稀疏需求：断岛数对容量的指数 = −1/α", "",
         "> 同一劈裂模型，需求换成「每格 κ 个随机伙伴」；5 个种子取中位。",
         "> 预测：稠密 α=2 → 指数 −0.50；稀疏 α=1 → 指数 −1.00。",
         "> 生成：`python analysis/derive_sparse_fracture.py`。", "",
         "| 口径 | κ | α（中缝负载对 k 的斜率） | K_island 对 c 的斜率（各 k 的中位） | 预测 −1/α |",
         "|---|---|---|---|---|"]
    print("mode    kappa   alpha   slope(K~c)   -1/alpha")
    for mode in ("local", "global"):
        for kappa in KAPPAS:
            if mode == "global" and kappa == "dense":
                continue
            a = [r["K"] for r in rows if r["mode"] == "alpha" and r["kappa"] == kappa][0]
            slopes = []
            for k in KS:
                ys = [r["K"] for r in rows if r["mode"] == mode and r["kappa"] == kappa and r["k"] == k]
                slopes.append(fit(ys)[0])
            b = statistics.median(slopes)
            pred = -1.0 / a if a else float("nan")
            print(f"{mode:>6}  {str(kappa):>6}  {a:6.3f}  {b:11.3f}  {pred:9.2f}")
            L.append(f"| {mode} | {kappa} | {a:.3f} | **{b:.3f}**（各 k：{', '.join(f'{s:.2f}' for s in slopes)}） | {pred:.2f} |")
    with open(os.path.join(OUT, "sparse_fracture_readings.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print("wrote", os.path.abspath(path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
