#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把两张表拟成闭式：暗流的指数律与审计的线性律。

暗流：  份额 = 1 − exp(−κ·m)，m = 捷径条数
审计：  检出 = 1 − (1 − n/P)^m'，P = 抽样池大小

输出 data/derived/laws.md
"""
from __future__ import annotations

import csv
import math
import os
import statistics

OUT = r"D:\0_Article\graph-fracture\data\derived"


def main() -> int:
    dark = list(csv.DictReader(open(os.path.join(OUT, "darkflow.csv"), encoding="utf-8-sig")))
    audit = list(csv.DictReader(open(os.path.join(OUT, "audit_sampling.csv"), encoding="utf-8-sig")))

    # κ：逐点解，再看散布
    kappa = []
    for r in dark:
        m = float(r["shortcuts"])
        d = float(r["dark_flow_share"]) / 100.0
        if m > 0 and 0 < d < 1:
            kappa.append(-math.log(1 - d) / m)
    kappa.sort()
    km = statistics.median(kappa)
    spread = (kappa[int(len(kappa) * 0.1)], kappa[int(len(kappa) * 0.9)])

    # 残差检验
    rel = []
    for r in dark:
        m = float(r["shortcuts"])
        pred = 100.0 * (1 - math.exp(-km * m))
        obs = float(r["dark_flow_share"])
        if obs > 0:
            rel.append(abs(pred - obs) / obs)
    mape = 100.0 * statistics.mean(rel) if rel else None

    lines = ["# 两条闭式（表 8、表 9 的拟合）", "",
             "## 暗流：份额 = 1 − exp(−κ·m)", "",
             f"κ = **{km:.5f}**（每加一条捷径，未覆盖需求乘 e^{{-κ}}）；"
             f"反解散布 p10–p90 = {spread[0]:.5f}–{spread[1]:.5f}；"
             f"平均绝对百分比误差 {mape:.1f}%（n={len(rel)}）。", "",
             f"含义：一条捷径平均覆盖 1/κ ≈ **{1/km:.0f}** 分之一的需求对。", "",
             "| q | 捷径 m | 实测暗流 | 拟合 |", "|---|---|---|---|"]
    for q in (0.01, 0.03, 0.06):
        rows = [r for r in dark if float(r["q"]) == q]
        if not rows:
            continue
        m = statistics.median([float(r["shortcuts"]) for r in rows])
        obs = statistics.median([float(r["dark_flow_share"]) for r in rows])
        lines.append(f"| {q:.0%} | {m:.0f} | {obs:.1f}% | {100*(1-math.exp(-km*m)):.1f}% |")

    # 审计：同一 n 下，不同池大小的检出
    lines += ["", "## 审计：检出 = 1 − (1 − n/P)^m'", "",
              "| q | 池子 | n | 实测 | 拟合 m' |", "|---|---|---|---|---|"]
    for q in (0.01,):
        for n in (20, 100, 500):
            rows = [r for r in audit if float(r["q"]) == q and int(r["audit_n"]) == n]
            if not rows:
                continue
            for arm, col, poolcol in (("已知边集", "detect_U", "n_realized"),
                                       ("只知可能", "detect_P", "n_potential")):
                d = statistics.median([float(r[col]) for r in rows]) / 100.0
                P = statistics.median([float(r[poolcol]) for r in rows])
                # 反解 m'
                if 0 < d < 1 and n < P:
                    mp = math.log(1 - d) / math.log(1 - n / P)
                else:
                    mp = None
                lines.append(f"| {q:.0%} | {arm}（P={P:.0f}） | {n} | {100*d:.1f}% | "
                             f"{mp:.2f} |" if mp is not None else
                             f"| {q:.0%} | {arm}（P={P:.0f}） | {n} | {100*d:.1f}% | — |")

    lines += ["", "## 一条推论", "",
              "若潜在空间 P ∝ N²、预算（审计条数 n）不随 N 增长，则覆盖率 n/P ∝ 1/N²。",
              "系统规模翻倍，覆盖率掉到四分之一。这是“越巡越漏”的形态：分母按平方长，不是指数爆炸。", ""]
    open(os.path.join(OUT, "laws.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print(f"kappa={km:.5f} (1/kappa={1/km:.1f}) mape={mape:.1f}% spread={spread}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
