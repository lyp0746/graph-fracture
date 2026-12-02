#!/usr/bin/env bash
# 组装可发布交付包（仅读者可见内容）。BASE 可覆盖。
# 与《粗码》同一口径：先构建，再由 scripts/build_release.py 一次生成
# 主文件＋MANIFEST.txt（含 SHA256 与页数）＋SHA256SUMS。
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
[ -f .env.build ] && . ./.env.build
PY="${PYTHON:-/mnt/d/0_Code/Iris Series/.venv/Scripts/python.exe}"

echo "== 构建最新产物 =="
bash scripts/build.sh >/dev/null

echo "== 刷新结构地图与阅读页 =="
"$PY" ../_series/tools/make_atlas.py graph-fracture
"$PY" ../_series/tools/make_reader.py graph-fracture
# 旧页已停用（三合一）：cp interactive/graph-fracture-explorer.html assets/graph-fracture-explorer.html
# 旧页已停用（三合一）：cp assets/graph-fracture-reader.html interactive/graph-fracture-reader.html
"$PY" ../_series/tools/inject_formula_lab.py graph-fracture

echo "== 组装 release/ =="
"$PY" scripts/build_release.py

BAD=$(find release -type f \( -name '*.py' -o -name '*.json' -o -name '*.xlsx' -o -name '*.csv' \) || true)
[ -n "$BAD" ] && { echo "ERROR: 发布包含非发布内容："; echo "$BAD"; exit 1; }
echo "== release/ 已生成 =="; ls -lh release
