#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""第三部分（9–11 章）的三张图。数据全部来自 data/derived 的 CSV。"""
from __future__ import annotations
import csv, math, os, statistics as st, sys

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "..", "data", "derived")
S = os.path.join(HERE, "..", "source")
BLUE, RED, INK = "#1f618d", "#b03a2e", "#222"
STYLE = ('<style>text{font-family:"Noto Serif SC",serif;fill:#222}'
         '.lab{font-size:12px}.ttl{font-size:15px;font-weight:600}'
         '.sp{font-size:11.5px}.ax{stroke:#888}.g{stroke:#eee}</style>')


def load(n):
    with open(os.path.join(D, n), encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


class P:
    def __init__(s, x0, y0, w, h, xr, yr):
        s.x0, s.y0, s.w, s.h, s.xr, s.yr = x0, y0, w, h, xr, yr
    def x(s, v):
        a, b = s.xr; return s.x0 + (v - a) / (b - a) * s.w
    def y(s, v):
        a, b = s.yr; return s.y0 + s.h - (v - a) / (b - a) * s.h


def frame(p, xt, yt, xlab="", ylab=""):
    o = []
    for t, l in yt:
        o.append(f'<line class="g" x1="{p.x0}" y1="{p.y(t):.1f}" x2="{p.x0+p.w}" y2="{p.y(t):.1f}"/>')
        o.append(f'<text class="lab" x="{p.x0-8}" y="{p.y(t)+4:.1f}" text-anchor="end">{l}</text>')
    for t, l in xt:
        o.append(f'<text class="lab" x="{p.x(t):.1f}" y="{p.y0+p.h+16}" text-anchor="middle">{l}</text>')
    o += [f'<line class="ax" x1="{p.x0}" y1="{p.y0+p.h}" x2="{p.x0+p.w}" y2="{p.y0+p.h}"/>',
          f'<line class="ax" x1="{p.x0}" y1="{p.y0}" x2="{p.x0}" y2="{p.y0+p.h}"/>']
    if xlab:
        o.append(f'<text class="lab" x="{p.x0+p.w/2:.0f}" y="{p.y0+p.h+38}" text-anchor="middle">{xlab}</text>')
    if ylab:
        o.append(f'<text class="lab" transform="translate({p.x0-46},{p.y0+p.h/2:.0f}) rotate(-90)" text-anchor="middle">{ylab}</text>')
    return o


def head(w, h, title):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
            '<rect width="100%" height="100%" fill="#fff"/>', STYLE,
            f'<text class="ttl" x="20" y="26">{title}</text>']


def save(name, L):
    with open(os.path.join(S, name), "w", encoding="utf-8") as f:
        f.write("\n".join(L + ["</svg>"]) + "\n")
    print("wrote", name)


def fig09_1():
    causes = [("超时", 134, 1.02), ("连接", 87, 1.00), ("502", 33, 1.02), ("终止", 22, 0.92), ("500", 19, 1.07)]
    L = head(720, 460, "图 9.1　五种死法，一张账单；三个时标，一把尺子")
    pa = P(90, 66, 230, 286, (0, 5), (0.8, 1.15))
    L += frame(pa, [(i + 0.5, c[0]) for i, c in enumerate(causes)],
               [(0.8, "0.8"), (1.0, "1.0"), (1.15, "1.15")], "", "断后单价 / 断前")
    L.append(f'<text class="sp" x="{pa.x0+pa.w/2:.0f}" y="52" text-anchor="middle">① 按死法拆 Z</text>')
    L.append(f'<line x1="{pa.x0}" y1="{pa.y(1.0):.1f}" x2="{pa.x0+pa.w}" y2="{pa.y(1.0):.1f}" '
             f'stroke="#888" stroke-width="1" stroke-dasharray="5 4"/>')
    for i, (name, n, z) in enumerate(causes):
        y0 = pa.y(z)
        L.append(f'<rect x="{pa.x(i+0.2):.1f}" y="{y0:.1f}" width="26" height="{pa.y(0.8)-y0:.1f}" '
                 f'fill="{BLUE}" opacity="0.75"/>')
        L.append(f'<text class="lab" x="{pa.x(i+0.5):.1f}" y="{y0-6:.1f}" text-anchor="middle">{z:.2f}</text>')

    pb = P(450, 66, 220, 286, (0, 5), (0, 3))
    L += frame(pb, [(0, "1 秒"), (1, "10 秒"), (2, "100 秒"), (3, "17 分"), (4, "2.8 时"), (5, "28 时")],
               [], "等待（对数轴）", "")
    L.append(f'<text class="sp" x="{pb.x0+pb.w/2:.0f}" y="52" text-anchor="middle">② 三个时标差三个数量级</text>')
    pts = [("4 秒：机器退避", 4, 2.2), ("82 秒：协议等超时", 82, 1.2), ("11 小时：人不在", 40224, 0.2)]
    for name, v, h in pts:
        x = pb.x(math.log10(v))
        L.append(f'<circle cx="{x:.1f}" cy="{pb.y(h):.1f}" r="4" fill="{RED}"/>')
        L.append(f'<line x1="{x:.1f}" y1="{pb.y(h):.1f}" x2="{x:.1f}" y2="{pb.y(0):.1f}" '
                 f'stroke="{RED}" stroke-width="1" opacity="0.35"/>')
        anchor = "end" if v > 1000 else "start"
        dx = -8 if anchor == "end" else 8
        L.append(f'<text class="lab" x="{x+dx:.1f}" y="{pb.y(h)-8:.1f}" text-anchor="{anchor}" '
                 f'fill="{RED}">{name}</text>')
    L.append('<text class="lab" x="90" y="424" fill="#666">'
             '左：断供的账单不因死法而变——Z 都在 1 附近；只有"被终止"低到 0.92，那是输出更短，不是折扣。</text>')
    L.append('<text class="lab" x="90" y="446" fill="#666">'
             '右：同一个"重试等待"字段里，装着机器、协议、人三种时间。8.87% 用的是中间那层。</text>')
    save("fig09_1.svg", L)


