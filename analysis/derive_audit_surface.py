#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""第 26 章：m′(q, x) 曲面与线索抽样（表 45）。

A. 曲面：q = 1%…10%，x = 0.1…0.9；每档用混合公式
   D(x) = E[1 − (1−x)^L]，反解 m′(x) = ln(1−D)/ln(1−x)。
   每档 5 个种子，报中位。
B. 线索抽样：边按端点度数加权（w = 1 + β·deg/mean_deg），
   在同样的预算 n 下比较检出；β = 0（均匀）/2/4。
   输出 x_eff = 1 − (1−D)^(1/m′)，看线索把"等效覆盖率"抬高多少。

输出 data/derived/audit_surface.csv、audit_clue.csv + audit_surface_readings.md（表 45）。
"""
from __future__ import annotations

import csv
import math
import os
import statistics as st

import numpy as np

import derive_audit as A

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "..", "data", "derived")
QS = [round(0.01 * i, 2) for i in range(1, 11)]
XS = [round(0.1 * i, 1) for i in range(1, 10)]
SEEDS = 5
NS = [20, 50, 100, 200]
BETAS = [0, 2, 4]
DRAWS = 100


def lengths_for(q, seed):
    dp, realized, dark_edges, zero_book, potential = A.build(q, seed)
    return [len(p) for p in dp], dp, realized


def mixture(L, x):
    return sum(1.0 - (1.0 - x) ** l for l in L) / len(L)


def main() -> int:
    surface = []
    for q in QS:
        Ls = [lengths_for(q, s)[0] for s in range(SEEDS)]
        for x in XS:
            ds = [mixture(L, x) for L in Ls]
            Dm = st.median(ds)
            mf = math.log(1 - Dm) / math.log(1 - x)
            surface.append({"q": q, "x": x, "detect": round(Dm, 5),
                            "m_fit": round(mf, 4),
                            "mu": round(st.median([st.mean(L) for L in Ls]), 3),
                            "var": round(st.median([st.pvariance(L) for L in Ls]), 3)})
    with open(os.path.join(D, "audit_surface.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(surface[0].keys()))
        w.writeheader()
        w.writerows(surface)

    rng = np.random.default_rng(20261129)
    clue = []
    for q in (0.01, 0.03, 0.06):
        for beta in BETAS:
            for n in NS:
                dets = []
                for s in range(SEEDS):
                    L, dp, realized = lengths_for(q, s)
                    deg = {}
                    for a, b in realized:
                        deg[a] = deg.get(a, 0) + 1
                        deg[b] = deg.get(b, 0) + 1
                    mean_deg = 2 * len(realized) / max(len(deg), 1)
                    wts = np.array([1 + beta * (deg[a] + deg[b]) / (2 * mean_deg) for a, b in realized])
                    p = wts / wts.sum()
                    take = min(n, len(realized))
                    for _ in range(DRAWS):
                        idx = rng.choice(len(realized), size=take, replace=False, p=p)
                        hit = {realized[i] for i in idx}
                        dets.append(sum(1 for s_ in dp if s_ & hit) / len(dp))
                clue.append({"q": q, "beta": beta, "n": n,
                             "detect": round(st.mean(dets), 4)})
    with open(os.path.join(D, "audit_clue.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(clue[0].keys()))
        w.writeheader()
        w.writerows(clue)

    # 低度线索：w = (d_i d_j)^(−β)
    leaf = []
    for q in (0.01, 0.03, 0.06):
        for beta in (0, 1, 2):
            for n in NS:
                dets = []
                for s_ in range(SEEDS):
                    L, dp, realized = lengths_for(q, s_)
                    deg = {}
                    for a, b in realized:
                        deg[a] = deg.get(a, 0) + 1
                        deg[b] = deg.get(b, 0) + 1
                    wts = np.array([(max(deg[a], 1) * max(deg[b], 1)) ** (-beta) for a, b in realized])
                    p_ = wts / wts.sum()
                    take = min(n, len(realized))
                    for _ in range(DRAWS):
                        idx = rng.choice(len(realized), size=take, replace=False, p=p_)
                        hit = {realized[i] for i in idx}
                        dets.append(sum(1 for s_ in dp if s_ & hit) / len(dp))
                leaf.append({"q": q, "beta": beta, "n": n, "detect": round(st.mean(dets), 4)})
    with open(os.path.join(D, "audit_leaf_clue.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(leaf[0].keys()))
        w.writeheader()
        w.writerows(leaf)

    md = ["# 表 45　m′(q, x) 曲面与线索抽样\n",
          "数据 `audit_surface.csv`（90 行）、`audit_clue.csv`（36 行）；脚本 `derive_audit_surface.py`。级：**C（合成树）**。\n",
          "## 一　曲面（q × x），m′(x)\n",
          "| q | x=0.1 | 0.3 | 0.5 | 0.7 | 0.9 |",
          "|---|---|---|---|---|---|"]
    for q in QS:
        cells = []
        for x in (0.1, 0.3, 0.5, 0.7, 0.9):
            r = next(a for a in surface if a["q"] == q and a["x"] == x)
            cells.append(f"{r['m_fit']:.2f}")
        md.append(f"| {q*100:.0f}% | " + " | ".join(cells) + " |")
    md.append("\n## 二　线索抽样：同预算的检出\n")
    md.append("| q | β | n=20 | n=50 | n=100 | n=200 |")
    md.append("|---|---|---|---|---|---|")
    for q in (0.01, 0.03, 0.06):
        for beta in BETAS:
            cells = []
            for n in NS:
                r = next(a for a in clue if a["q"] == q and a["beta"] == beta and a["n"] == n)
                cells.append(f"{r['detect']*100:.1f}%")
            md.append(f"| {q*100:.0f}% | {beta} | " + " | ".join(cells) + " |")
    md.append("\n## 三　低度线索（叶对叶，w = (d_i d_j)^(−β)）\n")
    md.append("| q | β | n=20 | n=50 | n=100 | n=200 |")
    md.append("|---|---|---|---|---|---|")
    for q in (0.01, 0.03, 0.06):
        for beta in (0, 1, 2):
            cells = []
            for n in NS:
                r = next(a for a in leaf if a["q"] == q and a["beta"] == beta and a["n"] == n)
                cells.append(f"{r['detect']*100:.1f}%")
            md.append(f"| {q*100:.0f}% | {beta} | " + " | ".join(cells) + " |")
    with open(os.path.join(D, "audit_surface_readings.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("surface rows", len(surface), "clue rows", len(clue))
    for q in QS:
        r = next(a for a in surface if a["q"] == q and a["x"] == 0.5)
        print(q, r["mu"], r["var"], r["m_fit"])
    for q in (0.01, 0.03, 0.06):
        for beta in BETAS:
            rs = [a for a in clue if a["q"] == q and a["beta"] == beta]
            print(q, beta, [r["detect"] for r in rs])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
