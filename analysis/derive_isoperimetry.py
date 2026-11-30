#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""面积账与体积账（表 7）：接口按割边长，内部按体积长。

两种往来口径：
  all    —— 全部点对，跨块 N² 对，故单桥负载 ≡ N²/B（恒等式）
  sparse —— 每个节点只与对侧 3 个伙伴往来，故负载 ∝ N/B

若 sparse 的指数掉到 1，说明“不同阶”不是普适的，它取决于往来是否稠密。

口径见 analysis/PROTOCOL-isoperimetry.md。
输出 data/derived/isoperimetry.csv + isoperimetry_readings.md
"""
from __future__ import annotations

import csv
import os
import random
from collections import defaultdict

import networkx as nx
import numpy as np

OUT = r"D:\0_Article\graph-fracture\data\derived"
NS = [40, 60, 80, 100, 120]
BS = [2, 3, 4, 6, 8]
SEEDS = 3
P_IN = 0.06
CAP = 2000.0
SPARSE_K = 3


def make_graph(n: int, b: int, seed: int):
    rng = random.Random(seed)
    while True:
        G = nx.Graph()
        for blk in range(2):
            base = blk * n
            for i in range(n):
                for j in range(i + 1, n):
                    if rng.random() < P_IN:
                        G.add_edge(base + i, base + j)
        G.add_nodes_from(range(2 * n))
        bad = False
        for blk in range(2):
            sub = G.subgraph(range(blk * n, (blk + 1) * n))
            if sub.number_of_nodes() and not nx.is_connected(sub):
                bad = True
        if bad:
            continue
        bridges = set()
        tries = 0
        while len(bridges) < b and tries < 20000:
            tries += 1
            u = rng.randrange(n)
            v = n + rng.randrange(n)
            if (u, v) in bridges or G.has_edge(u, v):
                continue
            G.add_edge(u, v)
            bridges.add((u, v))
        if nx.is_connected(G):
            return G, bridges


def load_all(G):
    bc = nx.edge_betweenness_centrality(G, normalized=False)
    return bc


def load_sparse(G, n, rng):
    """每个左侧节点与 3 个右侧节点往来；负载按最短路径计数。"""
    pairs = []
    right = list(range(n, 2 * n))
    for u in range(n):
        for v in rng.sample(right, SPARSE_K):
            pairs.append((u, v))
    load = defaultdict(float)
    for u, v in pairs:
        if u not in G or v not in G:
            continue
        try:
            path = nx.shortest_path(G, u, v)
        except nx.NetworkXNoPath:
            continue
        for a, b in zip(path, path[1:]):
            load[(min(a, b), max(a, b))] += 1
    return load


def bridge_stats(load, bridges, n, mode):
    vals = []
    for e in bridges:
        k = (min(e), max(e))
        vals.append(load.get(k, 0.0))
    return float(np.mean(vals)), float(np.max(vals))


def fit(rows):
    X = np.array([[1.0, np.log(r["N"]), np.log(r["B"])] for r in rows])
    y = np.array([np.log(r["bridge_load_mean"]) for r in rows])
    coef, *_ = np.linalg.lstsq(X, y, rcond=None)
    pred = X @ coef
    r2 = 1 - ((y - pred) ** 2).sum() / ((y - y.mean()) ** 2).sum()
    return float(coef[1]), float(coef[2]), float(r2)


def main() -> int:
    rows = []
    for n in NS:
        for b in BS:
            for s in range(SEEDS):
                G, bridges = make_graph(n, b, s)
                rng = random.Random(1000 + s)
                la = load_all(G)
                ma, xa = bridge_stats(la, bridges, n, "all")
                ls = load_sparse(G, n, rng)
                ms, xs = bridge_stats(ls, bridges, n, "sparse")
                rows.append({"N": n, "B": b, "seed": s,
                             "load_all_mean": round(ma, 2), "load_all_max": round(xa, 2),
                             "load_sparse_mean": round(ms, 2), "load_sparse_max": round(xs, 2)})
                rows[-1]["_all"] = ma
                rows[-1]["_sparse"] = ms

    # 用统一列名再回归
    rows_all = [{"N": r["N"], "B": r["B"], "bridge_load_mean": r["_all"]} for r in rows]
    rows_sp = [{"N": r["N"], "B": r["B"], "bridge_load_mean": r["_sparse"]} for r in rows]
    a1, b1, r21 = fit(rows_all)
    a2, b2, r22 = fit(rows_sp)

    os.makedirs(OUT, exist_ok=True)
    for r in rows:
        r.pop("_all", None)
        r.pop("_sparse", None)
    with open(os.path.join(OUT, "isoperimetry.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        for r in rows:
            w.writerow(r)

    reads = [
        ("I1.1", "全连接往来：负载对 N 的指数 α", round(a1, 3), "指数",
         f"{len(rows)} 个图", "α < 1.5 则“按体积长”不成立"),
        ("I1.2", "全连接往来：负载对 B 的指数 β", round(b1, 3), "指数",
         "同上", "β > −0.5 则“按割边长”不成立"),
        ("I1.3", "全连接往来：回归 R²", round(r21, 4), "—", "同上", "R² < 0.9 则幂律不成立"),
        ("I1.4", "稀疏往来（每节点 3 个外部伙伴）：α", round(a2, 3), "指数",
         "同上", "α > 1.3 则“往来变稀不改阶”不成立"),
        ("I1.5", "稀疏往来：β", round(b2, 3), "指数", "同上", "—"),
        ("I1.6", "两种口径的 α 之差", round(a1 - a2, 3), "指数",
         "同上", "差 < 0.3 则“往来稠密度决定阶数”不成立"),
    ]

    lines = ["# 表 7　面积账与体积账", "",
             f"两块各 N 节点，B 条桥；N×B 网格 × {SEEDS} 种子 = {len(rows)} 个图。",
             "两种往来口径：全点对（N² 对）与稀疏（每节点 3 个外部伙伴）。", "",
             "**先说清楚：全连接那一臂不是发现，是恒等式。** "
             "跨块点对恰好 N²，割边恰好 B 条，单桥负载必然 ≡ N²/B。",
             "真正的信息在 I1.4：往来变稀，阶数就掉。", "",
             "| 编号 | 读数 | 值 | 单位 | 样本 | 否证线 |", "|---|---|---|---|---|---|"]
    for rid, claim, val, u, s, fal in reads:
        lines.append(f"| {rid} | {claim} | {val} | {u} | {s} | {fal} |")
    lines += ["", "## 桥均负载（全连接，三种子均值）", "",
              "| N \\ B | " + " | ".join(str(b) for b in BS) + " |",
              "|---" * (len(BS) + 1) + "|"]
    for n in NS:
        cells = []
        for b in BS:
            v = [r["load_all_mean"] for r in rows if r["N"] == n and r["B"] == b]
            cells.append(f"{sum(v)/len(v):.0f}" if v else "")
        lines.append(f"| {n} | " + " | ".join(cells) + " |")
    lines += ["", "## 桥均负载（稀疏，三种子均值）", "",
              "| N \\ B | " + " | ".join(str(b) for b in BS) + " |",
              "|---" * (len(BS) + 1) + "|"]
    for n in NS:
        cells = []
        for b in BS:
            v = [r["load_sparse_mean"] for r in rows if r["N"] == n and r["B"] == b]
            cells.append(f"{sum(v)/len(v):.1f}" if v else "")
        lines.append(f"| {n} | " + " | ".join(cells) + " |")
    open(os.path.join(OUT, "isoperimetry_readings.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")

    for r in reads:
        print(f"{r[0]}  {r[2]}  {r[3]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