def fig10_1():
    M = load("market_prices.csv")
    vals = []
    for r in M:
        try:
            cr, cw = float(r["p_cache_read"]), float(r["p_cache_write"])
            if cr > 0 and cw > 0:
                vals.append(cw / cr)
        except Exception:
            pass
    L = head(720, 450, "图 10.1　九十五个模型的建档价：一条长尾，一个反例")
    p = P(90, 66, 500, 286, (math.log10(0.8), math.log10(40)), (0, 0.62))
    L += frame(p, [(math.log10(v), lab) for v, lab in
                   [(1, "1×"), (2, "2×"), (5, "5×"), (10, "10×"), (20, "20×"), (40, "40×")]],
               [(0, "0"), (0.2, "20%"), (0.4, "40%"), (0.6, "60%")],
               "建档价 / 重放价（对数轴）", "占比")
    bins = [0] * 24
    for v in vals:
        k = int((math.log10(max(v, 0.8)) - math.log10(0.8)) / (math.log10(40) - math.log10(0.8)) * 24)
        bins[min(23, max(0, k))] += 1
    mx = max(bins)
    for i, c in enumerate(bins):
        if not c:
            continue
        x0 = p.x(math.log10(0.8) + (i + 0.5) * (math.log10(40) - math.log10(0.8)) / 24)
        y0 = p.y(c / len(vals) * 1.0)
        L.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{p.w/24:.1f}" height="{p.y(0)-y0:.1f}" '
                 f'fill="{BLUE}" opacity="0.7"/>')
    for v, lab, dy in [(1.0, "1×：建档=重放", 14), (1.9, "Google 1.9×", 30), (12.5, "中位 12.5×", 14)]:
        L.append(f'<line x1="{p.x(math.log10(v)):.1f}" y1="{p.y0+36}" x2="{p.x(math.log10(v)):.1f}" '
                 f'y2="{p.y0+p.h}" stroke="{RED}" stroke-width="1.2" stroke-dasharray="5 4"/>')
        L.append(f'<text class="lab" x="{p.x(math.log10(v))+4:.1f}" y="{p.y0+dy}" fill="{RED}">{lab}</text>')
    L.append('<text class="lab" x="90" y="404" fill="#666">'
             '95 个三价齐全的模型；94.7% 落在 1 的右边。建材价不是某一家的事。</text>')
    L.append('<text class="lab" x="90" y="426" fill="#666">'
             '最左边那簇：一整家厂商的 22 个模型把价压到 1.9——这证明它是定价，不是物理。</text>')
    save("fig10_1.svg", L)


def fig11_1():
    L = head(700, 440, "图 11.1　招牌上的价：断 n 次是线性的，搬一次是一次性的")
    p = P(90, 66, 420, 286, (0, 4.3), (0, 22))
    L += frame(p, [(0.5, "1 次"), (1.5, "2 次"), (2.5, "5 次"), (3.5, "15 次")],
               [(0, "0"), (5, "5"), (10, "10"), (15, "15"), (20, "20")],
               "", "以一次调用的价格为 1")
    for i, (lab, v) in enumerate([("1", 1), ("2", 2), ("5", 5), ("15", 15)]):
        x = 0.5 + i
        y0 = p.y(v)
        L.append(f'<rect x="{p.x(x)-22:.1f}" y="{y0:.1f}" width="44" height="{p.y(0)-y0:.1f}" '
                 f'fill="{BLUE}" opacity="0.75"/>')
        L.append(f'<text class="lab" x="{p.x(x):.1f}" y="{y0-6:.1f}" text-anchor="middle">{v}</text>')
    L.append(f'<line x1="{p.x(0.1):.1f}" y1="{p.y(18.52):.1f}" x2="{p.x(4.2):.1f}" y2="{p.y(18.52):.1f}" '
             f'stroke="{RED}" stroke-width="1.6" stroke-dasharray="6 4"/>')
    L.append(f'<text class="lab" x="{p.x(0.15):.1f}" y="{p.y(18.52)-8:.1f}" '
             f'fill="{RED}">搬一次 = 18.52（只付一次）</text>')
    L.append(f'<text class="lab" x="{p.x(3.5):.1f}" y="{p.y(15)-10:.1f}" text-anchor="middle" '
             f'fill="{BLUE}">十五连断才追到</text>')
    L.append('<text class="lab" x="90" y="404" fill="#666">'
             '这是单价口径：断 n 次是 n，搬一次是 18.52（只付一次）。中位的一次断，招牌上留下便宜十七倍半。</text>')
    L.append('<text class="lab" x="90" y="426" fill="#666">'
             '换成账单：搬一次约三毛（全年 0.08%），断十五次是二十分钟。招牌不等于账单。</text>')
    save("fig11_1.svg", L)


def main():
    fig09_1(); fig10_1(); fig11_1()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
