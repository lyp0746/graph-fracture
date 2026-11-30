#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""中期大合卷审计（第 1–32 章）。输出 analysis/AUDIT.md（单文件，每次覆盖；日期在文件内，不在文件名里）。

七项：禁词与已被否的概念、图链与 XML、跨章引用、承重读数与分母、表号、字数盘点、**重复段落**。
只读源文件，不改任何正文。
"""
from __future__ import annotations

import glob
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "source")
OUT = os.path.join(HERE, "..", "analysis", "AUDIT.md")
CHECKLIST = os.path.join(HERE, "..", "校对清单.md")
RESULTS = os.path.join(HERE, "results")

BAN = ("必然", "注定", "不可避免", "死路")
REJECT = {
    "越加固越脆": "第 9/19 章已否",
    "22 倍": "已拒（第 28 章用 20.2 倍）",
    "59.7%": "已拒（位置中位，非介数峰值）",
    "宿命": "禁词",
    "兰道尔": "防火墙",
    "Landauer": "防火墙",
}
PARTS = {
    "一 舞台": range(1, 4), "二 个人": range(4, 9), "三 过缝的价": range(9, 13),
    "四 群体": range(13, 18), "五 演化": range(18, 24), "六 社会": range(24, 31),
    "七 文明": range(31, 37), "八 边界": range(37, 40),
}


TAG = re.compile(r"<[^>]+>")


def _plain(html: str) -> str:
    """把 HTML 片段切成"能数的正文"：去标签、压空白，表格单元用 ｜ 隔开。"""
    s = re.sub(r"</t[dh]>", "｜", html)
    s = re.sub(r"</(p|tr|h[1-6]|li|div|figure|figcaption|caption)>", "\n", s)
    s = TAG.sub("", s)
    s = s.replace("&nbsp;", " ").replace("&gt;", ">").replace("&lt;", "<").replace("&amp;", "&")
    return re.sub(r"[ \t]+", " ", s)


def load():
    """书的底稿是 source/*.html 片段（系列格式）：返回 (纯文本, 原件) 两本。"""
    plain, raw = {}, {}
    for f in sorted(glob.glob(os.path.join(SRC, "ch*.html"))):
        n = int(re.search(r"ch(\d+)", os.path.basename(f)).group(1))
        s = open(f, encoding="utf-8").read()
        raw[n] = s
        plain[n] = _plain(s)
    return plain, raw


def han(s):
    return len(re.findall(r"[\u4e00-\u9fff]", s))



def main() -> int:
    ch, RAW = load()
    L = ["# 中期大合卷审计（第 1–32 章）", "",
         "> 脚本：`analysis/audit_midterm.py`。只读，不改正文。", ""]

    # —— 1 禁词与被否概念
    L += ["## 一　禁词与被否概念", "", "| 词 | 命中 | 位置 |", "|---|---|---|"]
    hits = 0
    for w in BAN:
        loc = [(n, i + 1) for n, t in ch.items() for i, line in enumerate(t.split("\n")) if w in line]
        hits += len(loc)
        L.append(f"| {w} | {len(loc)} | {loc if loc else '—'} |")
    for w, why in REJECT.items():
        loc = [(n, i + 1) for n, t in ch.items() for i, line in enumerate(t.split("\n")) if w in line]
        L.append(f"| {w}（{why}） | {len(loc)} | {loc if loc else '—'} |")
    L += ["", f"**禁词命中合计：{hits}**（要求 0）。", ""]

    # —— 2 图链与 XML
    L += ["## 二　图链与 XML", ""]
    links, bad_link, orphans = [], [], []
    for n, t in RAW.items():
        for g in re.findall(r"<img[^>]+src=\"(?:\\./)?assets/svg/([^\"]+\.svg)\"", t):
            ok = os.path.exists(os.path.join(SRC, "..", "assets", "svg", g))
            links.append((n, g, ok))
            if not ok:
                bad_link.append((n, g))
    xmlbad = []
    figs = sorted(glob.glob(os.path.join(SRC, "..", "assets", "svg", "*.svg")))
    for f in figs:
        try:
            ET.parse(f)
        except Exception as e:  # noqa: BLE001
            xmlbad.append((os.path.basename(f), str(e)))
    used = {g for _, g, _ in links}
    # 卷首与附录也引图（图 R.1／R.2、图 B.1／B.2），算进"被引用"，否则会误报孤儿
    for extra in (glob.glob(os.path.join(SRC, "front", "*.md"))
                  + glob.glob(os.path.join(SRC, "front", "*.html"))
                  + glob.glob(os.path.join(SRC, "front_*.md"))
                  + glob.glob(os.path.join(SRC, "front_*.html"))
                  + glob.glob(os.path.join(SRC, "appendix_*.md"))
                  + glob.glob(os.path.join(SRC, "appendix_*.html"))):
        t = open(extra, encoding="utf-8").read()
        for g in re.findall(r"<img[^>]+src=\"(?:\\./)?assets/svg/([^\"]+\.svg)\"", t):
            links.append((0, g, os.path.exists(os.path.join(SRC, "..", "assets", "svg", g))))
            used.add(g)
    for f in figs:
        b = os.path.basename(f)
        # 封面与部分扉页插图由构建器引用，不在正文片段里，不算孤儿
        if b == "cover.svg" or b.startswith("part-"):
            continue
        if b not in used:
            orphans.append(b)
    L += [f"- 图链接 {len(links)} 条，缺失 {len(bad_link)}：{bad_link or '—'}",
          f"- SVG 文件 {len(figs)} 个，XML 解析失败 {len(xmlbad)}：{xmlbad or '—'}",
          f"- 未被正文引用的图 {len(orphans)}：{orphans or '—'}", ""]

    # —— 3 跨章引用
    L += ["## 三　跨章引用", ""]
    dangling = []
    sec_ok = 0
    for n, t in RAW.items():
        for m in re.finditer(r"第 (\d+) 章(\s+(\d+)\.(\d+) 节)?", t):
            k = int(m.group(1))
            if k not in ch:
                dangling.append((n, f"第 {k} 章", "章不存在"))
                continue
            if m.group(3):
                sec = f"{m.group(3)}.{m.group(4)}"
                if f"sec{sec.replace(chr(46), chr(45))}" not in RAW[k]:
                    dangling.append((n, f"第 {k} 章 {sec} 节", "节不存在"))
                else:
                    sec_ok += 1
        for m in re.finditer(r"(?<![第 ])(\d+)\.(\d+) 节", t):
            sec = f"{m.group(1)}.{m.group(2)}"
            owner = int(m.group(1))
            if owner in ch and f"sec{sec.replace(chr(46), chr(45))}" in RAW[owner]:
                sec_ok += 1
    L += [f"- 可解析的「第 N 章 M.K 节」引用：{sec_ok} 处", f"- 悬空引用：{len(dangling)}：{dangling or '—'}", ""]

    # —— 4 承重读数与分母
    L += ["## 四　承重读数与分母", ""]
    checks = [
        ("工具失败 4.60%", r"4\.60%", "4.59%"),
        ("工具失败分子分母", r"1,?450\s*/\s*31,?509", None),
        ("介数守恒 14,400", r"14,400", None),
        ("同刀异名 53.9%", r"53\.9%", None),
        ("同刀异名 360/668", r"360\s*/\s*668", None),
        ("原稿 63%", r"63%", None),
        ("时间账 8.90%", r"8\.90%", None),
        ("表 5 的 8.87%", r"8\.87%", None),
        ("签名 0/68", r"0\s*/\s*68", None),
        ("合并 ρ 0.907", r"0\.907", None),
        ("A 臂 −0.46", r"−0\.46|−\.46", None),
        ("B 臂 −0.945", r"−0\.945", None),
        ("hub 12/12", r"12\s*/\s*12", None),
        ("新断口 1.569", r"1\.569", None),
        ("独吞 38.8%", r"38\.8%", None),
    ]
    L += ["| 读数 | 命中章 | 反例 |", "|---|---|---|"]
    for name, pat, anti in checks:
        where = [n for n, t in ch.items() if re.search(pat, t)]
        a = [n for n, t in ch.items() if anti and re.search(anti, t)]
        L.append(f"| {name} | {where} | {a or '—'} |")

    # 疑似无分母的百分数（±40 字符内没有 '/' 或 '分母' 或 '占'）
    L += ["", "### 疑似无分母的百分数（±40 字符内无 `/`、`分母`、`占`）", ""]
    suspects = []
    for n, t in ch.items():
        for m in re.finditer(r"[\d.]+%", t):
            a, b = max(0, m.start() - 40), m.end() + 40
            ctx = t[a:b]
            line = t[max(0, t.rfind("\n", 0, m.start()) + 1): t.find("\n", m.end())]
            if line.strip().startswith("|"):
                continue
            if re.search(r"/|分母|占|比|中位|均值|共|里|内", ctx):
                continue
            if re.search(r"若|阈值|≤|≥|<|>", ctx):
                continue
            if re.search(r"\d", ctx.replace(m.group(0), "")):
                continue
            suspects.append((n, m.group(0), ctx.replace("\n", " ")[:70]))
    L += [f"共 {len(suspects)} 处（需人工判读，含阈值与假设值）：", ""]
    for n, p, c in suspects[:40]:
        L.append(f"- 第 {n} 章 `{p}`：…{c}…")
    L.append("")

    # —— 5 表号
    L += ["## 五　表号", ""]
    nums = Counter()
    for n, t in ch.items():
        for m in re.finditer(r"表 (\d+)", t):
            nums[int(m.group(1))] += 1
    mx = max(nums)
    missing = [i for i in range(0, mx + 1) if i not in nums]
    L += [f"- 引用到的表号：0–{mx}", f"- 从未被引用的表号：{missing}", ""]

    # —— 6 重复段落（连续 ≥3 行，跨章也算）
    L += ["## 六　重复段落", "",
          "同一条线连续 3 行以上出现两次，就是“同一件事写了两遍”。判据写死在这里：", "",
          "1. 只比**非空行**，归一化去掉行首行尾空白、把多个空格压成一个；",
          "2. 纯分隔行（只由 `|`、`-`、`:` 组成）不参与，避免表格线互相撞；",
          "3. 每行至少 8 个字符，避免“本章小结”“一句话带走”这类短标签误报；",
          "4. 窗口取 3 行：命中即报，位置给全部出现处。", ""]
    sep_re = re.compile(r"^[|\-: ]+$")

    def norm_lines(txt):
        out = []
        for i, line in enumerate(txt.split("\n")):
            s = " ".join(line.split())
            if not s or sep_re.match(s) or len(s) < 8:
                continue
            out.append((i + 1, s))
        return out

    grams = defaultdict(list)
    for n, t in ch.items():
        ns = norm_lines(t)
        for k in range(len(ns) - 2):
            grams[(ns[k][1], ns[k + 1][1], ns[k + 2][1])].append((n, ns[k][0]))
    dups = [(locs, key) for key, locs in grams.items() if len(locs) > 1]
    dups.sort(key=lambda x: (-sum(len(k) for k in x[1]), x[0]))
    L += [f"共 **{len(dups)}** 组三行重叠（连续 3 行完全相同）：", ""]
    for locs, key in dups[:30]:
        where = "；".join(f"第 {n} 章 第 {ln} 行" for n, ln in locs)
        L.append(f"- {where}")
        L.append(f"  > {key[0][:60]}")
    L.append("")

    # 两行窗口：只报不判——章首引语、同一算式的复述是这本书的写法，不是错
    g2 = defaultdict(list)
    for n, t in ch.items():
        ns = norm_lines(t)
        for k in range(len(ns) - 1):
            g2[(ns[k][1], ns[k + 1][1])].append((n, ns[k][0]))
    dups2 = [(v, k) for k, v in g2.items() if len(v) > 1]
    dups2.sort(key=lambda x: -sum(len(s) for s in x[1]))
    L += [f"**两行窗口的提示级呼应：{len(dups2)} 组**（章首引语、同一算式的复述属有意，判读时先看上下文）：", ""]
    for locs, key in dups2[:10]:
        where = "；".join(f"第 {n} 章 第 {ln} 行" for n, ln in locs)
        L.append(f"- {where}：`{key[0][:48]}`")
    L.append("")

    # —— 7 字数盘点
    L += ["## 七　字数与体量", ""]
    L += ["| 部分 | 章 | 汉字 | 均 | 极差 |", "|---|---|---|---|---|"]
    for pname, rng in PARTS.items():
        ns = [n for n in rng if n in ch]
        if not ns:
            continue
        vs = [han(ch[n]) for n in ns]
        L.append(f"| {pname} | {ns[0]}–{ns[-1]} | {sum(vs)} | {round(sum(vs) / len(vs))} | {min(vs)}–{max(vs)} |")
    tot = sum(han(t) for t in ch.values())
    L += ["", f"- 全书：{len(ch)} 章、{tot} 汉字、{len(figs)} 图"]
    L.append("")

    open(OUT, "w", encoding="utf-8").write("\n".join(L))
    os.makedirs(RESULTS, exist_ok=True)
    json.dump({"ban": hits, "fig_links": len(links), "fig_missing": bad_link,
               "svg_xml_fail": xmlbad, "orphan_figs": orphans, "dangling_refs": dangling,
               "table_numbers_missing": missing, "no_denominator_suspects": len(suspects),
               "duplicate_blocks": len(dups), "han": tot, "chapters": len(ch)},
              open(os.path.join(RESULTS, "audit.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("wrote", OUT)
    print("禁词", hits, "| 图链", len(links), "缺失", len(bad_link), "| XML 失败", len(xmlbad), "| 孤儿图", len(orphans))
    print("悬空引用", dangling)
    print("表号缺失", missing, "| 疑似无分母", len(suspects), "| 重复段", len(dups))
    print("章", len(ch), "汉字", tot)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
