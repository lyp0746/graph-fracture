#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""表册盘面：全书每一张管道表（pipe table）在哪儿、多大、有没有"可指认的位置"。

用途有两个，都只读不写正文：
1. `data/derived/tables.csv` —— 逐表一笔账，供正文数表时引用，不许手抄。
2. `analysis/TABLES.md` —— 人读版，列出"埋进正文、无题注、且不在标题下"的表，即真正的续编候选。

口径（写死在这里，改口径就改这个文件）：

| 判据 | 定义 |
|---|---|
| **数据表** | 表头 ≥4 列且数据行 ≥4；3 列的对照表是行文的一部分，读一次就完，不进候选 |
| **有题注** | 表格上方 3 行内有一整行 `**表 X　…**` 或 `## 表 X　…`（X 为 `0`—`N`、`42b`、`R.3`、`A.1` 这类） |
| **在标题下** | 表格与它上方的 `##`/`###` 标题之间只隔空行；此时位置由节号指认，不算"无处可指" |
| **续编候选** | 数据表 ∧ 无题注 ∧ 不在标题下 —— 只有这一类才需要新号 |

编号规则（作者定，2026-11-29）：**0—45 冻结，续编从 46 起**；0—45 里那些"只有引用、正文里没有题注"的，
先把已冻结的号补到它自己的表上（补标签，不是改号），剩下的才拿新号。

