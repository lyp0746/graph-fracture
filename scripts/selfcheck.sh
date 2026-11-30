#!/usr/bin/env bash
# 本书六项自查（收口用；本书不在 _series/lint 的 24 件之内，所以另立一条）
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
PY="${PYTHON:-/mnt/d/0_Code/Iris Series/.venv/Scripts/python.exe}"
export PYTHONIOENCODING=utf-8
fail=0
say() { printf '\n== %s\n' "$1"; }

say "1/6 结构：章数／节号／表号／图号／禁词／残留"
"$PY" analysis/audit_midterm.py || fail=1

say "2/6 表册索引"
"$PY" analysis/derive_index.py || fail=1

say "3/6 密度：加粗、段落中位、每章节数"
"$PY" - <<'PY'
import glob, io, re, statistics as st
def cn(s): return len(re.findall(r"[\u4e00-\u9fff]", re.sub(r"<[^>]+>", "", s)))
body, secs, paras = 0, {}, []
for f in sorted(glob.glob("source/ch*.html")):
    s = io.open(f, encoding="utf-8").read()
    body += cn(s)
    secs[f.split("/")[-1]] = len(re.findall(r'<h3 id=', s))
    paras += [cn(p) for p in re.findall(r"<p[^>]*>(.*?)</p>", s, re.S) if 40 <= cn(p) <= 900]
print(f"正文 {body:,} 汉字｜节 {sum(secs.values())}｜段落中位 {int(st.median(paras))} 字｜长段(>900) {sum(1 for p in paras if p>900)}")
print(f"加粗 {sum(io.open(f,encoding='utf-8').read().count('<b>') for f in glob.glob('source/ch*.html'))} 处")
PY

say "4/6 章节长度（底线 5,000）"
"$PY" - <<'PY'
import glob, re
v=[]
for f in sorted(glob.glob("source/ch*.html")):
    n=len(re.findall(r"[\u4e00-\u9fff]", re.sub(r"<[^>]+>","",open(f,encoding="utf-8").read())))
    v.append((n,f.split("/")[-1]))
v.sort()
print("最短", v[0], "｜最长", v[-1], "｜低于 5,000:", [x for x in v if x[0]<5000] or "无")
PY

say "5/6 产物（有就查）"
if [ -f output/book.pdf ]; then ls -lh output/book.pdf output/book-ereader.pdf output/book.epub 2>/dev/null | awk '{print "  ",$5,$9}'; else echo "  （未构建）"; fi

say "6/6 交付包"
if [ -d release ] && [ "$(ls -A release 2>/dev/null)" ]; then ls -1 release | sed 's/^/  /'; else echo "  （未组装）"; fi

echo
[ "$fail" = 0 ] && echo "自查通过" || echo "自查有失败项"
exit "$fail"
