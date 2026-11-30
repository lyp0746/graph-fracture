#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""结痂棘轮（表 4）：同样修好同一处，冗余加在内部还是接缝。

口径见 analysis/PROTOCOL-scar.md。
输出 data/derived/scar_cycles.csv + scar_readings.md
"""
from __future__ import annotations

import csv
import os
import random
import statistics
from collections import defaultdict

import networkx as nx
import numpy as np
from scipy.sparse.linalg import eigsh

OUT = r"D:\0_Article\graph-fracture\data\derived"
N_PER_BLOCK = 120
P_IN = 0.06
N_BRIDGE = 6
ROUNDS = 24
SEEDS = 12


def make_graph(seed: int):
    rng = random.Random(seed)
    while True:
        G = nx.Graph()
        for b in range(2):
            base = b * N_PER_BLOCK
            for i in range(N_PER_BLOCK):
                for j in range(i + 1, N_PER_BLOCK):
                    if rng.random() < P_IN:
                        G.add_edge(base + i, base + j)
        # 保证块内连通
        ok = True
        for b in range(2):
            base = b * N_PER_BLOCK
            sub = G.subgraph(range(base, base + N_PER_BLOCK))
            if sub.number_of_nodes() and not nx.is_connected(sub):
                ok = False
        if not ok:
            continue
        # 精确铺 6 条桥
        bridges = set()
        tries = 0
        while len(bridges) < N_BRIDGE and tries < 5000:
            tries += 1
            u = rng.randrange(N_PER_BLOCK)
            v = N_PER_BLOCK + rng.randrange(N_PER_BLOCK)
            if (u, v) in bridges or G.has_edge(u, v):
                continue
            G.add_edge(u, v)
            bridges.add((u, v))
        G.graph["bridges"] = bridges
        if nx.is_connected(G):
            return G


def spectra(G):
    A = nx.to_numpy_array(G)
    ev = np.linalg.eigvalsh(A)
    lam_n = float(ev[-1])
    L = np.diag(A.sum(1)) - A
    k = min(2, L.shape[0] - 1)
    vals = eigsh(L, k=k, which="SM", return_eigenvectors=False)
    lam2 = float(sorted(vals)[1]) if len(vals) > 1 else 0.0
    return lam2, lam_n


def block_of(v: int) -> int:
    return 0 if v < N_PER_BLOCK else 1


def neighbours_same_block(G, v):
    return [w for w in G.neighbors(v) if block_of(w) == block_of(v)]


def add_inside(G, v, rng):
    ns = neighbours_same_block(G, v)
    for _ in range(40):
        if len(ns) < 2:
            return False
        a, b = rng.sample(ns, 2)
        if not G.has_edge(a, b):
            G.add_edge(a, b)
            return True
    return False


def add_cross(G, u, v, rng):
    for _ in range(40):
        us = neighbours_same_block(G, u)
        vs = neighbours_same_block(G, v)
        if not us or not vs:
            return False
        a, b = rng.choice(us), rng.choice(vs)
        if not G.has_edge(a, b):
            G.add_edge(a, b)
            return True
    return False


def run(seed: int, arm: str):
    G = make_graph(seed)
    rng = random.Random(seed * 7919 + (1 if arm == "A" else 2))
    rows = []
    prev = None
    lam2_0, lamn_0 = spectra(G)
    for r in range(ROUNDS):
        bc = nx.edge_betweenness_centrality(G, normalized=False)
        e = max(bc, key=bc.get)
        u, v = e
        G.remove_edge(u, v)
        # 记录失败性质
        if prev is None:
            kind = "first"
        elif set(e) == set(prev):
            kind = "same"
        elif len(set(e) & set(prev)) > 0:
            kind = "adjacent"
        else:
            kind = "moved"
        # 两臂都原样装回
        G.add_edge(u, v)
        # 冗余落点
        added = 0
        if arm == "A":
            added += int(add_inside(G, u, rng))
            added += int(add_inside(G, v, rng))
        else:
            added += int(add_cross(G, u, v, rng))
            added += int(add_cross(G, u, v, rng))
        lam2, lamn = spectra(G)
        rows.append({
            "seed": seed, "arm": arm, "round": r + 1,
            "fail_u": u, "fail_v": v, "bc": round(bc[e], 2),
            "kind": kind,
            "lambda2": round(lam2, 6), "lambdan": round(lamn, 6),
            "R": round(lamn / lam2, 4) if lam2 > 1e-9 else "",
            "edges": G.number_of_edges(), "added": added,
            "seam": sum(1 for a, b in G.edges() if block_of(a) != block_of(b)),
            "lambda2_0": round(lam2_0, 6), "lambdan_0": round(lamn_0, 6),
        })
        prev = e
    return rows


def main() -> int:
    global ALLROWS
    allrows = ALLROWS = []
    for seed in range(SEEDS):
        for arm in ("A", "B"):
            allrows += run(seed, arm)

    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "scar_cycles.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(allrows[0].keys()))
        w.writeheader()
        for r in allrows:
            w.writerow(r)

    global BY
    by = defaultdict(list)
    for r in allrows:
        by[(r["seed"], r["arm"])].append(r)
    BY = by

    def R_series(seed, arm):
        rs = sorted(by[(seed, arm)], key=lambda x: x["round"])
        return [float(x["R"]) for x in rs if x["R"] != ""]

    def lam2_series(seed, arm):
        rs = sorted(by[(seed, arm)], key=lambda x: x["round"])
        return [float(x["lambda2"]) for x in rs]

    def kind_counts(seed, arm):
        c = defaultdict(int)
        for x in by[(seed, arm)]:
            c[x["kind"]] += 1
        return c

    growth, growth_lam2 = [], []
    recurA, recurB = [], []
    for s in range(SEEDS):
        ra, rb = R_series(s, "A"), R_series(s, "B")
        if ra and rb:
            growth.append(ra[-1] / ra[0])
            growth_lam2.append(lam2_series(s, "B")[-1] / max(1e-9, lam2_series(s, "A")[-1]))
        ca, cb = kind_counts(s, "A"), kind_counts(s, "B")
        recurA.append((ca["same"] + ca["adjacent"]) / max(1, sum(ca.values())))
        recurB.append((cb["same"] + cb["adjacent"]) / max(1, sum(cb.values())))

    def spearman(xs):
        ys = list(range(len(xs)))
        rx = np.argsort(np.argsort(xs))
        ry = np.argsort(np.argsort(ys))
        return float(np.corrcoef(rx, ry)[0, 1]) if len(xs) > 2 else float("nan")

    sp = []
    for s in range(SEEDS):
        ra = R_series(s, "A")
        if len(ra) > 3:
            sp.append(spearman(ra))

    reads = [
        ("T2.1", "A 臂 R 的增幅（末轮/首轮，中位）", round(statistics.median(growth), 2) if growth else None, "倍",
         f"{len(growth)} 个种子", "中位 ≤ 1 则“结痂推高 R”不成立"),
        ("T2.2", "A 臂 R 的单调性（Spearman 中位）", round(statistics.median(sp), 3) if sp else None, "ρ",
         f"{len(sp)} 个种子", "ρ < 0.5 则“单调上升”不成立"),
        ("T2.3", "A 的复发率（同处或邻边）", pct(statistics.mean(recurA)), "%",
         f"{SEEDS} 个种子", "若与 B 差 < 10 个百分点则无差别"),
        ("T2.4", "B 的复发率（同处或邻边）", pct(statistics.mean(recurB)), "%",
         f"{SEEDS} 个种子", "同上"),
        ("T2.5", "末轮 λ₂_B / λ₂_A（中位）", round(statistics.median(growth_lam2), 2) if growth_lam2 else None, "倍",
         "12 个种子", "≤ 1 则“接缝加固抬高瓶颈”不成立"),
        ("T2.6", "末轮 R_A / R_B（中位）", round(statistics.median(
            [R_series(s, "A")[-1] / R_series(s, "B")[-1] for s in range(SEEDS)]), 1), "倍",
         "12 个种子", "比值中位 < 1.2 则两臂无差别"),
        ("T2.7", "λ₂ 的末轮/首轮（A 臂，中位）", round(statistics.median(
            [lam2_series(s, "A")[-1] / lam2_series(s, "A")[0] for s in range(SEEDS)]), 3), "倍",
         "12 个种子", "若 > 1.2 则“内部加固对瓶颈零贡献”不成立"),
        ("T2.8", "λ₂ 的末轮/首轮（B 臂，中位）", round(statistics.median(
            [lam2_series(s, "B")[-1] / lam2_series(s, "B")[0] for s in range(SEEDS)]), 2), "倍",
         "12 个种子", "若 < 1.5 则“接缝加固抬高瓶颈”不成立"),
        ("T2.9", "同一处再断的比例（仅 same，A / B）", f"{_same('A')}% / {_same('B')}%", "%",
         "276 轮/臂（去首轮）", "差 < 20 个百分点则无差别"),
        ("T2.10", "末轮跨块边数（A / B）", f"{_conn('A')} / {_conn('B')}", "条边",
         "12 个种子中位", "若相同则“承载力无差别”"),
        ("T2.11", "末轮跨块边数之比（B / A）", _conn_ratio(), "倍",
         "12 个种子中位", "若 < 2 倍则补丁落点不影响承载力"),
    ]

    lines = ["# 表 4　结痂棘轮", "",
             f"合成图：2×{N_PER_BLOCK} 节点，块内 {P_IN}，{N_BRIDGE} 条桥；{SEEDS} 个种子 × {ROUNDS} 轮 × 2 臂。",
             "两臂都把失败边原样装回，只让冗余落点不同（内部 vs 跨块）。", "",
             "| 编号 | 读数 | 值 | 单位 | 样本 | 否证线 |", "|---|---|---|---|---|---|"]
    for rid, claim, val, u, s, fal in reads:
        lines.append(f"| {rid} | {claim} | {val} | {u} | {s} | {fal} |")
    open(os.path.join(OUT, "scar_readings.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")

    for r in reads:
        print(f"{r[0]}  {r[2]}  {r[3]}")
    return 0


def _same(arm):
    rows = [r for r in ALLROWS if r["arm"] == arm and r["kind"] != "first"]
    return round(100.0 * sum(1 for r in rows if r["kind"] == "same") / max(1, len(rows)), 1)


BY = {}


def _conn(arm):
    vals = []
    for s in range(SEEDS):
        rs = sorted(BY[(s, arm)], key=lambda x: x["round"])
        if rs:
            vals.append(int(rs[-1]["seam"]))
    return int(statistics.median(vals)) if vals else None


def _conn_ratio():
    a, b = _conn("A"), _conn("B")
    return round(b / a, 1) if a else None


def pct(x):
    return round(100.0 * x, 2)


if __name__ == "__main__":
    raise SystemExit(main())
