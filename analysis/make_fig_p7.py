#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""第七部分：第 32 章的一张图。数据：periodization_sources.csv、periodization.csv。"""
from __future__ import annotations
import csv
import os
import sys
from collections import Counter

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "..", "data", "derived")
S = os.path.join(HERE, "..", "source")
from make_fig_p6 import BLUE, RED, STYLE, head, save  # noqa: E402


def load(n):
    with open(os.path.join(D, n), encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def fig32_1():
    L = head(780, 470, "图 32.1　四十部书，三十二套切线，四套在重复")
    rows = load("periodization_sources.csv")
    cnt = Counter(r["template_id"] for r in rows)
    tpl = {}
    for r in rows:
        t = tpl.setdefault(r["template_id"], dict(n=0, years=[int(y) for y in r["years"].split("|")]))
        t["n"] += 1
    order = sorted(tpl, key=lambda k: (-cnt[k], min(tpl[k]["years"]), k))
    x0, x1, y0, rh = 104, 546, 76, 8.6
    lo, hi = 400, 2000

    def X(v):
        return x0 + (v - lo) / (hi - lo) * (x1 - x0)

    for gy, lab in ((1500, "1500"), (1914, "1914")):
        L.append(f'<line x1="{X(gy):.1f}" y1="{y0 - 4}" x2="{X(gy):.1f}" y2="{y0 + len(order) * rh + 2}" stroke="#dcdcdc" stroke-dasharray="3 3"/>')
        L.append(f'<text class="sp" x="{X(gy):.1f}" y="{y0 - 12}" text-anchor="middle" fill="#999">{lab}</text>')
    ax = y0 + len(order) * rh + 2
    L.append(f'<line x1="{x0}" y1="{ax}" x2="{x1}" y2="{ax}" stroke="#aaa"/>')
    for gv in (400, 800, 1200, 1600, 2000):
        L.append(f'<text class="sp" x="{X(gv):.1f}" y="{ax + 15}" text-anchor="middle" fill="#888">{gv}</text>')

    for i, k in enumerate(order):
        y = y0 + i * rh
        shared = cnt[k] > 1
        col = BLUE if shared else "#8d8d8d"
        rad = 3.1 if shared else 2.0
        for yy in tpl[k]["years"]:
            L.append(f'<circle cx="{X(yy):.1f}" cy="{y:.1f}" r="{rad}" fill="{col}"/>')


    n_shared = sum(1 for k in order if cnt[k] > 1)
    top, bot = y0, y0 + (n_shared - 1) * rh
    L.append(f'<line x1="{x0 - 10}" y1="{top:.1f}" x2="{x0 - 10}" y2="{bot:.1f}" stroke="{BLUE}" stroke-width="1.4"/>')
    L.append(f'<text class="sp" transform="translate({x0 - 18},{(top + bot) / 2:.1f}) rotate(-90)" text-anchor="middle" fill="{BLUE}">复用四套</text>')
    L.append(f'<text class="lab" x="{x0}" y="{y0 - 30}" fill="#666">三十二套顶层切线；每行一套，点是 part 级边界年；蓝＝被复用</text>')

    # 右：三个数各画各的，不拼成饼
    bx, bw = 636, 118
    L.append(f'<text class="lab" x="{bx - 8}" y="74" fill="#666">解释力（780 对）</text>')
    for lab, val, y, col in (("传统", 28.6, 92, BLUE), ("范围", 10.5, 120, BLUE), ("残差", 71.4, 152, "#c9c9c9")):
        L.append(f'<text class="lab" x="{bx - 8}" y="{y + 12}" text-anchor="end">{lab}</text>')
        L.append(f'<rect x="{bx}" y="{y:.0f}" width="{bw * val / 100:.1f}" height="15" fill="{col}"/>')
        L.append(f'<text class="sp" x="{bx + bw * val / 100 + 4:.1f}" y="{y + 12}" fill="#333">{val:.1f}%</text>')
    L.append(f'<text class="sp" x="{bx - 8}" y="196" fill="#666">三个数不构成一块饼。</text>')
    L.append(f'<text class="sp" x="{bx - 8}" y="214" fill="#666">残差是“传统”之后剩下的；</text>')
    L.append(f'<text class="sp" x="{bx - 8}" y="232" fill="#666">“范围”之后剩 89.5%。</text>')
    L.append(f'<text class="sp" x="{bx - 8}" y="258" fill="{RED}">p=0.0005，显著但不多。</text>')

    L.append('<text class="lab" x="24" y="398" fill="#666">左：40 部来源只用 32 套切线；蓝点为被 2—4 部共用的四套（×2、×3、×3、×4）。32 套展开共 124 条顶层切线。</text>')
    L.append('<text class="lab" x="24" y="422" fill="#666">右：传统解释 28.6%，范围 10.5%，其余是组内差异——同一“传统”里各家切得也不一样。</text>')
    L.append('<text class="lab" x="24" y="446" fill="#666">1500 与 1914 是仅有的两个穿透三组传统的门；1640 只在 9 部、1917 只在 10 部，都是中国教材。</text>')
    save("fig32_1.svg", L)


def fig33_1():
    import math

    L = head(780, 470, "图 33.1　跨度吃掉分辨率，书内却越写越密")
    rows = load("longitudinal_sources.csv")
    pts = [(float(r["span"]), float(r["res"])) for r in rows]
    lx = [math.log10(a) for a, _ in pts]
    ly = [math.log10(b) for _, b in pts]
    n = len(lx)
    mx, my = sum(lx) / n, sum(ly) / n
    sxx = sum((v - mx) ** 2 for v in lx)
    sxy = sum((a - mx) * (b - my) for a, b in zip(lx, ly))
    b = sxy / sxx
    a0 = my - b * mx

    px0, py0, pw, ph = 92, 80, 316, 268
    xlo, xhi = 1.35, 3.4
    ylo, yhi = 1.0, 2.65

    def X(v):
        return px0 + (math.log10(v) - xlo) / (xhi - xlo) * pw

    def Y(v):
        return py0 + ph - (math.log10(v) - ylo) / (yhi - ylo) * ph

    for gy in (10, 30, 100, 300):
        L.append(f'<line class="g" x1="{px0}" y1="{Y(gy):.1f}" x2="{px0 + pw}" y2="{Y(gy):.1f}"/>')
        L.append(f'<text class="lab" x="{px0 - 8}" y="{Y(gy) + 4:.1f}" text-anchor="end" fill="#888">{gy}</text>')
    for gx in (30, 100, 300, 1000, 2500):
        L.append(f'<line class="g" x1="{X(gx):.1f}" y1="{py0}" x2="{X(gx):.1f}" y2="{py0 + ph}"/>')
        L.append(f'<text class="lab" x="{X(gx):.1f}" y="{py0 + ph + 16}" text-anchor="middle" fill="#888">{gx}</text>')
    L.append(f'<line class="ax" x1="{px0}" y1="{py0 + ph}" x2="{px0 + pw}" y2="{py0 + ph}"/>')
    L.append(f'<line class="ax" x1="{px0}" y1="{py0}" x2="{px0}" y2="{py0 + ph}"/>')
    L.append(f'<text class="lab" x="{px0 + pw / 2:.0f}" y="{py0 + ph + 34}" text-anchor="middle">跨度 T（年，对数轴）</text>')
    L.append(f'<text class="lab" transform="translate({px0 - 46},{py0 + ph / 2:.0f}) rotate(-90)" text-anchor="middle">档宽 r = T/k（年，对数轴）</text>')
    L.append(f'<line x1="{X(28):.1f}" y1="{Y(10 ** (a0 + b * math.log10(28))):.1f}" x2="{X(2132):.1f}" y2="{Y(10 ** (a0 + b * math.log10(2132))):.1f}" stroke="{RED}" stroke-width="1.6" stroke-dasharray="6 4"/>')
    for x, y in pts:
        L.append(f'<circle cx="{X(x):.1f}" cy="{Y(y):.1f}" r="2.4" fill="{BLUE}" opacity="0.65"/>')
    L.append(f'<text class="sp" x="{X(60):.1f}" y="{Y(400):.1f}" fill="{RED}">斜率 0.807（R² 0.864）</text>')
    L.append(f'<text class="sp" x="{X(60):.1f}" y="{Y(300):.1f}" fill="#666">51 部；r 中位 183 年</text>')

    # 右：末/首比值
    rx0, rw = 520, 210
    rlo, rhi = math.log10(0.02), math.log10(3.2)

    def RX(v):
        return rx0 + (math.log10(v) - xlo) / (xhi - xlo) * rw

    def RY(v):
        return py0 + ph - (math.log10(v) - rlo) / (rhi - rlo) * ph

    for gv, lab in ((0.02, "0.02"), (0.1, "0.1"), (1, "1"), (3, "3")):
        L.append(f'<line class="g" x1="{rx0}" y1="{RY(gv):.1f}" x2="{rx0 + rw}" y2="{RY(gv):.1f}"/>')
        L.append(f'<text class="lab" x="{rx0 - 8}" y="{RY(gv) + 4:.1f}" text-anchor="end" fill="#888">{lab}</text>')
    L.append(f'<line x1="{rx0}" y1="{RY(1):.1f}" x2="{rx0 + rw}" y2="{RY(1):.1f}" stroke="#999" stroke-dasharray="5 4"/>')
    L.append(f'<line x1="{rx0}" y1="{RY(0.16):.1f}" x2="{rx0 + rw}" y2="{RY(0.16):.1f}" stroke="{BLUE}" stroke-dasharray="5 4"/>')
    L.append(f'<text class="sp" x="{rx0 + rw - 4}" y="{RY(1) - 6:.1f}" text-anchor="end" fill="#999">1.0：不加速</text>')
    L.append(f'<text class="sp" x="{rx0 + rw - 4}" y="{RY(0.16) - 6:.1f}" text-anchor="end" fill="{BLUE}">0.16：中位</text>')
    for r in rows:
        if not r["last_first_ratio"]:
            continue
        x = float(r["span"])
        y = float(r["last_first_ratio"])
        L.append(f'<circle cx="{RX(x):.1f}" cy="{RY(y):.1f}" r="2.8" fill="{RED}" opacity="0.75"/>')
        if y > 1:
            L.append(f'<text class="sp" x="{RX(x) - 6:.1f}" y="{RY(y) - 6:.1f}" text-anchor="end" fill="{RED}">塔巴里</text>')
    for gx in (30, 100, 300, 1000, 2500):
        L.append(f'<text class="lab" x="{RX(gx):.1f}" y="{py0 + ph + 16}" text-anchor="middle" fill="#888">{gx}</text>')
    L.append(f'<line class="ax" x1="{rx0}" y1="{py0 + ph}" x2="{rx0 + rw}" y2="{py0 + ph}"/>')
    L.append(f'<line class="ax" x1="{rx0}" y1="{py0}" x2="{rx0}" y2="{py0 + ph}"/>')
    L.append(f'<text class="lab" x="{rx0 + rw / 2:.0f}" y="{py0 + ph + 34}" text-anchor="middle">跨度 T（年，对数轴）</text>')
    L.append(f'<text class="lab" transform="translate({rx0 - 46},{py0 + ph / 2:.0f}) rotate(-90)" text-anchor="middle">末间隔 / 首间隔</text>')
    L.append(f'<text class="sp" x="{rx0}" y="{py0 - 8}" fill="#666">18 部（k≥5）：17 部 &lt; 1</text>')

    L.append('<text class="lab" x="24" y="418" fill="#666">左：跨度翻一倍，档宽只变差 1.75 倍——因为刀数几乎不随跨度涨（k ∝ T^0.19，R² 0.27）。长时段的书不增加刀，只把刀距拉长。</text>')
    L.append('<text class="lab" x="24" y="442" fill="#666">右：同一部书内部，末段比首段密约六倍（中位 0.16）。唯一反向的塔巴里（2.1），是一部不以近代为终点的编年。</text>')
    save("fig33_1.svg", L)


def fig34_1():
    L = head(780, 470, "图 34.1　词不共用，年也对不上：翻译的桥没有搭在词上")
    rows = load("translation.csv")
    pts = load("translation_points.csv")
    st = {}
    for r in rows:
        if r["id"].startswith("T2."):
            _, e, t = r["id"].split(".")
            st.setdefault(e, {})[t] = r
    order = ["medieval", "early_modern", "modern", "contemporary"]
    col = {"european": BLUE, "global": "#7f8c8d", "china": RED}
    off = {"european": -9, "global": 0, "china": 9}
    x0, x1 = 150, 500
    lo, hi = 400, 2000

    def X(v):
        return x0 + (v - lo) / (hi - lo) * (x1 - x0)

    for gy in (500, 1000, 1500, 1900):
        L.append(f'<line class="g" x1="{X(gy):.1f}" y1="84" x2="{X(gy):.1f}" y2="332"/>')
        L.append(f'<text class="lab" x="{X(gy):.1f}" y="350" text-anchor="middle" fill="#888">{gy}</text>')
    L.append(f'<line class="ax" x1="{x0}" y1="332" x2="{x1}" y2="332"/>')
    L.append(f'<text class="lab" x="{(x0 + x1) / 2:.0f}" y="372" text-anchor="middle">该词在各来源里起始的年份（点＝一部来源，横线＝中位）</text>')

    for i, e in enumerate(order):
        y = 100 + i * 58
        L.append(f'<text class="lab" x="130" y="{y + 4}" text-anchor="end">{e}</text>')
        for p_ in pts:
            if p_["era"] != e:
                continue
            t = p_["tradition"]
            L.append(f'<circle cx="{X(int(p_["start_year"])):.1f}" cy="{y + off[t]}" r="2.8" fill="{col[t]}" opacity="0.5"/>')
        for t, d in st.get(e, {}).items():
            med = float(d["value"])
            L.append(f'<line x1="{X(med) - 7:.1f}" y1="{y + off[t]:.0f}" x2="{X(med) + 7:.1f}" y2="{y + off[t]:.0f}" stroke="{col[t]}" stroke-width="3"/>')
            if t == "european":
                tx, ty, anc = X(med) - 9, y + off[t] - 5, "end"
            elif t == "global":
                tx, ty, anc = X(med) + 9, y + off[t] - 6, "start"
            else:
                tx, ty, anc = X(med) + 9, y + off[t] + 11, "start"
            L.append(f'<text class="sp" x="{tx:.1f}" y="{ty:.0f}" text-anchor="{anc}" fill="{col[t]}">{med:.0f}</text>')
    for i, (t, lab) in enumerate((("european", "欧洲中心"), ("global", "全球史"), ("china", "中国教材"))):
        L.append(f'<circle cx="{240 + i * 90}" cy="{404}" r="4" fill="{col[t]}"/>')
        L.append(f'<text class="sp" x="{248 + i * 90}" y="{408}" fill="#666">{lab}</text>')

    bx, bw = 560, 180
    L.append('<text class="lab" x="560" y="86" fill="#666">102 个时期名怎么分</text>')
    for i, (lab, v, c) in enumerate((("欧洲独有", 37, BLUE), ("全球独有", 35, "#7f8c8d"),
                                     ("中国独有", 18, RED), ("三传统共用", 12, "#333"))):
        y = 106 + i * 30
        L.append(f'<text class="lab" x="552" y="{y + 12}" text-anchor="end">{lab}</text>')
        L.append(f'<rect x="{bx}" y="{y}" width="{v * bw / 37:.1f}" height="16" fill="{c}" opacity="0.75"/>')
        L.append(f'<text class="sp" x="{bx + v * bw / 37 + 6:.1f}" y="{y + 12}" fill="#333">{v}</text>')
    L.append('<text class="sp" x="560" y="252" fill="#666">共用率 12/102 = 11.8%</text>')
    L.append('<text class="sp" x="560" y="270" fill="#666">其中纯事件名 6 个</text>')
    L.append('<text class="sp" x="560" y="296" fill="#666">类层上界：同刀对里</text>')
    L.append('<text class="sp" x="560" y="314" fill="#666">308/668（46.1%）用同一类名字</text>')

    L.append('<text class="lab" x="24" y="436" fill="#666">左：同一个词，三组起点。medieval 最大差 524 年（476 对 1000），modern 149 年，early_modern 47 年，contemporary 28 年。</text>')
    L.append('<text class="lab" x="24" y="458" fill="#666">右：能共用的词只有一成，其中一半是事件专名。翻译的桥在事件上；时代只能折算——损耗就是左图那些横线的距离。</text>')
    save("fig34_1.svg", L)


def fig35_1():
    L = head(780, 470, "图 35.1　新码在边上：史料与拓扑各给一次")
    # 左：era 桶构成（100% 归一）
    L.append('<text class="lab" x="24" y="86">边界落在哪个桶（长度归一为 100%）</text>')
    bars = [("三传统 43 部", 189, 0), ("边缘 11 部", 12, 29)]
    for i, (lab, a, b) in enumerate(bars):
        y = 120 + i * 66
        n = a + b
        wa, wb = 340 * a / n, 340 * b / n
        L.append(f'<text class="lab" x="24" y="{y + 15}">{lab}</text>')
        L.append(f'<rect x="170" y="{y}" width="{wa:.1f}" height="22" fill="{BLUE}" opacity="0.75"/>')
        if b:
            L.append(f'<rect x="{170 + wa:.1f}" y="{y}" width="{wb:.1f}" height="22" fill="{RED}" opacity="0.75"/>')
        L.append(f'<text class="sp" x="{170 + min(wa, 90) / 2:.1f}" y="{y + 15}" text-anchor="middle" fill="#fff">{a}</text>')
        if b:
            L.append(f'<text class="sp" x="{170 + wa + wb / 2:.1f}" y="{y + 15}" text-anchor="middle" fill="#fff">{b}（{100 * b / n:.1f}%）</text>')
    L.append(f'<line x1="170" y1="248" x2="510" y2="248" stroke="#ddd"/>')
    L.append('<text class="sp" x="170" y="268" fill="#666">蓝＝时代桶；红＝王朝/事件桶。两行共 230 条</text>')

    # 右：哑铃 + 两种接法

    L.append('<rect x="540" y="120" width="66" height="90" rx="6" fill="#eef3f7" stroke="#c9d6df"/>')
    L.append('<rect x="676" y="120" width="66" height="90" rx="6" fill="#eef3f7" stroke="#c9d6df"/>')
    for yy in (145, 165, 185):
        L.append(f'<line x1="606" y1="{yy}" x2="676" y2="{yy}" stroke="#9fb6c6" stroke-width="1.6"/>')
    L.append('<path d="M573,120 Q640,74 709,120" fill="none" stroke="' + RED + '" stroke-width="3"/>')
    L.append(f'<text class="sp" x="640" y="76" text-anchor="middle" fill="{RED}">hub：38.8%｜12/12</text>')
    L.append('<path d="M560,212 Q640,244 720,212" fill="none" stroke="' + BLUE + '" stroke-width="2" stroke-dasharray="6 4"/>')
    L.append(f'<text class="sp" x="640" y="264" text-anchor="middle" fill="{BLUE}">bypass：20.0%｜4/12</text>')
    L.append('<text class="sp" x="520" y="300" fill="#666">连两个度数最大的点，新边独吞近四成跨块往来，</text>')
    L.append('<text class="sp" x="520" y="318" fill="#666">12 次里 12 次自己成为最大介数。</text>')
    L.append('<text class="sp" x="520" y="342" fill="#666">连断口两端，份额两成，12 次里 4 次。</text>')

    L.append('<text class="lab" x="24" y="420" fill="#666">左：三传统 189 条边界，王朝/事件桶 0 条；边缘 41 条里 29 条（70.7%）用这两个桶。新码只在边缘被记下来。</text>')
    L.append('<text class="lab" x="24" y="444" fill="#666">右：中心的代偿把货吸到一条边上，边缘的代偿把它摊开——容量也一样：6 桥压到 3.08×封顶，摊成 54 桥 7.83×。</text>')
    save("fig35_1.svg", L)


def fig36_1():
    L = head(780, 470, "图 36.1　词的年份跨度：事件是点，过程是段，指示词是整条轴")
    rows = load("semantics_points.csv")
    col = {"event": RED, "process": BLUE, "era": "#7f8c8d"}
    zh = {"event": "事件", "process": "过程", "era": "时代"}
    x0, x1 = 210, 700
    lo, hi = 400, 2000

    def X(v):
        return x0 + (int(v) - lo) / (hi - lo) * (x1 - x0)

    L.append('<text class="lab" x="24" y="72" fill="#666">同一批 12 个共用词：它挂在哪些年份上（横＝跨度，点＝只有一个年份）</text>')
    for gy in (500, 1000, 1500, 1900):
        L.append(f'<line class="g" x1="{X(gy):.1f}" y1="84" x2="{X(gy):.1f}" y2="386"/>')
        L.append(f'<text class="lab" x="{X(gy):.1f}" y="404" text-anchor="middle" fill="#888">{gy}</text>')
    L.append(f'<line class="ax" x1="{x0}" y1="386" x2="{x1}" y2="386"/>')
    for i, r in enumerate(rows):
        y = 96 + i * 24
        c = col.get(r["type"], "#333")
        L.append(f'<text class="sp" x="196" y="{y + 4}" text-anchor="end">{r["word"]}</text>')
        if int(r["span"]) == 0:
            L.append(f'<circle cx="{X(r["lo"]):.1f}" cy="{y:.1f}" r="3.4" fill="{c}"/>')

        else:
            L.append(f'<line x1="{X(r["lo"]):.1f}" y1="{y}" x2="{X(r["hi"]):.1f}" y2="{y}" stroke="{c}" stroke-width="2.4"/>')
            L.append(f'<line x1="{X(r["lo"]):.1f}" y1="{y - 4}" x2="{X(r["lo"]):.1f}" y2="{y + 4}" stroke="{c}" stroke-width="2.4"/>')
            L.append(f'<line x1="{X(r["hi"]):.1f}" y1="{y - 4}" x2="{X(r["hi"]):.1f}" y2="{y + 4}" stroke="{c}" stroke-width="2.4"/>')
            L.append(f'<text class="sp" x="{X(r["hi"]) + 8:.1f}" y="{y + 4}" fill="{c}">{r["span"]} 年</text>')

    for i, (t, lab) in enumerate((("event", "事件（6 个，跨度中位 0）"), ("process", "过程（2 个，中位 102）"), ("era", "时代（4 个，中位 30）"))):
        L.append(f'<circle cx="{300 + i * 150}" cy="{428}" r="4" fill="{col[t]}"/>')
        L.append(f'<text class="sp" x="{310 + i * 150}" y="{432}" fill="#666">{lab}</text>')
    L.append('<text class="lab" x="24" y="456" fill="#666">事件词的年份是词的一部分；过程词的端点也是事件或整数；四个时代词里只有"当代"滑到千年，而它 8/11 已钉在 1945。</text>')
    save("fig36_1.svg", L)


def fig37_1():
    import math

    L = head(780, 470, "图 37.1　两处能测的缺口：次序不可交换，缩点换单位")
    rows = load("gaps_seeds.csv")
    pairs = [(float(r["lam_ab"]), float(r["lam_ba"])) for r in rows]
    px0, pw = 96, 300
    ylo, yhi = 0.0725, 0.0795

    def Y(v):
        return 350 - (v - ylo) / (yhi - ylo) * 250

    L.append('<text class="lab" x="24" y="86" fill="#666">12 个种子：先拆后补（实心）／先补后拆（空心）</text>')
    for gy in (0.073, 0.075, 0.077, 0.079):
        L.append(f'<line class="g" x1="{px0}" y1="{Y(gy):.1f}" x2="{px0 + pw}" y2="{Y(gy):.1f}"/>')
        L.append(f'<text class="lab" x="{px0 - 8}" y="{Y(gy) + 4:.1f}" text-anchor="end" fill="#888">{gy}</text>')
    for i, (ab, ba) in enumerate(pairs):
        x = px0 + 18 + i * 24
        L.append(f'<line x1="{x}" y1="{Y(ab):.1f}" x2="{x}" y2="{Y(ba):.1f}" stroke="#ccc"/>')
        L.append(f'<circle cx="{x}" cy="{Y(ab):.1f}" r="3.6" fill="{BLUE}"/>')
        L.append(f'<circle cx="{x}" cy="{Y(ba):.1f}" r="3.4" fill="none" stroke="{RED}" stroke-width="1.6"/>')
    L.append(f'<line class="ax" x1="{px0}" y1="350" x2="{px0 + pw}" y2="350"/>')
    L.append(f'<line class="ax" x1="{px0}" y1="100" x2="{px0}" y2="350"/>')
    L.append(f'<text class="lab" x="{px0 + pw / 2:.0f}" y="372" text-anchor="middle">种子（0—11）</text>')
    L.append(f'<text class="lab" transform="translate({px0 - 44},225) rotate(-90)" text-anchor="middle">λ₂</text>')
    L.append(f'<text class="sp" x="{px0 + pw - 4}" y="102" text-anchor="end" fill="{BLUE}">12/12 实心在上</text>')

    # 右：缩点三值（对数）
    bx, bw = 520, 210
    lo, hi = math.log10(0.05), math.log10(20)

    def BX(v):
        return bx + (math.log10(v) - lo) / (hi - lo) * bw

    L.append('<text class="lab" x="520" y="86" fill="#666">缩点：三个 λ₂，三种定义</text>')
    for gv, lab in ((0.0759, "0.076"), (1, "1"), (10, "10")):
        L.append(f'<line class="g" x1="{BX(gv):.1f}" y1="104" x2="{BX(gv):.1f}" y2="330"/>')
        L.append(f'<text class="lab" x="{BX(gv):.1f}" y="348" text-anchor="middle" fill="#888">{lab}</text>')
    bars = [("原图（240 点）", 0.0759, BLUE), ("缩点·去重数（2 点）", 2.0, "#7f8c8d"), ("缩点·保重数（2 点）", 12.0, RED)]
    for i, (lab, v, c) in enumerate(bars):
        y = 120 + i * 66
        L.append(f'<text class="lab" x="512" y="{y + 14}" text-anchor="end">{lab}</text>')
        L.append(f'<rect x="{bx}" y="{y}" width="{BX(v) - bx:.1f}" height="20" fill="{c}" opacity="0.75"/>')
        L.append(f'<text class="sp" x="{BX(v) + 6:.1f}" y="{y + 15}" fill="{c}">{v:g}</text>')
    L.append('<text class="sp" x="520" y="378" fill="#666">桥介数之和：14,400 → 1</text>')

    L.append('<text class="lab" x="24" y="420" fill="#666">左：两种次序没有一个种子得到同一张图；先补的那条边，12 次里 12 次被下一步拆掉——后一步把前一步撤销。</text>')
    L.append('<text class="lab" x="24" y="444" fill="#666">右：缩点后 λ₂ 从 0.076 变成 2 或 12，取决于你保不保留平行边的重数。三个数不是误差范围，是三种定义。</text>')
    save("fig37_1.svg", L)


def fig38_1():
    import math

    L = head(780, 470, "图 38.1　阈值是闭式，计数是近似；外部的 z 比两个预测都低")
    fr = load("fracture.csv")
    pts = [(float(r["K_pred"]), float(r["K"])) for r in fr if float(r["K"]) > 0]
    px0, py0, pw, ph = 96, 84, 290, 268
    lo, hi = math.log10(0.8), math.log10(64)

    def X(v):
        return px0 + (math.log10(v) - lo) / (hi - lo) * pw

    def Y(v):
        return py0 + ph - (math.log10(v) - lo) / (hi - lo) * ph

    for gv in (1, 4, 16, 64):
        L.append(f'<line class="g" x1="{X(gv):.1f}" y1="{py0}" x2="{X(gv):.1f}" y2="{py0 + ph}"/>')
        L.append(f'<line class="g" x1="{px0}" y1="{Y(gv):.1f}" x2="{px0 + pw}" y2="{Y(gv):.1f}"/>')
        L.append(f'<text class="lab" x="{X(gv):.1f}" y="{py0 + ph + 16}" text-anchor="middle" fill="#888">{gv}</text>')
        L.append(f'<text class="lab" x="{px0 - 8}" y="{Y(gv) + 4:.1f}" text-anchor="end" fill="#888">{gv}</text>')
    L.append(f'<line x1="{X(1):.1f}" y1="{Y(1):.1f}" x2="{X(64):.1f}" y2="{Y(64):.1f}" stroke="#999" stroke-dasharray="5 4"/>')
    for p_, k_ in pts:
        L.append(f'<circle cx="{X(p_):.1f}" cy="{Y(k_):.1f}" r="2.2" fill="{BLUE}" opacity="0.55"/>')
    L.append(f'<line class="ax" x1="{px0}" y1="{py0 + ph}" x2="{px0 + pw}" y2="{py0 + ph}"/>')
    L.append(f'<line class="ax" x1="{px0}" y1="{py0}" x2="{px0}" y2="{py0 + ph}"/>')
    L.append(f'<text class="lab" x="{px0 + pw / 2:.0f}" y="{py0 + ph + 36}" text-anchor="middle">预测 K_island = k / (2√c)（对数轴）</text>')
    L.append(f'<text class="lab" transform="translate({px0 - 48},{py0 + ph / 2:.0f}) rotate(-90)" text-anchor="middle">实测孤岛数 K_island（对数轴）</text>')
    L.append('<text class="sp" x="96" y="72" fill="#666">100 格：24 格恰好相等，中位差 1 个岛</text>')

    # 右：z 分布
    zs = sorted(float(r["z"]) for r in load("sar_z.csv"))
    rx0, rw = 500, 240
    def RX(i):
        return rx0 + i / (len(zs) - 1) * rw
    def RY(v):
        return 340 - v / 0.85 * 230
    for gv, lab, c in ((0.25, "0.25（周长）", "#999"), (0.5, "0.5（面积）", "#999"), (0.156, "0.156（中位）", RED)):
        L.append(f'<line x1="{rx0}" y1="{RY(gv):.1f}" x2="{rx0 + rw}" y2="{RY(gv):.1f}" stroke="{c}" stroke-dasharray="5 4"/>')
        L.append(f'<text class="sp" x="{rx0 + rw - 2}" y="{RY(gv) - 6:.1f}" text-anchor="end" fill="{c}">{lab}</text>')
    for i, z in enumerate(zs):
        L.append(f'<circle cx="{RX(i):.1f}" cy="{RY(z):.1f}" r="2.8" fill="{BLUE}" opacity="0.7"/>')
    L.append(f'<line class="ax" x1="{rx0}" y1="340" x2="{rx0 + rw}" y2="340"/>')
    L.append(f'<text class="lab" x="{rx0 + rw / 2:.0f}" y="362" text-anchor="middle">30 个数据集（按 z 排序）</text>')
    for gv in (0, 0.25, 0.5, 0.75):
        L.append(f'<text class="lab" x="{rx0 - 8}" y="{RY(gv) + 4:.1f}" text-anchor="end" fill="#888">{gv}</text>')
    L.append(f'<text class="lab" transform="translate({rx0 - 44},228) rotate(-90)" text-anchor="middle">物种-面积指数 z</text>')
    L.append('<text class="sp" x="500" y="86" fill="#666">表 15：中位 0.156，落在 0.25 以下</text>')

    L.append('<text class="lab" x="24" y="420" fill="#666">左：k_max = 2√c 是闭式，但"孤岛数"只是近似——c=4、k=80 那一格，实测 32，预测 20。</text>')
    L.append('<text class="lab" x="24" y="444" fill="#666">右：本书的容量机制预言 z=0.5（按面积）或 0.25（按周长）；30 个数据集的中位 0.156，比两个都低。</text>')
    save("fig38_1.svg", L)


def main():
    fig32_1()
    fig33_1()
    fig34_1()
    fig35_1()
    fig36_1()
    fig37_1()
    fig38_1()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
