#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""两本现成账（表 12、表 13），直接读已有产物，不复制。

表 12：LedgerReconciliation/ledger.csv —— 126 条主张的闭合状态。
表 13：SeamLedger/seams.csv —— 三十道接缝的类型与可测性。

输出 data/derived/ledger_status.csv, seam_types.csv, ledger_readings.md
"""
from __future__ import annotations

import csv
import os
from collections import Counter, defaultdict

OUT = r"D:\0_Article\graph-fracture\data\derived"
LEDGER = r"D:\0_Article\LedgerReconciliation\ledger.csv"
SEAMS = r"D:\0_Article\SeamLedger\seams.csv"


def pct(a, b):
    return round(100.0 * a / b, 1) if b else None


def main() -> int:
    L = list(csv.DictReader(open(LEDGER, encoding="utf-8-sig")))
    S = list(csv.DictReader(open(SEAMS, encoding="utf-8-sig")))

    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "ledger_status.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["paper", "core", "status", "grade", "scale"])
        w.writeheader()
        for r in L:
            w.writerow({k: r.get(k, "") for k in ("paper", "core", "status", "grade", "scale")})
    with open(os.path.join(OUT, "seam_types.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["id", "type", "core", "status", "meas", "grade"])
        w.writeheader()
        for r in S:
            w.writerow({k: r.get(k, "") for k in ("id", "type", "core", "status", "meas", "grade")})

    st = Counter(r["status"] for r in L)
    gr = Counter(r["grade"] for r in L)
    core = Counter(r["core"] for r in L)

    closed = sum(v for k, v in st.items() if k in ("支持", "否证", "反驳"))
    closed += sum(v for k, v in st.items() if k in ("已证伪", "已支持"))
    pending = st.get("待检验", 0) + st.get("未决", 0) + st.get("待定", 0)

    tp = Counter(r["type"] for r in S)
    ms = Counter(r["meas"] for r in S)
    sg = Counter(r["grade"] for r in S)
    ss = Counter(r["status"] for r in S)

    lines = ["# 表 12　账本闭合率（126 条主张）", "",
             "来源：`LedgerReconciliation/ledger.csv`（六核心对账台账，append-only）。", "",
             "| 读数 | 值 |", "|---|---|",
             f"| 主张总数 | {len(L)} |",
             f"| A 级 | {gr.get('A',0)}（{pct(gr.get('A',0), len(L))}%） |",
             f"| B 级 | {gr.get('B',0)}（{pct(gr.get('B',0), len(L))}%） |",
             f"| C 级 | {gr.get('C',0)}（{pct(gr.get('C',0), len(L))}%） |",
             f"| 待检验／未决／待定 | {pending}（{pct(pending, len(L))}%） |", "",
             "## 按核心", "", "| 核心 | 条数 |", "|---|---|"]
    for k, v in core.most_common():
        lines.append(f"| {k} | {v} |")
    lines += ["", "## 按状态", "", "| 状态 | 条数 |", "|---|---|"]
    for k, v in st.most_common():
        lines.append(f"| {k} | {v} |")

    lines += ["", "# 表 13　三十道接缝的类型与可测性", "",
              "来源：`SeamLedger/seams.csv`（量子力学与广义相对论的三十道裂缝）。", "",
              "| 类型 | 条数 | 对应本书的哪一半 |", "|---|---|---|",
              f"| 接口缺失 | {tp.get('接口缺失',0)} | 割边容量（Cap 不足） |",
              f"| 记账冲突 | {tp.get('记账冲突',0)} | 两本账对不上（公理 0） |",
              f"| 定理边界 | {tp.get('定理边界',0)} | 图的形状本身（定理层面） |",
              f"| 逻辑矛盾 | {tp.get('逻辑矛盾',0)} | 不是本书的对象 |", "",
              "| 可测性 | 条数 |", "|---|---|",
              f"| 直接 | {ms.get('直接',0)} |",
              f"| 间接 | {ms.get('间接',0)} |",
              f"| 不可测 | {ms.get('不可测',0)} |", "",
              "| 证据等级 | 条数 |", "|---|---|",
              f"| A | {sg.get('A',0)} |", f"| B | {sg.get('B',0)} |", f"| C | {sg.get('C',0)} |", "",
              "## 接缝的状态", "", "| 状态 | 条数 |", "|---|---|"] + \
             [f"| {k} | {v} |" for k, v in ss.most_common()] + [""]

    open(os.path.join(OUT, "ledger_readings.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("ledger", len(L), "seams", len(S))
    print("grades", dict(gr), "pending", pending)
    print("seam types", dict(tp), "meas", dict(ms))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
