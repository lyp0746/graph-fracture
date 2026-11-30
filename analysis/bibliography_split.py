#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把「参考文献总表」拆成「文献」与「来源与口径」两半（一次性重排，含映射表）。

为什么拆：302 条里真正的西文文献只有 18 条、典籍 36 条，其余 248 条是数据、脚本、
图表、内部交叉与通说——它们回答"这个数是哪来的"，不是"这本书读过谁"。
把两样东西放在一张表里，会让"参考文献 302 条"读成一个吹牛的数。

做法：
  1. 读 source/back_references.md（旧总表，1—302）；
  2. 按 derive_bibliography.classify() 分类；
  3. 唯一的合并：#11 与 #10 是同一篇（Simon 1971），并到 #10，章号并列；
  4. 重排：文献 = 西文（姓氏序）＋ 典籍（首次引用章序）；来源 = 四类，各自按章序；
  5. 写回 source/back_references.md，同时写 data/derived/bibliography_map.csv（旧号→新号）。

口径可核：每一条的正文一字不改，只换编号与位置；章号标签保留在句末。
级：**B（仓内可核）**。
"""
from __future__ import annotations

import csv
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from derive_bibliography import classify, parse, surname, years  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
SRC = os.path.join(ROOT, "source", "back_references.md")
# 输入是冻结的旧总表（2026-11-29 的 302 条），不是已拆好的 SRC——否则重跑会把两半再拆一次。
LEGACY = os.path.join(ROOT, "data", "derived", "references_legacy.md")
D = os.path.join(ROOT, "data", "derived")

MERGE = {10: 11}  # 同题异写的两条：并到 11（保留了书名的那条），章号并列（人工判断，见 CHANGELOG）

KIND_ORDER = ["数据与脚本", "图表来源", "内部交叉", "通说与口径"]
KIND_NAME = {}


def chapters(body: str) -> list[int]:
    """「（第 12 章）」「（第 1、5 章）」都认。"""
    out = set()
    for m in re.finditer(r"第 ([\d、]+) 章", body):
        out |= {int(x) for x in m.group(1).split("、") if x.isdigit()}
    return sorted(out)


def title_of(body: str) -> str:
    m = re.search(r"《([^》]{1,30})》", body)
    return m.group(1) if m else ""


def first_quote(body: str) -> str:
    m = re.search(r"[\"“]([^\"”]{3,80})[\"”]", body)
    if m:
        return m.group(1)
    m = re.search(r"\*([^*]{3,80})\*", body)
    return m.group(1) if m else ""


def main() -> int:
    rows = parse(LEGACY)
    by_id = {r["id"]: r for r in rows}

    # 合并：把被并条的章号并进保留条，正文取保留条
    merged_into = {}
    for dup, keep in MERGE.items():
        a, b = by_id[dup], by_id[keep]
        b["chapters"] = "、".join(str(x) for x in sorted(set(chapters(a["body"]) + chapters(b["body"]))))
        b["body"] = b["body"].replace(
            "（第 " + re.search(r"第 (\d+) 章）", b["body"]).group(1) + " 章）",
            "（第 " + b["chapters"] + " 章）")
        merged_into[dup] = keep

    lit_west, lit_cjk, src = [], [], []
    for r in rows:
        if r["id"] in merged_into:
            continue
        ch = chapters(r["body"])
        rec = dict(r, ch=ch, first=ch[0] if ch else 999)
        if r["kind"] == "西文文献":
            lit_west.append(rec)
        elif r["kind"] == "典籍与文献":
            lit_cjk.append(rec)
        else:
            src.append(rec)

    lit_west.sort(key=lambda r: (surname(r["body"]).lower(), years(r["body"])[:1], r["id"]))
    lit_cjk.sort(key=lambda r: (r["first"], title_of(r["body"]), r["id"]))
    src.sort(key=lambda r: (KIND_ORDER.index(r["kind"]), r["first"], r["id"]))

    out = []
    out.append("# 参考文献与来源")
    out.append("")
    out.append("> 旧总表 302 条，不是 302 篇文献。**一 文献**是书里真正引用的著作与典籍，"
               "按作者与书名可查；**二 来源与口径**是数据、脚本、图表、通说与内部交叉，回答"
               "\"这个数是哪来的\"。")
    out.append(">")
    out.append(f"> 编号在两半内各自重排：文献 1—{len(lit_west)+len(lit_cjk)}，来源 1—{len(src)}。"
               "旧总表的 1—302 与新编号逐条对照见 `data/derived/bibliography_map.csv`；"
               "分类与重排的脚本是 `analysis/bibliography_split.py`。每一条的正文一字未改，只换编号与位置。")
    out.append("")

    # 一 文献
    out.append(f"## 一　文献（{len(lit_west)+len(lit_cjk)} 条）")
    out.append("")
    out.append(f"### 一.1　西文（{len(lit_west)} 条，按第一作者姓氏排序）")
    out.append("")
    newid = {}
    n = 1
    for r in lit_west:
        newid[r["id"]] = ("文献", n)
        out.append(f"{n}. {r['body']}")
        n += 1
    out.append("")
    out.append(f"### 一.2　典籍与成书（{len(lit_cjk)} 条，按首次引用章序）")
    out.append("")
    for r in lit_cjk:
        newid[r["id"]] = ("文献", n)
        out.append(f"{n}. {r['body']}")
        n += 1
    out.append("")

    # 作者索引（只有西文；17 家，一行一家）
    out.append("### 一.3　作者索引（西文）")
    out.append("")
    out.append(f"> 只索引西文作者：{len(lit_west)} 家，一行一家，数字是章号。"
               f"典籍 {len(lit_cjk)} 种按书名排在上一节，不再另立索引。")
    out.append("")
    for r in lit_west:
        ch = r["ch"]
        who = surname(r["body"])
        yr = years(r["body"])
        y = f"（{yr[0]}）" if yr else ""
        out.append(f"**{who}{y}**　" + "、".join(f"第 {c} 章" for c in ch))
    out.append("")

    # 二 来源
    out.append(f"## 二　来源与口径（{len(src)} 条）")
    out.append("")
    out.append("> 四小节各自按首次引用章序。这些不是文献：它们指向本仓的文件、生成脚本、"
               "图表底稿，或是一句通说的出处。级：**B（仓内可核）**。")
    out.append("")
    sub = {k: [r for r in src if r["kind"] == k] for k in KIND_ORDER}
    for i, k in enumerate(KIND_ORDER, 1):
        out.append(f"### 二.{i}　{KIND_NAME.get(k, k)}（{len(sub[k])} 条）")
        out.append("")
        for r in sub[k]:
            newid[r["id"]] = ("来源", n - len(lit_west) - len(lit_cjk))
            out.append(f"{newid[r['id']][1]}. {r['body']}")
            n += 1
        out.append("")

    open(SRC, "w", encoding="utf-8", newline="").write("\r\n".join(out) + "\r\n")

    os.makedirs(D, exist_ok=True)
    with open(os.path.join(D, "bibliography_map.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["old_id", "kind", "new_section", "new_id", "merged_into", "body"])
        for r in rows:
            sec, nid = newid.get(r["id"], ("", ""))
            w.writerow([r["id"], r["kind"], sec, nid, merged_into.get(r["id"], ""), r["body"]])

    print(f"文献 {len(lit_west)}+{len(lit_cjk)}＝{len(lit_west)+len(lit_cjk)}；来源 {len(src)}"
          f"（" + "／".join(f"{KIND_NAME.get(k,k)} {len(sub[k])}" for k in KIND_ORDER) + "）")
    print(f"旧 302 条 → 新 {len(lit_west)+len(lit_cjk)+len(src)} 条（合并 {len(MERGE)} 条）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
