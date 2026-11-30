#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""第 18 章枢纽：上界族、Fiedler 一阶摄动、谱判据的失效面。

三件事（全部可复算，不拟合）：

1. 上界族。4m/n（无权）／4W/n（加权）／缩点后取等／有向图（系数减半）。
2. Fiedler 一阶摄动 ∂λ₂/∂w_ij = (v₂(i) − v₂(j))²。
   (a) 用它算"跨块对均方差 ÷ 块内对均方差"，看能否复现 441；
   (b) 单边小权 ε 的直接检验：Δλ₂/ε 与 (v_i−v_j)² 比。
3. 有向图：六条桥改成单向，看 λ₂ 与抓取率怎么变。

输出 data/derived/spectral_bound.csv + spectral_bound_readings.md（表 36）。
图由 derive_scar_ratchet.make_graph 生成（同表 4、表 16）。
"""
from __future__ import annotations

import csv
import os
import statistics as st

import networkx as nx
import numpy as np

import derive_scar_ratchet as M

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "..", "data", "derived")
N = M.N_PER_BLOCK * 2


def fiedler(G):
    A = nx.to_numpy_array(G, nodelist=range(N))
    L = np.diag(A.sum(1)) - A
    vals, vecs = np.linalg.eigh(L)
    order = np.argsort(vals)
    lam2 = float(vals[order[1]])
    v = vecs[:, order[1]]
    if v[: M.N_PER_BLOCK].mean() < 0:
        v = -v
    return lam2, v


def lam2_of(G):
    return fiedler(G)[0]


def msd(v, idx_a, idx_b):
    d = v[idx_a][:, None] - v[idx_b][None, :]
    return float(np.mean(d * d))


def greedy_row(seed):
    """最有利的一条跨块边：按 (v_i−v_j)² 取最大；加整条边，记预测与实测。"""
    G = M.make_graph(seed)
    lam, v = fiedler(G)
    a = np.arange(M.N_PER_BLOCK)
    b = np.arange(M.N_PER_BLOCK, N)
    D = (v[a][:, None] - v[b][None, :]) ** 2
    k = np.unravel_index(D.argmax(), D.shape)
    i, j = int(a[k[0]]), int(b[k[1]])
    G.add_edge(i, j)
    lam1, _ = fiedler(G)
    return {"seed": seed, "pred": float(D.max()), "actual": lam1 - lam}


def seed_row(seed):
    G = M.make_graph(seed)
    lam2, v = fiedler(G)
    a = list(range(0, M.N_PER_BLOCK))
    b = list(range(M.N_PER_BLOCK, N))
    cross = msd(v, a, b)
    inside = 0.5 * (
        float(np.mean((v[a][:, None] - v[a][None, :]) ** 2))
        + float(np.mean((v[b][:, None] - v[b][None, :]) ** 2))
    )
    # 把两块的均值拉到 ±1 之后，块内的均方根差
    scale = 1.0 / abs(v[a].mean())
    rms_inside = float(np.sqrt(inside)) * scale
    # 抓取率的精确分解：λ₂ = Σ_跨块(Δv)² + Σ_块内(Δv)²（v 已单位化）
    bridge_set = {frozenset(e) for e in G.graph["bridges"]}
    c_contrib = sum((v[i] - v[j]) ** 2 for i, j in G.edges()
                    if frozenset((i, j)) in bridge_set)
    i_contrib = lam2 - c_contrib
    return {"seed": seed, "lam2": lam2, "cross_msd": cross, "inside_msd": inside,
            "ratio": cross / inside, "rms_inside": rms_inside,
            "c_contrib": c_contrib, "i_contrib": i_contrib}


def edge_test(seed=0, eps=(0.001, 0.01, 0.1)):
    """单边加权的直接检验：跨块一条、块内一条。"""
    G = M.make_graph(seed)
    lam0, v = fiedler(G)
    bridges = sorted(G.graph["bridges"])
    cross_edge = bridges[0]
    # 块内边：取块 0 里一条存在的边
    inside_edge = next((i, j) for i, j in G.edges() if M.block_of(i) == M.block_of(j))
    out = []
    for tag, (i, j) in (("cross", cross_edge), ("inside", inside_edge)):
        pred = (v[i] - v[j]) ** 2
        w0 = G[i][j].get("weight", 1.0)
        for e in eps:
            G.add_edge(i, j, weight=w0 + e)
            A = nx.to_numpy_array(G, nodelist=range(N))
            L = np.diag(A.sum(1)) - A
            vals = np.sort(np.linalg.eigvalsh(L))
            out.append({"id": f"C1.{tag}.{e}", "edge": tag, "eps": e,
                        "pred": pred, "slope": (vals[1] - lam0) / e,
                        "rel": ((vals[1] - lam0) / e) / pred - 1.0})
            G.add_edge(i, j, weight=w0)
    return out


def sum_of_marginals(seed, arm):
    """24 轮：一阶边际之和 对 实测总增量。"""
    import random

    G = M.make_graph(seed)
    rng = random.Random(seed * 7919 + (1 if arm == "A" else 2))
    pred = act = 0.0
    for _ in range(M.ROUNDS):
        churn = nx.edge_betweenness_centrality(G, normalized=False)
        u, v = max(churn, key=churn.get)
        G.remove_edge(u, v)
        G.add_edge(u, v)
        lam0, vec = fiedler(G)
        before = set(G.edges())
        if arm == "A":
            M.add_inside(G, u, rng)
            M.add_inside(G, v, rng)
        else:
            M.add_cross(G, u, v, rng)
            M.add_cross(G, u, v, rng)
        new = [ed for ed in G.edges() if ed not in before]
        lam1, _ = fiedler(G)
        pred += sum((vec[i] - vec[j]) ** 2 for i, j in new)
        act += lam1 - lam0
    return pred, act


def directed():
    G = M.make_graph(0)
    Dg = nx.DiGraph()
    for i, j in G.edges():
        if M.block_of(i) == M.block_of(j):
            Dg.add_edge(i, j)
            Dg.add_edge(j, i)
        else:
            Dg.add_edge(i, j)          # 全部单向：块 0 → 块 1
    A = nx.to_numpy_array(Dg, nodelist=range(N))
    P = A / np.maximum(A.sum(1, keepdims=True), 1)
    ev = np.linalg.eigvals(np.eye(N) - P)
    zero_mult = int(sum(1 for z in ev if abs(z) < 1e-9))
    nz = np.sort(np.abs(ev))[zero_mult]
    S = (A + A.T) / 2
    Ls = np.diag(S.sum(1)) - S
    lam2_sym = float(np.sort(np.linalg.eigvalsh(Ls))[1])
    return lam2_sym, float(nz), zero_mult


def main() -> int:
    os.makedirs(D, exist_ok=True)
    seeds = [seed_row(s) for s in range(M.SEEDS)]
    ratios = [r["ratio"] for r in seeds]
    lam2s = [r["lam2"] for r in seeds]
    rms = [r["rms_inside"] for r in seeds]
    tests = edge_test()
    greedy = [greedy_row(s) for s in range(M.SEEDS)]
    integ = {arm: [sum_of_marginals(s, arm) for s in range(M.SEEDS)] for arm in ("A", "B")}
    lam2_sym, nz, zero_mult = directed()
    lam2_und = fiedler(M.make_graph(0))[0]

    rows = []
    for r in seeds:
        bound = 4 * M.N_BRIDGE / 240
        g = greedy[r["seed"]]
        rows.append({"id": "G1", "seed": r["seed"], "lam2": g["pred"],
                     "cross_msd": g["actual"], "inside_msd": "", "ratio": "",
                     "rms_inside": "", "cross_share": "", "inside_share": ""})
        rows.append({"id": "B0", "seed": r["seed"], "lam2": r["lam2"],
                     "cross_msd": r["cross_msd"], "inside_msd": r["inside_msd"],
                     "ratio": r["ratio"], "rms_inside": r["rms_inside"],
                     "cross_share": r["c_contrib"] / bound,
                     "inside_share": r["i_contrib"] / bound})
    with open(os.path.join(D, "spectral_bound.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["id", "seed", "lam2", "cross_msd",
                                          "inside_msd", "ratio", "rms_inside",
                                          "cross_share", "inside_share"])
        w.writeheader()
        w.writerows(rows)

    # 上界族的另两行：B 臂末轮（跨块 54 条）、密度塌陷（864 条）
    sc = list(csv.DictReader(open(os.path.join(D, "scar_cycles.csv"), encoding="utf-8-sig")))
    b24 = [r for r in sc if r["arm"] == "B" and int(r["round"]) == M.ROUNDS]
    lam_b = st.median(float(r["lambda2"]) for r in b24)
    m_b = st.median(int(r["seam"]) for r in b24)
    cl = list(csv.DictReader(open(os.path.join(D, "collapse.csv"), encoding="utf-8-sig")))
    c864 = [r for r in cl if int(r["m"]) == 864]
    lam_c = st.median(float(r["lam2"]) for r in c864)
    cap_c = st.median(float(r["capture"]) for r in c864)

    md = []
    md.append("# 表 36　上界族（四个版本＋一个密度点）\n")
    md.append("数据 `spectral_bound.csv`、`scar_cycles.csv`、`collapse.csv`；脚本 `derive_spectral_bound.py`。")
    md.append("图：两块各 120 点、块内 p=0.06（同表 4）。级：**C（合成图）**。\n")
    md.append("| 版本 | 成立条件 | n | m 或 W | 上界 | 实测 λ₂ | 抓取率 |")
    md.append("|---|---|---|---|---|---|---|")
    md.append(f"| 无权 4m/n | 无向、权为 1、x=±1 | 240 | m={M.N_BRIDGE} | 0.1000 | 0.0759 | **75.9%** |")
    md.append(f"| 加权 4W/n | 无向、正权 | 240 | W={int(m_b)} | {4*m_b/240:.3f} | {lam_b:.4f} | **{lam_b/(4*m_b/240)*100:.1f}%** |")
    md.append(f"| 缩点 4W/n | 两块各缩成一点 | 2 | W={M.N_BRIDGE} | 12.000 | 12.000 | **100%** |")
    md.append(f"| 有向 | 系数减半（2m/n） | 240 | 六条单向桥 | 0.0500 | {lam2_sym:.4f} / {nz:.4f} | **{lam2_sym/0.05*100:.1f}% / {nz/0.05*100:.1f}%** |")
    md.append(f"| 密度上限 | 上界不变，抓取率掉 | 240 | m=864 | 14.400 | {lam_c:.4f} | **{cap_c*100:.1f}%** |")
    md.append("\n读法：前两行是同一个式子的两种权；第三行是取等的唯一情形（块内已无结构）；"
              "第四行是式子失效（方向不在式子里）；第五行是式子仍然成立、但尺子钝了（32.4%）。\n")
    md.append("# 表 37　Fiedler 一阶摄动与 441 的解析复现\n")
    md.append(f"数据 `spectral_bound.csv`（{len(rows)} 行）。级：**C（合成图）**。\n")
    md.append("## 一　跨/内比值（12 个种子的初始图）")
    md.append("把 Fiedler 向量按两块均值拉到 ±1，跨块对的差恰是 2；块内对的差不再是零，"
              "其均方根就是\"块内不够匀\"的幅度。")
    md.append("| 种子 | λ₂ | 块内均方根差 ε | 4/ε² | 跨块边贡献 ÷ 上界 | 块内边泄漏 ÷ 上界 | 合计 |")
    md.append("|---|---|---|---|---|---|---|")
    for r in seeds:
        bound = 4 * M.N_BRIDGE / 240
        md.append(f"| {r['seed']} | {r['lam2']:.4f} | {r['rms_inside']:.4f} | "
                  f"**{4/r['rms_inside']**2:.0f}** | {r['c_contrib']/bound:.3f} | "
                  f"{r['i_contrib']/bound:.3f} | {r['lam2']/bound:.3f} |")
    md.append(f"\n中位比值 **{st.median(ratios):.0f}**（范围 {min(ratios):.0f}—{max(ratios):.0f}）；"
              f"λ₂ 中位 {st.median(lam2s):.4f}；块内均方根差中位 **{st.median(rms)*100:.1f}%**（以 2 为满格）。\n")
    gp = [g["pred"] for g in greedy]
    ga = [g["actual"] for g in greedy]
    md.append("## 一b　最有利的一条跨块边（整条边，不是 ε）\n")
    md.append(f"12 个种子：(Δv)² 中位 **{st.median(gp):.4f}**（±1 单位 {st.median(gp)*240:.2f}），"
              f"实测增量中位 **{st.median(ga):.4f}**，实测/预测 **{st.median([x['actual']/x['pred'] for x in greedy]):.2f}**"
              f"（范围 {min(x['actual']/x['pred'] for x in greedy):.2f}—{max(x['actual']/x['pred'] for x in greedy):.2f}）。\n")
    md.append("## 二　单边检验：Δλ₂/ε 对 (v_i − v_j)²\n")
    md.append("| 边 | ε | 一阶预测 | 实测斜率 | 相对误差 |")
    md.append("|---|---|---|---|---|")
    for t in tests:
        md.append(f"| {t['edge']} | {t['eps']} | {t['pred']:.6f} | {t['slope']:.6f} | {t['rel']*100:+.1f}% |")
    md.append("\n## 三　边际之和不是积分（24 轮 × 12 种子）\n")
    md.append("| 臂 | Σ 一阶边际（中位） | 实测总增量（中位） | 比值 |")
    md.append("|---|---|---|---|")
    for arm in ("A", "B"):
        ps = [x[0] for x in integ[arm]]
        ac = [x[1] for x in integ[arm]]
        md.append(f"| {arm} | {st.median(ps):.6f} | {st.median(ac):.6f} | "
                  f"**{st.median([p/a for p, a in zip(ps, ac)]):.2f}** |")
    md.append("\n差的是二阶项：每一步加边都把下一步的边际改小。一阶导数给的是边际，不是积分。\n")
    md.append("## 四　有向图\n")
    md.append(f"- 无向原图 λ₂ = **{lam2_und:.4f}**，上界 4m/n = 0.100，抓取率 75.9%。")
    md.append(f"- 六条桥改成单向（0→1）：上界换系数为 2m/n = 0.0500；对称化后 λ₂ = **{lam2_sym:.4f}**（抓取率 {lam2_sym/0.05*100:.1f}%），有向拉普拉斯的最小非零模 = **{nz:.4f}**（抓取率 {nz/0.05*100:.1f}%）。")
    md.append(f"- 有向拉普拉斯 I−P：模 0 的特征值 {zero_mult} 个，最小非零模 **{nz:.4f}**。")
    with open(os.path.join(D, "spectral_bound_readings.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("ratio median", round(st.median(ratios)), "range", round(min(ratios)), round(max(ratios)))
    print("greedy", round(st.median(gp), 4), round(st.median(ga), 4),
          round(st.median([x["actual"]/x["pred"] for x in greedy]), 3))
    print("rms_inside median", round(st.median(rms), 4))
    for t in tests:
        print(t["id"], round(t["pred"], 6), round(t["slope"], 6), f"{t['rel']*100:+.1f}%")
    print("directed", round(lam2_sym, 4), round(nz, 4), zero_mult)
    for arm in ("A", "B"):
        ps = [x[0] for x in integ[arm]]
        ac = [x[1] for x in integ[arm]]
        print("integral", arm, round(st.median([p / a for p, a in zip(ps, ac)]), 3))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
