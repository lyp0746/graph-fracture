#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""第三部分（第 9–12 章）的读数：一张合成图，五个切面。

输入：data/derived/scar_cycles.csv（2 臂 × 24 轮 × 12 种子）
      data/derived/fixedpoint.csv（同图复跑，多记介数余量）
输出：data/derived/part3_readings.md（表 16–18）

三条纪律写进代码，不写进注释：
  1. 一律先在种子内部取比值，再取中位。跨种子拼中位数会造出假增长
     （第 8 章那个 +1.5% 就是这么来的，见 T3.3）。
  2. λ₂ 的上界用 Rayleigh 商算，不拟合。
  3. 所有"倍数"都给出分子分母，便于复算。
"""
from __future__ import annotations

import csv
import math
import os
import statistics as st
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "..", "data", "derived")
N = 240          # 2 × 120 节点
N_BRIDGE = 6     # 初始桥数


def load(name):
    with open(os.path.join(D, name), encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def series(rows, arm):
    d = defaultdict(list)
    for r in rows:
        d[(int(r["seed"]), r["arm"])].append(r)
    for k in d:
        d[k].sort(key=lambda r: int(r["round"]))
    return d


def med(xs):
    return st.median(xs)


def ratio(rs, a, b, col):
    return float(rs[b][col]) / float(rs[a][col])


def main() -> int:
    rows = load("scar_cycles.csv")
    fp = load("fixedpoint.csv")
    d = series(rows, None)

    seeds = sorted({int(r["seed"]) for r in rows})

    # ---------- 9：轨迹与斜率 ----------
    agg = {}
    for arm in "AB":
        r2 = [ratio(d[(s, arm)], 0, -1, "lambda2") for s in seeds]
        rn = [ratio(d[(s, arm)], 0, -1, "lambdan") for s in seeds]
        rr = [ratio(d[(s, arm)], 0, -1, "R") for s in seeds]
        rs = [float(d[(s, arm)][-1]["seam"]) for s in seeds]
        agg[arm] = dict(r2=r2, rn=rn, rr=rr, rs=rs)
    # 第 8 章用的"中位水平"算法（错的那个）
    lvl = {}
    for arm in "AB":
        lvl[arm] = (med([float(d[(s, arm)][0]["lambda2"]) for s in seeds]),
                    med([float(d[(s, arm)][-1]["lambda2"]) for s in seeds]))

    # 每轮增量（种子内差分，再取中位）
    inc = {}
    for arm in "AB":
        per_round = defaultdict(list)
        for s in seeds:
            rs = d[(s, arm)]
            for i in range(1, len(rs)):
                per_round[i + 1].append(float(rs[i]["lambda2"]) - float(rs[i - 1]["lambda2"]))
        inc[arm] = {rd: med(v) for rd, v in per_round.items()}
    # B 臂增量随轮次的斜率（每轮中位增量对轮次做最小二乘）
    b_inc = inc["B"]
    xs = sorted(b_inc)
    mx, my = sum(xs) / len(xs), sum(b_inc[x] for x in xs) / len(xs)
    slope = sum((x - mx) * (b_inc[x] - my) for x in xs) / sum((x - mx) ** 2 for x in xs)

    # Rayleigh 上界：λ₂ ≤ 4m/n（用 ±1 分块指示向量做试验向量）
    ray = {}
    for arm in "AB":
        ray[arm] = [(float(d[(s, arm)][i]["lambda2"]) /
                     (4 * float(d[(s, arm)][i]["seam"]) / N), i) for s in seeds for i in (0, -1)]

    # λ₂ 对跨块边：log-log 斜率与 R²
    xs_l, ys_l = [], []
    for arm in "AB":
        for s in seeds:
            for r in d[(s, arm)]:
                xs_l.append(math.log(float(r["seam"])))
                ys_l.append(math.log(float(r["lambda2"])))
    mx, my = sum(xs_l) / len(xs_l), sum(ys_l) / len(ys_l)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs_l, ys_l))
    sxx = sum((x - mx) ** 2 for x in xs_l)
    syy = sum((y - my) ** 2 for y in ys_l)
    loglog = (sxy / sxx, sxy ** 2 / (sxx * syy))

    # 每条边的 λ₂ 效率
    dA = med([float(d[(s, "A")][-1]["lambda2"]) for s in seeds]) - med([float(d[(s, "A")][0]["lambda2"]) for s in seeds])
    dB = med([float(d[(s, "B")][-1]["lambda2"]) for s in seeds]) - med([float(d[(s, "B")][0]["lambda2"]) for s in seeds])
    edges_added = 46
    per_edge = (dA / edges_added, dB / edges_added)
    price = per_edge[1] / per_edge[0]

    # ---------- 10：余量的耗散 ----------
    fpd = series(fp, None)
    gap = {}
    for arm in "AB":
        gap[arm] = {rd: med([float(fpd[(s, arm)][rd - 1]["gap"]) for s in seeds]) for rd in (1, 6, 12, 18, 24)}
    moved = [r for r in fp if r["arm"] == "A" and r["kind"] == "moved"]
    same = [r for r in fp if r["arm"] == "A" and r["kind"] == "same"]
    mg = [float(r["gap"]) for r in moved]
    sg = [float(r["gap"]) for r in same]
    thin = [r for r in fp if r["arm"] == "A" and float(r["gap"]) <= 1.09]
    ties = [r for r in fp if float(r["gap"]) == 1.0]

    # ---------- 11：β 窗口 ----------
    # 定理 17.1 要的是**拉普拉斯**的 λₙ，scar_cycles.csv 里的 lambdan 是邻接谱半径。
    # 两个算子差一倍，故表 18 一律读 spectrum.csv。
    sp_rows = load("spectrum.csv")
    spd = series(sp_rows, None)
    beta = {}
    for arm in "AB":
        def g(s, i, col):
            return float(spd[(s, arm)][i][col])

        b1 = [g(s, 0, "beta1") for s in seeds]
        b2 = [g(s, 0, "beta2") for s in seeds]
        B1 = [g(s, -1, "beta1") for s in seeds]
        B2 = [g(s, -1, "beta2") for s in seeds]
        W0 = [y - x for x, y in zip(b1, b2)]
        W1 = [y - x for x, y in zip(B1, B2)]
        beta[arm] = dict(
            b1=(med(b1), med(B1)), b2=(med(b2), med(B2)),
            W=(med(W0), med(W1)),
            # 一律种子内比值再取中位；水平端点只作对照
            b1ratio=med([y / x for x, y in zip(b1, B1)]),
            b2ratio=med([y / x for x, y in zip(b2, B2)]),
            Wratio=med([y / x for x, y in zip(W0, W1)]),
            Wratio_levels=med(W1) / med(W0),
            Wb1=(med([w / x for w, x in zip(W0, b1)]), med([w / x for w, x in zip(W1, B1)])),
            Wb1ratio=med([(w1 / x1) / (w0 / x0) for w0, w1, x0, x1 in zip(W0, W1, b1, B1)]),
            Rratio=med([g(s, -1, "R_L") / g(s, 0, "R_L") for s in seeds]),
            tvisratio=med([(g(s, 0, "lamn_L") - g(s, 0, "lam2_L")) /
                           (g(s, -1, "lamn_L") - g(s, -1, "lam2_L"))
                           for s in seeds]),
        )

    # ---------- 12：复发与落点 ----------
    rec = {}
    for arm in "AB":
        rs = [r for r in rows if r["arm"] == arm and r["kind"] != "first"]
        rec[arm] = dict(same=sum(1 for r in rs if r["kind"] == "same"),
                        adjacent=sum(1 for r in rs if r["kind"] == "adjacent"),
                        moved=sum(1 for r in rs if r["kind"] == "moved"), n=len(rs))
    moved_seeds = sorted({int(r["seed"]) for r in moved})
    per_seed_moved = {s: sum(1 for r in moved if int(r["seed"]) == s) for s in moved_seeds}
    # 断点搬走的那几颗种子，λ₂ 涨了多少
    mv_r2 = {s: ratio(d[(s, "A")], 0, -1, "lambda2") for s in moved_seeds}
    other_r2 = [ratio(d[(s, "A")], 0, -1, "lambda2") for s in seeds if s not in moved_seeds]

    seam_end = {arm: med([float(d[(s, arm)][-1]["seam"]) for s in seeds]) for arm in "AB"}
    seam_ratio = seam_end["B"] / seam_end["A"]

    # ---------- 写表 ----------
    L = []
    A = L.append
    A("# 表 16–18　第三部分读数（第 9–12 章）")
    A("")
    A("> 数据：`data/derived/scar_cycles.csv`、`data/derived/fixedpoint.csv`。")
    A("> 生成：`python analysis/derive_part3.py`。级：**C（合成图，只证模型自洽）**。")
    A(f"> 图：2×120 节点，块内 p=0.06，{N_BRIDGE} 条桥；12 种子 × 24 轮 × 2 臂；两臂都把失败边原样装回，各加 2 条边。")
    A("")
    A("## 表 16　λ₂ 的二十四轮：平与斜")
    A("")
    A("| 编号 | 读数 | A 臂（内部加固） | B 臂（接缝加固） | 否证线 |")
    A("|---|---|---|---|---|")
    A(f"| T3.1 | λ₂ 末/首（种子内比值，12 个种子的中位） | **{med(agg['A']['r2']):.4f}×**（最低 {min(agg['A']['r2']):.4f}，最高 {max(agg['A']['r2']):.4f}） | **{med(agg['B']['r2']):.3f}×**（{min(agg['B']['r2']):.2f}–{max(agg['B']['r2']):.2f}） | A 臂 >1.2 则“零贡献”不成立；B 臂 <1.5 则“接缝抬高瓶颈”不成立 |")
    A(f"| T3.2 | λₙ 末/首（同法） | {med(agg['A']['rn']):.3f}× | {med(agg['B']['rn']):.3f}× | 两臂同向则“动的是不同地方”不成立 |")
    A(f"| T3.3 | **同一条数据，两种算法**：先取中位水平再相除 | {lvl['A'][1]/lvl['A'][0]:.4f}×（= +{100*(lvl['A'][1]/lvl['A'][0]-1):.1f}%） | {lvl['B'][1]/lvl['B'][0]:.3f}× | 与 T3.1 差 10 倍，说明跨种子拼中位会造假增长 |")
    A(f"| T3.4 | 每轮增量（首轮 / 末轮，中位） | {inc['A'][2]*1e6:.1f}×10⁻⁶ / {inc['A'][24]*1e6:.1f}×10⁻⁶ | {inc['B'][2]:.4f} / {inc['B'][24]:.4f} | A 单调递减但绝对量可忽略；B 的斜率 {slope*1e6:.1f}×10⁻⁶/轮 |")
    A(f"| T3.5 | λ₂ 的上界 4m/n 收紧到什么程度（首/末） | {ray['A'][0][0]:.3f} / {ray['A'][1][0]:.3f} | {ray['B'][0][0]:.3f} / {ray['B'][1][0]:.3f} | 若比值随 m 上升则“内部加固能修形状”成立 |")
    A(f"| T3.6 | λ₂ 对跨块边数的 log-log 斜率（两臂合并 576 点） | {loglog[0]:.3f}（R²={loglog[1]:.3f}） | 同左 | 斜率 ≤0.5 则“λ₂ 不是计边器” |")
    A(f"| T3.7 | 每条加边换来的 λ₂（46 条边，末−首） | {per_edge[0]:.2e} | {per_edge[1]:.2e} | 比值 **{price:.0f}×**：一条跨块边抵得上四百多条内部边 |")
    A("")
    A("## 表 17　不动点的余量（第 10 章）")
    A("")
    A("| 编号 | 读数 | A 臂 | B 臂 | 否证线 |")
    A("|---|---|---|---|---|")
    A(f"| T3.8 | 第一名领先第二名（bc₁/bc₂）的中位，首轮 → 末轮 | {gap['A'][1]:.2f} → {gap['A'][24]:.2f} | {gap['B'][1]:.2f} → {gap['B'][24]:.2f} | 若两臂余量都不降，则“余量耗散”不成立 |")
    A(f"| T3.9 | 同一处再断（same/全部，去首轮） | {rec['A']['same']}/{rec['A']['n']} = **{100*rec['A']['same']/rec['A']['n']:.2f}%** | {rec['B']['same']}/{rec['B']['n']} = **{100*rec['B']['same']/rec['B']['n']:.1f}%** | 差 <20 个百分点则两臂无差别 |")
    A(f"| T3.10 | 断点搬走（moved）那几轮的余量 | 中位 {med(mg):.3f}（{min(mg):.2f}–{max(mg):.2f}），n={len(mg)} | moved {rec['B']['moved']} 次 | 若 moved 轮余量 >1.1，则“余量薄才搬走”不成立 |")
    A(f"| T3.11 | 未搬走（same）那几轮的余量 | 中位 {med(sg):.3f} | — | 若 same 轮余量都 >1.1，则余量是充分条件 |")
    A(f"| T3.12 | 余量 ≤1.09 的轮次里，搬走了几次 | {len([r for r in thin if r['kind']=='moved'])}/{len(thin)} | — | 余量薄是必要条件，不是充分条件 |")
    A(f"| T3.13 | 严格并列（bc₁=bc₂）的轮次 | {sum(1 for r in ties if r['arm']=='A')} | {sum(1 for r in ties if r['arm']=='B')} | 并列时断点由 `max()` 的字典顺序决定 |")
    ms = "、".join(f"{s}（{per_seed_moved[s]} 次）" for s in moved_seeds)
    A(f"| T3.14 | 搬走集中在哪几颗种子 | seed {ms}；这三颗的 λ₂ 涨幅 "
      f"{', '.join(f'{100*(mv_r2[s]-1):.1f}%' for s in moved_seeds)}，其余九颗中位 {100*(med(other_r2)-1):.2f}% | — | "
      f"若其余种子也有搬走，则“动了瓶颈才换断点”不成立 |")
    A("")
    A("## 表 18　β 窗口：差与比（第 11 章）")
    A("")
    A("> 取 α=1（《区分的语言》定理 17.1：β₁=α/λₙ，β₂=α/λ₂）。窗口是 (β₁, β₂)。")
    A("")
    A("| 编号 | 读数 | A 臂 | B 臂 | 否证线 |")
    A("|---|---|---|---|---|")
    A(f"| T3.15 | β₁ 末/首（种子内比值，中位） | {beta['A']['b1ratio']:.4f}×（水平 {beta['A']['b1'][0]:.4f} → {beta['A']['b1'][1]:.4f}） | {beta['B']['b1ratio']:.4f}×（{beta['B']['b1'][0]:.4f} → {beta['B']['b1'][1]:.4f}） | 两臂都降，则“β₁ 只由 λₙ 决定”成立 |")
    A(f"| T3.16 | β₂ 末/首（同法） | {beta['A']['b2ratio']:.4f}×（水平 {beta['A']['b2'][0]:.2f} → {beta['A']['b2'][1]:.2f}） | {beta['B']['b2ratio']:.3f}×（{beta['B']['b2'][0]:.2f} → {beta['B']['b2'][1]:.2f}） | 若 A 臂 β₂ 严格不动，则“差别全在 β₁”；实测动了 0.15% |")
    A(f"| T3.17 | **窗口宽度 W=β₂−β₁** 末/首 | **{beta['A']['Wratio']:.4f}×**（{beta['A']['W'][0]:.3f} → {beta['A']['W'][1]:.3f}） | **{beta['B']['Wratio']:.3f}×**（{beta['B']['W'][0]:.2f} → {beta['B']['W'][1]:.2f}） | A 臂 W 静止：**“窗口变宽”在差值口径上不成立**（按中位水平算是 {beta['A']['Wratio_levels']:.3f}×） |")
    A(f"| T3.18 | 无量纲宽度 W/β₁（=R−1）末/首 | {beta['A']['Wb1ratio']:.4f}×（{beta['A']['Wb1'][0]:.1f} → {beta['A']['Wb1'][1]:.1f}） | {beta['B']['Wb1ratio']:.3f}×（{beta['B']['Wb1'][0]:.1f} → {beta['B']['Wb1'][1]:.1f}） | 若比值也不涨，则“时标拉开”不成立 |")
    A(f"| T3.19 | 时标比 R=λₙ/λ₂（拉普拉斯）末/首 | **{beta['A']['Rratio']:.4f}×** | **{beta['B']['Rratio']:.3f}×** | <1.05 则“时标拉开”不成立 |")
    A(f"| T3.20 | 可见时长因子 (λₙ−λ₂) 的末/首（t_vis ∝ 1/(β(λₙ−λ₂))，《区分的语言》17.5b） | {beta['A']['tvisratio']:.3f}× | {beta['B']['tvisratio']:.3f}× | A 臂 >1 则“参数轴变宽 ⇒ 更好看见”成立 |")
    A(f"| T3.21 | 末轮跨块边（中位） | {seam_end['A']:.0f} | {seam_end['B']:.0f} | 相同则落点无关 |")
    A(f"| T3.22 | 跨块边之比 | **{seam_ratio:.1f}×** | （分母为 A） | <2 则无差别 |")
    A(f"| T3.23 | **两个算子**：λₙ（邻接，scar_cycles）/ λₙ（拉普拉斯，本表） | {med([float(d[(s,'A')][0]['lambdan']) for s in seeds]):.2f} → {med([float(d[(s,'A')][-1]['lambdan']) for s in seeds]):.2f} / {beta['A']['b1'][0]:.4f} 的倒数 {1/beta['A']['b1'][0]:.2f} → {1/beta['A']['b1'][1]:.2f} | {med([float(d[(s,'B')][0]['lambdan']) for s in seeds]):.2f} → {med([float(d[(s,'B')][-1]['lambdan']) for s in seeds]):.2f} / {1/beta['B']['b1'][0]:.2f} → {1/beta['B']['b1'][1]:.2f} | 两者差一倍：8.66 不是 17.85，混用会把 R 算小一半 |")
    A("")
    # ---------- 12b：容量压在哪 ----------
    cc = load("concentrated.csv")
    conc = defaultdict(list)
    for r in cc:
        conc[str(r["width"])].append(r)
    def cmed(w, col):
        return med([float(r[col]) for r in conc[w]])

    A("")
    A("## 表 19　同样的总容量，压在六条桥上还是摊到五十四条（第 12 章）")
    A("")
    A("> `concentrated.csv`：12 种子，A 臂末态图（6 条桥），把桥的权乘上 k。k→∞ 指把每对桥端点合并。")
    A("")
    A("| 编号 | 放法 | 总容量 | λ₂ 中位 | 对 A 的倍数 | 对 B（54 桥）的比例 |")
    A("|---|---|---|---|---|---|")
    for w, lab, tot in (("1", "6 条桥 ×1（A 臂末态）", "6"), ("2", "6 条桥 ×2", "12"),
                        ("4", "6 条桥 ×4", "24"), ("9", "6 条桥 ×9", "54"),
                        ("27", "6 条桥 ×27", "162"), ("inf", "6 条桥 ×∞（端点合并）", "∞")):
        A(f"| T3.{(24 + ['1','2','4','9','27','inf'].index(w))} | {lab} | {tot} | {cmed(w,'lam2'):.4f} | "
          f"**{cmed(w,'ratio_vs_A'):.2f}×** | {100*cmed(w,'ratio_vs_B'):.0f}% |")
    A(f"| T3.30 | 54 条桥（B 臂末态） | 54 | {cmed('1','lam2')/cmed('1','ratio_vs_B'):.4f} | **{1/cmed('1','ratio_vs_B'):.2f}×** | 100% |")
    A("")
    A("同样 54 个单位的总容量：摊成 54 条桥是 7.7 倍，压在 6 条桥上是 3.1 倍，"
      "而 6 条桥无论加多宽，天花板是 4.1 倍。**瓶颈不是总容量，是桥的端点个数。**")
    A("")
    A("## 复算方式")
    A("")
    A("```bash")
    A("python analysis/derive_part3.py      # 本表")
    A("python analysis/derive_fixedpoint.py # fixedpoint.csv，约 51 秒")
    A("python analysis/derive_spectrum.py   # spectrum.csv（拉普拉斯的 λₙ），约 57 秒")
    A("python analysis/derive_concentrated.py # concentrated.csv，约 53 秒")
    A("python analysis/derive_ledger_seam.py  # 账本侧标本（第 9、10 章）")
    A("python analysis/make_fig_part3.py    # 图 9.1、9.2、10.1、11.1、12.1、12.2")
    A("```")
    A("")
    A("三个最容易算错的地方，写在这里免得下一个人重犯：")
    A("")
    A("1. **比值要在种子内算，再取中位。** 先把 12 颗种子的 λ₂ 取中位、再相除，"
      "得到 +1.5%；先相除、再取中位，得到 +0.15%。十个种子各自水平不同，"
      "中位水平的变化会被“谁跨过了中位”这件事污染。第 8 章引的是前者。")
    A("2. **“窗口变宽”要问是差还是比。** β₂ 比 β₁ 大两个数量级时，差值由 β₂ 一项决定；"
      "λ₂ 涨 0.15% 就足以让差值缩 0.6%，把 β₁ 下移 9.4% 的效果全部吃掉。")
    A("3. **λ₂ 与跨块边数是同一件事的两种写法。** log-log 斜率 0.94、R² 0.99，"
      "所以“λ₂ 涨了六倍”与“跨块边从 8 条涨到 54 条”不是两条独立证据。")
    A("4. **两个算子不能混用。** `scar_cycles.csv` 的 `lambdan` 是邻接谱半径（8.66），"
      "定理 17.1 要的是拉普拉斯最大特征值（17.85）。混用会把 R 算小一半。表 18 读 `spectrum.csv`。")
    A("5. **总容量不决定 λ₂，分布才决定。** 同样 54 个单位：摊成 54 条桥 = 7.7 倍，"
      "压在 6 条桥 = 3.1 倍，6 条桥加宽到无穷 = 4.1 倍（表 19）。")

    txt = "\n".join(L) + "\n"
    with open(os.path.join(D, "part3_readings.md"), "w", encoding="utf-8") as f:
        f.write(txt)
    print("wrote part3_readings.md (%d bytes)" % len(txt.encode("utf-8")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
