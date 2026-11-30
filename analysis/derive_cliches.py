#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""套话扫描：把「不用看上下文就知道能删」的词找出来，按章计数。

为什么单独一个脚本：`audit_midterm.py` 数的是**防御性写作**（预设反驳、表演式诚实一类），
它抓不到"说到底""不难发现""值得注意的是"这类**填充**。两类病不一样：
防御性写作是**姿态错**，套话是**信息为零**。

三档判读（不自动改，改不改要人看上下文）：
  D 删   —— 删掉后句子更硬，信息不变（"其实"多半是这一档）
  C 改   —— 换个肯定句（"值得注意的是" → 直接说那件事）
  K 留   —— 是真对照或真限定（"另一方面""在某种意义上"有时非它不可）
脚本给的是**候选**，不是判决；`clihes.csv` 里每条都带上下文，改完把该行标 K 留。

用法：python analysis/derive_cliches.py
输出：data/derived/cliches.csv + cliches_readings.md
"""
from __future__ import annotations

import csv
import glob
import os
import re
import sys
from collections import Counter, defaultdict

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
D = os.path.join(ROOT, "data", "derived")

# (键, 正则, 默认档)
PATTERNS = [
    ("其实", r"其实", "D"),
    ("事实上", r"事实上", "D"),
    ("实际上", r"实际上", "D"),
    ("说到底", r"说到底", "D"),
    ("归根结底", r"归根结底|归根到底", "D"),
    ("本质上", r"本质上", "C"),
    ("实质上", r"实质上", "C"),
    ("不难发现", r"不难发现|不难看出|不难想象", "D"),
    ("显而易见", r"显而易见", "D"),
    ("众所周知", r"众所周知", "D"),
    ("显然", r"显然", "C"),
    ("毫无疑问", r"毫无疑问|无疑", "C"),
    ("值得注意的是", r"值得注意的是|值得一提的是", "C"),
    ("需要指出的是", r"需要指出的是|应当指出|必须指出", "C"),
    ("顺便说一句", r"顺便说一句|顺带提一句|顺便一提", "D"),
    ("可以说", r"可以说", "C"),
    ("某种意义上", r"某种意义上|某种程度上|一定程度上", "K"),
    ("也就是说", r"也就是说|换句话说|换言之", "C"),
    ("简而言之", r"简而言之|一言以蔽之|总而言之|综上所述|由此可见", "D"),
    ("我们", r"我们(?!的)", "C"),
    ("不妨", r"不妨|试想", "C"),
    ("至关重要", r"至关重要|举足轻重|不可或缺|不可忽视", "D"),
    ("至关重要2", r"具有重要意义|具有深远影响|起到了.{0,6}作用", "D"),
    ("值得深思", r"值得深思|发人深省|耐人寻味", "D"),
    ("不得不", r"不得不|不能不说", "C"),
    ("随着", r"随着.{0,12}(发展|进步|演进)", "D"),
    ("在当今", r"在当今|在信息时代|在这个时代", "D"),
    ("从这个角度看", r"从这个角度看|站在.{0,8}角度|换一个角度", "C"),
    ("更准确地说", r"更准确地说|更准确地说|严格地说|准确地说", "K"),
    ("正是", r"正是", "K"),
    ("恰恰", r"恰恰", "K"),
]


def scan(path: str) -> list[dict]:
    txt = open(path, encoding="utf-8").read()
    # 去掉代码块与引用块（引用块是题记与场景，不算正文套话）
    body = re.sub(r"```.*?```", "", txt, flags=re.S)
    out = []
    for key, pat, grade in PATTERNS:
        for m in re.finditer(pat, body):
            line_start = body.rfind("\n", 0, m.start()) + 1
            line_end = body.find("\n", m.end())
            line = body[line_start:line_end].strip()
            if line.startswith(">") or line.startswith("|") or line.startswith("#"):
                continue
            out.append({"file": os.path.basename(path), "key": key, "grade": grade,
                        "pos": m.start(), "context": line[:120]})
    return out


def main() -> int:
    files = sorted(glob.glob(os.path.join(ROOT, "source", "ch*.md")))
    files += sorted(glob.glob(os.path.join(ROOT, "source", "front", "*.md")))
    files += sorted(glob.glob(os.path.join(ROOT, "source", "appendix_*.md")))
    files += sorted(glob.glob(os.path.join(ROOT, "source", "back_*.md")))
    rows = []
    for f in files:
        rows += scan(f)
    os.makedirs(D, exist_ok=True)
    with open(os.path.join(D, "cliches.csv"), "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["file", "key", "grade", "pos", "context"])
        w.writeheader()
        w.writerows(rows)

    by_key = Counter(r["key"] for r in rows)
    by_grade = Counter(r["grade"] for r in rows)
    by_file = Counter(r["file"] for r in rows)
    md = ["# 套话扫描\n",
          f"候选 **{len(rows)}** 处；D 删 {by_grade['D']}／C 改 {by_grade['C']}／K 留 {by_grade['K']}。",
          "脚本 `analysis/derive_cliches.py`；逐条上下文在 `cliches.csv`。**这份表是候选，不是判决。**\n",
          "## 一　按词\n", "| 词 | 默认档 | 处 | 例 |", "|---|---|---|---|"]
    for key, n in by_key.most_common():
        grade = next(g for k, _, g in PATTERNS if k == key)
        ex = next(r["context"] for r in rows if r["key"] == key)
        md.append(f"| {key} | {grade} | {n} | {ex.replace('|', '／')} |")
    md += ["", "## 二　按文件（前 15）\n", "| 文件 | 处 |", "|---|---|"]
    for f, n in by_file.most_common(15):
        md.append(f"| {f} | {n} |")
    with open(os.path.join(D, "cliches_readings.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(md) + "\n")

    print(f"候选 {len(rows)}｜D {by_grade['D']}／C {by_grade['C']}／K {by_grade['K']}")
    print("最多的八个词：", "、".join(f"{k} {n}" for k, n in by_key.most_common(8)))
    print("最多的五章：", "、".join(f"{f} {n}" for f, n in by_file.most_common(5)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
