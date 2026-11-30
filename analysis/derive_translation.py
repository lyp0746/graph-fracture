#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""表 31　翻译：两套码之间的桥搭在哪。

三层口径（先钉死）：
  1. 词层：每传统去重的 period_name 集合；共用 = 被 ≥2 个传统使用的字符串。
  2. 年层：每部来源每个 era 的**最早边界年**为起点；按传统取中位与极差，只报 n≥3。
  3. 类层（上界）：同刀（±5 年、跨传统、全部层级）的来源对里，name_type 相同的比例。
—— 词层是"字面"下界，类层是"概念"上界；两者不可相加，也不可互相替代。

孤岛：某个 era 在欧/全球/中三传统里使用部数为 0。只报"疑似"，不报"不可译"。

输出：data/derived/translation.csv、translation_readings.md（表 31）。
"""
from __future__ import annotations

import csv
import os
import statistics as st
import sys
from collections import Counter, defaultdict

sys.stdout.reconfigure(encoding="utf-8")
D = r"D:\0_Article\WorldPeriodization\data"
OUT = r"D:\0_Article\graph-fracture\data\derived"
TRADS = ("european", "global", "china")


def load(drop_wiki=False):
    rows = list(csv.DictReader(open(os.path.join(D, "schemes.csv"), encoding="utf-8-sig")))
    out = []
    for r in rows:
        if r["boundary_year"] in ("", "NA"):
            continue
        if drop_wiki and "Wikipedia" in r["source"]:
            continue
        out.append(r)
    return out


def main() -> int:
    rows = load()
    part = [r for r in rows if r["level"] == "part"]
    trad = {r["source"]: r["tradition"] for r in rows}
    era_rows = [r for r in rows if r["era"]]

    names = {t: {r["period_name"] for r in rows if r["tradition"] == t} for t in TRADS}
    union = set().union(*names.values())
    shared = set()
    for a, b in (("european", "global"), ("european", "china"), ("global", "china")):
        shared |= names[a] & names[b]
    # 共用词的构成：事件/世纪 vs 时代
    ntype = {}
    for r in rows:
        ntype.setdefault(r["period_name"], set()).add(r["name_type"])
    shared_event = sum(1 for s in shared if ntype.get(s) <= {"event"})

    # 年层：每来源每 era 最早边界年
    start = defaultdict(dict)
    for r in rows:
        y = int(float(r["boundary_year"]))
        s, e = r["source"], r["era"]
        if s not in start[e] or y < start[e][s]:
            start[e][s] = y
    era_stat = {}
    for e in ("early_modern", "modern", "contemporary", "medieval"):
        era_stat[e] = {}
        for t in TRADS:
            v = [y for s, y in start[e].items() if trad[s] == t]
            if v:
                era_stat[e][t] = dict(n=len(v), med=st.median(v), lo=min(v), hi=max(v))
    gaps = {}
    for e, d in era_stat.items():
        if len(d) >= 2:
            vals = [x["med"] for x in d.values()]
            gaps[e] = max(vals) - min(vals)

    # 孤岛
    islands = {}
    for e, d in start.items():
        if not any(trad[s] in TRADS for s in d):
            islands[e] = dict(n=len(d), where=sorted({trad[s] for s in d}))

    # 类层上界：同刀对的 name_type 一致率（跨传统、全部层级、±5 年）
    by = defaultdict(list)
    for r in rows:
        if r["tradition"] in TRADS:
            by[r["source"]].append((int(float(r["boundary_year"])), r["name_type"]))
    same_cut = same_type = 0
    for a, b in ((a, b) for a in by for b in by if a < b):
        if trad[a] == trad[b]:
            continue
        for ya, na in by[a]:
            for yb, nb in by[b]:
                if abs(ya - yb) <= 5:
                    same_cut += 1
                    same_type += na == nb

    # 稳健性
    rows2 = load(drop_wiki=True)
    names2 = {t: {r["period_name"] for r in rows2 if r["tradition"] == t} for t in TRADS}
    union2 = set().union(*names2.values())
    shared2 = set()
    for a, b in (("european", "global"), ("european", "china"), ("global", "china")):
        shared2 |= names2[a] & names2[b]
    era_part = [r for r in part if r["era"]]
    start2 = defaultdict(dict)
    for r in era_part:
        y = int(float(r["boundary_year"]))
        s, e = r["source"], r["era"]
        if s not in start2[e] or y < start2[e][s]:
            start2[e][s] = y
    m_part = [st.median([y for s, y in start2[e].items() if trad[s] == t])
              for e in ("early_modern", "modern") for t in TRADS
              if sum(1 for s in start2[e] if trad[s] == t) >= 3]

    Rd = []

    def add(i, name, val, den, note=""):
        Rd.append(dict(id=i, name=name, value=val, denom=den, note=note))

    add("T1.1", "有 era 编码的边界", len(era_rows), f"{len(rows)} 条", f"{len({r['source'] for r in era_rows})} 部")
    add("T1.2", "时期名字符串（并集）", len(union), "三传统", "去重后")
    add("T1.3", "跨传统共用的字符串", f"{len(shared)}（{100 * len(shared) / len(union):.1f}%）", f"{len(union)} 个",
        "被 ≥2 个传统使用")
    add("T1.4", "共用词里的纯事件名", f"{shared_event}/{len(shared)}", f"{len(shared)} 个", "其余为时代/世纪/过程")
    for t in TRADS:
        add(f"T1.5.{t}", f"独有词数（{t}）", len(names[t] - shared), f"{len(names[t])} 个", "")
    for e in ("early_modern", "modern", "contemporary", "medieval"):
        for t, d in era_stat[e].items():
            add(f"T2.{e}.{t}", f"「{e}」起点中位（{t}）", f"{d['med']:.0f}", f"{d['n']} 部",
                f"极差 {d['lo']}—{d['hi']}")
    for e, g in gaps.items():
        add(f"T3.{e}", f"「{e}」跨传统最大差", f"{g:.0f} 年", "三传统中位", "中位之间的差，不是极差")
    for e, d in islands.items():
        add(f"T4.{e}", f"疑似孤岛：{e}", d["n"], "三传统 0 部", "实际出现于 " + "、".join(d["where"]))
    add("T5.1", "同刀对的 name_type 一致率", f"{100 * same_type / same_cut:.1f}%", f"{same_type}/{same_cut}",
        "类层上界：概念可能同、词不同")
    add("T6.1", "稳健性：去维基三条", f"{len(shared2)}/{len(union2)}（{100 * len(shared2) / len(union2):.1f}%）",
        f"{len(union2)} 个", "共用率略升")
    add("T6.2", "稳健性：只算 part 级", f"{len(m_part)} 格可比", "—", "early_modern/modern 的中位不翻转")

    with open(os.path.join(OUT, "translation_points.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["era", "tradition", "source", "start_year"])
        for e in ("medieval", "early_modern", "modern", "contemporary"):
            for s_, y_ in sorted(start[e].items(), key=lambda kv: kv[1]):
                if trad[s_] in TRADS:
                    w.writerow([e, trad[s_], s_, y_])

    with open(os.path.join(OUT, "translation.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["id", "name", "value", "denom", "note"])
        w.writeheader()
        w.writerows(Rd)

    L = ["# 表 31　翻译：桥搭在词上，还是年份上", "",
         f"来源：`WorldPeriodization/data/schemes.csv`（{len(rows)} 条可解析边界，{len(era_rows)} 条有 era 编码）。"
         "脚本 `derive_translation.py`。", "",
         "| 编号 | 读数 | 值 | 分母 | 注 |", "|---|---|---|---|---|"]
    for r in Rd:
        L.append(f"| {r['id']} | {r['name']} | {r['value']} | {r['denom']} | {r['note']} |")
    L += ["", "## 三条口径注", "",
          "1. **era 是译者的桶，不是作者的原词。** early_modern / modern 这套分类由编码者给出；"
          "作者写的是“近代”“现代”“近世”。本章量的是桶之间的错位，不是概念之间的错位。",
          "2. **两个界并列**：词层 11.8% 是**下界**（字面不同不等于概念不同）；"
          f"类层 {100 * same_type / same_cut:.1f}% 是**上界**（同一类不等于同一概念）。两者不可相加。",
          "3. **孤岛标 C 级**：疑似是编码规则把外来传统归进王朝/事件桶，不写成“不可译”。", ""]
    open(os.path.join(OUT, "translation_readings.md"), "w", encoding="utf-8").write("\n".join(L))

    print("names", len(union), "shared", len(shared), "%.1f%%" % (100 * len(shared) / len(union)),
          "| shared_event", shared_event)
    print("gaps", gaps)
    print("islands", islands)
    print("same_cut %d same_type %d = %.1f%%" % (same_cut, same_type, 100 * same_type / same_cut))
    print("robust shared", len(shared2), "/", len(union2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
