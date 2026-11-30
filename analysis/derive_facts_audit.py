#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""底稿：全书事实册（FACTS.md）的自审计（供第 39 章引用，**不占表号**）。

只读 `analysis/FACTS.md`，不改任何正文。做三件事：

  1. 逐行取出编号与"级"（A/B/C），统计分布；表格形态不一的（如表 23 那张没有级列）单列为"无级列"。
  2. 统计每条事实有没有否证线（最后一列非空且不是 "—"）。
  3. 按节（`## 一、`…`## 二十六、`）汇总，给出每节的条数与 A 级占比。

口径：
  - "级"只认 A/B/C 开头（含 "A（算术）"、"B/A" 这类写法，按第一个字母归）。
  - 行号带字母的（190a 等）是本轮新增，照算。
  - 本脚本不判对错，只数账。判读在正文 39.2 与 39.7。

输出：data/derived/facts_audit.csv、facts_audit_readings.md
"""
from __future__ import annotations

import csv
import os
import re
import sys
from collections import Counter, OrderedDict

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "analysis", "FACTS.md")
OUT = os.path.join(HERE, "..", "data", "derived")

ROW = re.compile(r"^\| (\d+[a-j]?) \|")
SEC = re.compile(r"^## ([一二三四五六七八九十百]+)、(.+)$")


def grade_of(cells):
    for c in cells[3:]:
        m = re.match(r"^([ABC])(（|$|/)", c.strip())
        if m:
            return m.group(1)
    return ""


def main() -> int:
    rows = []
    section = "（卷首）"
    for line in open(SRC, encoding="utf-8"):
        line = line.rstrip("\n")
        m = SEC.match(line)
        if m:
            section = m.group(2).strip()
            continue
        m = ROW.match(line)
        if not m:
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        g = grade_of(cells)
        last = cells[-1] if len(cells) > 1 else ""
        rows.append(dict(id=m.group(1), section=section, grade=g,
                         falsifier="0" if last in ("", "—", "-") else "1",
                         claim=cells[1] if len(cells) > 1 else ""))

    # 按编号数字排序（190a 跟在 190 后）
    def key(r):
        n = re.match(r"(\d+)([a-j]?)", r["id"])
        return (int(n.group(1)), n.group(2))

    rows.sort(key=key)

    g = Counter(r["grade"] or "无级列" for r in rows)
    n = len(rows)
    with_f = sum(1 for r in rows if r["falsifier"] == "1")

    sec = OrderedDict()
    for r in rows:
        d = sec.setdefault(r["section"], Counter())
        d["n"] += 1
        d[r["grade"] or "无级列"] += 1

    with open(os.path.join(OUT, "facts_audit.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["id", "section", "grade", "falsifier", "claim"])
        w.writeheader()
        w.writerows(rows)

    L = ["# 底稿：事实册自审计（FACTS.md；不占表号，正文第 39 章只引这组数）", "",
         f"> 脚本 `analysis/derive_facts_audit.py`。只读 `analysis/FACTS.md`。",
         f"> 共 **{n} 条**事实；判读在正文 39.2（分母之差）与 39.7（自曝）。", "",
         "## 一 级分布", "",
         "| 级 | 条数 | 占比 |", "|---|---|---|"]
    for k in ("A", "B", "C", "无级列"):
        if g.get(k):
            L.append(f"| {k} | {g[k]} | {100 * g[k] / n:.1f}% |")
    graded = n - g.get("无级列", 0)
    L += ["", f"- 有否证线的条目：**{with_f}/{n}（{100 * with_f / n:.1f}%）**",
          f"- 两个分母都要报：按**全部 {n} 条**，A 为 {100 * g['A'] / n:.1f}%；"
          f"按**带级列的 {graded} 条**，A 为 {100 * g['A'] / graded:.1f}%（正文第 29、39 章用的是后一个分母）",
          f"- A ÷ C = {g['A'] / g['C']:.2f}（口径不同的两个量，不做除法结论，只作对照）", ""]
    L += ["## 二 按节", "", "| 节 | 条数 | A | B | C | 无级列 |", "|---|---|---|---|---|---|"]
    for s, d in sec.items():
        L.append(f"| {s} | {d['n']} | {d['A']} | {d['B']} | {d['C']} | {d['无级列']} |")
    L += ["", "## 三条口径注", "",
          "1. **级不是可信度评分，是证据类型**：A 是本机日志或可复算的算术，B 是外部公开估计，C 是合成图与同构候选。",
          "2. **“无级列”不是漏标**：表 23 那张表按列放数（策略／恢复／新断口），没有单列级——它的级在表注里写了 C。",
          "3. **本表只数账，不判对错。** 有没有错由正文勘误表（39.5）与 `MASTER.md` §10 交代。", ""]
    open(os.path.join(OUT, "facts_audit_readings.md"), "w", encoding="utf-8").write("\n".join(L))

    print("facts", n, dict(g), "falsifier", with_f)
    print("sections", len(sec))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
