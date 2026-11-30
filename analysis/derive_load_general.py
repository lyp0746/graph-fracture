#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""第 3 章枢纽：负载的一般理论（表 39、表 40）。

三组读数：

A. 两个临界：局部临界 k = 2√c（最大接缝过载）与全局临界 k = 2c（平均负载 L = 1）。
   用表 10 的 100 格验证，并数出"L < 1 但已碎"的格子。
B. 容量 c 的三种定义：常数 / 分布 / 时变。同一批 k 上跑同一个线状断裂模型，
   看孤岛数 K 的分布与常数口径差多少。
C. 块结构 × L：线 / 环 / 星 / 完全 / 两级层级 / 嵌套 / 重叠，
   L = k(k−1)/(2mc) 的解析值（需求截断时 Vol 改为 k−1）。

输出 data/derived/load_general.csv、load_defs.csv、load_blocks.csv
     ＋ data/derived/load_general_readings.md（表 39、表 40）。
"""
from __future__ import annotations

import csv
import math
import os
import random
import statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "..", "data", "derived")
KS = [10, 12, 16, 20, 24, 30, 40, 50, 64, 80]
CS = [4.0, 9.0, 16.0, 25.0, 36.0]


def split_seg(a: int, b: int, caps) -> int:
    """[a,b) 段；seam i（a ≤ i < b−1）的负载 = (i−a+1)(b−1−i)。返回段数。"""
    n = b - a
    if n <= 1:
        return 1
    worst = None
    for i in range(a, b - 1):
        load = (i - a + 1) * (b - 1 - i)
        excess = load - caps[i]
        if excess > 0 and (worst is None or excess > worst[0]):
            worst = (excess, i)
    if worst is None:
        return 1
    i = worst[1]
    return split_seg(a, i + 1, caps) + split_seg(i + 1, b, caps)


def islands(k: int, caps) -> int:
    return split_seg(0, k, caps)


def load_of(k: int, c: float) -> float:
    """线状全对需求：L = k(k−1)/(2(k−1)c) = k/(2c)。"""
    return k / (2.0 * c)


def part_a():
    rows = list(csv.DictReader(open(os.path.join(D, "fracture.csv"), encoding="utf-8-sig")))
    first_break, under = {}, []
    for c in CS:
        ks = sorted({int(r["k"]) for r in rows if float(r["c"]) == c})
        b = None
        for k in ks:
            hit = [int(r["K"]) for r in rows if float(r["c"]) == c and int(r["k"]) == k]
            if any(h > 1 for h in hit):
                b = k
                break
        first_break[c] = b
        for r in rows:
            if float(r["c"]) != c:
                continue
            L = int(r["k"]) / (2.0 * c)
            if L < 1 and int(r["K"]) > 1:
                under.append((c, int(r["k"]), int(r["topology"] == "ring"), int(r["K"]), round(L, 3)))
    return rows, first_break, under


def part_b(rows):
    out = []
    cbar = 25.0
    rng = random.Random(20261129)
    for k in (40, 50, 80):
        caps = [cbar] * (k - 1)
        k_const = islands(k, caps)
        # 分布：每条缝的容量独立同分布，中位 cbar，对数标准差 0.4
        dist = []
        for _ in range(300):
            caps = [rng.lognormvariate(math.log(cbar), 0.4) for _ in range(k - 1)]
            dist.append(islands(k, caps))
        # 时变：AR(1)，均值 cbar，变异系数 0.2，滞后相关 0.9
        tv = []
        for _ in range(60):
            x = 0.0
            for _t in range(200):
                x = 0.9 * x + rng.gauss(0, 1) * math.sqrt(1 - 0.81)
                caps = [cbar * (1 + 0.2 * x) for _ in range(k - 1)]
                tv.append(islands(k, caps))
        out.append({
            "k": k, "const": k_const,
            "dist_med": st.median(dist),
            "dist_p10": sorted(dist)[int(0.1 * len(dist))],
            "dist_p90": sorted(dist)[int(0.9 * len(dist))],
            "tv_med": st.median(tv),
            "tv_p10": sorted(tv)[int(0.1 * len(tv))],
            "tv_p90": sorted(tv)[int(0.9 * len(tv))],
            "tv_same": sum(1 for v in tv if v == k_const) / len(tv),
        })
    return out


def part_c():
    """块结构：m 条接缝，需求全对（Vol ∝ k(k−1)）或截断（Vol = k−1）。"""
    out = []
    for k in (16, 80):
        c = 25.0
        base = k / (2 * c)          # 线：m = k−1
        structs = [
            ("线（m=k−1）", k - 1, k * (k - 1) / 2, "全对"),
            ("环（m=k）", k, k * (k - 1) / 2, "全对"),
            ("星（m=k−1）", k - 1, k * (k - 1) / 2, "全对"),
            ("完全（m=k(k−1)/2）", k * (k - 1) // 2, k * (k - 1) / 2, "全对"),
            ("两级层级·全需求（m=k−1）", k - 1, k * (k - 1) / 2, "全对"),
            ("两级层级·截断需求（m=k−1）", k - 1, k - 1, "截断"),
            ("嵌套 s=2（m≈2k）", 2 * k, (2 * k) * (2 * k - 1) / 2, "全对"),
        ]
        for name, m, vol, demand in structs:
            L = vol / (m * c)
            out.append({"k": k, "struct": name, "m": m, "vol": vol,
                        "demand": demand, "L": round(L, 4),
                        "rel": round(L / base, 3)})
        # 重叠：ω 比例的节点同时属于两块
        for w in (0.2, 0.5):
            m = k - 1
            vol = k * (k - 1) / 2 * (1 + w) ** 2
            out.append({"k": k, "struct": f"重叠 ω={w}", "m": m,
                        "vol": round(vol, 1), "demand": "全对",
                        "L": round(vol / (m * c), 4),
                        "rel": round((vol / (m * c)) / base, 3)})
    return out


def main() -> int:
    os.makedirs(D, exist_ok=True)
    rows, first_break, under = part_a()
    dist = part_b(rows)
    blocks = part_c()

    with open(os.path.join(D, "load_general.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["c", "k_local", "k_global", "ratio"])
        for c in CS:
            w.writerow([c, first_break[c], 2 * c, round(math.sqrt(c), 2)])
    with open(os.path.join(D, "load_defs.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(dist[0].keys()))
        w.writeheader()
        w.writerows(dist)
    with open(os.path.join(D, "load_blocks.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(blocks[0].keys()))
        w.writeheader()
        w.writerows(blocks)

    md = ["# 表 39　容量 c 的三种定义\n",
          "数据 `load_defs.csv`、`load_general.csv`；脚本 `derive_load_general.py`。",
          "线状模型（同表 10）：k 个格、k−1 条缝、全对需求；c̄ = 25。级：**C（构造）**。\n",
          "| k | 常数 c | 分布 c（中位 [p10, p90]） | 时变 c（中位 [p10, p90]） | 时变落在常数格上的比例 |",
          "|---|---|---|---|---|"]
    for r in dist:
        md.append(f"| {r['k']} | {r['const']} | {r['dist_med']} [{r['dist_p10']}, {r['dist_p90']}] | "
                  f"{r['tv_med']} [{r['tv_p10']}, {r['tv_p90']}] | {r['tv_same']*100:.0f}% |")
    md.append("\n两个临界（表 10 的 100 格）：\n")
    md.append("| c | 2√c（峰值临界） | 2c（L=1） | 倍数 √c | 首次观测断裂的 k | 首断时平均利用率 |")
    md.append("|---|---|---|---|---|---|")
    for c in CS:
        k_loc = 2 * math.sqrt(c)
        mean_at = k_loc * (k_loc + 1) / 6.0
        md.append(f"| {c:.0f} | {k_loc:.2f} | {2*c:.0f} | {math.sqrt(c):.2f} | {first_break[c]} | {mean_at/c:.2f} |")
    md.append(f"\n**L < 1 但已碎的格子：{len(under)} 个**（线状与环状合计；全表 100 格）。"
              "逐格：\n")
    md.append("| c | k | 环？ | K_island | L |")
    md.append("|---|---|---|---|---|")
    for c, k, ring, K, L in under:
        md.append(f"| {c:.0f} | {k} | {'环' if ring else '线'} | {K} | {L} |")
    md.append("\n# 表 40　块结构 × L\n")
    md.append("数据 `load_blocks.csv`。需求全对时 Vol ∝ k(k−1)；截断需求 Vol = k−1（每块只与一个上级往来）。"
              "c = 25，L 的基准是线状。级：**C（构造）**。\n")
    md.append("| k | 结构 | m | Vol | L | 相对线状 |")
    md.append("|---|---|---|---|---|---|")
    for r in blocks:
        md.append(f"| {r['k']} | {r['struct']} | {r['m']} | {r['vol']:.0f} | {r['L']:.3f} | {r['rel']:.2f}× |")
    with open(os.path.join(D, "load_general_readings.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("under-L1", len(under), "first_break", first_break)
    for r in dist:
        print(r["k"], r["const"], r["dist_med"], r["tv_med"], round(r["tv_same"], 2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
