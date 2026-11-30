#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""图 3.1：两种往来口径的负载增长（对数—对数）。

读 data/derived/isoperimetry.csv，取 B=4 那一列，把 N 与负载都归一化到 N=40，
画点与拟合线，标出斜率。输出 source/fig03_1.svg。
"""
from __future__ import annotations

import csv
import math
import os
from collections import defaultdict

OUT = r"D:\0_Article\graph-fracture\data\derived"
SVG = r"D:\0_Article\graph-fracture\source\fig03_1.svg"
W, H = 720, 460
PAD_L, PAD_R, PAD_T, PAD_B = 70, 40, 40, 60


def main() -> int:
    rows = list(csv.DictReader(open(os.path.join(OUT, "isoperimetry.csv"), encoding="utf-8-sig")))
    rows = [r for r in rows if r["B"] == "4"]
    agg = defaultdict(list)
    for r in rows:
        agg[(r["N"], "dense")].append(float(r["load_all_mean"]))
        agg[(r["N"], "sparse")].append(float(r["load_sparse_mean"]))

    Ns = sorted({int(r["N"]) for r in rows})
    x0, y0 = Ns[0], None

    series = {}
    for key in ("dense", "sparse"):
        pts = []
        for n in Ns:
            v = agg.get((str(n), key))
            if not v:
                continue
            m = sum(v) / len(v)
            if y0 is None:
                y0 = m
            pts.append((n, m))
        base = pts[0][1]
        series[key] = [((math.log10(n / Ns[0])), math.log10(m / base)) for n, m in pts]

    xs = [p[0] for s in series.values() for p in s]
    ys = [p[1] for s in series.values() for p in s]
    xmin, xmax = min(xs), max(xs)
    ymin, ymax = min(ys), max(ys)

    def sx(v):
        return PAD_L + (v - xmin) / (xmax - xmin) * (W - PAD_L - PAD_R)

    def sy(v):
        return H - PAD_B - (v - ymin) / (ymax - ymin) * (H - PAD_T - PAD_B)

    def slope(pts):
        n = len(pts)
        mx = sum(p[0] for p in pts) / n
        my = sum(p[1] for p in pts) / n
        sxx = sum((p[0] - mx) ** 2 for p in pts)
        sxy = sum((p[0] - mx) * (p[1] - my) for p in pts)
        return sxy / sxx if sxx else 0.0

    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
             '<rect width="100%" height="100%" fill="#fff"/>',
             '<style>text{font-family:"Noto Serif SC",serif;fill:#222}'
             '.ax{stroke:#888;stroke-width:1}.grid{stroke:#eee;stroke-width:1}'
             '.lab{font-size:13px}.ttl{font-size:15px;font-weight:600}</style>']

    for t in (0, 0.25, 0.5, 0.75, 1.0):
        yy = sy(ymin + t * (ymax - ymin))
        parts.append(f'<line class="grid" x1="{PAD_L}" y1="{yy:.1f}" x2="{W-PAD_R}" y2="{yy:.1f}"/>')
        parts.append(f'<text class="lab" x="{PAD_L-10}" y="{yy+4:.1f}" text-anchor="end">'
                     f'{ymin + t*(ymax-ymin):.2f}</text>')
    for t in (0, 0.25, 0.5, 0.75, 1.0):
        xx = sx(xmin + t * (xmax - xmin))
        parts.append(f'<text class="lab" x="{xx:.1f}" y="{H-PAD_B+20}" text-anchor="middle">'
                     f'{xmin + t*(xmax-xmin):.2f}</text>')

    parts.append(f'<line class="ax" x1="{PAD_L}" y1="{H-PAD_B}" x2="{W-PAD_R}" y2="{H-PAD_B}"/>')
    parts.append(f'<line class="ax" x1="{PAD_L}" y1="{PAD_T}" x2="{PAD_L}" y2="{H-PAD_B}"/>')
    parts.append(f'<text class="lab" x="{(PAD_L+W-PAD_R)/2}" y="{H-14}" text-anchor="middle">'
                 f'log₁₀(N / 40)</text>')
    parts.append(f'<text class="lab" transform="translate(20,{(PAD_T+H-PAD_B)/2}) rotate(-90)" '
                 f'text-anchor="middle">log₁₀(L / L₄₀)</text>')
    parts.append(f'<text class="ttl" x="{PAD_L}" y="24">图 3.1　两种往来口径的负载增长</text>')

    colors = {"dense": "#b03a2e", "sparse": "#1f618d"}
    names = {"dense": "人人对人人", "sparse": "每家三伙伴"}
    for key, pts in series.items():
        k = slope(pts)
        c = colors[key]
        x1, y1 = sx(pts[0][0]), sy(pts[0][1])
        x2, y2 = sx(pts[-1][0]), sy(pts[-1][1])
        parts.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
                     f'stroke="{c}" stroke-width="2" opacity="0.55"/>')
        for px, py in pts:
            parts.append(f'<circle cx="{sx(px):.1f}" cy="{sy(py):.1f}" r="4" fill="{c}"/>')
        ly = sy(pts[-1][1]) - 12 if key == "dense" else sy(pts[-1][1]) + 22
        parts.append(f'<text class="lab" x="{x2+8:.1f}" y="{ly:.1f}" fill="{c}">'
                     f'{names[key]}　斜率 {k:.2f}</text>')

    parts.append(f'<text class="lab" x="{PAD_L}" y="{H-PAD_B+42}" fill="#666">'
                 f'B = 4 条接缝；每个点三个种子的均值；斜率由归一化点最小二乘拟合。</text>')
    parts.append("</svg>")
    os.makedirs(os.path.dirname(SVG), exist_ok=True)
    open(SVG, "w", encoding="utf-8").write("\n".join(parts))
    print("斜率", {k: round(slope(v), 3) for k, v in series.items()})
    print("写出", SVG)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
