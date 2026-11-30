#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""第 3 章 3.13 的拓扑扫描：块图上的割裂（表 43）。

线状模型（表 10）只测了线/环。本脚本把"块"当节点、"接缝"当边，
在六种块图上跑同一个规则：

  需求 = 所有块对，各 1 单位；沿最短路走（环/小世界用 BFS，树唯一）。
  接缝负载 = 有多少对的最短路经过它。
  负载 > c 的缝里，拆超出最多的一条；重算分量；递归到没有超载。

输出 data/derived/topology_fracture.csv、topology_readings.md（表 43）。
"""
from __future__ import annotations

import csv
import math
import os
import statistics as st
from collections import defaultdict

import networkx as nx

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "..", "data", "derived")
KS = list(range(4, 81))
CS = [4.0, 9.0, 16.0, 25.0, 36.0]


def make(k, topo, seed=0):
    if topo == "line":
        G = nx.path_graph(k)
    elif topo == "ring":
        G = nx.cycle_graph(k)
    elif topo == "star":
        G = nx.star_graph(k - 1)
    elif topo == "complete":
        G = nx.complete_graph(k)
    elif topo == "tree4":
        G = nx.Graph()
        G.add_node(0)
        frontier, nxt = [0], 1
        while nxt < k:
            new = []
            for p in frontier:
                for _ in range(4):
                    if nxt >= k:
                        break
                    G.add_edge(p, nxt)
                    new.append(nxt)
                    nxt += 1
            frontier = new
    elif topo == "ws":
        G = nx.watts_strogatz_graph(max(k, 6), 4, 0.1, seed=seed)
        G = nx.convert_node_labels_to_integers(G)
        if not nx.is_connected(G):
            G = nx.path_graph(k)
    else:
        raise ValueError(topo)
    return G


def loads(G, comps):
    """每个分量内：所有块对沿最短路；返回每条边的负载。"""
    load = defaultdict(int)
    for comp in comps:
        nodes = sorted(comp)
        if len(nodes) < 2:
            continue
        sub = G.subgraph(nodes)
        for s in nodes:
            sp = nx.single_source_shortest_path(sub, s)
            for t in nodes:
                if t <= s:
                    continue
                path = sp[t]
                for a, b in zip(path, path[1:]):
                    load[(min(a, b), max(a, b))] += 1
    return load


def fracture(k, c, topo, seed=0):
    G = make(k, topo, seed)
    removed = set()
    while True:
        H = G.copy()
        H.remove_edges_from(removed)
        comps = list(nx.connected_components(H))
        load = loads(G, comps)
        over = [(L, e) for e, L in load.items() if L > c and e not in removed]
        if not over:
            return len(comps), removed
        over.sort(key=lambda x: (-x[0], x[1]))
        removed.add(over[0][1])


def main() -> int:
    rows = []
    for topo in ("line", "ring", "star", "complete", "tree4", "ws"):
        for c in CS:
            first = None
            for k in KS:
                K, _ = fracture(k, c, topo)
                rows.append({"topo": topo, "c": c, "k": k, "K": K,
                             "lb": math.ceil(k / (2 * math.sqrt(c)))})
                if K > 1 and first is None:
                    first = k
    os.makedirs(D, exist_ok=True)
    with open(os.path.join(D, "topology_fracture.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["topo", "c", "k", "K", "lb"])
        w.writeheader()
        w.writerows(rows)

    md = ["# 表 43　六种块拓扑的割裂\n",
          "数据 `topology_fracture.csv`；脚本 `derive_topology_fracture.py`。",
          "规则：块图 + 全对需求 + 最短路；负载 > c 拆超出最多的一条，递归。级：**C（合成图）**。\n",
          "| 拓扑 | c=4 | c=9 | c=16 | c=25 | c=36 |",
          "|---|---|---|---|---|---|"]
    for topo in ("line", "ring", "star", "complete", "tree4", "ws"):
        cells = []
        for c in CS:
            sub = [r for r in rows if r["topo"] == topo and r["c"] == c]
            first = next((r["k"] for r in sub if r["K"] > 1), None)
            k80 = next(r["K"] for r in sub if r["k"] == 80)
            cells.append(f"首断 {first if first else '—'}；k=80 时 {k80} 块")
        md.append(f"| {topo} | " + " | ".join(cells) + " |")
    md.append("\n## 首断点与下界\n")
    md.append("| 拓扑 | c=25 首断 k | 2√c | k=80,c=25 的 K | 下界 ⌈k/(2√c)⌉ |")
    md.append("|---|---|---|---|---|")
    for topo in ("line", "ring", "star", "complete", "tree4", "ws"):
        sub = [r for r in rows if r["topo"] == topo and r["c"] == 25.0]
        first = next((r["k"] for r in sub if r["K"] > 1), None)
        k80 = next(r["K"] for r in sub if r["k"] == 80)
        md.append(f"| {topo} | {first if first else '—'} | 10 | {k80} | 8 |")
    with open(os.path.join(D, "topology_readings.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    for topo in ("line", "ring", "star", "complete", "tree4", "ws"):
        sub = [r for r in rows if r["topo"] == topo and r["c"] == 25.0]
        first = next((r["k"] for r in sub if r["K"] > 1), None)
        k80 = next(r["K"] for r in sub if r["k"] == 80)
        print(topo, first, k80)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
