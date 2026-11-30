#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""表 33　语义：同一个词，挂在哪些年份上。

口径：
  1. 共用词 = 被 ≥2 个传统使用的 period_name（同第 34 章的 12 个）。
  2. 每个词：使用次数 n、最小年、最大年、跨度 = max−min、主类型（name_type 众数）。
  3. 按类型汇总：事件／过程／时代 三类各自的跨度中位。
  4. 跨度不是"语义漂移"的直接测量：它是"这个词能挂到多远的年份上"。

输出：data/derived/semantics.csv、semantics_readings.md（表 33）。
"""
from __future__ import annotations

import csv
import os
import statistics as st
import sys
from collections import Counter

sys.stdout.reconfigure(encoding="utf-8")
D = r"D:\0_Article\WorldPeriodization\data"
OUT = r"D:\0_Article\graph-fracture\data\derived"
TRADS = ("european", "global", "china")


def main() -> int:
    R = [r for r in csv.DictReader(open(os.path.join(D, "schemes.csv"), encoding="utf-8-sig"))
         if r["boundary_year"] not in ("", "NA")]
    names = {t: {r["period_name"] for r in R if r["tradition"] == t} for t in TRADS}
    shared = set()
    for a, b in (("european", "global"), ("european", "china"), ("global", "china")):
        shared |= names[a] & names[b]

    rows = []
    for s in sorted(shared):
        sub = [r for r in R if r["period_name"] == s]
        ys = [int(float(r["boundary_year"])) for r in sub]
        nt = Counter(r["name_type"] for r in sub).most_common(1)[0][0]
        tr = Counter(r["tradition"] for r in sub)
        # nval：这个词挂在几个不同的年份值上（多值度）；nmodal：最常被挂的那一年的次数
        cy = Counter(ys)
        modal_year, modal_n = cy.most_common(1)[0]
        rows.append(dict(word=s, n=len(sub), lo=min(ys), hi=max(ys),
                         span=max(ys) - min(ys), type=nt, trad=dict(tr),
                         nval=len(cy), modal_year=modal_year, modal_n=modal_n,
                         ys=sorted(ys)))
    rows.sort(key=lambda r: -r["span"])

    by_type = {}
    for t in ("event", "process", "era"):
        v = [r["span"] for r in rows if r["type"] == t]
        if v:
            by_type[t] = dict(n=len(v), med=st.median(v), lo=min(v), hi=max(v))

    Rd = []

    def add(i, name, val, den, note=""):
        Rd.append(dict(id=i, name=name, value=val, denom=den, note=note))

    for r in rows:
        add(f"S.{r['word']}", f"「{r['word']}」的年跨度", f"{r['span']}", f"{r['n']} 次使用",
            f"{r['lo']}—{r['hi']}，{r['type']}")
    add("S.median", "12 个共用词的年跨度中位", f"{st.median([r['span'] for r in rows]):.0f}", "12 个词", "")
    for t, d in by_type.items():
        add(f"S.type.{t}", f"{t} 类词的年跨度中位", f"{d['med']:.0f}", f"{d['n']} 个词",
            f"范围 {d['lo']}—{d['hi']}")
    add("S.max", "跨度最大的词", f"当代：{rows[0]['span']}", f"{rows[0]['n']} 次", "指示词")

    # —— 多值度：把“跨度”换一个问题——一个词挂在几个不同的年份值上
    nv_total = sum(r["nval"] for r in rows)
    add("S.distinct", "12 个共用词挂在多少个不同的年份值上", f"{nv_total}", f"12 个词",
        f"均值 {nv_total / len(rows):.1f}；跨度会被一个端点带跑，这个不会")
    for t in ("event", "process", "era"):
        v = [r["nval"] for r in rows if r["type"] == t]
        add(f"S.nval.{t}", f"{t} 类词的平均多值度", f"{sum(v) / len(v):.2f}", f"{len(v)} 个词",
            f"合计 {sum(v)} 个年份值；单值词 {sum(1 for x in v if x == 1)} 个")
    add("S.single", "只挂在一个年份上的词", f"{sum(1 for r in rows if r['nval'] == 1)}/12",
        "12 个词", "就是跨度 0 的那五个")
    add("S.narrow", "使用次数 ≤3 的共用词", f"{sum(1 for r in rows if r['n'] <= 3)}/12",
        "12 个词", "两次使用的跨度 0 几乎没有信息量")

    # —— “当代”这个指示词：跨度大，但分布极窄
    dang = next(r for r in rows if r["word"] == "当代")
    n1945 = Counter(dang["ys"])[1945]
    add("S.当代.1945", "「当代」落在 1945 的次数", f"{n1945}", f"{dang['n']} 次使用",
        "欧洲 3 部、中国 4 部；“文献都指同一场战争的结束”")
    add("S.当代.median", "「当代」11 次使用的年份中位", f"{st.median(dang['ys']):.0f}",
        f"{dang['n']} 次使用", "跨度 1,034 年，中位却是单一年份")
    near = sum(1 for y in dang["ys"] if 1945 <= y <= 1949)
    add("S.当代.near", "「当代」落在 1945—1949（±5 年内）的次数", f"{near}/{dang['n']}",
        f"{dang['n']} 次使用", "按第 32 章的“同一条刀”门槛，8 次算同一把刀")

    # —— 同一把刀的两个名字，使用者是否重叠
    u20 = {r["source"] for r in R if r["period_name"] == "20 世纪"}
    ugc = {r["source"] for r in R if r["period_name"] == "全球冲突"}
    add("S.overlap", "「20 世纪」与「全球冲突」的使用者重叠",
        f"{len(u20 & ugc)}/{len(u20) + len(ugc)}", f"{len(u20) + len(ugc)} 次使用",
        "两批书各 5 部；两个词指同一段 1900—1914，却没有一部书两个都用")

    with open(os.path.join(OUT, "semantics.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["id", "name", "value", "denom", "note"])
        w.writeheader()
        w.writerows(Rd)
    with open(os.path.join(OUT, "semantics_points.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["word", "type", "n", "lo", "hi", "span"])
        for r in rows:
            w.writerow([r["word"], r["type"], r["n"], r["lo"], r["hi"], r["span"]])

    L = ["# 表 33　语义：同一个词，挂在哪些年份上", "",
         "| 编号 | 读数 | 值 | 分母 | 注 |", "|---|---|---|---|---|"]
    for r in Rd:
        L.append(f"| {r['id']} | {r['name']} | {r['value']} | {r['denom']} | {r['note']} |")
    L += ["", "## 四条口径注", "",
          "1. **跨度不是漂移。** 它是“这个词能挂到多远的年份上”；指示词（当代）跨度大，是因为它每次指“作者写书那年”。",
          "2. **共用词门槛低。** 被两个传统用过即算共用，不等于共识。12 个词里 6 个只有 2—3 次使用。",
          "3. **多值度是跨度的补丁。** 跨度只由两个端点定，一个离群的端点能把它拉走（当代 1,034 年）；多值度数“一个词挂在几个不同的年份值上”，离群端点只加一。两个数一起报。",
          "4. **偶数个词的中位是中间两值的平均。** 过程类 101.5、时代类 30.5；表内按四舍五入记 102 与 30。", ""]
    open(os.path.join(OUT, "semantics_readings.md"), "w", encoding="utf-8").write("\n".join(L))

    print("words", len(rows), "median span", st.median([r["span"] for r in rows]))
    print("by type", by_type)
    for r in rows[:4]:
        print(" ", r["word"], r["span"], r["lo"], r["hi"], r["type"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
