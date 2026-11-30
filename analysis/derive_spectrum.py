#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""第 11 章：两个算子的 λₙ 不是同一个数。

`scar_cycles.csv` 里的 `lambdan` 是**邻接矩阵**的最大特征值（谱半径）。
《区分的语言》定理 17.1 用的是**拉普拉斯矩阵**的最大特征值。
两者不是一回事：一个量"最多能连几条"，一个量"最快的扩散模式有多快"。

本脚本按同一批图、同一套规则复跑 24 轮，每轮记三个量：
  lam2_L     拉普拉斯第二小特征值（Fiedler 值，与 scar_cycles 一致）
  lamn_L     拉普拉斯最大特征值（定理 17.1 要的那个）
  lamn_A     邻接矩阵最大特征值（scar_cycles 里的那个，留作对照）

输出 data/derived/spectrum.csv（576 行）
"""
from __future__ import annotations

import csv
import os
import statistics

import networkx as nx
import numpy as np
from scipy.sparse.linalg import eigsh

import derive_scar_ratchet as M

OUT = os.path.join(os.path.dirname(__file__), "..", "data", "derived")


def spectra(G):
    A = nx.to_numpy_array(G)
    lamn_A = float(np.linalg.eigvalsh(A)[-1])
    L = np.diag(A.sum(1)) - A
    lamn_L = float(eigsh(L, k=1, which="LA", return_eigenvectors=False)[0])
    k = min(2, L.shape[0] - 1)
    vals = eigsh(L, k=k, which="SM", return_eigenvectors=False)
    lam2 = float(sorted(vals)[1]) if len(vals) > 1 else 0.0
    return lam2, lamn_L, lamn_A


def run(seed, arm):
    G = M.make_graph(seed)
    rng = __import__("random").Random(seed * 7919 + (1 if arm == "A" else 2))
    rows = []
    for r in range(M.ROUNDS):
        bc = nx.edge_betweenness_centrality(G, normalized=False)
        e = max(bc, key=bc.get)
        u, v = e
        G.remove_edge(u, v)
        G.add_edge(u, v)
        if arm == "A":
            M.add_inside(G, u, rng)
            M.add_inside(G, v, rng)
        else:
            M.add_cross(G, u, v, rng)
            M.add_cross(G, u, v, rng)
        lam2, lamn_L, lamn_A = spectra(G)
        rows.append({
            "seed": seed, "arm": arm, "round": r + 1,
            "seam": sum(1 for a, b in G.edges() if M.block_of(a) != M.block_of(b)),
            "lam2_L": round(lam2, 6),
            "lamn_L": round(lamn_L, 6),
            "lamn_A": round(lamn_A, 6),
            "beta1": round(1.0 / lamn_L, 6),
            "beta2": round(1.0 / lam2, 6),
            "W": round(1.0 / lam2 - 1.0 / lamn_L, 6),
            "R_L": round(lamn_L / lam2, 3),
        })
    return rows


def main() -> int:
    rows = []
    for seed in range(M.SEEDS):
        for arm in ("A", "B"):
            rows += run(seed, arm)
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "spectrum.csv")
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    for arm in "AB":
        rs = [r for r in rows if r["arm"] == arm]
        r24 = [r for r in rs if r["round"] == 24]
        r1 = [r for r in rs if r["round"] == 1]
        print(arm,
              "lamn_L", round(statistics.median([float(r["lamn_L"]) for r in r1]), 3), "→",
              round(statistics.median([float(r["lamn_L"]) for r in r24]), 3),
              "| lamn_A", round(statistics.median([float(r["lamn_A"]) for r in r1]), 3), "→",
              round(statistics.median([float(r["lamn_A"]) for r in r24]), 3),
              "| R_L", round(statistics.median([float(r["R_L"]) for r in r1]), 1), "→",
              round(statistics.median([float(r["R_L"]) for r in r24]), 1))
    print("wrote", os.path.abspath(path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
