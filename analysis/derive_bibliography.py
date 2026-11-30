#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""参考文献总表的机械读数（表 R.4 的底稿）：分类、归一键、合并候选。

不合并、不改 `source/back_references.md`——这一步只回答"哪几条可能是同一件"。
合并要有人的判断：同题异写（Simon 1971 两条）、同一底稿两处引用（DERIVATION.md）、
同一个数在两个仓（63%/53.9%）看起来都像重复，处置却不一样。

输出：
  data/derived/bibliography.csv      每条的类、年、作者串、归一键、簇号
  data/derived/bibliography_clusters.md  按类计数 + 合并候选（按相似度降序）

用法：python analysis/derive_bibliography.py
"""
from __future__ import annotations

import csv
import os
import re
import sys
from collections import Counter, defaultdict

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "..", "data", "derived")
SRC = os.path.join(HERE, "..", "source", "back_references.md")

STOP = set("""the of and for with from into some on in to a an is are was were by at as its it
this that these those not but or than then about under over between within among
vol no pp ed eds版 press university journal review""".split())


def classify(body: str) -> str:
    """去掉末尾的（第 N 章）归属标签再分类——那是章号，不是"内部交叉"。

    次序很重要：先认"本仓文件"（最硬的指纹），再认"以拉丁人名开头"（真文献），
    再认图表，最后才是典籍与内部交叉。以拉丁字母开头的条目即使句中有《》也算西文
    （例如 Pacioli 的《簿记论》），因为作者是西文文献。
    """
    b = re.sub(r"（第 [\d、]+ 章）\s*$", "", body).strip()
    files = re.findall(r"`([^`]+)`", b)
    if any(f.startswith(("source/", "data/", "analysis/", "docs/")) for f in files):
        return "内部交叉" if all(f.startswith("source/") for f in files) else "数据与脚本"
    if re.search(r"`[^`]*\.(csv|json|tsv|py)`|derive_|PROTOCOL|stats\.json|FACTS", b):
        return "数据与脚本"
    if re.match(r"^(图|表)\s*\d", b):
        return "图表来源"
    if re.search(r"(教材|教科书|通行做法|通行描述|通行的描述)", b):
        return "通说与口径"
    if re.match(r"^[A-Za-z]", b) and not re.match(r"^[A-Z]{1,2}\d", b):
        return "西文文献"
    if re.search(r"《[^》]{1,20}》", b):
        return "典籍与文献"
    if re.search(r"(第 \d+ 章|姊妹篇|另一侧|系列|本章|本书)", b):
        return "内部交叉"
    return "通说与口径"


def years(body: str) -> list[int]:
    out = []
    for m in re.finditer(r"(?<!\d)(1[5-9]\d\d|20[0-2]\d)(?!\d)", body):
        out.append(int(m.group(1)))
    return out


def latin_tokens(body: str) -> set[str]:
    t = re.sub(r"[`*_]", " ", body)
    toks = re.findall(r"[A-Za-z][A-Za-z\-]{2,}", t)
    return {x.lower().strip("-") for x in toks if x.lower() not in STOP and len(x) >= 4}


def surname(body: str) -> str:
    """姓：取第一个逗号之前的实词。缩写（H.／J. L.）丢掉；
    剩下三词以上当机构（Columbia Accident Investigation Board → Columbia），
    两词以下取最后一个（Adam Smith → Smith，R. I. M. Dunbar → Dunbar）。
    """
    t = re.sub(r"[`*_]", " ", body)
    head = re.split(r"[,，:：]", t, maxsplit=1)[0]
    words = [w for w in head.split() if not re.fullmatch(r"[A-Z]\.?([A-Z]\.)*", w)]
    words = [w for w in words if re.match(r"^[A-Za-z]", w)]
    if not words:
        return ""
    return words[0] if len(words) >= 3 else words[-1]


def parse(path: str | None = None) -> list[dict]:
    rows = []
    txt = open(path or SRC, encoding="utf-8").read()
    for m in re.finditer(r"^(\d+)\.\s+(.*)$", txt, flags=re.M):
        num, body = int(m.group(1)), m.group(2).strip()
        chaps = [int(x) for x in re.findall(r"第 (\d+) 章", body)]
        ys = years(body)
        rows.append({"id": num, "body": body, "kind": classify(body),
                     "year": ys[0] if ys else "", "years": "/".join(map(str, ys)),
                     "surname": surname(body), "chapters": "、".join(map(str, chaps)),
                     "tokens": latin_tokens(body)})
    return rows


def jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def score(a: set[str], b: set[str]) -> float:
    """相似度 = max(Jaccard, 包含度)。包含度对"一条是另一条的短线版"更稳。"""
    if not a or not b:
        return 0.0
    inter = len(a & b)
    return max(inter / len(a | b), inter / min(len(a), len(b)))


def cluster(rows: list[dict]) -> list[list[dict]]:
    """候选簇：西文文献内，相似度 ≥0.60，或同姓同年且 ≥0.30。"""
    cand = [r for r in rows if r["kind"] == "西文文献"]
    parent = {r["id"]: r["id"] for r in cand}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    edges = []
    for i, a in enumerate(cand):
        for b in cand[i + 1:]:
            sc = score(a["tokens"], b["tokens"])
            same = bool(a["surname"]) and a["surname"] == b["surname"] and a["year"] == b["year"] and a["year"] != ""
            if sc >= 0.60 or (same and sc >= 0.30):
                parent[find(a["id"])] = find(b["id"])
                edges.append((a["id"], b["id"], round(sc, 2), same))
    groups = defaultdict(list)
    for r in cand:
        groups[find(r["id"])].append(r)
    out = [g for g in groups.values() if len(g) > 1]
    out.sort(key=lambda g: -len(g))
    return out, edges


def main() -> int:
    rows = parse()
    groups, edges = cluster(rows)
    cluster_of = {}
    for i, g in enumerate(groups, 1):
        for r in g:
            cluster_of[r["id"]] = i
    os.makedirs(D, exist_ok=True)
    with open(os.path.join(D, "bibliography.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "kind", "year", "surname", "chapters", "cluster", "tokens", "body"])
        for r in rows:
            w.writerow([r["id"], r["kind"], r["year"], r["surname"], r["chapters"],
                        cluster_of.get(r["id"], ""), len(r["tokens"]), r["body"]])

    cnt = Counter(r["kind"] for r in rows)
    dup = sum(len(g) - 1 for g in groups)
    md = ["# 参考文献与来源：机械读数\n",
          f"输入 `source/back_references.md`（{len(rows)} 条，拆表后状态）。"
          "拆表前是 302 条，其中一条同题异写（Simon 1971）已并，见 `bibliography_map.csv`。\n",
          f"条目 **{len(rows)}**；合并候选簇 **{len(groups)}** 个，涉及 **{sum(len(g) for g in groups)}** 条，"
          f"若全部合并则净减 **{dup}** 条。\n",
          "## 一　按类\n",
          "| 类 | 条 |", "|---|---|"]
    for k, v in cnt.most_common():
        md.append(f"| {k} | {v} |")
    md += ["", "口径：`数据与脚本` 指正文引用的是本仓文件而非文献；`图表来源` 指图 N／表 N 的生成脚本；",
           "`典籍与文献` 指带《》的条目（含中土典籍与成书）；`内部交叉` 指指向本书其他章或系列文件的条目。",
           "**这一栏不是「文献数」**：302 条里只有一部分是引用文献，其余是「这个数是哪来的」。\n",
           "## 二　合并候选（西文文献）\n",
           "| 簇 | 条 | 相似度 | 同姓同年 | 摘要 |", "|---|---|---|---|---|"]
    for i, g in enumerate(groups, 1):
        ids = "、".join(str(r["id"]) for r in g)
        best = max([e[2] for e in edges if e[0] in {r["id"] for r in g} and e[1] in {r["id"] for r in g}] or [0])
        same = "是" if any(e[3] for e in edges if e[0] in {r["id"] for r in g} and e[1] in {r["id"] for r in g}) else "否"
        heads = " ‖ ".join(r["body"][:60].replace("|", "／") for r in g[:3])
        md.append(f"| {i} | {ids} | {best:.2f} | {same} | {heads} |")
    md.append("\n级：**B（仓内可核）**。脚本 `analysis/derive_bibliography.py`；数据 `bibliography.csv`。")
    with open(os.path.join(D, "bibliography_clusters.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")

    print(f"条目 {len(rows)}｜按类 {dict(cnt)}｜候选簇 {len(groups)}｜净可减 {dup}")
    for i, g in enumerate(groups, 1):
        print(f"  簇{i}: " + " | ".join(f"#{r['id']} {r['body'][:44]}" for r in g))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
