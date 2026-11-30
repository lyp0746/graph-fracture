#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""第 13 章的承重实验：两块什么时候在谱上不再是两块。

做法：同一批初始图（6 条桥），按随机顺序逐个补跨块边，m 从 6 推到 864
（864 = 0.06×120×120，即跨块密度追平块内密度）。每个 m 上算：

  lam2        第二小拉普拉斯特征值（接缝模式）
  lam3        第三小（块内第一个模式）
  gap         lam3 − lam2：接缝模式与块内模式的距离
  capture     lam2 / (4m/n)：上界用了多少
  corr        Fiedler 向量与 ±1 块指示向量的相关系数（绝对值）
  wrong_frac  Fiedler 符号与块归属不一致的节点比例（取两种符号里小的一种）
  cut_edges   Fiedler 划分切断的边数（接缝就是 m，熔解后接近全图一半）

输出 data/derived/collapse.csv + collapse_readings.md
"""
from __future__ import annotations

import csv
import os
import random
import statistics as st

import networkx as nx
import numpy as np

import derive_scar_ratchet as M

OUT = os.path.join(os.path.dirname(__file__), "..", "data", "derived")
GRID = [6, 8, 10, 12, 14, 16, 20, 24, 28, 32, 40, 48, 54,
        56, 58, 60, 62, 64, 66, 68, 70, 72, 74, 76, 78, 80,
        84, 88, 92, 96, 100, 110, 120, 128, 140, 150, 160, 180, 200,
        240, 280, 320, 400, 480, 560, 640, 720, 864]
N = 240


def laplacian(G):
    A = nx.to_numpy_array(G)
    return np.diag(A.sum(1)) - A


def run(seed):
    G = M.make_graph(seed)
    rng = random.Random(seed * 104729 + 7)
    # 候选跨块边池：块间所有尚未连上的点对，打乱后逐个补
    pool = [(u, 120 + v) for u in range(120) for v in range(120) if not G.has_edge(u, 120 + v)]
    rng.shuffle(pool)
    rows = []
    for target in GRID:
        while sum(1 for a, b in G.edges() if M.block_of(a) != M.block_of(b)) < target:
            if not pool:
                break
            u, v = pool.pop()
            if not G.has_edge(u, v):
                G.add_edge(u, v)
        m = sum(1 for a, b in G.edges() if M.block_of(a) != M.block_of(b))
        L = laplacian(G)
        ev, vec = np.linalg.eigh(L)
        lam2, lam3, lamn = float(ev[1]), float(ev[2]), float(ev[-1])
        f = vec[:, 1]
        ind = np.array([-1.0] * 120 + [1.0] * 120)
        corr = abs(float(np.corrcoef(f, ind)[0, 1]))
        b0 = f[:120]
        b1 = f[120:]
        # 每个块内的多数符号
        wrong = int((b0 > 0).sum() + (b1 < 0).sum())
        wrong = min(wrong, N - wrong)
        # Fiedler 划分切断了多少条边
        side = f > 0
        cut = sum(1 for a, b in G.edges() if side[a] != side[b])
        rows.append({
            "seed": seed, "m": m,
            "lam2": round(lam2, 6), "lam3": round(lam3, 6), "lamn": round(lamn, 4),
            "gap": round(lam3 - lam2, 6),
            "capture": round(lam2 / (4 * m / N), 4),
            "corr": round(corr, 4),
            "wrong_frac": round(wrong / N, 4),
            "cut_edges": cut, "cut_excess": cut - m,
        })
    return rows


def main() -> int:
    rows = []
    for seed in range(12):
        rows += run(seed)
        print("seed", seed, "done")

    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "collapse.csv")
    with open(path, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    by_m = {}
    for r in rows:
        by_m.setdefault(r["m"], []).append(r)
    L = ["# 表 20　谱隙塌陷：两块什么时候不再是两块", "",
         "> 12 个种子；从 6 条桥起，随机补跨块边到 864 条（= 块内密度）。",
         "> 生成：`python analysis/derive_collapse.py`。", "",
         "| m | 跨块/块内密度 | λ₂ | λ₃ | **λ₃−λ₂** | λₙ | λ₂/(4m/n) | \\|corr\\| | 符号不一致 | 切超出的边 |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    print("\n  m   p/p_in   lam2      lam3      gap       capture  |corr|  wrong  cut")
    for m in sorted(by_m):
        rs = by_m[m]
        med = lambda k: st.median([float(r[k]) for r in rs])
        L.append(f"| {m} | {m/864:.3f} | {med('lam2'):.4f} | {med('lam3'):.3f} | "
                 f"**{med('gap'):.4f}** | {med('lamn'):.2f} | {med('capture'):.3f} | {med('corr'):.3f} | "
                 f"{med('wrong_frac'):.3f} | {med('cut_excess'):.0f} |")
        print(f"{m:4d}  {m/864:6.3f}  {med('lam2'):8.4f}  {med('lam3'):8.3f}  {med('gap'):8.4f}  "
              f"{med('capture'):6.3f}  {med('corr'):5.3f}  {med('wrong_frac'):5.3f}  {med('cut_edges'):5.0f}")
    with open(os.path.join(OUT, "collapse_readings.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")
    print("wrote", os.path.abspath(path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
