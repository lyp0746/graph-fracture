#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""第四部分的图。一律从 data/derived 的 CSV 读。

图 21.1  两块性的衰减：两个幂律，一个拐点   (collapse.csv)

用法：python analysis/make_fig_part4.py → source/fig21_1.svg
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
            out.append(f'<text class="lab" transform="translate({self.x0-44},{self.y0+self.h/2:.1f}) '
                       f'rotate(-90)" text-anchor="middle">{ylabel}</text>')
        return out

    def path(self, pts, color, w=0.9, opacity=1.0):
        d = " L".join(f"{self.x(a):.1f},{self.y(b):.1f}" for a, b in pts)
        return (f'<path d="M{d}" fill="none" stroke="{color}" '
                f'stroke-width="{w}" opacity="{opacity}"/>')

    def vline(self, at, label, color="#888"):
        return (f'<line x1="{self.x(at):.1f}" y1="{self.y0}" x2="{self.x(at):.1f}" '
                f'y2="{self.y0+self.h}" stroke="{color}" stroke-width="1" '
                f'stroke-dasharray="5 4"/>'
                f'<text class="lab" x="{self.x(at)+4:.1f}" y="{self.y0+14}" fill="{color}">{label}</text>')

    def title(self, text, color=INK):
        return (f'<text class="sp" x="{self.x0+self.w/2:.0f}" y="52" '
                f'text-anchor="middle" fill="{color}">{text}</text>')


def head(w, h, title):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
            '<rect width="100%" height="100%" fill="#fff"/>', STYLE,
            f'<text class="ttl" x="20" y="26">{title}</text>']


def save(name, lines):
    with open(os.path.join(S, name), "w", encoding="utf-8") as f:
        f.write("\n".join(lines + ["</svg>"]) + "\n")
    print("wrote", name)


ROUNDS = [(6, "6"), (16, "16"), (54, "54"), (128, "128"), (400, "400"), (864, "864")]


def fig21_1(rows):
    g = defaultdict(list)
    for r in rows:
        g[int(r["m"])].append(r)
    ms = sorted(g)
    lam2 = {m: st.median([float(r["lam2"]) for r in g[m]]) for m in ms}
    lam3 = {m: st.median([float(r["lam3"]) for r in g[m]]) for m in ms}
    S = {m: st.median([float(r["lam3"]) / float(r["lam2"]) for r in g[m]]) for m in ms}

    L = head(720, 470, "图 21.1　两块性的衰减：两个幂律，一个拐点")
    pl = Panel(90, 66, 250, 296, (math.log10(6), math.log10(864)),
               (math.log10(0.05), math.log10(12)))
    L += pl.frame([(math.log10(6), "6"), (math.log10(16), "16"), (math.log10(54), "54"),
                   (math.log10(128), "128"), (math.log10(400), "400"), (math.log10(864), "864")],
                  [(math.log10(0.1), "0.1"), (0, "1"), (1, "10")],
                  "跨块边 m（对数轴）", "特征值（对数轴）")
    L.append(pl.title("λ₂ 与 λ₃"))
    for key, d, col in (("lam2", lam2, BLUE), ("lam3", lam3, RED)):
        for seed in range(12):
            pts = [(math.log10(int(r["m"])), math.log10(float(r[key])))
                   for r in rows if int(r["seed"]) == seed]
            L.append(pl.path(pts, col, 0.7, 0.20))
        L.append(pl.path([(math.log10(m), math.log10(d[m])) for m in ms], col, 2.2))
    L.append(pl.vline(math.log10(128), "拐点 m≈128"))
    L.append(f'<text class="lab" x="{pl.x(math.log10(8)):.0f}" y="{pl.y(math.log10(4.2)):.1f}" '
             f'fill="{BLUE}">λ₂ ∝ m^0.96</text>')

    pr = Panel(450, 66, 225, 296, (math.log10(6), math.log10(864)),
               (math.log10(1.0), math.log10(14)))
    L += pr.frame([(math.log10(6), "6"), (math.log10(54), "54"), (math.log10(128), "128"),
                   (math.log10(864), "864")],
                  [(0, "1"), (math.log10(2), "2"), (math.log10(5), "5"), (1, "10")],
                  "跨块边 m（对数轴）", "S = λ₃/λ₂")
    L.append(pr.title("两块性 S"))
    for seed in range(12):
        pts = [(math.log10(int(r["m"])), math.log10(float(r["lam3"]) / float(r["lam2"])))
               for r in rows if int(r["seed"]) == seed]
        L.append(pr.path(pts, INK, 0.7, 0.18))
    L.append(pr.path([(math.log10(m), math.log10(S[m])) for m in ms], BLUE, 2.4))
    L.append(pr.vline(math.log10(128), "拐点"))
    L.append(pr.path([(math.log10(6), math.log10(2.0)), (math.log10(60), math.log10(2.0))], RED, 1.2))
    L.append(f'<text class="lab" x="{pr.x(math.log10(6))+4:.0f}" y="{pr.y(math.log10(2.0))-6:.1f}" '
             f'fill="{RED}">S=2（m≈58）</text>')
    L.append('<text class="lab" x="90" y="424" fill="#666">'
             '12 个种子，从 6 条桥起随机补到 864 条（= 块内密度）。左：接缝与最慢的内部模式；右：两者之比。</text>')
    L.append('<text class="lab" x="90" y="446" fill="#666">'
             '拐点之前 λ₂ ∝ m^0.96、λ₃ ∝ m^0.25；拐点之后两个指数并成 ≈0.57，S 就不再降。</text>')
    save("fig21_1.svg", L)


