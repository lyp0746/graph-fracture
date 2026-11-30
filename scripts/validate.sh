#!/usr/bin/env bash
# 质量门禁：术语/编号/交叉引用校对 + EPUB 结构校验
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
[ -f .env.build ] && . ./.env.build
PY="${PYTHON:-python}"

echo "== 全书校对 =="
"$PY" analysis/audit_midterm.py

echo "== 结构断言（CSV／图／章数／表号两段）=="
"$PY" - <<'PY'
import csv, glob, hashlib, os, re, sys
import xml.etree.ElementTree as ET
sys.stdout.reconfigure(encoding="utf-8")
bad=[]; n_csv=0
for f in sorted(glob.glob("data/derived/*.csv")):
    n_csv+=1
    if len(list(csv.reader(open(f,encoding="utf-8-sig"))))<2: bad.append("CSV 只有表头: "+f)
man="data/derived/MANIFEST_SNAPSHOT.sha256"
if os.path.exists(man):
    if open(man).read().split()[0] != hashlib.sha256(open("data/derived/MANIFEST_SNAPSHOT.tsv","rb").read()).hexdigest():
        bad.append("MANIFEST 哈希不符")
figs=sorted(glob.glob("assets/svg/fig*.svg"))
for f in figs:
    try: ET.parse(f)
    except Exception: bad.append("SVG 解析失败: "+os.path.basename(f))
ch=len(glob.glob("source/ch*.html"))
if ch!=39: bad.append("章数不是 39: %d"%ch)
caps={}
for f in glob.glob("source/ch*.html")+glob.glob("source/appendix_*.html"):
    for ln in open(f,encoding="utf-8"):
        m=re.match(r'<caption class="cap">表\s*(\d{2,3})\u3000', ln.strip())
        if m: caps.setdefault(int(m.group(1)),[]).append(os.path.basename(f))
lack=sorted(set(range(46,107))-set(caps)); dup={k:v for k,v in caps.items() if len(v)>1}
if lack: bad.append("印张号没有题注: %s"%lack)
if dup: bad.append("印张号题注重复: %s"%dup)
print("CSV %d｜图 %d｜章 %d｜印张题注 %d 个"%(n_csv,len(figs),ch,len(caps)))
if bad:
    print("FAIL"); [print("  -",b) for b in bad]; sys.exit(1)
print("OK")
PY

echo "== EPUB 结构校验 =="
"$PY" - <<'PY'
import sys, zipfile
from lxml import etree
try:
    z = zipfile.ZipFile('output/book.epub')
except FileNotFoundError:
    print('未找到 output/book.epub，先运行 scripts/build.sh'); sys.exit(0)
assert z.read('mimetype') == b'application/epub+zip', 'mimetype 错误'
bad = []
for n in z.namelist():
    if n.endswith(('.xhtml', '.opf', '.ncx', '.xml')):
        try:
            etree.fromstring(z.read(n))
        except Exception as e:
            bad.append((n, str(e)))
print('XML 解析错误：', bad or '无')
print('条目数：', len(z.namelist()))
PY
echo "校验完成。"
