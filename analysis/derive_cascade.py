#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""第 14 章：拆桥——介数往哪挪，级联会不会放大。

与第 13 章反方向：不补边，只拆边。每一步取当前介数最大的边拆掉，
不装回、不补丁，直到图断开。每步记四件事：

  bc1 / bc2      拆之前第一、第二大的边介数（余量）
  top_internal   块内边的最大介数（看它离第一还有多远）
  moved_share    被拆那条边的介数，有多大份额落到了剩下最大的那条桥上
  lam2           拆之后（断开前）的 Fiedler 值

关键问题：级联是放大（雪崩）还是收敛（直线）？

输出 data/derived/cascade.csv + cascade_readings.md
"""
from __future__ import annotations

import csv
import os
import statistics as st
from collections import defaultdict

import networkx as nx
import numpy as np

import derive_scar_ratchet as M

OUT = os.path.join(os.path.dirname(__file__), "..", "data", "derived")


def lam2(G):
    A = nx.to_numpy_array(G)
    L = np.diag(A.sum(1)) - A
    return float(np.linalg.eigvalsh(L)[1])


def run(seed):
    G = M.make_graph(seed)
    rows = []
    prev = None
    for step in range(1, 30):
        if not nx.is_connected(G):
            break
        bc = nx.edge_betweenness_centrality(G, normalized=False)
        order = sorted(bc.items(), key=lambda kv: -kv[1])
        e, b1 = order[0]
        b2 = order[1][1]
        seam = sum(1 for a, b in G.edges() if M.block_of(a) != M.block_of(b))
        top_int = max((v for (a, b), v in bc.items() if M.block_of(a) == M.block_of(b)),
                      default=float("nan"))
        is_seam = M.block_of(e[0]) != M.block_of(e[1])
        l_before = lam2(G)
        G.remove_edge(*e)
        # 被拆那条边的介数，挪到哪了
        moved = {}
        if nx.is_connected(G):
            bc2 = nx.edge_betweenness_centrality(G, normalized=False)
            for (a, b), v in bc2.items():
                if M.block_of(a) != M.block_of(b):
                    moved[(a, b)] = v - bc.get((a, b), 0.0)
        top_share = (max(moved.values()) / b1) if moved else float("nan")
        pos = [max(v, 0.0) for v in moved.values()]
        tot = sum(pos)
        ps = [v / tot for v in pos if v > 0] if tot else []
        eff = (1.0 / sum(p * p for p in ps)) if ps else float("nan")
        seam_bc = sum(v for (a, b), v in bc.items() if M.block_of(a) != M.block_of(b))
        total_bc = sum(bc.values())
        tot_share = (sum(v for v in moved.values() if v > 0) / b1) if moved else float("nan")
        rows.append({
            "seed": seed, "step": step,
            "is_seam": int(is_seam),
            "m_before": seam,
            "bc1": round(b1, 1), "bc2": round(b2, 1),
            "gap": round(b1 / b2, 3) if b2 else "",
            "top_internal": round(top_int, 1),
            "bridge_over_internal": round(b1 / top_int, 1) if top_int else "",
            "moved_share": round(top_share, 3) if moved else "",
            "seam_bc_share": round(seam_bc / total_bc, 3),
            "n_bridges_after": sum(1 for a, b in G.edges() if M.block_of(a) != M.block_of(b)),
            "eff_bridges": round(eff, 2) if ps else "",
            "moved_total": round(tot_share, 3) if moved else "",
            "lam2_after": round(lam2(G), 6) if nx.is_connected(G) else 0.0,
            "lam2_before": round(l_before, 6),
        })
        prev = e
    return rows


def main() -> int:
    rows = []
    for seed in range(12):
        rows += run(seed)

    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "cascade.csv")
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    by_seed = defaultdict(list)
    for r in rows:
        by_seed[r["seed"]].append(r)

    steps = [len(v) for v in by_seed.values()]
    print("每颗种子的级联步数：", steps, "中位", st.median(steps))
    print("拆掉的边全是桥？", all(r["is_seam"] == 1 for r in rows))

    print("\nstep  m_before  bc1      bc2      gap   bridge/int  moved_share  moved_total  lam2_before -> after")
    L = ["# 表 21　拆桥：介数往哪挪，级联会不会放大", "",
         "> 12 种子；每步拆当前介数最大的边，不装回，直到图断开。",
         "> 生成：`python analysis/derive_cascade.py`。", "",
         "| 步 | 剩几条桥（拆前） | bc₁ | bc₂ | 余量 bc₁/bc₂ | 桥/块内 | 挪给最大桥的份额 | 均摊份额 | 有效桥数/剩余桥数 | λ₂ 拆前 → 拆后 |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for s in range(1, 8):
        rs = [r for r in rows if r["step"] == s]
        if not rs:
            continue
        def med(k):
            vals = [float(r[k]) for r in rs if r[k] != ""]
            return st.median(vals) if vals else float("nan")
        print(f"{s:4d}  {med('m_before'):8.0f}  {med('bc1'):8.1f}  {med('bc2'):8.1f}  "
              f"{med('gap'):5.2f}  {med('bridge_over_internal'):10.1f}  {med('moved_share'):11.3f}  "
              f"{med('eff_bridges'):6.2f}/{med('n_bridges_after'):.0f}  "
              f"{med('lam2_before'):.5f} -> {med('lam2_after'):.5f}")
        uni = 1.0 / (6 - s) if s < 6 else float("nan")
        L.append(f"| {s} | {med('m_before'):.0f} | {med('bc1'):.0f} | {med('bc2'):.0f} | "
                 f"{med('gap'):.2f} | {med('bridge_over_internal'):.1f} | "
                 f"{(f'{med(chr(109)+chr(111)+chr(118)+chr(101)+chr(100)+chr(95)+chr(115)+chr(104)+chr(97)+chr(114)+chr(101)):.2f}' if s < 6 else '—')} | "
                 f"{(f'{uni:.2f}' if s < 6 else '—')} | "
                 f"{(f'{med(chr(101)+chr(102)+chr(102)+chr(95)+chr(98)+chr(114)+chr(105)+chr(100)+chr(103)+chr(101)+chr(115)):.2f} / {med(chr(110)+chr(95)+chr(98)+chr(114)+chr(105)+chr(100)+chr(103)+chr(101)+chr(115)+chr(95)+chr(97)+chr(102)+chr(116)+chr(101)+chr(114)):.0f}' if s < 6 else '—')} | "
                 f"{med('lam2_before'):.5f} → {med('lam2_after'):.5f} |")
    with open(os.path.join(OUT, "cascade_readings.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print("wrote", os.path.abspath(path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
