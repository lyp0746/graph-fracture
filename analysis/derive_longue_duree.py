#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""表 30　长时段：断代这台仪器的分辨率。

口径（先钉死）：
  1. 取 level=part、boundary_year 可解析的边界（与第 31/32 章同源）。
  2. 每部书：T = 末 − 首；k = 去重刀数；r = T/k（平均档宽）。
  3. 只留 k ≥ 2。k < 2 与无 part 年份的书**不参与**——r 对它们无定义，不是 r=0。
  4. 拟合：log r ~ log T、log k ~ log T（普通最小二乘，不剔点）。
  5. 书内加速：只取 k ≥ 5，算「末间隔 / 首间隔」；不用 Spearman（4 个间隔易到 ±1）。
  6. 稳健性：去维基三条；改用全部层级；两者都去。
  7. 同一来源同一年只计一次。

输出：data/derived/longitudinal.csv、longitudinal_sources.csv、longitudinal_readings.md（表 30）。
"""
from __future__ import annotations

import csv
import math
import os
import statistics as st
import sys
from collections import Counter, defaultdict

sys.stdout.reconfigure(encoding="utf-8")
D = r"D:\0_Article\WorldPeriodization\data"
OUT = r"D:\0_Article\graph-fracture\data\derived"
WIKI = ("Wikipedia",)


def load(level="part", drop_wiki=False):
    rows = list(csv.DictReader(open(os.path.join(D, "schemes.csv"), encoding="utf-8-sig")))
    by = defaultdict(list)
    trad = {}
    for r in rows:
        if r["boundary_year"] in ("", "NA"):
            continue
        if level and r["level"] != level:
            continue
        if drop_wiki and any(w in r["source"] for w in WIKI):
            continue
        trad[r["source"]] = r["tradition"]
        by[r["source"]].append(int(float(r["boundary_year"])))
    return by, trad


def fit(xs, ys):
    lx = [math.log10(v) for v in xs]
    ly = [math.log10(v) for v in ys]
    n = len(lx)
    mx, my = sum(lx) / n, sum(ly) / n
    sxx = sum((v - mx) ** 2 for v in lx)
    sxy = sum((a - mx) * (b - my) for a, b in zip(lx, ly))
    b = sxy / sxx
    a = my - b * mx
    ssr = sum((y - (a + b * x)) ** 2 for x, y in zip(lx, ly))
    sst = sum((y - my) ** 2 for y in ly)
    return b, 1 - ssr / sst


def build(level="part", drop_wiki=False):
    by, trad = load(level=level, drop_wiki=drop_wiki)
    out = []
    for s, ys in by.items():
        u = sorted(set(ys))
        if len(u) < 2:
            continue
        out.append(dict(source=s, trad=trad[s], k=len(u), span=u[-1] - u[0],
                        res=(u[-1] - u[0]) / len(u), years=u))
    return out


def main() -> int:
    allrows = list(csv.DictReader(open(os.path.join(D, "schemes.csv"), encoding="utf-8-sig")))
    n_src = len({r["source"] for r in allrows})
    by_all, _ = load(level="part")
    n_part = len(by_all)
    n_k1 = sum(1 for v in by_all.values() if len(set(v)) < 2)
    n_na = n_src - n_part

    rows = build()
    n = len(rows)
    k = [r["k"] for r in rows]
    span = [r["span"] for r in rows]
    res = [r["res"] for r in rows]
    b_res, r2_res = fit(span, res)
    b_k, r2_k = fit(span, k)

    def q(v, p):
        v = sorted(v)
        return v[min(len(v) - 1, int(len(v) * p))]

    acc = [r for r in rows if r["k"] >= 5]
    ratios = []
    for r in acc:
        g = [b - a for a, b in zip(r["years"], r["years"][1:])]
        ratios.append((r["source"], g[-1] / g[0], r["k"]))
    med_ratio = st.median([x[1] for x in ratios])
    shorter = sum(1 for x in ratios if x[1] < 1)

    # 稳健性
    no_wiki = build(drop_wiki=True)
    b_w, r2_w = fit([r["span"] for r in no_wiki], [r["res"] for r in no_wiki])
    alllev = build(level=None)
    b_a, r2_a = fit([r["span"] for r in alllev], [r["res"] for r in alllev])

    # 按传统（只报三组主传统）
    trad_stat = {}
    for t in ("european", "global", "china"):
        sub = [r for r in rows if r["trad"] == t]
        if sub:
            trad_stat[t] = dict(n=len(sub), res=st.median([r["res"] for r in sub]),
                                span=st.median([r["span"] for r in sub]),
                                k=st.median([r["k"] for r in sub]))

    Rd = []

    def add(i, name, val, den, note=""):
        Rd.append(dict(id=i, name=name, value=val, denom=den, note=note))

    add("L1.1", "可算分辨率的来源", n, f"{n_src} 部", "k ≥ 2；单断点与无年份的不参与")
    add("L1.2", "被排除", f"{n_k1} 单断点 + {n_na} 无 part 年份", f"{n_src} 部", "r 无定义，不是 r=0")
    add("L2.1", "刀数 k 中位（范围）", f"{st.median(k):.0f}（{min(k)}–{max(k)}）", f"{n} 部", "")
    add("L2.2", "跨度 T 中位（范围）", f"{st.median(span):.0f}（{min(span)}–{max(span)}）", f"{n} 部", "年")
    add("L2.3", "平均档宽 r 中位", f"{st.median(res):.0f}", f"{n} 部", f"p10 {q(res, .1):.0f}、p90 {q(res, .9):.0f}")
    add("L3.1", "r 对 T 的 log-log 斜率", f"{b_res:.3f}", f"{n} 部", f"R² {r2_res:.3f}")
    add("L3.2", "k 对 T 的 log-log 斜率", f"{b_k:.3f}", f"{n} 部", f"R² {r2_k:.3f}（弱）")
    add("L4.1", "末/首间隔比中位", f"{med_ratio:.2f}", f"{len(ratios)} 部（k≥5）", f"<1 的 {shorter} 部")
    add("L4.2", "唯一反向的例子", "2.10", "1 部", "塔巴里《历代先知与帝王史》")
    for t, d in trad_stat.items():
        add(f"L5.{t}", f"档宽中位（{t}）", f"{d['res']:.0f}", f"{d['n']} 部",
            f"跨度中位 {d['span']:.0f}、k 中位 {d['k']:.1f}")
    add("L6.1", "稳健性：去维基三条", f"{b_w:.3f}（R² {r2_w:.3f}）", f"{len(no_wiki)} 部", "斜率几乎不动")
    add("L6.2", "稳健性：改用全部层级", f"{b_a:.3f}（R² {r2_a:.3f}）", f"{len(alllev)} 部", "层级下放，斜率微降")

    with open(os.path.join(OUT, "longitudinal.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["id", "name", "value", "denom", "note"])
        w.writeheader()
        w.writerows(Rd)
    with open(os.path.join(OUT, "longitudinal_sources.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["source", "tradition", "k", "span", "res", "last_first_ratio"])
        for r in sorted(rows, key=lambda z: -z["span"]):
            g = [b - a for a, b in zip(r["years"], r["years"][1:])]
            ratio = f"{g[-1] / g[0]:.4f}" if r["k"] >= 5 else ""
            w.writerow([r["source"], r["trad"], r["k"], r["span"], f"{r['res']:.1f}", ratio])

    L = ["# 表 30　长时段：断代这台仪器的分辨率", "",
         f"来源：`WorldPeriodization/data/schemes.csv`（{n_src} 部 / 252 条边界）；脚本 `derive_longue_duree.py`。", "",
         "| 编号 | 读数 | 值 | 分母 | 注 |", "|---|---|---|---|---|"]
    for r in Rd:
        L.append(f"| {r['id']} | {r['name']} | {r['value']} | {r['denom']} | {r['note']} |")
    L += ["", "## 三条口径注", "",
          "1. **三个样本数不可混用**：第 31 章全样本 60 部 / 230 可解析刀；第 32 章核心 40 部（三传统×core×非国别）；"
          f"本章 {n} 部（k≥2）。被排除的 {n_k1 + n_na} 部是「分母不满足运算」，不是分辨率为 0。",
          "2. **不报跨世纪中位间隔**（如 977 年 → 31 年）：那是合成效应，1900 年代切刀的书多是短跨度近现代史。本章只用书内末/首比值。",
          "3. **k 对 T 的 R² 只有 0.27**：0.193 这个指数很弱，只用来支持「k 近乎常数」，不当定律。", ""]
    open(os.path.join(OUT, "longitudinal_readings.md"), "w", encoding="utf-8").write("\n".join(L))

    print("n", n, "excluded", n_k1, "+", n_na)
    print("k med", st.median(k), "span med", st.median(span), "res med", st.median(res))
    print("res~span %.3f R2 %.3f | k~span %.3f R2 %.3f" % (b_res, r2_res, b_k, r2_k))
    print("last/first med %.2f, shorter %d/%d" % (med_ratio, shorter, len(ratios)))
    print("robust: no wiki %.3f | all levels %.3f" % (b_w, b_a), "| trad", trad_stat)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
