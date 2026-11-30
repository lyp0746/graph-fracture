#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""图 7.1　失灵的分类账与重试等待的双峰。数据：pi_events.csv、pi_retry.csv。"""
from __future__ import annotations
import csv, math, os, statistics as st
from collections import Counter
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from derive_hands import classify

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
        o.append(f'<text class="lab" transform="translate({p.x0-46},{p.y0+p.h/2:.0f}) rotate(-90)" '
                 f'text-anchor="middle">{ylab}</text>')
    return o


def main() -> int:
    E = load("pi_events.csv")
    T = [r for r in E if r["kind"] == "tool"]
    c = Counter(classify(r["detail"]) for r in T)
    items = c.most_common()
    R = load("pi_retry.csv")
    waits = [float(r["wait_s"]) for r in R if r["wait_s"] not in ("", "None")]

    L = [f'<svg xmlns="http://www.w3.org/2000/svg" width="720" height="470" viewBox="0 0 720 470">',
         '<rect width="100%" height="100%" fill="#fff"/>', STYLE,
         '<text class="ttl" x="20" y="26">图 7.1　失灵的分类账，与重试等待的双峰</text>']
    pa = P(110, 66, 230, 286, (0, 7), (0, 0.34))
    L += frame(pa, [], [(0, "0"), (0.1, "10%"), (0.2, "20%"), (0.3, "30%")], "", "占全部事件")
    L.append(f'<text class="sp" x="{pa.x0+pa.w/2:.0f}" y="52" text-anchor="middle">① 1,450 条事件长什么样</text>')
    for i, (k, v) in enumerate(items[:7]):
        share = v / len(T)
        y0 = pa.y(share)
        L.append(f'<rect x="{pa.x(i+0.15):.1f}" y="{y0:.1f}" width="26" '
                 f'height="{pa.y(0)-y0:.1f}" fill="{BLUE}" opacity="0.75"/>')
        L.append(f'<text class="lab" x="{pa.x(i+0.5):.1f}" y="{y0-5:.1f}" text-anchor="middle">'
                 f'{100*share:.0f}%</text>')
        short = {"其它": "未归类", "脚本报错": "脚本错", "环境警告（WSL 代理）": "环境",
                 "路径不存在": "路径", "非零退出": "退出码", "编辑没对上": "编辑",
                 "脚本输出（被记成事件）": "输出"}.get(k, k[:5])
        dy = 16 if i % 2 == 0 else 30
        L.append(f'<text class="lab" x="{pa.x(i+0.5):.1f}" y="{pa.y(0)+dy:.1f}" text-anchor="middle" '
                 f'font-size="10">{short}</text>')

    pb = P(470, 66, 200, 286, (0, 5), (0, 1.0))
    bins = [0] * 25
    for w in waits:
        k = min(24, max(0, int(5 * math.log10(max(w, 1.0)))))
        bins[k] += 1
    mx = max(bins)
    L += frame(pb, [(0, "1s"), (1, "10s"), (2, "100s"), (3, "17m"), (4, "2.8h"), (5, "28h")],
               [(0, "0"), (0.5, str(mx // 2)), (1.0, str(mx))], "重试等待（对数轴）", "次数")
    L.append(f'<text class="sp" x="{pb.x0+pb.w/2:.0f}" y="52" text-anchor="middle">② 146 次重试，等待多久</text>')
    for i, v in enumerate(bins):
        if v == 0:
            continue
        x0 = pb.x(i / 5)
        y0 = pb.y(v / mx)
        L.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{pb.w/25:.1f}" '
                 f'height="{pb.y(0)-y0:.1f}" fill="{RED}" opacity="0.7"/>')
    L.append(f'<text class="lab" x="{pb.x(0.75):.0f}" y="{pb.y(0.90):.1f}" fill="{RED}">4 秒：机器的退避</text>')
    L.append(f'<text class="lab" x="{pb.x(3.4):.0f}" y="{pb.y(0.62):.1f}" fill="{RED}">十一小时：人不在</text>')
    L.append('<text class="lab" x="90" y="424" fill="#666">'
             '左：逾六成"事件"不是命令失败——环境警告、正常输出被记成事件、以及未归类的混合输出。</text>')
    L.append('<text class="lab" x="90" y="446" fill="#666">'
             '右：同一字段里装着两种时间；中位 4 秒描述机器，均值 333 秒被那个十一小时的离场拖走。</text>')
    L.append("</svg>")
    with open(os.path.join(S, "fig07_1.svg"), "w", encoding="utf-8") as f:
        f.write("\n".join(L))
    print("wrote fig07_1.svg")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
