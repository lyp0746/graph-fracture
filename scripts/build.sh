#!/usr/bin/env bash
# 一键构建：书稿转换 -> 印刷版 PDF -> 电子阅读版 PDF -> EPUB -> Markdown
# 与《粗码》同一套流程；本册图件已定稿，封面不再每次重建。
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
[ -f .env.build ] && . ./.env.build
PY="${PYTHON:-python}"

echo "== 1/4 印刷版（正式书稿版式）=="
"$PY" build_book.py --pdf

echo "== 2/4 电子阅读版 =="
"$PY" build_book.py --ereader --pdf

echo "== 3/4 EPUB 3 =="
"$PY" build_epub.py

echo "== 4/4 Markdown =="
"$PY" build_markdown.py

echo
echo "完成。产物："
ls -lh output/*.pdf output/*.epub output/*.html output/markdown/book.md 2>/dev/null || true