# ---------------------------------------------------------------- 14.1
def fig22_1(rows):
    """cascade.csv：拆桥六步，λ₂ 一条直线，最后一步见底。"""
    by = defaultdict(list)
    for r in rows:
        by[int(r["step"])].append(r)
    steps = sorted(by)
    lam = {0: st.median([float(r["lam2_before"]) for r in by[1]])}
    for s in steps:
        lam[s] = st.median([float(r["lam2_after"]) for r in by[s]])
    share = {s: st.median([float(r["moved_share"]) for r in by[s] if r["moved_share"] != ""])
             for s in steps if any(r["moved_share"] != "" for r in by[s])}
    uniform = {s: 1.0 / (6 - s) for s in share}   # 拆掉一条后还剩几条

    L = head(720, 470, "图 22.1　拆桥六步：一条直线，最后一步见底")
    pa = Panel(84, 66, 240, 296, (0, 6), (0, 0.08))
    L += pa.frame([(0, "0"), (1, "1"), (2, "2"), (3, "3"), (4, "4"), (5, "5"), (6, "6")],
                  [(0, "0"), (0.02, "0.02"), (0.04, "0.04"), (0.06, "0.06"), (0.08, "0.08")],
                  "拆掉的桥数", "λ₂")
    L.append(pa.title("谱是一条直线，末尾一跳"))
    for seed in range(12):
        pts = [(int(r["step"]), float(r["lam2_after"])) for r in rows
               if int(r["seed"]) == seed and r["lam2_after"] != ""]
        pts = [(0, float([r for r in rows if int(r["seed"]) == seed and int(r["step"]) == 1][0]["lam2_before"]))] + pts
        L.append(pa.path(pts, BLUE, 0.7, 0.22))
    L.append(pa.path([(k, lam[k]) for k in sorted(lam)], BLUE, 2.4))
    L.append(f'<text class="lab" x="{pa.x(5.1):.0f}" y="{pa.y(0.019):.1f}" '
             f'fill="{BLUE}">0.0112 → 0</text>')

    pb = Panel(430, 66, 245, 296, (0.4, 5.6), (0, 1.05))
    L += pb.frame([(1, "1"), (2, "2"), (3, "3"), (4, "4"), (5, "5")],
                  [(0, "0"), (0.25, "0.25"), (0.5, "0.50"), (0.75, "0.75"), (1.0, "1.00")],
                  "第几步", "份额")
    L.append(pb.title("被拆的介数，有多少落到最大那条桥上"))
    for s in sorted(share):
        x0 = pb.x(s) - 18
        y0 = pb.y(share[s])
        L.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="36" height="{pb.y(0)-y0:.1f}" '
                 f'fill="{RED}" opacity="0.70"/>')
        L.append(f'<text class="lab" x="{pb.x(s):.1f}" y="{y0-6:.1f}" text-anchor="middle" '
                 f'fill="{RED}">{share[s]:.2f}</text>')
    L.append(pb.path([(s, uniform[s]) for s in sorted(uniform)], "#666", 1.6))
    L.append(f'<text class="lab" x="{pb.x(1.1):.0f}" y="{pb.y(0.13):.1f}" fill="#666">'
             f'均匀摊（1/剩几条）</text>')
    L.append('<text class="lab" x="84" y="424" fill="#666">'
             '12 个种子，每步拆当前介数最大的边，不装回。左：谱是直线，最后一条桥拆掉即归零。</text>')
    L.append('<text class="lab" x="84" y="446" fill="#666">'
             '右：负荷不是均匀摊开，而是向邻近的桥集中 1.2–1.5 倍；桥越少，越没法集中。</text>')
    save("fig22_1.svg", L)


