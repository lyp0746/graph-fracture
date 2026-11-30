#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""卷首与附录的四张图：图 R.1／R.2、图 B.1／B.2。

数据：`data/derived/pi_sessions.csv`、`pi_calls.csv`（本机账），口径与正文同。
输出：`source/figR_1.svg`、`figR_2.svg`、`figB_1.svg`、`figB_2.svg`。
用法：python analysis/make_fig_appendix.py
"""
from __future__ import annotations

import csv
import math
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "..", "data", "derived")

from make_fig_p6 import BLUE, RED, INK, STYLE, P, frame, head, save  # noqa: E402


def load(n):
    with open(os.path.join(D, n), encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def figR_1():
    """两书对偶：同一张图，两个问法。"""
    L = head(760, 430, "图 R.1　两书对偶：一张图，两个问法")
    # 中间一条竖轴（同一张图）
    cx, top, bot = 380, 86, 360
    L.append(f'<line x1="{cx}" y1="{top}" x2="{cx}" y2="{bot}" stroke="#bbb" stroke-width="1.2"/>')
    L.append(f'<text class="sp" x="{cx}" y="{top - 12}" text-anchor="middle" fill="#666">同一张图</text>')
    # 左：看见
    L.append(f'<rect x="60" y="{top}" width="240" height="{bot - top}" fill="#f7f9fb" stroke="#dde6ee"/>')
    L.append(f'<text class="ttl" x="80" y="{top + 28}" fill="{BLUE}">另一侧：看见</text>')
    for i, s in enumerate(["选码 q：切几块、按什么切",
                           "代价：失真 D 与记号成本 R",
                           "参数：预算 T、疲劳 λ、中心 μ",
                           "极限：率—失真，内点解 v*"]):
        L.append(f'<text class="sp" x="80" y="{top + 56 + i * 24}" fill="#333">{s}</text>')
    # 右：临界
    L.append(f'<rect x="460" y="{top}" width="240" height="{bot - top}" fill="#fdf7f5" stroke="#f0ddd6"/>')
    L.append(f'<text class="ttl" x="480" y="{top + 28}" fill="{RED}">《裂图》：临界</text>')
    for i, s in enumerate(["切开与补上：拆边、加边、加宽",
                           "代价：Vol 与 Cap 的失配（L）",
                           "参数：容量 c、谱隙 λ₂、介数",
                           "极限：逾渗，角点解 k ≤ 2√c"]):
        L.append(f'<text class="sp" x="480" y="{top + 56 + i * 24}" fill="#333">{s}</text>')
    # 中间的箭头
    for y in (top + 90, top + 150):
        L.append(f'<path d="M300,{y} L460,{y}" stroke="#999" stroke-width="1" stroke-dasharray="4 3" marker-end="url(#a)"/>')
    L.append('<defs><marker id="a" markerWidth="7" markerHeight="7" refX="5" refY="3" orient="auto">'
             '<path d="M0,0 L6,3 L0,6 z" fill="#999"/></marker></defs>')
    L.append(f'<text class="lab" x="{cx}" y="{top + 118}" text-anchor="middle" fill="#777">同一批接缝</text>')
    L.append(f'<text class="lab" x="{cx}" y="{top + 176}" text-anchor="middle" fill="#777">一个问"划在哪"，一个问"缝怎么裂"</text>')
    L.append('<text class="sp" x="60" y="392" fill="#666">两处不可代入：内点解（v*）与角点解（k_eq）；连续失真（D）与无量纲负载（L）。</text>')
    save("figR_1.svg", L)


def figR_2():
    """三十九章体量与八部分。"""
    rows = {r["chapter"]: int(r["han"]) for r in load("index_chapters.csv")}
    parts = [("一", range(1, 4), "#1f618d"), ("二", range(4, 9), "#2874a6"),
             ("三", range(9, 13), "#5499c7"), ("四", range(13, 18), "#7fb3d5"),
             ("五", range(18, 24), "#b03a2e"), ("六", range(24, 31), "#cd6155"),
             ("七", range(31, 37), "#a04000"), ("八", range(37, 40), "#6e2c00")]
    L = head(780, 420, "图 R.2　三十九章的体量：八部分，无短章")
    p = P(70, 70, 640, 270, (0, 40), (0, 10500))
    L += frame(p, [], [(0, "0"), (2500, "2.5k"), (5000, "5k"), (7500, "7.5k"), (10000, "10k")], "章", "汉字")
    # 5000 字底线
    L.append(f'<line x1="{p.x(0):.1f}" y1="{p.y(5000):.1f}" x2="{p.x(40):.1f}" y2="{p.y(5000):.1f}" stroke="{RED}" stroke-dasharray="5 4" stroke-width="1.2"/>')
    L.append(f'<text class="sp" x="{p.x(40) - 4:.1f}" y="{p.y(5000) - 7:.1f}" text-anchor="end" fill="{RED}">5,000 字底线</text>')
    for name, rng, col in parts:
        for n in rng:
            v = rows[str(n)]
            x = p.x(n)
            L.append(f'<rect x="{x - 6:.1f}" y="{p.y(v):.1f}" width="12" height="{p.y(0) - p.y(v):.1f}" fill="{col}" opacity="0.85"/>')
    for n in range(1, 40, 4):
        L.append(f'<text class="sp" x="{p.x(n):.1f}" y="{p.y(0) + 15:.1f}" text-anchor="middle" fill="#888">{n}</text>')
    L.append('<text class="sp" x="70" y="392" fill="#666">八部分：27,086／31,203／20,138／25,312／30,214／35,220／31,497／15,222 汉字；最矮一章 5,000，最高 10,051。</text>')
    save("figR_2.svg", L)


def figB_1():
    """账本规模律：token ∝ N^1.891。"""
    S = load("pi_sessions.csv")
    pts = [(int(r["n_call"]), int(r["tok_total"])) for r in S]
    pts = [(n, t) for n, t in pts if n > 0 and t > 0]
    xs = [math.log10(n) for n, _ in pts]
    ys = [math.log10(t) for _, t in pts]
    import statistics as st
    mx, my = st.mean(xs), st.mean(ys)
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    a = my - b * mx
    L = head(720, 440, "图 B.1　账本的规模律：token 按调用数的 1.89 次方长")
    p = P(78, 70, 470, 280, (1.0, 3.1), (4.0, 9.0))
    L += frame(p, [(1.0, "10"), (2.0, "100"), (3.0, "1,000")],
               [(4, "10⁴"), (5, "10⁵"), (6, "10⁶"), (7, "10⁷"), (8, "10⁸"), (9, "10⁹")],
               "会话的调用数 N（对数）", "会话 token（对数）")
    for n, t in pts:
        L.append(f'<circle cx="{p.x(math.log10(n)):.1f}" cy="{p.y(math.log10(t)):.1f}" r="2.6" fill="{BLUE}" opacity="0.55"/>')
    x0, x1 = 1.0, 3.1
    L.append(f'<line x1="{p.x(x0):.1f}" y1="{p.y(a + b * x0):.1f}" x2="{p.x(x1):.1f}" y2="{p.y(a + b * x1):.1f}" stroke="{RED}" stroke-width="1.6"/>')
    L.append(f'<text class="sp" x="{p.x(2.1):.1f}" y="{p.y(a + b * 2.1) - 10:.1f}" fill="{RED}">斜率 {b:.2f}（R² 0.973）</text>')
    L.append('<text class="sp" x="78" y="404" fill="#666">68 个会话；横轴 16—1,053 次调用。平方律只在带宽内成立，两头不外推。</text>')
    save("figB_1.svg", L)


def figB_2():
    """钱是摊的，等待是聚的：两条累积曲线。"""
    C = load("pi_calls.csv")
    cost = sorted((float(r["cost_usd"] or 0) for r in C), reverse=True)
    tot = sum(cost)
    cum = []
    s = 0.0
    for i, c in enumerate(cost, 1):
        s += c
        if i % max(1, len(cost) // 60) == 0:
            cum.append((i / len(cost), s / tot))
    L = head(720, 430, "图 B.2　钱是摊的：前 10% 的调用只占 24% 的支出")
    p = P(78, 70, 470, 270, (0, 100), (0, 100))
    L += frame(p, [(0, "0"), (25, "25%"), (50, "50%"), (75, "75%"), (100, "100%")],
               [(0, "0"), (25, "25%"), (50, "50%"), (75, "75%"), (100, "100%")],
               "按支出排序的调用（累积份额）", "支出（累积份额）")
    L.append(f'<line x1="{p.x(0):.1f}" y1="{p.y(0):.1f}" x2="{p.x(100):.1f}" y2="{p.y(100):.1f}" stroke="#bbb" stroke-dasharray="4 3"/>')
    L.append('<path d="M' + " L".join(f"{p.x(x*100):.1f},{p.y(y*100):.1f}" for x, y in cum) + '" fill="none" stroke="%s" stroke-width="2.2"/>' % BLUE)
    L.append(f'<text class="sp" x="{p.x(10):.1f}" y="{p.y(24) - 8:.1f}" fill="{BLUE}">前 10% → 24.0%</text>')
    L.append(f'<text class="sp" x="{p.x(1):.1f}" y="{p.y(7.1) - 8:.1f}" fill="{BLUE}">前 1% → 7.1%</text>')
    # 右：三条集中度对照
    bx, bw = 590, 90
    bars = [("支出\n前 10%", 24.0), ("工具失败\n最差 6 会话", 23.2), ("断供\n最重 6 会话", 56.5)]
    for i, (lab, v) in enumerate(bars):
        y = 96 + i * 74
        L.append(f'<text class="sp" x="{bx - 8}" y="{y + 15}" text-anchor="end" fill="#555">{lab.split(chr(10))[0]}</text>')
        L.append(f'<text class="sp" x="{bx - 8}" y="{y + 30}" text-anchor="end" fill="#888">{lab.split(chr(10))[1]}</text>')
        L.append(f'<rect x="{bx}" y="{y}" width="{bw * v / 60:.1f}" height="22" fill="{"#b03a2e" if v > 40 else "#1f618d"}" opacity="0.8"/>')
        L.append(f'<text class="sp" x="{bx + bw * v / 60 + 6:.1f}" y="{y + 16}" fill="#333">{v:.1f}%</text>')
    L.append('<text class="sp" x="78" y="404" fill="#666">同一本账：支出按调用摊开，断供按会话聚团——三个分布，三种形状。</text>')
    save("figB_2.svg", L)


if __name__ == "__main__":
    figR_1()
    figR_2()
    figB_1()
    figB_2()
