#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""表 34　三处缺口里，能被测的那两处。

实验一（不对易）：同一张哑铃图上两个操作
  A = 拆当前介数最大的边
  B = 连两块里度数最大的两点（hub）
  比较 A∘B 与 B∘A 的最终图与 λ₂（12 种子）。

实验二（缩点）：把两块各缩成一个超节点
  保留重数（6 条平行边 → 权 6）与丢掉重数（一条边）两种口径，
  各算 λ₂；并比较桥的介数之和。

R4（承载力）不在此重算，只引用第 16 章：ρ = −0.907 / −0.46 / −0.945。

输出 data/derived/gaps.csv、gaps_readings.md（表 34）。
"""
from __future__ import annotations

import os
import statistics as st
import sys

import networkx as nx
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import derive_scar_ratchet as M  # noqa: E402

OUT = r"D:\0_Article\graph-fracture\data\derived"


def lam2(G) -> float:
    A = nx.to_numpy_array(G)
    L = np.diag(A.sum(1)) - A
    return float(np.linalg.eigvalsh(L)[1])


def op_cut(G):
    G = G.copy()
    bc = nx.edge_betweenness_centrality(G, normalized=False)
    e = max(bc, key=lambda k: bc[k])
    G.remove_edge(*e)
    return G, e


def op_hub(G):
    G = G.copy()
    a = [n for n in G if M.block_of(n) == 0]
    b = [n for n in G if M.block_of(n) == 1]
    u = max(a, key=lambda n: G.degree(n))
    v = max(b, key=lambda n: G.degree(n))
    G.add_edge(u, v)
    return G, (u, v)


def main() -> int:
    rows = []
    undo = 0
    for seed in range(12):
        G0 = M.make_graph(seed)
        l0 = lam2(G0)
        Ga, cut_e = op_cut(G0)
        la = lam2(Ga)
        Gab, hub = op_hub(Ga)
        lab = lam2(Gab)
        Gb, _ = op_hub(G0)
        lb = lam2(Gb)
        Gba, cut_ba = op_cut(Gb)
        lba = lam2(Gba)
        same = set(Gab.edges()) == set(Gba.edges())
        undone = set(cut_ba) == set(hub)
        undo += undone
        rows.append(dict(seed=seed, lam_ab=lab, lam_ba=lba, diff=lab - lba,
                         same_graph=same, hub_was_cut=undone,
                         l0=l0, la=la, lb=lb, lba=lba,
                         d_cut=la - l0, d_add=lab - la, restored=abs(lba - l0) < 1e-9))

    # 缩点
    G = M.make_graph(0)
    bc = nx.edge_betweenness_centrality(G, normalized=False)
    seam = [(a, b) for a, b in G.edges() if M.block_of(a) != M.block_of(b)]
    seam_bc = sum(bc.get(e, bc.get((e[1], e[0]), 0)) for e in seam)
    seam_each = sorted(bc.get(e, bc.get((e[1], e[0]), 0)) for e in seam)
    S1 = nx.Graph(); S1.add_edge(0, 1, weight=1)
    S6 = nx.Graph(); S6.add_edge(0, 1, weight=6)
    l_simple, l_multi = lam2(S1), lam2(S6)
    l_orig = lam2(G)
    # 上界 4m/n（第 18 章）：两点图里 λ₂ 恰好取到上界
    bound_orig = 4 * len(seam) / G.number_of_nodes()
    bound_two = 4 * 6 / 2

    Rd = []

    def add(i, name, val, den, note=""):
        Rd.append(dict(id=i, name=name, value=val, denom=den, note=note))

    add("G1.1", "两种次序得到不同图的种子", f"{sum(1 for r in rows if not r['same_graph'])}/12", "12 种子", "A∘B ≠ B∘A")
    add("G1.2", "λ₂ 差（A∘B − B∘A）中位", f"{st.median([r['diff'] for r in rows]):+.5f}", "12 种子",
        f"范围 {min(r['diff'] for r in rows):+.5f}—{max(r['diff'] for r in rows):+.5f}")
    add("G1.3", "方向一致的种子", f"{sum(1 for r in rows if r['diff'] > 0)}/12", "12 种子", "先拆后补更高")
    add("G1.4", "先补后拆时，被拆的正是新补那条", f"{undo}/12", "12 种子", "后一操作把前一操作撤销")
    md = lambda k: st.median([r[k] for r in rows])  # noqa: E731
    add("G1.5", "切开一步：λ₂ 变化（中位）", f"{md('d_cut'):+.5f}", "12 种子",
        f"即 {100 * md('d_cut') / st.median([r['l0'] for r in rows]):+.1f}%（相对原图）")
    add("G1.6", "补上 hub 边一步：λ₂ 变化（中位）", f"{md('d_add'):+.5f}", "12 种子",
        f"即 {100 * md('d_add') / st.median([r['l0'] for r in rows]):+.1f}%")
    add("G1.7", "净差 ÷ 单步效应", f"{abs(md('diff') / md('d_cut')) * 100:.1f}%", "12 种子",
        "0.00081 ÷ 0.0137；净值是两个大分量的差")
    add("G1.8", "B∘A 的 λ₂ 与原图相同的种子", f"{sum(1 for r in rows if r['restored'])}/12", "12 种子",
        "差 < 1e-9：不是“得到另一张图”，是原图复原")
    add("G2.1", "λ₂：原图", f"{l_orig:.4f}", "240 节点", "")
    add("G2.2", "λ₂：缩点后（去重数）", f"{l_simple:.1f}", "2 节点", "一条边")
    add("G2.3", "λ₂：缩点后（保重数）", f"{l_multi:.1f}", "2 节点", "权 6")
    add("G2.4", "桥介数之和：原图 / 缩点后", f"{seam_bc:.0f} / 1", f"{len(seam)} 条桥", "120×120 对 1 对")
    add("G2.5", "原图六条桥的介数：最小—最大", f"{seam_each[0]:.0f}—{seam_each[-1]:.0f}",
        f"{len(seam)} 条桥", f"差 {seam_each[-1] / seam_each[0]:.2f} 倍；均值 {seam_bc / len(seam):.0f}")
    add("G2.6", "两点图的 λ₂ = 2×权重", f"{l_simple:.0f} = 2×1；{l_multi:.0f} = 2×6", "2 节点",
        f"也正好等于上界 4W/n = {bound_two:.0f}（100%）；原图只用上界 {100 * l_orig / bound_orig:.1f}%")
    add("G2.7", "一个“对”值多少：原图每条桥 / 缩点后", f"{seam_bc / len(seam):.0f} / 1",
        "6 条桥", f"合计 {seam_bc:.0f} → 1；14,400 对压成 1 对")
    add("G3.1", "R4：ρ(bc₁, λ₂) 合并 / A 臂 / B 臂", "−0.907 / −0.46 / −0.945", "576 / 288 / 288 行",
        "第 16 章；本章不重算")

    with open(os.path.join(OUT, "gaps_seeds.csv"), "w", encoding="utf-8-sig", newline="") as f:
        import csv
        w = csv.writer(f)
        w.writerow(["seed", "lam_ab", "lam_ba", "diff", "same_graph", "hub_was_cut",
                    "lam_orig", "lam_cut", "lam_hub_only", "lam_ba"])
        for r in rows:
            w.writerow([r["seed"], f"{r['lam_ab']:.5f}", f"{r['lam_ba']:.5f}",
                        f"{r['diff']:+.5f}", int(r["same_graph"]), int(r["hub_was_cut"]),
                        f"{r['l0']:.5f}", f"{r['la']:.5f}", f"{r['lb']:.5f}", f"{r['lba']:.5f}"])

    with open(os.path.join(OUT, "gaps.csv"), "w", encoding="utf-8-sig", newline="") as f:
        import csv
        w = csv.DictWriter(f, fieldnames=["id", "name", "value", "denom", "note"])
        w.writeheader()
        w.writerows(Rd)

    L = ["# 表 34　三处缺口", "",
         "| 编号 | 读数 | 值 | 分母 | 注 |", "|---|---|---|---|---|"]
    for r in Rd:
        L.append(f"| {r['id']} | {r['name']} | {r['value']} | {r['denom']} | {r['note']} |")
    L += ["", "## 三条口径注", "",
          "1. **A、B 两个操作是本章定义的规则**：A 拆当前最大介数边，B 连两块度数最大的点。",
          "   换规则（例如 B 选别处加边），12/12 的方向可能不成立。",
          "2. **缩点后的三个 λ₂（0.0759 / 2 / 12）不是误差范围，是三种定义**；没有哪一个是“对的”。",
          "3. **净值小、分量大。** 净差是 0.00081，而单步各自动 0.0137／0.0146——净值是它们相差的那一点。", ""]
    open(os.path.join(OUT, "gaps_readings.md"), "w", encoding="utf-8").write("\n".join(L))

    print("lam_ab vs lam_ba", [(round(r["lam_ab"], 5), round(r["lam_ba"], 5)) for r in rows[:3]])
    print("median diff %.5f  undo %d/12" % (st.median([r["diff"] for r in rows]), undo))
    print("contraction: orig %.4f simple %.1f multi %.1f | seam bc %.0f" % (l_orig, l_simple, l_multi, seam_bc))
    print("cut d %+.5f add d %+.5f net %+.5f | restored %d/12" % (
        md("d_cut"), md("d_add"), md("diff"), sum(1 for r in rows if r["restored"])))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