def fig23_1(rc):
    """reconnect.csv：四种接法的谱恢复与新断口。"""
    import csv as _csv
    with open(os.path.join(D, "reconnect.csv"), encoding="utf-8-sig") as f:
        rows = list(_csv.DictReader(f))
    order = ["random", "hub", "bypass", "internal"]
    label = {"random": "随机", "hub": "枢纽", "bypass": "旁路", "internal": "内部"}
    L = head(720, 460, "图 23.1　断了以后怎么接：恢复最快的那种，最会制造下一个断口")
    pa = Panel(96, 66, 250, 286, (0, 5), (0, 1.2))
    L += pa.frame([(0.5 + i, "") for i in range(4)],
                  [(0, "0"), (0.3, "0.3"), (0.6, "0.6"), (0.9, "0.9"), (1.2, "1.2")],
                  "", "λ₂ 恢复比例")
    L.append(pa.title("① 连通度恢复了多少", INK))
    for i, s in enumerate(order):
        rs = [float(r["recovery"]) for r in rows if r["strategy"] == s and r["recovery"] != ""]
        v = st.median(rs)
        x0 = pa.x(0.5 + i) - 20
        y0 = pa.y(v)
        col = RED if s == "hub" else BLUE
        L.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="40" height="{pa.y(0)-y0:.1f}" '
                 f'fill="{col}" opacity="0.72"/>')
        L.append(f'<text class="lab" x="{pa.x(0.5+i):.1f}" y="{min(y0, pa.y(0))-6:.1f}" text-anchor="middle" '
                 f'fill="{col}">{v:.2f}</text>')
        L.append(f'<text class="lab" x="{pa.x(0.5+i):.1f}" y="{pa.y(0)+16:.1f}" '
                 f'text-anchor="middle">{label[s]}</text>')

    pb = Panel(440, 66, 210, 286, (0, 5), (0, 1.8))
    L += pb.frame([(0.5 + i, "") for i in range(4)],
                  [(0, "0"), (0.6, "0.6"), (1.2, "1.2"), (1.8, "1.8")],
                  "", "新最大介数 / 原断口")
    L.append(pb.title("② 新断口有多大", INK))
    for i, s in enumerate(order):
        rs = [float(r["bc1_over_before"]) for r in rows if r["strategy"] == s and r["bc1_over_before"] != ""]
        v = st.median(rs)
        x0 = pb.x(0.5 + i) - 16
        y0 = pb.y(v)
        col = RED if s == "hub" else BLUE
        L.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="32" height="{pb.y(0)-y0:.1f}" '
                 f'fill="{col}" opacity="0.72"/>')
        L.append(f'<text class="lab" x="{pb.x(0.5+i):.1f}" y="{y0-6:.1f}" text-anchor="middle" '
                 f'fill="{col}">{v:.2f}</text>')
    L.append('<text class="lab" x="96" y="424" fill="#666">'
             '12 个种子；先拆介数最大的桥，再只加一条边。左：λ₂ 恢复到断前的比例（1.00 = 完全恢复）。</text>')
    L.append('<text class="lab" x="96" y="446" fill="#666">'
             '右：接完以后新的最大介数，是原断口的几倍；枢纽直连 12 次里 12 次自己成了新断口。</text>')
    save("fig23_1.svg", L)


def main() -> int:
    fig21_1(load("collapse.csv"))
    fig22_1(load("cascade.csv"))
    fig23_1(None)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