跑两次结果一样（幂等）。ASCII 与中文字符都用 UTF-8 读写。
"""
from __future__ import annotations

import csv
import glob
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "source")
OUTDIR = os.path.join(ROOT, "data", "derived")

# 题注：整行、短、以"表 X"起头（可带 ** 或 ##）
CAP_RE = re.compile(
    r"^\s*(?:#{1,6}\s*)?\*{0,2}\s*表\s*"
    r"(?P<num>[0-9]{1,3}b?|[RABCDEF]\.\d{1,2}[a-z]?)\s*(?:\u3000|\*\*|：|:|\s{2,})"
)
CAP_MAXLEN = 110
MENTION_RE = re.compile(r"表\s*(\d{1,2})(?!\d)")


def order():
    """正文顺序：卷首 → 三十九章 → 附录 → 书后。"""
    seq = []
    seq += [(os.path.basename(f), f) for f in sorted(glob.glob(os.path.join(SRC, "front", "*.md")))]
    seq += [(f"ch{n:02d}.md", os.path.join(SRC, f"ch{n:02d}.md")) for n in range(1, 40)]
    seq += [(f"appendix_{c}.md", os.path.join(SRC, f"appendix_{c}.md")) for c in "abcdef"]
    seq += [(os.path.basename(f), f) for f in sorted(glob.glob(os.path.join(SRC, "back_*.md")))]
    return [(k, p) for k, p in seq if os.path.exists(p)]


def blocks(lines):
    """连续的 `|` 行算一块；返回 [(起始下标, 块内各行)]。"""
    out, cur = [], []
    for i, ln in enumerate(lines):
        if ln.strip().startswith("|"):
            if not cur:
                cur = [i]
            cur.append(ln)
        elif cur:
            out.append((cur[0], cur[1:]))
            cur = []
    if cur:
        out.append((cur[0], cur[1:]))
    return out


def scan(path):
    lines = open(path, encoding="utf-8").read().replace("\r\n", "\n").split("\n")
    heading, hgap, found = "", None, []
    for start, body in blocks(lines):
        hdr = [c.strip() for c in body[0].strip().strip("|").split("|")]
        data = [b for b in body[2:] if b.strip()]
        # 上方最近的标题，以及中间隔了几行非空行
        while heading is not None:
            break
        up = None
        for j in range(start - 1, max(-1, start - 12), -1):
            if lines[j].startswith("#"):
                up = j
                break
        if up is not None:
            heading = lines[up].lstrip("#").strip()
        # 标题本身就是题注（"表 R.2　…""C.1　…""E.9　…"）——位置已可指认
        head_cap = ""
        if heading:
            m = re.match(r"^\*{0,2}表\s*([0-9]{1,3}b?|[RABCDEF]\.\d{1,2}[a-z]?)", heading)
            if m:
                head_cap = m.group(1)
            elif re.match(r"^[ABCDEFR]\.\d{1,2}[a-z]?\u3000", heading):
                head_cap = heading.split("\u3000")[0]
        gap = None if up is None else len([x for x in lines[up + 1:start] if x.strip()])
        # 题注
        cap, capkind = "", ""
        for j in (start - 1, start - 2, start - 3):
            if 0 <= j < len(lines) and len(lines[j]) <= CAP_MAXLEN:
                m = CAP_RE.match(lines[j])
                if m:
                    cap, capkind = m.group("num"), "heading" if lines[j].lstrip().startswith("#") else "bold"
                    break
        if not cap and head_cap:
            cap, capkind = head_cap, "heading"
        # 正文里"（表 A.3）"这类括号标注，也算有位置
        if not cap:
            for j in range(max(0, start - 3), start):
                m = re.search(r"[（(]\s*表\s*([RABCDEF]\.\d{1,2}[a-z]?)\s*[)）]", lines[j])
                if m:
                    cap, capkind = m.group(1), "inline"
                    break
        near = sorted({int(m.group(1)) for j in range(max(0, start - 9), min(len(lines), start + len(body) + 9))
                       for m in MENTION_RE.finditer(lines[j])})
        found.append(dict(line=start + 1, heading=heading or "", rows=len(data), cols=len(hdr),
                          header=" / ".join(hdr), caption=cap, capkind=capkind,
                          gap=("" if gap is None else gap), near=" ".join(map(str, near))))
    return found


def main() -> int:
    rows = []
    for fname, path in order():
        for r in scan(path):
            r["file"] = fname
            r["big"] = int(r["rows"] >= 4 and r["cols"] >= 4)
            r["under"] = int(r["gap"] != "" and int(r["gap"]) == 0)
            r["cand"] = int(r["big"] and not r["caption"] and not r["under"])
            rows.append(r)

    os.makedirs(OUTDIR, exist_ok=True)
    cols = ["file", "line", "heading", "rows", "cols", "header", "caption", "capkind",
            "gap", "near", "big", "under", "cand"]
    with open(os.path.join(OUTDIR, "tables.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)

    caps = sorted({r["caption"] for r in rows if r["caption"]})
    numbered = [r for r in rows if re.fullmatch(r"[0-9]{1,3}b?", r["caption"] or "")]
    cand = [r for r in rows if r["cand"]]
    big = [r for r in rows if r["big"]]

    md = ["# 表册盘面（脚本生成，勿手改）", "",
          "> 来源：`analysis/derive_tables.py`；逐表账在 `data/derived/tables.csv`。口径见脚本 docstring。", "",
          f"- 管道表 **{len(rows)}**；带可指认位置（题注或标题下）**{len(rows) - len(cand) - sum(1 for r in rows if not r['big'])}**；"
          f"数据表（≥4×4）**{len(big)}**；**续编候选 {len(cand)}**。",
          f"- 正文表号题注：{', '.join(caps)}。", "",
          "## 一　续编候选（埋进正文、无题注、不在标题下）", "",
          "| 位置 | 行×列 | 所在节 | 表头 | 近邻表号 |", "|---|---|---|---|---|"]
    for r in cand:
        md.append(f"| {r['file']}:{r['line']} | {r['rows']}×{r['cols']} | {r['heading'][:26]} | "
                  f"{r['header'][:54]} | {r['near']} |")
    md += ["", "## 二　有题注的表", "", "| 位置 | 号 | 行×列 |", "|---|---|---|"]
    for r in rows:
        if r["caption"]:
            md.append(f"| {r['file']}:{r['line']} | {r['caption']} | {r['rows']}×{r['cols']} |")
    md += ["", "## 三　数据表但在标题下（位置由节号指认，不进候选）", "",
           "| 位置 | 行×列 | 节 |", "|---|---|---|"]
    for r in rows:
        if r["big"] and r["under"]:
            md.append(f"| {r['file']}:{r['line']} | {r['rows']}×{r['cols']} | {r['heading'][:34]} |")
    open(os.path.join(ROOT, "analysis", "TABLES.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")

    numbers = sorted({int(r["caption"].rstrip("b")) for r in numbered})
    print(f"管道表 {len(rows)}｜数据表 {len(big)}｜续编候选 {len(cand)}")
    print(f"已有表号题注 {len(numbers)} 个：{numbers[0]}—{numbers[-1]}")
    print("wrote data/derived/tables.csv + analysis/TABLES.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
