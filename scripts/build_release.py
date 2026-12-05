#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""重建 release/（读者可见交付包）—— 一源一轮，不手抄。

与《粗码》（resolution-grain）同一套交付口径：
  14 个主文件 + 分章 Markdown 目录 + MANIFEST.txt（字节数＋SHA256 前 16 位＋页数）
  + SHA256SUMS（全 64 位）。本书没有卷首合册，故无 *-print-combined.pdf。

来源（唯一）：
  output/book.pdf                 -> graph-fracture-print.pdf
  output/book-ereader.pdf         -> graph-fracture-ereader.pdf
  output/book.epub                -> graph-fracture.epub
  output/book.html                -> graph-fracture.html
  output/book-ereader.html        -> graph-fracture-ereader.html
  output/markdown/                -> graph-fracture.md + graph-fracture-markdown/
  assets/svg/cover.svg            -> cover.svg
  assets/<repo>-station.html      -> graph-fracture-station.html（三合一后唯一一张页）
  assets/charts|svg + 地图/阅读页  -> visuals -> graph-fracture-visuals.zip
  README.md                       -> release/README.md
  docs/RELEASE-NOTES.md           -> release/修订说明.md
  docs/DATA-GAPS.md               -> release/数据缺口清单.md
  docs/REQUESTS.md                -> release/欢迎补充数据.md

用法：  "$PY" scripts/build_release.py
"""
from __future__ import annotations

import hashlib
import json
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output"
REL = ROOT / "release"
SLUG = "graph-fracture"

book = json.loads((ROOT / "source" / "book.json").read_text(encoding="utf-8"))
DATE = book.get("date", "")

# 名称 -> 来源（None 表示由本脚本就地生成，只校验存在）
MAIN = [
    ("README.md", ROOT / "README.md"),
    ("cover.svg", ROOT / "assets" / "svg" / "cover.svg"),
    (f"{SLUG}.html", OUT / "book.html"),
    (f"{SLUG}-ereader.html", OUT / "book-ereader.html"),
    (f"{SLUG}-print.pdf", OUT / "book.pdf"),
    (f"{SLUG}-ereader.pdf", OUT / "book-ereader.pdf"),
    (f"{SLUG}.epub", OUT / "book.epub"),
    (f"{SLUG}.md", OUT / "markdown" / "book.md"),
    (f"{SLUG}-markdown.zip", None),
    (f"{SLUG}-visuals.zip", None),
    (f"{SLUG}-station.html", ROOT / "assets" / f"{SLUG}-station.html"),
    ("修订说明.md", ROOT / "docs" / "RELEASE-NOTES.md"),
    ("数据缺口清单.md", ROOT / "docs" / "DATA-GAPS.md"),
    ("欢迎补充数据.md", ROOT / "docs" / "REQUESTS.md"),
]

# 清单里的说明行（与实物一一对应；页数由 PDF 实测）
DESC = {
    "README.md": "仓库首页",
    "cover.svg": "封面",
    f"{SLUG}.html": "网页版",
    f"{SLUG}-ereader.html": "网页版（电子阅读版式）",
    f"{SLUG}-print.pdf": "印刷版 PDF（A4，独册，{print} 页）",
    f"{SLUG}-ereader.pdf": "电子阅读版 PDF（重排单册，{er} 页）",
    f"{SLUG}.epub": "EPUB 3",
    f"{SLUG}.md": "合并 Markdown",
    f"{SLUG}-markdown.zip": "分章 Markdown（压缩包）",
    f"{SLUG}-visuals.zip": "可视化包（图件＋结构地图）",
    f"{SLUG}-explorer.html": "结构地图（单文件，零依赖）",
    f"{SLUG}-reader.html": "阅读页（三档＋章末审问卡）",
    "修订说明.md": "本版改了什么",
    "数据缺口清单.md": "本书的缺口、边界与可改写条件",
    "欢迎补充数据.md": "想帮忙的话",
}


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def zip_dir(src: Path, dst: Path) -> None:
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(src.rglob("*")):
            if p.is_file():
                z.write(p, p.relative_to(src).as_posix())


def pages(path: Path) -> int:
    try:
        from pypdf import PdfReader
        return len(PdfReader(str(path)).pages)
    except Exception:
        return 0


def main() -> int:
    REL.mkdir(exist_ok=True)

    # 1) 先做两个由目录派生的包（MAIN 里只校验存在）
    md_dir = REL / f"{SLUG}-markdown"
    if md_dir.exists():
        shutil.rmtree(md_dir)
    shutil.copytree(OUT / "markdown", md_dir)
    zip_dir(OUT / "markdown", REL / f"{SLUG}-markdown.zip")

    vis = OUT / "viz-release"
    if vis.exists():
        shutil.rmtree(vis)
    (vis / "charts").mkdir(parents=True)
    (vis / "svg").mkdir(parents=True)
    for p in sorted((ROOT / "assets" / "charts").glob("*.png")):
        shutil.copy2(p, vis / "charts" / p.name)
    for p in sorted((ROOT / "assets" / "svg").glob("*.svg")):
        shutil.copy2(p, vis / "svg" / p.name)
    # 三合一后只有一张工作台页；旧的 explorer / reader 若存在也一并带上
    for name in (f"{SLUG}-station.html", f"{SLUG}-explorer.html", f"{SLUG}-reader.html"):
        src = ROOT / "assets" / name
        if src.exists():
            shutil.copy2(src, vis / name)
    zip_dir(vis, REL / f"{SLUG}-visuals.zip")

    # 2) 主文件（有来源的复制；无来源的必须已存在，不静默跳过）
    for name, src in MAIN:
        dst = REL / name
        if src is not None:
            if not src.exists():
                raise SystemExit(f"缺来源：{src}")
            shutil.copy2(src, dst)
        elif not dst.exists():
            raise SystemExit(f"缺文件：{name}")

    # 3) 分章 Markdown 目录已在第 1 步重建

    n_print = pages(REL / f"{SLUG}-print.pdf")
    n_er = pages(REL / f"{SLUG}-ereader.pdf")
    rows = []
    for name, _ in MAIN:
        p = REL / name
        rows.append((name, p.stat().st_size, sha(p)))

    with (REL / "MANIFEST.txt").open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(f"# {SLUG} — 发布包清单（{DATE}）\n")
        fh.write(f"# 印刷版 {n_print} 页 ／ 阅读版 {n_er} 页\n")
        fh.write("# 路径\t字节数\tSHA256 前 16 位\t说明\n")
        for (name, size, h), _ in zip(rows, MAIN):
            d = DESC.get(name, "").format(print=n_print, er=n_er)
            fh.write(f"{name}\t{size}\t{h[:16]}\t{d}\n")
        fh.write(f"{SLUG}-markdown/\t-\t-\t分章 Markdown（目录）\n")
        fh.write("\n不包含：analysis/ 脚本、data/ 原始数据、source/ 源文件、*.py。\n")

    with (REL / "SHA256SUMS").open("w", encoding="utf-8", newline="\n") as fh:
        for name, _, h in rows:
            fh.write(f"{h}  {name}\n")

    print(f"release: {len(rows)} 主文件（印刷 {n_print} / 阅读 {n_er} 页）")
    print(f"visuals: {len(list(vis.rglob('*')))} 条")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
