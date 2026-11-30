#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""md → 系列底稿格式（source/*.html 片段 ＋ book/parts.json）。

为什么要它：系列里每本书的 `source/` 都是 **HTML 片段＋两个 json**（《粗码》即如此），
`build_book.py`／`make_atlas.py`／`make_reader.py` 都按这一套读。本书的底稿原来是
Markdown，工具链是自己的一套，产物与系列对不上。这一步把底稿本身换成系列格式。

映射（一条一条写死，不猜）：

| 原 Markdown | 系列格式 |
|---|---|
| `# 第 N 章　题` | 去掉（章标题由 `parts.json` ＋ `build_chapter_opener` 生成） |
| `## N.M　题` | `<h3 id="secN-M">N.M　题</h3>` |
| `### 题` | `<h4>题</h4>` |
| `**表 N　题**` ＋ 管道表 | `<table class="nat"><caption class="cap">表 N　题</caption><thead>…` |
| `![图 N.M　题](figNN_M.svg)` | `<figure><img src="assets/svg/figNN_M.svg" alt="图 N.M　题"><figcaption>图 N.M　题</figcaption></figure>` |
| `**一句话带走：**X` | `<div class="box box-takeaway"><b>一句话带走</b>　X</div>` |
| `**本章否证线…**` ＋ 列表 | `<div class="note"><b>本章否证线…</b><ol>…</ol></div>` |
| 章首第一条 `> …` | `<div class="epi"><p>…</p></div>` |
| 其余 | 由 `markdown` 库转 HTML，原样保留 |

