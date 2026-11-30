#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""第 10 章补算：单价十八倍，账单三点三倍。

冷调用的定义：tok_cache_r / tok_in < 0.1（缓存份额低于一成）。
输出 data/derived/migration_readings.md
"""
from __future__ import annotations
import csv, os, statistics as st

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "derived")


def load(n):
    with open(os.path.join(D, n), encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def main() -> int:
    C = load("pi_calls.csv")
    S = load("pi_sessions.csv")
    tot = cold = 0.0
    n = ncold = 0
    for r in C:
        try:
            cost = float(r["cost_usd"]); tin = float(r["tok_in"]); cr = float(r["tok_cache_r"])
        except Exception:
            continue
        n += 1
        tot += cost
        if tin and cr / tin < 0.1:
            ncold += 1
            cold += cost
    edits = sum(int(r["n_ctx_edit"] or 0) for r in S)
    sess = len(S)
    L = ["# 第 10 章补算：冷调用的份额", "",
         "> 数据：`pi_calls.csv`、`pi_sessions.csv`；脚本 `analysis/derive_migration.py`。",
         "> 冷调用 = 该次调用的缓存读份额低于一成（`tok_cache_r / tok_in < 0.1`）。", "",
         "| 编号 | 读数 | 值 |", "|---|---|---|",
         f"| M-a | 调用总数 / 总支出 | {n:,} / ${tot:.2f} |",
         f"| M-b | 冷调用数（占比） | **{ncold}**（{100*ncold/n:.2f}%） |",
         f"| M-c | 冷调用花掉的支出占比 | **{100*cold/tot:.1f}%** |",
         f"| M-d | 平均一次冷调用 ÷ 平均一次调用 | **{(cold/ncold)/(tot/n):.2f} 倍** |",
         f"| M-e | 会话首调用 + 上下文编辑 | {sess} + {edits} = **{sess+edits}**（与 M-b 的 {ncold} 对照） |",
         f"| M-f | 每个会话的重新入场次数（{sess+edits} / {sess}） | **{(sess+edits)/sess:.2f}** |",
         ""]
    txt = "\n".join(L) + "\n"
    open(os.path.join(D, "migration_readings.md"), "w", encoding="utf-8").write(txt)
    print("wrote migration_readings.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
