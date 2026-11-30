#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""表 R.4　双账对照：姊妹篇的两个版本 × 裂图的天花板。

姊妹篇有两个写法，不能混：
  S（图 3.2 的示意，线性失真 D = w·v，R = ½log₂(1/v)）：k*_S = 2w/(T+λ)
  Q（附录 A.4/A.6，量化失真 D = d/k²，R = log₂k + (k−1)b）：
      2 w d = (T+λ)[k²/ln2 + b k³]

裂图的天花板：k ≤ 2√c。
本脚本对每个 (κ = w/(T+λ), c, d, b) 算：两个 k*、天花板、谁统治、D(k_eff)、
若强推到 k* 会碎成几块。

输出 data/derived/dual_accounting.csv + dual_readings.md（表 R.4）。
"""
from __future__ import annotations

import csv
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "..", "data", "derived")
CS = [4, 9, 16, 25, 36]
KAPPAS = [3, 10, 100, 866]
DP = 1.0 / 12.0      # 均匀量化常数
B = 0.0              # 每切点比特成本（先取 0）


def k_star_s(kappa):
    return 2 * kappa


def k_star_q(kappa, d=DP, b=B):
    # 解 2 κ d = k²/ln2 + b k³（单调，二分）
    lo, hi = 0.0, 1.0
    while 2 * kappa * d > hi ** 2 / math.log(2) + b * hi ** 3:
        hi *= 2
        if hi > 1e6:
            return float("inf")
    for _ in range(200):
        mid = (lo + hi) / 2
        if mid ** 2 / math.log(2) + b * mid ** 3 < 2 * kappa * d:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def main() -> int:
    rows = []
    for c in CS:
        ceil_ = 2 * math.sqrt(c)
        for kap in KAPPAS:
            ks, kq = k_star_s(kap), k_star_q(kap)
            for tag, k in (("S", ks), ("Q", kq)):
                eff = max(1.0, min(k, ceil_))
                over = max(1, math.ceil(k / ceil_)) if k > ceil_ else 1
                rows.append({"c": c, "kappa": kap, "model": tag,
                             "k_star": round(k, 2), "ceiling": round(ceil_, 2),
                             "k_eff": round(eff, 2),
                             "ruler": ("裂图（角点）" if k > ceil_ else "另一侧（内点）") if k >= 1 else "k*<1（渐近律失效）",
                             "D": round(DP / eff ** 2, 6),
                             "K_if_forced": over})
    with open(os.path.join(D, "dual_accounting.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    md = ["# 表 R.4　双账对照：谁在统治\n",
          "数据 `dual_accounting.csv`；脚本 `derive_dual_accounting.py`。κ = w/(T+λ)，d = 1/12，b = 0。级：**C（两书模型并置）**。\n",
          "| c | 天花板 2√c | κ | 另一侧 S 的 k* | 另一侧 Q 的 k* | 谁统治 | D(k_eff) | 强推到 k* 的 K |",
          "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        if r["model"] == "S":
            q = next(x for x in rows if x["c"] == r["c"] and x["kappa"] == r["kappa"] and x["model"] == "Q")
            md.append(f"| {r['c']} | {r['ceiling']} | {r['kappa']} | {r['k_star']} | {q['k_star']} | "
                      f"S：{r['ruler']}；Q：{q['ruler']} | {q['D']} | {q['K_if_forced']} |")
    md.append("\n读法：同一组 (c, κ)，两个模型在 κ=10、c=25 处给出相反的判定（S 说角点，Q 说内点）。"
              "会师点不是一个数，是两条曲线：S 的 κ* = √c；Q 的 κ* = 2c/(d ln2)。")
    with open(os.path.join(D, "dual_readings.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    for kap in KAPPAS:
        print(kap, round(k_star_s(kap), 2), round(k_star_q(kap), 2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