跑法：`python analysis/md_to_source.py`（幂等：已存在的 .html 先备份到 `_temp/md-backup/` 再覆盖）。
"""
from __future__ import annotations

import glob
import json
import os
import re
import shutil
import sys

import markdown

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "source")
MDSRC = os.path.join(ROOT, "_temp", "md-src")
BACKUP = os.path.join(ROOT, "_temp", "md-backup")

MD_EXT = ["tables", "fenced_code", "sane_lists"]

PARTS = [("一 舞台", "舞台：两本账、一个差、一条判据", 1, 3),
         ("二 个人", "个人：切、记、忘、出手、分身", 4, 8),
         ("三 过缝的价", "过缝的价：断、搬、留、补", 9, 12),
         ("四 群体", "群体：三本账、转移、签名、代理、维护", 13, 17),
         ("五 演化", "演化：谱、窗口、两块性、级联、重连", 18, 23),
         ("六 社会", "社会：暗流、抽样、巡审、池子、证据、可测", 24, 30),
         ("七 文明", "文明：断代、模板、分辨率、词、边缘、多值", 31, 36),
         ("八 边界", "边界：缺的三处、会师、停在哪", 37, 39)]

FRONT = [("导论　两本账，一张图", "02-introduction.md", "front_introduction.html"),
         ("路线图", "00-roadmap.md", "front_roadmap.html"),
         ("图表速查", "01-figures-tables.md", "front_figures.html"),
         ("两书对偶", "03-dual.md", "front_dual.html"),
         ("内容提要", "00-abstract.md", "front_abstract.html")]
BACK = [("证据矩阵", "back_matrix.md", "back_matrix.html"),
        ("参考文献与来源", "back_references.md", "back_references.html"),
        ("术语表", "back_glossary.md", "back_glossary.html"),
        ("主题索引", "back_index.md", "back_index.html"),
        ("阅读指南", "back_guide.md", "back_guide.html"),
        ("结论", "back_conclusion.md", "back_conclusion.html"),
        ("后记", "back_postscript.md", "back_postscript.html")]


def backup(path: str):
    os.makedirs(BACKUP, exist_ok=True)
    if not os.path.exists(path):
        return
    dst = os.path.join(BACKUP, os.path.basename(path))
    if not os.path.exists(dst):
        shutil.copy2(path, dst)


def pipe_table_to_html(block: str, caption: str) -> str:
    rows = [r.strip().strip("|").split("|") for r in block.strip().split("\n") if r.strip().startswith("|")]
    rows = [[c.strip() for c in r] for r in rows]
    rows = [r for r in rows if not all(re.fullmatch(r"[-: ]*", c) for c in r)]
    if not rows:
        return ""
    head, body = rows[0], rows[1:]
    md = markdown.Markdown(extensions=MD_EXT)

    def cell(c):
        md.reset()
        return md.convert(c).strip()

    out = ['<table class="nat">']
    if caption:
        out.append(f'<caption class="cap">{caption}</caption>')
    out.append("<thead><tr>" + "".join(f"<th>{cell(c)}</th>" for c in head) + "</tr></thead>")
    out.append("<tbody>")
    for r in body:
        out.append("<tr>" + "".join(f"<td>{cell(c)}</td>" for c in r) + "</tr>")
    out.append("</tbody></table>")
    return "\n".join(out)


def convert(text: str, is_chapter: bool) -> str:
    lines = text.replace("\r\n", "\n").split("\n")
    out, buf = [], []
    md = markdown.Markdown(extensions=MD_EXT)

    def flush():
        nonlocal buf
        if not buf:
            return
        block = "\n".join(buf).strip()
        buf = []
        if not block:
            return
        md.reset()
        out.append(md.convert(block))

    i = 0
    # 章首题记：第一个 blockquote 且在最前面，转 epi
    while i < len(lines):
        ln = lines[i]
        if re.match(r"^#\s*第\s*\d+\s*章", ln) or ln.startswith("# "):
            i += 1
            continue
        m = re.match(r"^\*\*表\s*([0-9A-Za-z.]+)\u3000(.+?)\*\*$", ln.strip())
        if m:
            flush()
            cap = f"表 {m.group(1)}　{m.group(2)}"
            j = i + 1
            tbl = []
            while j < len(lines) and (lines[j].strip().startswith("|") or not lines[j].strip()):
                if lines[j].strip().startswith("|"):
                    tbl.append(lines[j])
                j += 1
            out.append(pipe_table_to_html("\n".join(tbl), cap))
            i = j
            continue
        if ln.strip().startswith("|"):
            tbl = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                tbl.append(lines[i])
                i += 1
            flush()
            out.append(pipe_table_to_html("\n".join(tbl), ""))
            continue
        m = re.match(r"^!\[([^\]]*)\]\((fig[^)]+\.svg)\)\s*$", ln.strip())
        if m:
            flush()
            alt, fn = m.group(1), m.group(2)
            out.append(f'<figure><img src="assets/svg/{fn}" alt="{alt}">'
                       f'<figcaption>{alt}</figcaption></figure>')
            i += 1
            continue
        if re.match(r"^```", ln.strip()):
            flush()
            i += 1
            code = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code.append(lines[i])
                i += 1
            i += 1
            out.append('<pre><code>' + "\n".join(code).replace("<", "&lt;") + "</code></pre>")
            continue
        if re.match(r"^##\s*\d+\.\d+", ln):
            flush()
            num = re.match(r"^##\s*(\d+)\.(\d+)", ln).groups()
            title = ln[len("## "):].strip()
            out.append(f'<h3 id="sec{num[0]}-{num[1]}">{title}</h3>')
            i += 1
            continue
        if ln.startswith("### "):
            flush()
            out.append(f'<h4>{ln[4:].strip()}</h4>')
            i += 1
            continue
        buf.append(ln)
        i += 1
    flush()
    html = "\n".join(x for x in out if x)

    # ① 主提问框 / 本章主张 / 本章记号 → 系列盒子
    html = re.sub(r"<p><strong>主提问框</strong></p>\s*<p>(.*?)</p>",
                  lambda m: '<div class="box box-question"><b>主提问框</b>　' + m.group(1) + "</div>",
                  html, flags=re.S)
    html = re.sub(r"<p><strong>本章主张[。：]?</strong>\s*(.*?)</p>",
                  lambda m: '<div class="box box-do"><b>本章主张</b>　' + m.group(1) + "</div>",
                  html, flags=re.S)
    html = re.sub(r"<p><strong>(本章记号[^<]*?)[。：]?</strong>\s*(.*?)</p>",
                  lambda m: '<div class="box box-ledger"><b>' + m.group(1).rstrip("。：") + '</b>　' + m.group(2) + "</div>",
                  html, flags=re.S)
    # ② 一句话带走 → box-takeaway（冒号在粗体内外两种写法都接）
    html = re.sub(r"<p><strong>一句话带走[：:]?\s*(.*?)</strong></p>",
                  lambda m: '<div class="box box-takeaway"><b>一句话带走</b>　' + m.group(1) + "</div>",
                  html, flags=re.S)
    html = re.sub(r"<p><strong>一句话带走</strong>[：:]\s*(.*?)</p>",
                  lambda m: '<div class="box box-takeaway"><b>一句话带走</b>　' + m.group(1) + "</div>",
                  html, flags=re.S)
    # ③ 分隔线不进片段
    html = re.sub(r"\n?<hr />\n?", "\n", html)
    # 本章否证线 → note
    html = re.sub(r"<p><strong>(本章否证线[^<]*)</strong></p>\s*<ol>(.*?)</ol>",
                  lambda m: '<div class="note"><b>' + m.group(1) + "</b><ol>" + m.group(2) + "</ol></div>",
                  html, flags=re.S)
    # 章首题记：第一个 blockquote
    if is_chapter:
        html = re.sub(r"^<blockquote>\s*(.*?)\s*</blockquote>",
                      lambda m: '<div class="epi">' + m.group(1) + "</div>", html, count=1, flags=re.S)
    return html


def main() -> int:
    os.makedirs(BACKUP, exist_ok=True)
    n = 0
    # 1) 卷首
    for title, mdname, outname in FRONT:
        p = os.path.join(MDSRC, mdname)
        if not os.path.exists(p):
            print("  ! 缺卷首", mdname)
            continue
        body = convert(open(p, encoding="utf-8").read(), False)
        backup(os.path.join(SRC, outname))
        open(os.path.join(SRC, outname), "w", encoding="utf-8", newline="\n").write(body + "\n")
        n += 1
    # 2) 章
    ch_meta = {}
    for no in range(1, 40):
        p = os.path.join(MDSRC, f"ch{no:02d}.md")
        if not os.path.exists(p):
            continue
        raw = open(p, encoding="utf-8").read()
        m = re.search(r"^#\s*第\s*\d+\s*章\u3000(.+)$", raw, re.M)
        title = m.group(1).strip() if m else f"第 {no} 章"
        secs = [re.sub(r"^##\s*", "", x.strip()) for x in re.findall(r"^##\s*\d+\.\d+\u3000.+$", raw, re.M)]
        body = convert(raw, True)
        backup(os.path.join(SRC, f"ch{no:02d}.html"))
        open(os.path.join(SRC, f"ch{no:02d}.html"), "w", encoding="utf-8", newline="\n").write(body + "\n")
        ch_meta[no] = {"title": title, "sections": secs}
        n += 1
    # 3) 附录
    app_meta = []
    for letter in "abcdef":
        p = os.path.join(MDSRC, f"appendix_{letter}.md")
        if not os.path.exists(p):
            continue
        raw = open(p, encoding="utf-8").read()
        m = re.match(r"^#\s*(.+)$", raw, re.M)
        title = m.group(1).strip() if m else f"附录 {letter.upper()}"
        body = convert(raw, False)
        # 片段里保留 h2.chapter（系列写法）
        head = f'<h2 class="chapter">{title}</h2>\n'
        body = re.sub(r"^<h1>.*?</h1>\s*", "", body)
        backup(os.path.join(SRC, f"appendix_{letter}.html"))
        open(os.path.join(SRC, f"appendix_{letter}.html"), "w", encoding="utf-8", newline="\n").write(head + body + "\n")
        app_meta.append(letter)
        n += 1
    # 4) 书后
    for title, mdname, outname in BACK:
        p = os.path.join(MDSRC, mdname)
        if not os.path.exists(p):
            print("  ! 缺书后", mdname)
            continue
        raw = open(p, encoding="utf-8").read()
        body = convert(raw, False)
        body = re.sub(r"^<h1>.*?</h1>\s*", "", body)
        backup(os.path.join(SRC, outname))
        open(os.path.join(SRC, outname), "w", encoding="utf-8", newline="\n").write(
            f'<h2 class="chapter">{title}</h2>\n' + body + "\n")
        n += 1

    # 5) book.json / parts.json（系列格式）
    meta = json.load(open(os.path.join(ROOT, "data", "book-meta.json"), encoding="utf-8"))
    json.dump(meta, open(os.path.join(SRC, "book.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    parts = []
    for pname, pdesc, a, b in PARTS:
        chs = []
        for no in range(a, b + 1):
            if no in ch_meta:
                chs.append({"no": str(no), "title": ch_meta[no]["title"], "file": f"ch{no:02d}.html",
                            "written": True, "sections": ch_meta[no]["sections"] + ["本章否证线", "本章文献"]})
        parts.append({"part": pname, "desc": pdesc, "intro": "", "summary": "", "chapters": chs})
    json.dump(parts, open(os.path.join(SRC, "parts.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"转换 {n} 个片段；book.json／parts.json 已写；md 备份在 _temp/md-backup/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
