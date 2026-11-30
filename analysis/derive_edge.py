#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""表 32　边缘：新码在哪一层先出现。

三层证据，各算各的：
  史料层  三传统 vs 边缘传统：era 桶的构成（时代桶 vs 王朝/事件桶）。
  拓扑层  重连策略（hub / bypass）的新边份额与"自己成为最大介数"的次数；容量的三种铺法。
  生物层  表 6（C 级同构），只引用、不重算。

输出：data/derived/edge.csv、edge_readings.md（表 32）。
"""
from __future__ import annotations

import csv
import os
import statistics as st
import sys
from collections import Counter, defaultdict

sys.stdout.reconfigure(encoding="utf-8")
D = r"D:\0_Article\WorldPeriodization\data"
G = r"D:\0_Article\graph-fracture\data\derived"
OUT = G
TRADS = ("european", "global", "china")
ERA = {"dynastic", "event"}


def load(path):
    with open(path, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def main() -> int:
    R = [r for r in load(os.path.join(D, "schemes.csv")) if r["boundary_year"] not in ("", "NA")]
    src = {r["source"]: r["tradition"] for r in R}
    core = {s for s, t in src.items() if t in TRADS}
    edge = {s for s, t in src.items() if t not in TRADS}

    def era_stat(ss):
        rows = [r for r in R if r["source"] in ss]
        c = Counter(r["era"] for r in rows)
        n = sum(c.values())
        w = sum(c[k] for k in ERA)
        part = defaultdict(set)
        for r in rows:
            if r["level"] == "part":
                part[r["source"]].add(int(float(r["boundary_year"])))
        ks = [len(v) for v in part.values() if len(v) >= 2]
        sp = [max(v) - min(v) for v in part.values() if len(v) >= 2]
        return dict(n_src=len(ss), rows=n, dyn=w, share=100 * w / n if n else 0,
                    k=st.median(ks) if ks else None, span=st.median(sp) if sp else None,
                    buckets=dict(c))

    C, E = era_stat(core), era_stat(edge)
    edge_nowiki = {s for s in edge if "Wikipedia" not in s}
    EN = era_stat(edge_nowiki)

    rec = load(os.path.join(G, "reconnect.csv"))
    strat = {}
    for s in ("hub", "bypass", "random"):
        sub = [r for r in rec if r["strategy"] == s and r["break_mode"] == "max"]
        strat[s] = dict(n=len(sub),
                        share=100 * st.median([float(r["new_edge_share"]) for r in sub]),
                        top=sum(1 for r in sub if r["new_edge_is_top"] == "1"))

    conc = load(os.path.join(G, "concentrated.csv"))
    by = defaultdict(list)
    for r in conc:
        by[int(r["seam"])].append(float(r["lam2"]))

    Rd = []

    def add(i, name, val, den, note=""):
        Rd.append(dict(id=i, name=name, value=val, denom=den, note=note))

    add("F1.1", "三传统：王朝/事件桶的边界", f"{C['dyn']}（{C['share']:.1f}%）", f"{C['rows']} 条",
        f"{C['n_src']} 部；其余为时代桶")
    add("F1.2", "边缘传统：王朝/事件桶的边界", f"{E['dyn']}（{E['share']:.1f}%）", f"{E['rows']} 条",
        f"{E['n_src']} 部；{', '.join(f'{k} {v}' for k, v in sorted(E['buckets'].items()))}")
    add("F1.2b", "边缘（去维基三条）", f"{EN['dyn']}（{EN['share']:.1f}%）", f"{EN['rows']} 条", f"{EN['n_src']} 部")
    add("F1.3", "边缘：k 中位 / 跨度中位", f"{E['k']:.0f} / {E['span']:.0f}", f"{E['n_src']} 部", "年")
    add("F1.4", "三传统：k 中位 / 跨度中位", f"{C['k']:.0f} / {C['span']:.0f}", f"{C['n_src']} 部", "年")
    add("F2.1", "hub 重连：新边份额 / 成最大介数", f"{strat['hub']['share']:.1f}% / {strat['hub']['top']}/{strat['hub']['n']}",
        f"{strat['hub']['n']} 种子", "中心化代偿")
    add("F2.2", "bypass 重连：新边份额 / 成最大介数", f"{strat['bypass']['share']:.1f}% / {strat['bypass']['top']}/{strat['bypass']['n']}",
        f"{strat['bypass']['n']} 种子", "边缘化代偿")
    add("F3.1", "容量铺法：54 桥 / 6 桥 / 6 桥无穷宽", "7.83 / 3.08 / 4.14", "54 单位容量", "对 A 臂的 λ₂ 倍数")

    with open(os.path.join(OUT, "edge.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["id", "name", "value", "denom", "note"])
        w.writeheader()
        w.writerows(Rd)

    L = ["# 表 32　边缘：新码在哪一层先出现", "",
         "| 编号 | 读数 | 值 | 分母 | 注 |", "|---|---|---|---|---|"]
    for r in Rd:
        L.append(f"| {r['id']} | {r['name']} | {r['value']} | {r['denom']} | {r['note']} |")
    L += ["", "## 两条口径注", "",
          "1. **边缘 = 非三传统的 11 部。** 它们用 dynastic / event 桶，是编码时的归类；"
          "本章只能说“新码在边缘被记下来”，不能说“新码只在边缘产生”。",
          "2. **拓扑层与史料层不同源。** 前者是合成图（C），后者是分期语料（B）；两侧的数字不可相加，只并列。", ""]
    open(os.path.join(OUT, "edge_readings.md"), "w", encoding="utf-8").write("\n".join(L))

    print("core", C, "\nedge", E, "\nedge-no-wiki", EN)
    print("strat", strat)
    print("conc seams", {k: len(v) for k, v in by.items()})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
