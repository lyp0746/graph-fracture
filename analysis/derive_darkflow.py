#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""暗环流量（表 8）：树上记的账，看不见环里的流。

口径见 analysis/PROTOCOL-darkflow.md。
输出 data/derived/darkflow.csv + darkflow_readings.md
"""
from __future__ import annotations

import csv
import os
import random
from collections import defaultdict

import networkx as nx

OUT = r"D:\0_Article\graph-fracture\data\derived"
QS = [0.0, 0.01, 0.03, 0.06]
SEEDS = 5
PAIRS = 5000


def make_tree(branch: int = 4, depth: int = 3):
    G = nx.Graph()
    G.add_node(0)
    frontier = [0]
    nxt = 1
    for _ in range(depth):
        new = []
        for p in frontier:
            for _ in range(branch):
                G.add_edge(p, nxt)
                new.append(nxt)
                nxt += 1
        frontier = new
    return G, frontier  # frontier = leaves


def run(q: float, seed: int):
    G0, leaves = make_tree()
    rng = random.Random(seed)
    G = G0.copy()
    tree_edges = {tuple(sorted(e)) for e in G0.edges()}
    # 加捷径：叶与叶之间
    added = 0
    target = int(q * len(leaves) * (len(leaves) - 1) / 2)
    tries = 0
    while added < target and tries < target * 50 + 100:
        tries += 1
        a, b = rng.sample(leaves, 2)
        if G.has_edge(a, b):
            continue
        G.add_edge(a, b)
        added += 1

    # 需求
    nodes = list(G.nodes())
    pairs = [(rng.choice(nodes), rng.choice(nodes)) for _ in range(PAIRS)]
    pairs = [(u, v) for u, v in pairs if u != v]

    # 一次源点算全部最短路
    by_src = defaultdict(list)
    for u, v in pairs:
        by_src[u].append(v)

    dark_flow = 0
    hops_total = 0
    hops_dark = 0
    miss = 0
    detour_sum = 0.0
    for u, targets in by_src.items():
        sp = nx.single_source_shortest_path(G, u)
        for v in targets:
            path = sp.get(v)
            if not path or len(path) < 2:
                continue
            hops = len(path) - 1
            d = 0
            for a, b in zip(path, path[1:]):
                if tuple(sorted((a, b))) not in tree_edges:
                    d += 1
            hops_total += hops
            hops_dark += d
            if d > 0:
                dark_flow += 1
            # 树路径长度
            tpath = nx.shortest_path(G0, u, v)
            thops = len(tpath) - 1
            if thops > 0:
                detour_sum += hops / thops
            if path != tpath:
                miss += 1

    n = len(pairs)
    return {
        "q": q, "seed": seed, "shortcuts": added, "n_pairs": n,
        "dark_flow_share": round(100.0 * dark_flow / n, 2) if n else "",
        "dark_hop_share": round(100.0 * hops_dark / hops_total, 2) if hops_total else "",
        "audit_miss_share": round(100.0 * miss / n, 2) if n else "",
        "detour_ratio": round(detour_sum / n, 3) if n else "",
    }


def main() -> int:
    rows = []
    for q in QS:
        for s in range(SEEDS):
            rows.append(run(q, s))

    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "darkflow.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        for r in rows:
            w.writerow(r)

    def med(q, col):
        v = [float(r[col]) for r in rows if r["q"] == q and r[col] != ""]
        return round(sorted(v)[len(v) // 2], 2) if v else None

    reads = [
        ("D1.1", "无捷径时暗流占比", med(0.0, "dark_flow_share"), "%",
         f"{SEEDS} 个种子", "若 > 1% 则口径错（树即全部）"),
        ("D1.2", "捷径密度 1% 时暗流占比", med(0.01, "dark_flow_share"), "%",
         f"{SEEDS} 个种子", "若 < 5% 则“捷径一开，暗流即涨”不成立"),
        ("D1.3", "捷径密度 3% 时暗流占比", med(0.03, "dark_flow_share"), "%", "同上", "—"),
        ("D1.4", "捷径密度 6% 时暗流占比", med(0.06, "dark_flow_share"), "%", "同上", "—"),
        ("D1.5", "6% 时，路径跳数里非树边占的比重", med(0.06, "dark_hop_share"), "%",
         "同上", "若与流量占比差 > 30 个百分点，则两指标不可混用"),
        ("D1.6", "6% 时审计漏检率（实际路径 ≠ 树路径）", med(0.06, "audit_miss_share"), "%",
         "同上", "与暗流占比差 > 15 个百分点则口径有问题"),
        ("D1.7", "6% 时的平均绕行（实际跳数 / 树路径跳数）", med(0.06, "detour_ratio"), "倍",
         "同上", "若 < 0.9 则捷径并未缩短，结论要重述"),
    ]

    lines = ["# 表 8　暗环流量", "",
             f"完全 4 叉树，深 3（85 节点、64 叶）；{PAIRS} 对需求 × {SEEDS} 种子。",
             "捷径只加在叶与叶之间；树账 = 只看生成树上的唯一路径。", "",
             "| 编号 | 读数 | 值 | 单位 | 样本 | 否证线 |", "|---|---|---|---|---|---|"]
    for rid, claim, val, u, s, fal in reads:
        lines.append(f"| {rid} | {claim} | {val} | {u} | {s} | {fal} |")
    lines += ["", "## 按捷径密度", "",
              "| 捷径密度 q | 平均捷径数 | 暗流占比 | 暗段占比 | 审计漏检 | 绕行 |",
              "|---|---|---|---|---|---|"]
    for q in QS:
        sc = [r["shortcuts"] for r in rows if r["q"] == q]
        lines.append(f"| {q:.0%} | {sum(sc)/len(sc):.0f} | {med(q,'dark_flow_share')}% | "
                     f"{med(q,'dark_hop_share')}% | {med(q,'audit_miss_share')}% | "
                     f"{med(q,'detour_ratio')} |")
    open(os.path.join(OUT, "darkflow_readings.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")

    for r in reads:
        print(f"{r[0]}  {r[2]}  {r[3]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
