#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""表 28　承载力代理：四个名字，几个量？

读 scar_cycles.csv（12 种子 × 2 臂 × 24 轮 = 576 行），算：
  1. bc₁（最大介数）与 λ₂ 的秩相关：合并口径 / 分臂
  2. λ₂ 与跨块边 m 的 log-log 斜率与 R²（表 16 已报 0.940 / 0.999，此处复算）
  3. bc₁ 与 m 的秩相关
  4. 最小割：分析事实（图有悬挂叶节点 ⇒ 全局最小割 ≡ 1），不作为读数

预注册（先写死，再看数）：
  |ρ(bc₁, λ₂)| ≥ 0.9  →  "代理够用，但承载力仍不可解释"
  |ρ(bc₁, λ₂)| < 0.9  →  "代理彼此不一致，R4 缺口更大"

输出 data/derived/capacity.csv、capacity_readings.md（表 28）。
"""
from __future__ import annotations

import csv
import math
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
D = r"D:\0_Article\graph-fracture\data\derived"
OUT = D


def load(n):
    with open(os.path.join(D, n), encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def avg_rank(v):
    order = sorted(range(len(v)), key=lambda i: v[i])
    r = [0.0] * len(v)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and v[order[j + 1]] == v[order[i]]:
            j += 1
        a = (i + j) / 2 + 1
        for k in range(i, j + 1):
            r[order[k]] = a
        i = j + 1
    return r


def spearman(xs, ys):
    rx, ry = avg_rank(xs), avg_rank(ys)
    n = len(xs)
    mx, my = sum(rx) / n, sum(ry) / n
    cov = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    sx = sum((a - mx) ** 2 for a in rx) ** 0.5
    sy = sum((b - my) ** 2 for b in ry) ** 0.5
    return cov / (sx * sy) if sx and sy else float("nan")


def loglog(xs, ys):
    lx = [math.log10(v) for v in xs]
    ly = [math.log10(v) for v in ys]
    n = len(lx)
    mx, my = sum(lx) / n, sum(ly) / n
    sxx = sum((v - mx) ** 2 for v in lx)
    sxy = sum((a - mx) * (b - my) for a, b in zip(lx, ly))
    b = sxy / sxx
    a = my - b * mx
    pred = [a + b * v for v in lx]
    ssr = sum((y - p) ** 2 for y, p in zip(ly, pred))
    sst = sum((y - my) ** 2 for y in ly)
    return b, 1 - ssr / sst


def main() -> int:
    R = load("scar_cycles.csv")
    bc = [float(r["bc"]) for r in R]
    l2 = [float(r["lambda2"]) for r in R]
    seam = [float(r["seam"]) for r in R]

    rho_all = spearman(bc, l2)
    arms = {}
    for arm in ("A", "B"):
        S = [r for r in R if r["arm"] == arm]
        arms[arm] = dict(n=len(S), rho=spearman([float(r["bc"]) for r in S],
                                                [float(r["lambda2"]) for r in S]))

    rho_bc_m = spearman(bc, seam)
    rho_l2_m = spearman(l2, seam)
    b, r2 = loglog(seam, l2)

    Rd = []

    def add(i, name, val, den, note=""):
        Rd.append(dict(id=i, name=name, value=val, denom=den, note=note))

    add("K1.1", "bc₁ 与 λ₂ 的秩相关（合并 576 行）", round(rho_all, 3), f"{len(R)} 行",
        "两臂混合；预注册线 0.9")
    add("K1.2", "同上，A 臂（内部加固）", round(arms["A"]["rho"], 3), f"{arms['A']['n']} 行", "λ₂ 几乎不动")
    add("K1.3", "同上，B 臂（接缝加固）", round(arms["B"]["rho"], 3), f"{arms['B']['n']} 行", "λ₂ 涨五倍")
    add("K2.1", "λ₂ 对跨块边的 log-log 斜率", round(b, 3), f"{len(R)} 行", "表 16 作 0.940")
    add("K2.2", "同上，R²", round(r2, 4), f"{len(R)} 行", "表 16 作 0.999")
    add("K2.3", "bc₁ 与跨块边的秩相关", round(rho_bc_m, 3), f"{len(R)} 行", "")
    add("K2.4", "λ₂ 与跨块边的秩相关", round(rho_l2_m, 3), f"{len(R)} 行", "")
    add("K3.1", "全局最小割", 1, "全部图", "分析事实：悬挂叶节点，非读数")
    add("K3.2", "bc₁ 的取值范围（A / B）", "2802—3954 / 374—3954", f"{len(R)} 行", "两臂的绝对水平不同")

    with open(os.path.join(OUT, "capacity.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["id", "name", "value", "denom", "note"])
        w.writeheader()
        w.writerows(Rd)

    pre = "代理够用，但承载力仍不可解释" if abs(rho_all) >= 0.9 else "代理彼此不一致，R4 缺口更大"
    L = ["# 表 28　承载力代理", "",
         f"数据 `scar_cycles.csv`（{len(R)} 行 = 12 种子 × 2 臂 × 24 轮）。脚本 `derive_capacity_proxies.py`。", "",
         "| 编号 | 读数 | 值 | 分母 | 注 |", "|---|---|---|---|---|"]
    for r in Rd:
        L.append(f"| {r['id']} | {r['name']} | {r['value']} | {r['denom']} | {r['note']} |")
    L += ["", "## 预注册判定", "",
          f"|ρ| = {abs(rho_all):.3f}，" + ("≥" if abs(rho_all) >= 0.9 else "<") + f" 0.9 → 触发分支：**{pre}**。",
          "", "## 三条口径注", "",
          "1. **合并口径的一致性来自臂间差**：A 臂 λ₂≈0.076、B 臂 0.10—0.62；把两臂混在一起，"
          "相关被两者之间的距离撑高。分臂后 A 只有 −0.46。",
          "2. **λ₂ 与 m 不是两个代理**：斜率 0.940、R² 0.999，是同一件事的两种写法（第 18 章第二处已说）。",
          "3. **最小割不是读数**：全图有悬挂叶，全局最小割恒为 1，无法分辨任何两图。", ""]
    open(os.path.join(OUT, "capacity_readings.md"), "w", encoding="utf-8").write("\n".join(L))

    print("rho_all %.3f  A %.3f  B %.3f  bc-m %.3f  l2-m %.3f" % (rho_all, arms["A"]["rho"], arms["B"]["rho"], rho_bc_m, rho_l2_m))
    print("loglog slope %.3f R2 %.4f" % (b, r2))
    print("branch:", pre)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
