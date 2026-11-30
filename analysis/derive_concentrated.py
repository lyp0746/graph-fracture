#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""第 12 章补做：把容量压在六条桥上，还是摊到五十四条桥上？

同一个"总容量 54 个单位"，三种放法：
  B 臂    ：54 条桥，每条权 1        （scar_cycles.csv 的 B 臂）
  加宽臂  ： 6 条桥，每条权 9        （本轮新算）
  极限    ： 6 条桥，权重趋于无穷    （把每对桥端点合并后的 λ₂）

若 λ₂ 只认总容量，三者应当相同。实测不是。

输出 data/derived/concentrated.csv（12 种子 × 5 个权重档）
"""
from __future__ import annotations

import csv
import os
import random
import statistics

import networkx as nx
import numpy as np

import derive_scar_ratchet as M

OUT = os.path.join(os.path.dirname(__file__), "..", "data", "derived")
WIDTHS = [1, 2, 4, 9, 27]


def lam2(G, weight=None):
    A = nx.to_numpy_array(G, weight=weight)
    L = np.diag(A.sum(1)) - A
    return float(np.linalg.eigvalsh(L)[1])


def run_arm_a(seed):
    """复跑 A 臂 24 轮，拿到末态图（6 条桥）。"""
    G = M.make_graph(seed)
    rng = random.Random(seed * 7919 + 1)
    for _ in range(M.ROUNDS):
        bc = nx.edge_betweenness_centrality(G)
        e = max(bc, key=bc.get)
        u, v = e
        G.remove_edge(u, v)
        G.add_edge(u, v)
        M.add_inside(G, u, rng)
        M.add_inside(G, v, rng)
    return G


def run_arm_b(seed):
    G = M.make_graph(seed)
    rng = random.Random(seed * 7919 + 2)
    for _ in range(M.ROUNDS):
        bc = nx.edge_betweenness_centrality(G)
        e = max(bc, key=bc.get)
        u, v = e
        G.remove_edge(u, v)
        G.add_edge(u, v)
        M.add_cross(G, u, v, rng)
        M.add_cross(G, u, v, rng)
    return G


def main() -> int:
    rows = []
    for seed in range(M.SEEDS):
        A = run_arm_a(seed)
        B = run_arm_b(seed)
        seam = [(a, b) for a, b in A.edges() if M.block_of(a) != M.block_of(b)]
        base = lam2(A)
        b54 = lam2(B)
        # 极限：把每对桥端点合并（权重无穷）
        C = nx.contracted_nodes(A, *seam[0], self_loops=False)
        for a, b in seam[1:]:
            if C.has_node(a) and C.has_node(b):
                C = nx.contracted_nodes(C, a, b, self_loops=False)
        lim = lam2(nx.Graph(C))
        for w in WIDTHS:
            H = A.copy()
            for a, b in seam:
                H[a][b]["weight"] = float(w)
            rows.append({
                "seed": seed,
                "seam": len(seam),
                "width": w,
                "lam2": round(lam2(H, "weight"), 6),
                "ratio_vs_A": round(lam2(H, "weight") / base, 4),
                "ratio_vs_B": round(lam2(H, "weight") / b54, 4),
            })
        rows.append({
            "seed": seed, "seam": len(seam), "width": "inf",
            "lam2": round(lim, 6),
            "ratio_vs_A": round(lim / base, 4),
            "ratio_vs_B": round(lim / b54, 4),
        })
        print(seed, "seam", len(seam), "A", round(base, 4), "B54", round(b54, 4),
              "x9", round(lam2({**{}} or A, None), 4) if False else "", "lim", round(lim, 4))

    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "concentrated.csv")
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    print("\nwidth  lam2中位  ratio_vs_A中位  ratio_vs_B中位")
    for w in WIDTHS + ["inf"]:
        rs = [r for r in rows if str(r["width"]) == str(w)]
        print(f"{str(w):>5}  {statistics.median([r['lam2'] for r in rs]):9.4f}  "
              f"{statistics.median([r['ratio_vs_A'] for r in rs]):14.2f}  "
              f"{statistics.median([r['ratio_vs_B'] for r in rs]):14.2f}")
    print("wrote", os.path.abspath(path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
