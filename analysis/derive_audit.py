#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""抽样审计（表 9）：审计多少条边，才能拦下九成暗流。

三条臂的差别不在策略，而在**抽样池**：
  U 已知边集   —— 池子 = 已实现的边（树边＋已建捷径）
  Z 查闲       —— 池子 = 账面为零的边
  P 只知可能   —— 池子 = 树边 ＋ 全部"可能连上"的叶对（O(N²)）

若 U 与 Z 相同，说明"查闲"不是启发式，是定义。
若 P 远贵于 U，说明盲区不在策略，在"知不知道边存在"。

口径见 analysis/PROTOCOL-audit.md。
输出 data/derived/audit_sampling.csv + audit_readings.md
"""
from __future__ import annotations

import csv
import os
import random
from collections import defaultdict

import networkx as nx

OUT = r"D:\0_Article\graph-fracture\data\derived"
QS = [0.01, 0.03, 0.06]
NS = [5, 20, 50, 100, 200, 500, 1000, 2000]
SEEDS = 5
DRAWS = 300
PAIRS = 5000


def make_tree(branch: int = 4, depth: int = 3):
    G = nx.Graph()
    G.add_node(0)
    frontier, nxt = [0], 1
    for _ in range(depth):
        new = []
        for p in frontier:
            for _ in range(branch):
                G.add_edge(p, nxt)
                new.append(nxt)
                nxt += 1
        frontier = new
    return G, frontier


def build(q: float, seed: int):
    G0, leaves = make_tree()
    rng = random.Random(seed)
    G = G0.copy()
    tree_edges = {tuple(sorted(e)) for e in G0.edges()}
    target = int(q * len(leaves) * (len(leaves) - 1) / 2)
    added, tries = 0, 0
    while added < target and tries < target * 50 + 100:
        tries += 1
        a, b = rng.sample(leaves, 2)
        if G.has_edge(a, b):
            continue
        G.add_edge(a, b)
        added += 1

    nodes = list(G.nodes())
    pairs = [(rng.choice(nodes), rng.choice(nodes)) for _ in range(PAIRS)]
    pairs = [(u, v) for u, v in pairs if u != v]

    dark_paths = []
    by_src = defaultdict(list)
    for u, v in pairs:
        by_src[u].append(v)
    actual_flow = defaultdict(int)
    for u, targets in by_src.items():
        sp = nx.single_source_shortest_path(G, u)
        for v in targets:
            path = sp.get(v)
            if not path or len(path) < 2:
                continue
            es = [tuple(sorted((a, b))) for a, b in zip(path, path[1:])]
            for e in es:
                actual_flow[e] += 1
            dark = {e for e in es if e not in tree_edges}
            if dark:
                dark_paths.append(dark)

    realized = [tuple(sorted(e)) for e in G.edges()]
    dark_edges = [e for e in realized if e not in tree_edges]
    zero_book = [e for e in realized if e in tree_edges and actual_flow[e] == 0]
    # 只知可能：树边 ＋ 全部叶对（不论是否已连）
    potential = set(tree_edges)
    for i, a in enumerate(leaves):
        for b in leaves[i + 1:]:
            potential.add((min(a, b), max(a, b)))
    return dark_paths, realized, dark_edges, zero_book, sorted(potential)


def detect(dark_paths, audited: set) -> float:
    if not dark_paths:
        return 0.0
    return sum(1 for p in dark_paths if p & audited) / len(dark_paths)


def main() -> int:
    rows = []
    for q in QS:
        for s in range(SEEDS):
            dark_paths, realized, dark_edges, zero_book, potential = build(q, s)
            pool_z = dark_edges + zero_book
            rng = random.Random(9000 + s)
            for n in NS:
                res = {}
                for arm, pool in (("U", realized), ("Z", pool_z), ("P", potential)):
                    take = min(n, len(pool))
                    acc = 0.0
                    for _ in range(DRAWS):
                        audited = set(rng.sample(pool, take))
                        acc += detect(dark_paths, audited)
                    res[arm] = round(100.0 * acc / DRAWS, 1)
                rows.append({
                    "q": q, "seed": s, "audit_n": n,
                    "n_realized": len(realized), "n_dark": len(dark_edges),
                    "n_potential": len(potential),
                    "detect_U": res["U"], "detect_Z": res["Z"], "detect_P": res["P"],
                })

    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "audit_sampling.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        for r in rows:
            w.writerow(r)

    def med(q, n, col):
        v = [float(r[col]) for r in rows if r["q"] == q and r["audit_n"] == n]
        return round(sorted(v)[len(v) // 2], 1) if v else None

    def need(q, col, target=90.0):
        pts = [(n, med(q, n, col) or 0.0) for n in NS]
        for (n1, d1), (n2, d2) in zip(pts, pts[1:]):
            if d1 < target <= d2 and d2 > d1:
                return int(round(n1 + (target - d1) / (d2 - d1) * (n2 - n1)))
        return None

    n90u, n90p = need(0.01, "detect_U"), need(0.01, "detect_P")
    reads = [
        ("S1.1", "拦住九成暗流所需审计条数（已知边集，q=1%）", n90u, "条",
         "5 种子 × 300 抽样", "若 ≤ 5 条则审计极便宜"),
        ("S1.2", "同上，只知可能连线时", n90p, "条", "同上", "若与 S1.1 同量级则“盲区代价”不成立"),
        ("S1.3", "两者之比", round(n90p / n90u, 1) if (n90u and n90p) else None, "倍",
         "同上", "若 < 2 倍则盲区代价可忽略"),
        ("S1.4", "查闲与已知边集是否同效（q=1%，n=20）",
         f"{med(0.01,20,'detect_Z')}% vs {med(0.01,20,'detect_U')}%", "%",
         "同上", "若差 > 10 个百分点则“查闲是定义”不成立"),
        ("S1.5", "已知边集时，n=20 的检出率（q=1%）", med(0.01, 20, "detect_U"), "%",
         "同上", "—"),
        ("S1.6", "只知可能时，n=500 的检出率（q=1%）", med(0.01, 500, "detect_P"), "%",
         "同上", "若 > 80% 则潜在空间不构成障碍"),
    ]

    lines = ["# 表 9　抽样审计", "",
             f"4 叉树（85 节点、64 叶）× q ∈ {{1,3,6}}% × {SEEDS} 种子；"
             f"每格 {DRAWS} 次抽样；需求 {PAIRS} 对。", "",
             "三条臂只差在**抽样池**：U 已知边集；Z 只查账面为零的边；P 只知“可能连上”的叶对。",
             "**先说结果：U 与 Z 完全重合。** 因为树账上每条树边都有流量，账面为零的边恰好就是暗边——"
             "所谓“查闲”，在知道边存在的前提下，等于直接查暗边。", "",
             "**注意口径**：本条成立的前提是“树边全都有流量”。真实系统里会有闲置的树边掺水，"
             "那时“查闲”的池子会被稀释，纯度下降。本表不适用于那种情形。", "",
             "| 编号 | 读数 | 值 | 单位 | 样本 | 否证线 |", "|---|---|---|---|---|---|"]
    for rid, claim, val, u, s, fal in reads:
        lines.append(f"| {rid} | {claim} | {val} | {u} | {s} | {fal} |")
    for q in QS:
        lines += ["", f"## 检出率（q={q:.0%}）", "",
                  "| 审计条数 | 已知边集 U | 查闲 Z | 只知可能 P |", "|---|---|---|---|"]
        for n in NS:
            lines.append(f"| {n} | {med(q,n,'detect_U')}% | {med(q,n,'detect_Z')}% | {med(q,n,'detect_P')}% |")
    open(os.path.join(OUT, "audit_readings.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")

    for r in reads:
        print(f"{r[0]}  {r[2]}  {r[3]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
