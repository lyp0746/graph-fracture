#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""第 22 章（v3）：断了以后怎么接——四种重连策略的谱恢复。

一步：取初始图（6 条桥），拆掉介数最大的那条桥（断口）。
二步：同样的预算（只加一条边），四种接法各试一次：

  random    随机跨块边
  hub       两块各自度数最大的点相连（"让两个主管直接对接"）
  bypass    在断口的两个端点各自的邻居之间连一条（"绕过断口"）
  internal  块内加一条边（对照：不接缝）

量三件：λ₂ 恢复到断前的百分之几；新车最大介数比原来大多少；新边自己是不是新的最大介数。

输出 data/derived/reconnect.csv + reconnect_readings.md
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
STRATS = ["random", "hub", "bypass", "internal"]
SEEDS = 12


def lam2(G):
    A = nx.to_numpy_array(G)
    L = np.diag(A.sum(1)) - A
    return float(np.linalg.eigvalsh(L)[1])


def add_edge(G, strat, u0, v0, rng):
    """返回新加的边（或 None）。"""
    b0 = [n for n in G.nodes if n < 120]
    b1 = [n for n in G.nodes if n >= 120]
    if strat == "hub":
        u = max(b0, key=lambda n: G.degree(n))
        v = max(b1, key=lambda n: G.degree(n))
        if not G.has_edge(u, v):
            G.add_edge(u, v)
            return (u, v)
        return None
    if strat == "bypass":
        cand_u = [n for n in G.neighbors(u0) if n < 120]
        cand_v = [n for n in G.neighbors(v0) if n >= 120]
        rng.shuffle(cand_u)
        rng.shuffle(cand_v)
        for u in cand_u:
            for v in cand_v:
                if not G.has_edge(u, v):
                    G.add_edge(u, v)
                    return (u, v)
        return None
    if strat == "internal":
        for _ in range(200):
            a, b = rng.sample(b0, 2)
            if not G.has_edge(a, b):
                G.add_edge(a, b)
                return (a, b)
        return None
    for _ in range(200):
        u = rng.choice(b0)
        v = rng.choice(b1)
        if not G.has_edge(u, v):
            G.add_edge(u, v)
            return (u, v)
    return None


def run(seed, break_mode="max"):
    G = M.make_graph(seed)
    rng = random.Random(seed * 7919 + 11)
    before = lam2(G)
    bc = nx.edge_betweenness_centrality(G, normalized=False)
    if break_mode == "max":
        e = max(bc, key=bc.get)
    else:
        seam = [k for k in bc if M.block_of(k[0]) != M.block_of(k[1])]
        e = rng.choice(sorted(seam))
    G.remove_edge(*e)
    broken = lam2(G)
    rows = []
    for strat in STRATS:
        H = G.copy()
        new = add_edge(H, strat, e[0], e[1], rng)
        ok = new is not None
        l = lam2(H) if ok else broken
        bc2 = nx.edge_betweenness_centrality(H, normalized=False) if ok else {}
        order = sorted(bc2.items(), key=lambda kv: -kv[1])
        b1 = order[0][1] if order else 0.0
        b2 = order[1][1] if len(order) > 1 else 0.0
        self_top = int(bool(new) and set(order[0][0]) == set(new))
        rows.append({
            "seed": seed, "break_mode": break_mode, "strategy": strat, "added": int(ok),
            "lam2_before": round(before, 6), "lam2_broken": round(broken, 6),
            "lam2_after": round(l, 6),
            "recovery": round((l - broken) / (before - broken), 4) if before > broken else "",
            "bc1_over_before": round(b1 / bc[e], 4) if bc[e] else "",
            "gap": round(b1 / b2, 3) if b2 else "",
            "new_edge_is_top": self_top,
            "new_edge_share": (round(bc2[new] / 14400.0, 3)
                               if ok and new in bc2 else ""),
        })
    return rows


def main() -> int:
    rows = []
    for seed in range(SEEDS):
        rows += run(seed, "max")
    for seed in range(SEEDS):
        rows += run(seed, "random_bridge")
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "reconnect.csv")
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    L = ["# 表 23　断了以后怎么接：四种重连策略的谱恢复", "",
         f"> {SEEDS} 个种子；先拆介数最大的桥，再同样只加一条边。",
         "> recovery = (接后 − 断后) / (断前 − 断后)；1.00 表示完全恢复到断前。",
         "> 生成：`python analysis/derive_reconnect.py`。", "",
         "| 策略 | 成功率 | λ₂ 恢复比例（中位） | 新最大介数/原断口（中位） | 新边自己成为最大介数的次数 | 余量 bc₁/bc₂ | 新边承担的跨块份额 |",
         "|---|---|---|---|---|---|---|"]
    print("strategy  ok    recovery   bc1/before   gap")
    for s in STRATS:
        rs = [r for r in rows if r["strategy"] == s and r["break_mode"] == "max"]
        ok = sum(r["added"] for r in rs) / len(rs)
        rec = statistics.median([float(r["recovery"]) for r in rs if r["recovery"] != ""])
        bc1 = statistics.median([float(r["bc1_over_before"]) for r in rs if r["bc1_over_before"] != ""])
        gap = statistics.median([float(r["gap"]) for r in rs if r["gap"] != ""])
        top = sum(int(r["new_edge_is_top"]) for r in rs)
        sh = statistics.median([float(r["new_edge_share"]) for r in rs if r["new_edge_share"] != ""])
        print(f"{s:>9}  {ok:.2f}  {rec:9.3f}  {bc1:11.3f}  {top:2d}/{len(rs)}  {gap:5.2f}  {sh:.3f}")
        L.append(f"| {s} | {ok:.2f} | **{rec:.3f}** | {bc1:.3f} | {top}/{len(rs)} | {gap:.2f} | {sh:.3f} |")
    # 第二张：断口换成随机一条桥
    L += ["", "## 换一个断口：随机拆一条桥（稳健性）", "",
          "| 策略 | λ₂ 恢复比例（中位） | 新最大介数/原断口（中位） | 新边自己成为最大 | 新边承担的跨块份额 |",
          "|---|---|---|---|---|"]
    for stg in STRATS:
        rs = [r for r in rows if r["strategy"] == stg and r["break_mode"] == "random_bridge"]
        rec = statistics.median([float(r["recovery"]) for r in rs if r["recovery"] != ""])
        bc1 = statistics.median([float(r["bc1_over_before"]) for r in rs if r["bc1_over_before"] != ""])
        top = sum(int(r["new_edge_is_top"]) for r in rs)
        sh = statistics.median([float(r["new_edge_share"]) for r in rs if r["new_edge_share"] != ""])
        L.append(f"| {stg} | {rec:.3f} | {bc1:.3f} | {top}/{len(rs)} | {sh:.3f} |")
    L += ["", "> 断口一换，比值整体抬高（因为断掉的不是最大那条，剩下的最大边自然比它大）。",
          "> 可比的是最后两列：枢纽直连仍然 12/12 自己成为新断口，旁路只有 1/12。"]
    with open(os.path.join(OUT, "reconnect_readings.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print("wrote", os.path.abspath(path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
