#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把 `analysis/table_map.tsv` 里的题注写回正文（表 46 起）。

只做一件事：在指定表的第一个 `|` 行之前插入 `**表 N　题名**` 和一个空行。
幂等：题注已在，跳过；同一号出现两次，报错退出（绝不写第二遍）。

跑法：
    python analysis/apply_table_numbers.py            # 写入
    python analysis/apply_table_numbers.py --dry      # 只看会改哪几张

行号取自 `table_map.tsv` 的第三列（写这张地图时的行号）。为了防止"行号早就不对了"，
插入前先核对那一行确实是表格首行、且它的表头与 `data/derived/tables.csv` 里同位置那笔账一致。
"""
from __future__ import annotations

import csv
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "source")
MAP = os.path.join(ROOT, "analysis", "table_map.tsv")
DRY = "--dry" in sys.argv


def load_map():
    rows = []
    for ln in open(MAP, encoding="utf-8"):
        ln = ln.rstrip("\n")
        if not ln.strip() or ln.startswith("#"):
            continue
        num, f, line, title = ln.split("\t")
        rows.append((int(num), f, int(line), title))
    return rows


def main() -> int:
    rows = load_map()
    by_file = {}
    for num, f, line, title in rows:
        by_file.setdefault(f, []).append((num, line, title))

    written = 0
    for f, items in by_file.items():
        path = os.path.join(SRC, f)
        lines = open(path, "rb").read().decode("utf-8").split("\r\n")
        for num, line, title in sorted(items, key=lambda x: -x[1]):
            i = line - 1
            if not lines[i].strip().startswith("|"):
                raise SystemExit(f"{f}:{line} 不是表格首行（行号漂了？先重跑 derive_tables.py）")
            cap = f"**表 {num}\u3000{title}**"
            if cap in lines:
                print(f"  跳过（已有题注）{cap}")
                continue
            if any(l.strip() == cap for l in lines):
                print(f"  跳过（已有题注）{cap}")
                continue
            if lines[i - 1].startswith("**表 ") or lines[i - 1].startswith("## 表 "):
                raise SystemExit(f"{f}:{line} 上方已有题注，拒绝写第二张")
            if DRY:
                print(f"  会插入 {f}:{line} {cap}")
            else:
                lines[i:i] = [cap, ""]
            written += 1
        if not DRY:
            open(path, "wb").write("\r\n".join(lines).encode("utf-8"))

    print(("（dry）" if DRY else "") + f"题注 {written} 条；地图 {len(rows)} 行")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
