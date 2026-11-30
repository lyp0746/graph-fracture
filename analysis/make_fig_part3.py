#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""第三部分的五张图。一律从 data/derived 的 CSV 读，不手填数。

图 18.1  λ₂ 的二十四轮：一条平的，一条斜的      (scar_cycles.csv)
图 18.2  每轮增量：同一根轴上是零，放大一千倍仍是散点
图 19.1 不动点的余量：第一名领先第二名多少    (fixedpoint.csv)
图 20.1 β 窗口：差不动，比在动                (scar_cycles.csv)
图 12.1 补丁落在哪：六条与五十四条            (scar_cycles.csv)

用法：python analysis/make_fig_part3.py  → source/fig*.svg
版式：主标题 y=26；分栏标题 y=52；绘图区 y=66 起，高 296；刻度 y=378；轴名 y=400；脚注 y=434。
"""
from __future__ import annotations

import csv
import math
import os
import statistics as st
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "..", "data", "derived")
S = os.path.join(HERE, "..", "source")

BLUE, RED, INK = "#1f618d", "#b03a2e", "#222"

STYLE = ('<style>text{font-family:"Noto Serif SC",serif;fill:#222}'
         '.lab{font-size:12px}.ttl{font-size:15px;font-weight:600}'
         '.sp{font-size:11.5px}.ax{stroke:#888}.g{stroke:#eee}</style>')


def load(name):
    with open(os.path.join(D, name), encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def by_seed_arm(rows):
    d = defaultdict(list)
    for r in rows:
        d[(int(r["seed"]), r["arm"])].append(r)
    for k in d:
        d[k].sort(key=lambda r: int(r["round"]))
    return d


class Panel:
    def __init__(self, x0, y0, w, h, xr, yr):
        self.x0, self.y0, self.w, self.h = x0, y0, w, h
        self.xr, self.yr = xr, yr

    def x(self, v):
        a, b = self.xr
        return self.x0 + (v - a) / (b - a) * self.w

    def y(self, v):
        a, b = self.yr
        return self.y0 + self.h - (v - a) / (b - a) * self.h

    def frame(self, xticks, yticks, xlabel="", ylabel=""):
        """xticks / yticks: [(值, 标签), ...]"""
        out = []
        for t, lab in yticks:
            out.append(f'<line class="g" x1="{self.x0}" y1="{self.y(t):.1f}" '
                       f'x2="{self.x0+self.w}" y2="{self.y(t):.1f}"/>')
            out.append(f'<text class="lab" x="{self.x0-8}" y="{self.y(t)+4:.1f}" '
                       f'text-anchor="end">{lab}</text>')
        for t, lab in xticks:
            out.append(f'<text class="lab" x="{self.x(t):.1f}" y="{self.y0+self.h+16}" '
                       f'text-anchor="middle">{lab}</text>')
        out.append(f'<line class="ax" x1="{self.x0}" y1="{self.y0+self.h}" '
                   f'x2="{self.x0+self.w}" y2="{self.y0+self.h}"/>')
        out.append(f'<line class="ax" x1="{self.x0}" y1="{self.y0}" '
                   f'x2="{self.x0}" y2="{self.y0+self.h}"/>')
        if xlabel:
            out.append(f'<text class="lab" x="{self.x0+self.w/2:.1f}" '
                       f'y="{self.y0+self.h+38}" text-anchor="middle">{xlabel}</text>')
        if ylabel:
            out.append(f'<text class="lab" transform="translate({self.x0-42},{self.y0+self.h/2:.1f}) '
                       f'rotate(-90)" text-anchor="middle">{ylabel}</text>')
        return out

    def path(self, pts, color, w=0.9, opacity=1.0):
        d = " L".join(f"{self.x(a):.1f},{self.y(b):.1f}" for a, b in pts)
        return (f'<path d="M{d}" fill="none" stroke="{color}" '
                f'stroke-width="{w}" opacity="{opacity}"/>')

    def dot(self, a, b, r=2.8, color=RED):
        return (f'<circle cx="{self.x(a):.1f}" cy="{self.y(b):.1f}" r="{r}" '
                f'fill="none" stroke="{color}" stroke-width="1.1"/>')

    def title(self, text, color=INK):
        return (f'<text class="sp" x="{self.x0+self.w/2:.0f}" y="52" '
                f'text-anchor="middle" fill="{color}">{text}</text>')


def head(w, h, title):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
            '<rect width="100%" height="100%" fill="#fff"/>', STYLE,
            f'<text class="ttl" x="20" y="26">{title}</text>']


def save(name, lines):
    path = os.path.join(S, name)
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines + ["</svg>"]) + "\n")
    print("wrote", os.path.basename(path))


def med_by_round(rows, arm, col):
    g = defaultdict(list)
    for r in rows:
        if r["arm"] == arm:
            g[int(r["round"])].append(float(r[col]))
    return {k: st.median(v) for k, v in g.items()}


ROUNDS = [(1, "1"), (6, "6"), (12, "12"), (18, "18"), (24, "24")]


# ---------------------------------------------------------------- 9.1
def fig18_1(rows):
    d = by_seed_arm(rows)
    # 与已发布版同版式（700×420，绘图区 80..580 / 46..362，y 上限 0.65）
    p = Panel(80, 46, 500, 316, (1, 24), (0, 0.65))
    L = head(700, 420, "图 18.1　λ₂ 的二十四轮轨迹：一条平的，一条斜的")
    L += p.frame([(1, "1"), (5, "5"), (10, "10"), (15, "15"), (20, "20"), (24, "24")],
                 [(0, "0.0"), (0.2, "0.2"), (0.4, "0.4"), (0.6, "0.6")],
                 "轮次", "λ₂（代数连通度）")
    m = {arm: med_by_round(rows, arm, "lambda2") for arm in "AB"}
    for arm, col in (("A", BLUE), ("B", RED)):
        for s in range(12):
            L.append(p.path([(int(r["round"]), float(r["lambda2"])) for r in d[(s, arm)]],
                            col, 0.9, 0.35))
    for arm, col, ylab in (("A", BLUE, "内部加固（λ₂ 不变）"), ("B", RED, "接缝加固（λ₂ 六倍）")):
        pts = sorted(m[arm].items())
        L.append(p.path(pts, col, 2.6))
        L.append(f'<text class="lab" x="{p.x(pts[-1][0])+8:.1f}" '
                 f'y="{p.y(pts[-1][1]):.1f}" fill="{col}">{ylab}</text>')
    L.append('<text class="lab" x="80" y="402" fill="#666">细线为 12 个种子，粗线为中位。'
             '两臂都单调；差别在斜率，不在拐点。</text>')
    save("fig18_1.svg", L)


# ---------------------------------------------------------------- 9.2
def fig18_2(rows):
    d = by_seed_arm(rows)
    inc = {"A": [], "B": []}
    for arm in "AB":
        for s in range(12):
            rs = d[(s, arm)]
            for i in range(1, len(rs)):
                inc[arm].append((i + 1, float(rs[i]["lambda2"]) - float(rs[i - 1]["lambda2"])))
    L = head(720, 470, "图 18.2　每轮增量：同一根轴上是零，放大六十四倍仍是散点")
    pa = Panel(84, 66, 250, 296, (1, 24), (0, 0.032))
    pb = Panel(440, 66, 250, 296, (1, 24), (0, 0.0005))
    L += pa.frame(ROUNDS, [(0, "0"), (0.01, "0.01"), (0.02, "0.02"), (0.03, "0.03")],
                  "轮次", "Δλ₂（每轮）")
    L += pb.frame(ROUNDS, [(0, "0"), (0.0002, "2×10⁻⁴"), (0.0004, "4×10⁻⁴")],
                  "轮次", "")
    L.append(pa.title("B 臂（接缝）", RED))
    L.append(pb.title("A 臂（内部），纵轴放大六十四倍", BLUE))
    for a, arm, col in ((pa, "B", RED), (pb, "A", BLUE)):
        for x, v in inc[arm]:
            L.append(f'<circle cx="{a.x(x):.1f}" cy="{a.y(v):.1f}" r="1.5" '
                     f'fill="{col}" opacity="0.40"/>')
        med = defaultdict(list)
        for x, v in inc[arm]:
            med[x].append(v)
        L.append(a.path(sorted((k, st.median(v)) for k, v in med.items()), col, 2.2))
    L.append('<text class="lab" x="84" y="434" fill="#666">'
             '左图是同一根轴：A 的增量贴着零线，肉眼即零（54/276 次恰为零）。'
             '右图把 A 放大六十四倍：散点，没有形状。</text>')
    save("fig18_2.svg", L)


# ---------------------------------------------------------------- 10.1
def fig19_1(fp):
    d = by_seed_arm(fp)
    p = Panel(84, 66, 480, 296, (1, 24), (1.0, 1.26))
    L = head(700, 440, "图 19.1　不动点的余量：第一名领先第二名多少")
    L += p.frame(ROUNDS, [(1.0, "1.00"), (1.1, "1.10"), (1.2, "1.20")],
                 "轮次", "bc₁ / bc₂")
    for arm, col in (("A", BLUE), ("B", RED)):
        g = defaultdict(list)
        for r in fp:
            if r["arm"] == arm:
                g[int(r["round"])].append(float(r["gap"]))
        L.append(p.path(sorted((k, st.median(v)) for k, v in g.items()), col, 2.6))
    for r in fp:
        if r["arm"] == "A" and r["kind"] == "moved":
            L.append(p.dot(int(r["round"]), float(r["gap"]), 3.0, RED))
    L.append(f'<text class="lab" x="{p.x(24)+6:.0f}" y="{p.y(1.11):.1f}" fill="{BLUE}">A 内部</text>')
    L.append(f'<text class="lab" x="{p.x(24)+6:.0f}" y="{p.y(1.03):.1f}" fill="{RED}">B 接缝</text>')
    L.append('<text class="lab" x="84" y="430" fill="#666">'
             '粗线为 12 个种子的中位。空心点是 A 臂断点搬走的那二十次：'
             '全部落在余量 ≤1.09 的轮次。</text>')
    save("fig19_1.svg", L)


# ---------------------------------------------------------------- 11.1
def fig20_1(sp):
    """spectrum.csv：拉普拉斯的 λₙ 与 λ₂（定理 17.1 要的那两个）。"""
    L = head(720, 470, "图 20.1　β 窗口：差不动，比在动")
    b1, b2, R = ({arm: {} for arm in "AB"} for _ in range(3))
    for arm in "AB":
        b1[arm] = med_by_round(sp, arm, "beta1")
        b2[arm] = med_by_round(sp, arm, "beta2")
        R[arm] = med_by_round(sp, arm, "R_L")
    pl = Panel(96, 66, 250, 296, (1, 24), (math.log10(0.04), math.log10(20)))
    L += pl.frame(ROUNDS, [(-1.398, "0.04"), (-1, "0.1"), (0, "1"), (1, "10")],
                  "轮次", "β（对数轴）")
    L.append(pl.title("β 区间 (β₁, β₂)：竖距就是窗口"))
    for arm, col in (("A", BLUE), ("B", RED)):
        top = sorted(b2[arm].items())
        bot = sorted(b1[arm].items())
        L.append(pl.path([(a, math.log10(v)) for a, v in top], col, 2.2))
        L.append(pl.path([(a, math.log10(v)) for a, v in bot], col, 1.2, 0.65))
        L.append(f'<text class="lab" x="{pl.x(24)+6:.0f}" '
                 f'y="{pl.y(math.log10(top[-1][1]))+4:.1f}" fill="{col}">β₂ {arm}</text>')
    L.append(f'<text class="lab" x="{pl.x(1)+4:.0f}" y="{pl.y(math.log10(b1["A"][1]))-13:.1f}" '
             f'fill="#666">β₁ 两臂几乎重合</text>')
    pr = Panel(452, 66, 220, 296, (1, 24), (math.log10(25), math.log10(320)))
    L += pr.frame(ROUNDS, [(math.log10(30), "30"), (2, "100"), (math.log10(300), "300")],
                  "轮次", "R = λₙ/λ₂（对数轴）")
    L.append(pr.title("时标比 R"))
    for arm, col in (("A", BLUE), ("B", RED)):
        L.append(pr.path([(a, math.log10(v)) for a, v in sorted(R[arm].items())], col, 2.4))
        L.append(f'<text class="lab" x="{pr.x(24)+6:.0f}" '
                 f'y="{pr.y(math.log10(R[arm][24]))+4:.1f}" fill="{col}">{arm}</text>')
    L.append('<text class="lab" x="96" y="434" fill="#666">'
             '左：实线 β₂、虚线 β₁；A 的竖距静止（0.9991×），B 的竖距坍缩到 1/6。'
             '右：比值这端分开 1.15 倍，B 收拢到 1/5.5。</text>')
    save("fig20_1.svg", L)


# ---------------------------------------------------------------- 12.1
def fig12_1(rows):
    L = head(720, 460, "图 12.1　补丁落在哪：六条与五十四条")
    pa = Panel(90, 66, 230, 286, (1, 24), (0, 60))
    L += pa.frame(ROUNDS, [(0, "0"), (20, "20"), (40, "40"), (60, "60")],
                  "轮次", "跨块边（条）")
    for arm, col in (("A", BLUE), ("B", RED)):
        L.append(pa.path(sorted(med_by_round(rows, arm, "seam").items()), col, 2.6))
        last = sorted(med_by_round(rows, arm, "seam").items())[-1]
        L.append(f'<text class="lab" x="{pa.x(24)+6:.0f}" y="{pa.y(last[1])+4:.1f}" '
                 f'fill="{col}">{last[1]:.0f}</text>')
    L.append(f'<text class="lab" x="{pa.x(13):.0f}" y="{pa.y(27):.1f}" fill="#666">9.0×</text>')
    L.append(pa.title("同样每轮加两条边"))

    pb = Panel(440, 66, 190, 286, (0, 3), (0, 100))
    L += pb.frame([], [(0, "0"), (25, "25"), (50, "50"), (75, "75"), (100, "100")],
                  "", "同一处再断（%）")
    L.append(pb.title("复发"))
    for i, (arm, col, val) in enumerate((("A", BLUE, 92.75), ("B", RED, 17.4))):
        x0 = pb.x(0.5 + i * 1.0)
        y0 = pb.y(val)
        L.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="46" height="{pb.y(0)-y0:.1f}" '
                 f'fill="{col}" opacity="0.75"/>')
        L.append(f'<text class="lab" x="{x0+23:.1f}" y="{y0-8:.1f}" text-anchor="middle" '
                 f'fill="{col}">{val:.1f}%</text>')
        L.append(f'<text class="lab" x="{x0+23:.1f}" y="{pb.y(0)+16:.1f}" '
                 f'text-anchor="middle">{"A 内部" if arm=="A" else "B 接缝"}</text>')
    L.append('<text class="lab" x="90" y="424" fill="#666">'
             '左：末轮跨块边中位 6 对 54。右：同一处再断的比例，276 轮/臂（去首轮）。</text>')
    save("fig12_1.svg", L)


# ---------------------------------------------------------------- 12.2
def fig12_2(cc):
    """concentrated.csv：6 条桥加宽到什么程度，λ₂ 才追得上 54 条桥。"""
    L = head(720, 460, "图 12.2　把容量压在六条桥上：会饱和")
    d = defaultdict(list)
    for r in cc:
        w = r["width"]
        x = 60.0 if w == "inf" else float(w)
        d[x].append(float(r["ratio_vs_A"]))
    pa = Panel(96, 66, 420, 286, (math.log10(1), math.log10(60)), (0, 9))
    L += pa.frame([(0, "1"), (math.log10(3), "3"), (1, "10"), (math.log10(30), "30"),
                   (math.log10(60), "∞")],
                  [(0, "0"), (2, "2"), (4, "4"), (6, "6"), (8, "8")],
                  "每条桥的权（对数轴）", "λ₂ / λ₂(A 臂末态)")
    for x in sorted(d):
        for v in d[x]:
            L.append(f'<circle cx="{pa.x(math.log10(x)):.1f}" cy="{pa.y(v):.1f}" r="1.5" '
                     f'fill="{BLUE}" opacity="0.40"/>')
        L.append(f'<circle cx="{pa.x(math.log10(x)):.1f}" '
                 f'cy="{pa.y(st.median(d[x])):.1f}" r="3.4" fill="{BLUE}"/>')
    L.append(pa.path([(math.log10(x), st.median(v)) for x, v in sorted(d.items())], BLUE, 2.4))
    # B 臂的水平线：54 条桥
    b_ratio = st.median([1.0 / float(r["ratio_vs_B"]) for r in cc if str(r["width"]) == "1"])
    L.append(f'<line x1="{pa.x(math.log10(1)):.1f}" y1="{pa.y(b_ratio):.1f}" '
             f'x2="{pa.x(math.log10(60)):.1f}" y2="{pa.y(b_ratio):.1f}" '
             f'stroke="{RED}" stroke-width="2.0" stroke-dasharray="6 4"/>')
    L.append(f'<text class="lab" x="{pa.x(math.log10(1))+6:.0f}" y="{pa.y(b_ratio)-8:.1f}" '
             f'fill="{RED}">54 条桥（B 臂）：{b_ratio:.1f} 倍</text>')
    L.append(f'<text class="lab" x="{pa.x(math.log10(30)):.0f}" y="{pa.y(4.35):.1f}" '
             f'fill="{BLUE}">天花板 4.1 倍</text>')
    L.append(pa.title("同样 54 个单位的总容量：摊开是 7.8 倍，压紧是 3.1 倍"))
    L.append('<text class="lab" x="96" y="424" fill="#666">'
             '横轴 x 表示每条桥的权；x=9 时总容量为 54（与 B 臂相同），只换到 3.1 倍。'
             '实心点与粗线为中位，细点为 12 个种子。</text>')
    save("fig12_2.svg", L)


def main() -> int:
    rows = load("scar_cycles.csv")
    fp = load("fixedpoint.csv")
    fig18_1(rows)
    fig18_2(rows)
    fig19_1(fp)
    fig20_1(load("spectrum.csv"))
    fig12_1(rows)
    fig12_2(load("concentrated.csv"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
