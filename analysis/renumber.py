#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""重编号：v2 的 14 章 → v3 的 39 章骨架（SKELETON-v3.md）。

映射：7→31, 9→18, 10→19, 11→20, 13→21, 14→22；其余不变。
连带：章内小节号（9.1→18.1）、图号（图 9.1→图 18.1）、图文件名（fig09_1→fig18_1）、
部分号（v2 的第三/第七部分并入 v3 第五部分；v2 第四部分→v3 第三部分；v2 第五部分→v3 第六部分）。

用法：
  python analysis/renumber.py --dry     # 只打印改动，不落盘
  python analysis/renumber.py           # 落盘（先备份到 _backup/，验完手删）
"""
from __future__ import annotations

import glob
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "source")
BK = os.path.join(HERE, "..", "_backup")

CH = {7: 31, 9: 18, 10: 19, 11: 20, 13: 21, 14: 22}
FIG = {  # 旧图名 → 新图名
    "fig07_1": "fig31_1", "fig07_2": "fig31_2",
    "fig09_1": "fig18_1", "fig09_2": "fig18_2",
    "fig10_1": "fig19_1", "fig11_1": "fig20_1",
    "fig13_1": "fig21_1", "fig14_1": "fig22_1",
}
# v2 部分 → v3 部分（第三、第七都并入第五；第四→第三；第五→第六）
PART = {"第一部分": "第一部分", "第二部分": "第二部分",
        "第三部分": "第五部分", "第四部分": "第三部分",
        "第五部分": "第六部分", "第六部分": "第六部分",
        "第七部分": "第五部分", "第八部分": "第八部分"}


def transform(text: str):
    out = text
    for o, n in CH.items():
        # 1. 小节标题：## 9.1
        out = re.sub(rf"^## {o}\.(\d+)", lambda m, n=n: f"## {n}.{m.group(1)}", out, flags=re.M)
        # 2. 章引用：第 9 章
        out = re.sub(rf"第 {o} 章", f"第 {n} 章", out)
        # 3. 带"第"的节引用：第 9.3 节
        out = re.sub(rf"第 {o}\.(\d+) 节", lambda m, n=n: f"第 {n}.{m.group(1)} 节", out)
        # 4. 裸节引用：9.3 节
        out = re.sub(rf"(?<!第 ){o}\.(\d+) 节", lambda m, n=n: f"{n}.{m.group(1)} 节", out)
        # 5. 图号：图 9.1
        out = re.sub(rf"图 {o}\.(\d+)", lambda m, n=n: f"图 {n}.{m.group(1)}", out)
    for o, n in FIG.items():
        out = out.replace(o, n)
    # 6. 部分号（先占位，避免链式替换）
    for i, (o, n) in enumerate(PART.items()):
        out = out.replace(o, f"\x00{i}\x00")
    for i, (o, n) in enumerate(PART.items()):
        out = out.replace(f"\x00{i}\x00", n)
    return out


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    dry = "--dry" in sys.argv
    files = sorted(glob.glob(os.path.join(SRC, "ch*.md")))
    if not dry:
        os.makedirs(BK, exist_ok=True)
        for f in files:
            shutil.copy2(f, BK)
        for f in glob.glob(os.path.join(SRC, "fig*.svg")):
            if os.path.basename(f).startswith(tuple(FIG)):
                shutil.copy2(f, BK)

    changed = 0
    for path in files:
        base = os.path.basename(path)
        m = re.match(r"ch(\d+)\.md", base)
        if not m:
            continue
        old = int(m.group(1))
        new = CH.get(old, old)
        text = open(path, encoding="utf-8").read()
        out = transform(text)
        if out != text:
            changed += 1
            diffs = [(a, b) for a, b in zip(text.splitlines(), out.splitlines()) if a != b]
            print(f"== {base} -> ch{new:02d}.md  ({len(diffs)} 行改动)")
            for a, b in diffs[:6]:
                print(f"   - {a.strip()[:90]}")
                print(f"   + {b.strip()[:90]}")
            if len(diffs) > 6:
                print(f"   ... 另有 {len(diffs)-6} 行")
        if not dry:
            if new != old:
                os.remove(path)
            open(os.path.join(SRC, f"ch{new:02d}.md"), "w", encoding="utf-8").write(out)
    print(f"\n共 {changed} 个文件有改动。{'（dry run，未落盘）' if dry else ''}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
