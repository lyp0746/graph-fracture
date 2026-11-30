#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""第 10 章：不动点的余量。

同一批图（与 derive_scar_ratchet.py 同种子同规则，逐轮复现），
但每轮多记两件 scar_cycles.csv 里没有的东西：

  bc1 / bc2   本轮最大与次大边介数
  gap         第一名领先第二名多少倍（bc1/bc2）
  rank        上一轮的失败边在本轮的介数排名（1 = 仍居首）

用途：92.8% 的"同一处再断"是因为判据不动，还是因为第一名只是勉强领先？
若 gap 很小，小幅扰动就能换断点；若 gap 很大，断点是判据的稳定解。

输出 data/derived/fixedpoint.csv（576 行）
"""
from __future__ import annotations

import csv
import os
import random
import statistics
from collections import defaultdict

import networkx as nx

import derive_scar_ratchet as M

OUT = os.path.join(os.path.dirname(__file__), "..", "data", "derived")


def run(seed: int, arm: str):
    G = M.make_graph(seed)
    rng = random.Random(seed * 7919 + (1 if arm == "A" else 2))
    rows = []
    prev = None
    for r in range(M.ROUNDS):
        bc = nx.edge_betweenness_centrality(G, normalized=False)
        order = sorted(bc.items(), key=lambda kv: -kv[1])
        e, b1 = order[0]
        b2 = order[1][1] if len(order) > 1 else float("nan")
        u, v = e
        G.remove_edge(u, v)
        kind = ("first" if prev is None else
                "same" if set(e) == set(prev) else
                "adjacent" if set(e) & set(prev) else "moved")
        G.add_edge(u, v)
        if arm == "A":
            M.add_inside(G, u, rng)
            M.add_inside(G, v, rng)
        else:
            M.add_cross(G, u, v, rng)
            M.add_cross(G, u, v, rng)
        # 上一轮那条边，本轮排第几
        if prev is not None:
            p = tuple(sorted(prev))
            rank = 1 + sum(1 for k, _ in order if tuple(sorted(k)) != p and _ > bc.get(p, -1))
        else:
            rank = 1
        rows.append({
            "seed": seed, "arm": arm, "round": r + 1,
            "fail_u": u, "fail_v": v,
            "bc1": round(b1, 2), "bc2": round(b2, 2),
            "gap": round(b1 / b2, 3) if b2 else "",
            "prev_rank": rank,
            "kind": kind,
            "seam": sum(1 for a, b in G.edges() if M.block_of(a) != M.block_of(b)),
        })
        prev = e
    return rows


def main() -> int:
    rows = []
    for seed in range(M.SEEDS):
        for arm in ("A", "B"):
            rows += run(seed, arm)
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "fixedpoint.csv")
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    by = defaultdict(list)
    for r in rows:
        by[(r["seed"], r["arm"])].append(r)
    for k in by:
        by[k].sort(key=lambda x: x["round"])

    print("arm  gap_min  gap_med  gap_max  prev_rank1_share")
    for arm in "AB":
        g = [float(r["gap"]) for r in rows if r["arm"] == arm]
        r1 = [r["prev_rank"] for r in rows if r["arm"] == arm and r["round"] > 1]
        print(f"{arm}  {min(g):6.2f}  {statistics.median(g):7.2f}  {max(g):7.2f}  "
              f"{100*sum(1 for x in r1 if x==1)/len(r1):5.1f}%")
    # 每轮 gap 的中位，用于看余量是否随轮次变薄
    print("\nround  gapA  gapB")
    for rd in (1, 2, 6, 12, 18, 24):
        a = statistics.median([float(r["gap"]) for r in rows if r["arm"] == "A" and r["round"] == rd])
        b = statistics.median([float(r["gap"]) for r in rows if r["arm"] == "B" and r["round"] == rd])
        print(f"{rd:5d}  {a:5.2f}  {b:5.2f}")
    # 断点搬走的那几轮，余量是多少
    mv = [float(r["gap"]) for r in rows if r["arm"] == "A" and r["kind"] == "moved"]
    if mv:
        print(f"\nA 臂 moved 轮的 gap：中位 {statistics.median(mv):.2f}，最小 {min(mv):.2f}，最大 {max(mv):.2f}，n={len(mv)}")
    print(f"\nwrote {os.path.abspath(path)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
