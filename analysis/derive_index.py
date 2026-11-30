#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""全书总账索引：两段表号（底稿 0—45／印张 46—104）、各章字数、图。

- **底稿号** 0—45：一张数据底稿一个号。首引章与引次从正文现算（引次会因第 39 章的列举整体抬高）。
- **印张号** 46—104：页上那张表一个号。题名与所在章从 `**表 N　题名**` 题注现算，行×列取自
  `data/derived/tables.csv`（`analysis/derive_tables.py` 生成）。**题注是唯一来源**，这里不另存一份题名。

输出 `data/derived/index_tables.csv`、`index_chapters.csv`、`analysis/INDEX-BOOK.md`。
"""
from __future__ import annotations
import csv, glob, os, re, sys
sys.stdout.reconfigure(encoding="utf-8")
ROOT = r"D:\0_Article\graph-fracture"
SRC = os.path.join(ROOT, "source")
OUT = os.path.join(ROOT, "data", "derived")
ch = {}
TAG = re.compile(r"<[^>]+>")
FIGS = {}


def _plain(h: str) -> str:
    h = re.sub(r"</t[dh]>", "｜", h)
    h = TAG.sub("", h)
    return re.sub(r"[ \t]+", " ", h)


FIGRE = re.compile(r"assets/svg/[^\"\']*fig[^\"\']*\.svg")
for f in glob.glob(os.path.join(SRC, "ch*.html")):
    n = int(re.search(r"ch(\d+)", f).group(1))
    _raw = open(f, encoding="utf-8").read()
    ch[n] = _plain(_raw)
    FIGS[n] = len(set(FIGRE.findall(_raw)))
rows = []
for t in range(46):
    first, cnt = None, 0
    for n in sorted(ch):
        k = len(re.findall(rf"表 {t}(?!\d)", ch[n]))
        cnt += k
        if k and first is None:
            first = n
    rows.append(dict(table=t, first_chapter=first, mentions=cnt))
with open(os.path.join(OUT, "index_tables.csv"), "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["table", "first_chapter", "mentions"]); w.writeheader(); w.writerows(rows)

# —— 印张号：题注是唯一来源
dims = {}
tf = os.path.join(OUT, "tables.csv")
if os.path.exists(tf):
    for r in csv.DictReader(open(tf, encoding="utf-8-sig")):
        dims[(r["file"], int(r["line"]))] = f"{r['rows']}×{r['cols']}"
prints = []
for f in sorted(glob.glob(os.path.join(SRC, "ch*.html"))) + sorted(glob.glob(os.path.join(SRC, "appendix_*.html"))):
    base = os.path.basename(f)
    for i, ln in enumerate(open(f, encoding="utf-8").read().replace("\r\n", "\n").split("\n")):
        m = re.match(r'<caption class="cap">表\s*(\d{2,3})\u3000(.+?)</caption>', ln.strip())
        if m and int(m.group(1)) >= 36:
            prints.append(dict(num=int(m.group(1)), title=m.group(2), where=base, line=i + 3,
                               dims=dims.get((base, i + 3), "")))
prints.sort(key=lambda r: r["num"])
with open(os.path.join(OUT, "index_prints.csv"), "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["num", "title", "where", "line", "dims"]); w.writeheader(); w.writerows(prints)

chs = []
for n in sorted(ch):
    chs.append(dict(chapter=n, han=len(re.findall(r"[\u4e00-\u9fff]", ch[n])),
                    figs=FIGS.get(n, 0)))
with open(os.path.join(OUT, "index_chapters.csv"), "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["chapter", "han", "figs"]); w.writeheader(); w.writerows(chs)
print("底稿号", len(rows), "｜印张题注", len(prints), "｜min first", min(r["first_chapter"] for r in rows))
print("chapters", len(chs), "words", sum(c["han"] for c in chs), "figs", sum(c["figs"] for c in chs))

KW = ["pi 账本（68 会话）", "断供价（Z）", "断点位置与串", "裁剪与断供（不可识别）", "两臂合成图",
      "重试等待与时间账", "生物阈值（6 条）", "等周指数（75 图）", "暗流（捷径）", "抽样审计",
      "断裂（k、c、K）", "市场价（463 模型）", "126 条主张", "30 道接缝", "受控对照（冷/热）",
      "物种-面积 z（30 集）", "λ₂ 上界与效率", "复发与判据", "窗口（W、R）", "集中容量（4.14×）",
      "塌陷（S）", "拆桥（级联）", "稀疏断裂（α 条件）", "重连（hub/bypass）", "分期（1500 三量）",
      "三本账", "三类转移", "跨格签名", "容量代理", "三种省法",
      "长时段分辨率", "翻译三层", "边缘", "词的年跨度", "三处缺口", "会师（k ≤ 2√c）", "上界族（四个版本）", "一阶摄动与 441", "容量当权喂给 λ₂", "容量 c 的三种定义", "块结构 × L", "预算—池子相图", "暗流的长度与 m′", "六种块拓扑", "真实网络检验", "m′ 曲面与线索"]
parts = [("一 舞台", 1, 3), ("二 个人", 4, 8), ("三 过缝的价", 9, 12), ("四 群体", 13, 17),
         ("五 演化", 18, 23), ("六 社会", 24, 30), ("七 文明", 31, 36), ("八 边界", 37, 39)]
L = ["# 《裂图》总账索引", "",
     f"{len(chs)} 章 / {sum(c['han'] for c in chs)} 汉字 / {sum(c['figs'] for c in chs)} 图（章内）+ 4 图（卷首与附录）/ 底稿号 46 个 + 印张号 {len(prints)} 张（36—104）。", "",
     "## 一 底稿号（0—45）：数据落地的登记号", "", "| 表 | 首引章 | 内容 | 引用次数 |", "|---|---|---|---|"]
for r, kw in zip(rows, KW):
    L.append(f"| {r['table']} | 第 {r['first_chapter']} 章 | {kw} | {r['mentions']} |")
L += ["", "## 二 印张号（36—104）：页上那张表", "",
      "| 表 | 题名 | 所在 | 行×列 |", "|---|---|---|---|"]
for r in prints:
    L.append(f"| {r['num']} | {r['title']} | {r['where'][:-3]} | {r['dims']} |")
L += ["", "## 三 各章体量", "", "| 部分 | 章 | 汉字 | 图 |", "|---|---|---|---|"]
for name, a, b in parts:
    sub = [c for c in chs if a <= c["chapter"] <= b]
    if sub:
        L.append(f"| {name} | {a}—{b} | {sum(c['han'] for c in sub)} | {sum(c['figs'] for c in sub)} |")
L += ["", "## 四 符号表", "",
      "| 符号 | 含义 | 出现 |", "|---|---|---|",
      "| k | 格数（码的粗细） | 第 3、4、8 章 |",
      "| c | 单缝容量（核实能力）；本书从未独立测过 | 第 3、8、16、38 章 |",
      "| L = Vol/Cap | 接缝负载 | 第 3 章 |",
      "| λ₂ | 代数连通度 | 第 18 章起 |",
      "| λ₃ | 第三特征值；S = λ₃/λ₂ 量两块性 | 第 21 章 |",
      "| K_island | 孤岛数（第 3 章定理 7、第 38 章会师） | 第 3、29、38 章 |",
      "| K_code | 码的上限（五道防线取 min，个位数） | 第 8 章 |",
      "| κ | 捷径捕获率 0.0137 | 第 25 章 |",
      "| m′ | 每条暗流的暗边数（q=1% 时 1.23，随 q 升到 1.92） | 第 26 章 |",
      "", "## 五 七条边界", "",
      "1. 结论强度 ≤ 证据强度；C 级只证模型自洽。",
      "2. 不借兰道尔、不借广相/量场；外部系统只作内部地图。",
      "3. 不焊假常数：7±2、150、0.25 只到“相容”。",
      "4. 承载力只有代理（R4），没有独立测量。",
      "5. 群体层是“换一个记账单位重读”，不是多主体实验。",
      "6. 长时段只能用“刀”代理，不是历史速率。",
      "7. 已发布的数与名不改；修订只发新版本。", ""]
open(r"D:\0_Article\graph-fracture\analysis\INDEX-BOOK.md", "w", encoding="utf-8").write("\n".join(L))
print("wrote INDEX-BOOK.md")
