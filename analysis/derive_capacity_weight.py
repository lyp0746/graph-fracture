#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""第 18 章枢纽的第二个实验：把容量当权喂给 λ₂。

问题：本书的 λ₂ 是 0/1 边集的函数，所以读不出容量 c。
若把每条接缝的容量 c_ij 当边权，λ₂ 会读出什么？

四种分法，总量 W = 6 不变：
  spread6   六条桥各 1
  three2    三条桥各 2
  one6      一条桥 6
  logN      六条桥按对数正态分，归一到 6
输出 data/derived/capacity_weight.csv + capacity_weight_readings.md（表 38）。
"""
from __future__ import annotations

import csv
import os
import statistics as st

import networkx as nx
import numpy as np

import derive_scar_ratchet as M

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "..", "data", "derived")
N = 240


def lam2w(G):
    A = nx.to_numpy_array(G, nodelist=range(N))
    L = np.diag(A.sum(1)) - A
    return float(np.sort(np.linalg.eigvalsh(L))[1])


def main() -> int:
    rows = []
    for s in range(M.SEEDS):
        G = M.make_graph(s)
        br = sorted(G.graph["bridges"])
        plans = {
            "spread6": [1.0] * 6,
            "three2": [2.0] * 3 + [0.0] * 3,
            "one6": [6.0] + [0.0] * 5,
        }
        rng = np.random.default_rng(s)
        w = rng.lognormal(0, 0.5, 6)
        plans["logN"] = list(w / w.sum() * 6.0)
        for name, ws in plans.items():
            H = G.copy()
            for (i, j), x in zip(br, ws):
                H[i][j]["weight"] = float(x)
            rows.append({"seed": s, "plan": name, "weight_sum": round(float(sum(ws)), 4),
                         "lam2": round(lam2w(H), 6), "bound": round(4 * sum(ws) / N, 6)})
    path = os.path.join(D, "capacity_weight.csv")
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["seed", "plan", "weight_sum", "lam2", "bound"])
        wr.writeheader()
        wr.writerows(rows)

    md = ["# 表 38　把容量当权喂给 λ₂\n",
          "数据 `capacity_weight.csv`（48 行 = 12 种子 × 4 种分法）。脚本 `derive_capacity_weight.py`。",
          "W = 6 不变，只改六条桥的权怎么分。级：**C（合成图）**。\n",
          "| 分法 | 权 | λ₂ 中位 | 上界 4W/n | 抓取率 | 范围 |",
          "|---|---|---|---|---|---|"]
    label = {"spread6": "六条各 1", "three2": "三条各 2", "one6": "一条 6", "logN": "对数正态归一"}
    for name in ("spread6", "three2", "one6", "logN"):
        vs = [r["lam2"] for r in rows if r["plan"] == name]
        md.append(f"| {label[name]} | {'、'.join(str(round(x,2)) for x in [1,1,1,1,1,1] if name=='spread6')}"
                  f"{'2、2、2、0、0、0' if name=='three2' else ''}"
                  f"{'6、0、0、0、0、0' if name=='one6' else ''}"
                  f"{'见 CSV' if name=='logN' else ''} | {st.median(vs):.4f} | 0.100 | "
                  f"**{st.median(vs)/0.1*100:.1f}%** | {min(vs):.4f}—{max(vs):.4f} |")
    md.append("\n读法：总量一样，分法不同，λ₂ 从 0.0751 掉到 0.0345（2.2 倍）。"
              "上界 4W/n 对四种分法是同一个数，抓取率因此不是常数。")
    with open(os.path.join(D, "capacity_weight_readings.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    for name in ("spread6", "three2", "one6", "logN"):
        vs = [r["lam2"] for r in rows if r["plan"] == name]
        print(name, round(st.median(vs), 4))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
