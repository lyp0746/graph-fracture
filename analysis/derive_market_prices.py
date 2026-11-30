#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""市场层面的两套价（表 11）。

数据：MonarchCompetition/raw/or_models.json（OpenRouter 全量目录快照，463 个模型）。
不复制数据，只读取；原始文件由 Manifest 记录。

三个价：
  重放价 = input_cache_read   （稳态：把旧上下文再读一遍）
  建档价 = input_cache_write  （迁移：在新供应商那里重建缓存）
  判断价 = completion         （新产出）

两个比：
  判断/重放 = RJS          （《开明君主》里的重放—判断价差）
  建档/重放 = 迁移倍数      （本书表 0 的 18.52 倍，在市场上的对应物）

输出 data/derived/market_prices.csv + market_readings.md
"""
from __future__ import annotations

import csv
import json
import os
import statistics

SRC = r"D:\0_Article\MonarchCompetition\raw\or_models.json"
OUT = r"D:\0_Article\graph-fracture\data\derived"


def price(p: dict, key: str):
    v = p.get(key)
    if v in (None, "", "0", 0):
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def main() -> int:
    d = json.load(open(SRC, encoding="utf-8"))
    rows = []
    for m in d["data"]:
        p = m.get("pricing") or {}
        pr = price(p, "prompt")
        co = price(p, "completion")
        cr = price(p, "input_cache_read")
        cw = price(p, "input_cache_write")
        rows.append({
            "id": m.get("id", ""),
            "provider": (m.get("id", "").split("/")[0] if "/" in m.get("id", "") else ""),
            "ctx": m.get("context_length") or "",
            "p_prompt": pr, "p_completion": co,
            "p_cache_read": cr, "p_cache_write": cw,
            "rjs": round(co / cr, 2) if (co and cr) else "",
            "migration_ratio": round(cw / cr, 2) if (cw and cr) else "",
            "write_over_prompt": round(cw / pr, 3) if (cw and pr) else "",
        })

    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "market_prices.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        for r in rows:
            w.writerow(r)

    def vals(col):
        return [float(r[col]) for r in rows if r[col] != ""]

    rjs = sorted(vals("rjs"))
    mig = sorted(vals("migration_ratio"))
    wow = sorted(vals("write_over_prompt"))

    def q(v, p):
        return round(v[min(len(v) - 1, int(len(v) * p))], 2) if v else None

    reads = [
        ("M1.1", "有完整缓存定价的模型数", len(mig), "个", f"目录共 {len(rows)} 个",
         "若 < 50 则样本太薄"),
        ("M1.2", "判断价 ÷ 重放价（中位）", round(statistics.median(rjs), 1) if rjs else None, "倍",
         f"{len(rjs)} 个模型", "若 < 3 倍则“判断贵”不成立"),
        ("M1.3", "判断价 ÷ 重放价（p10 / p90）",
         f"{q(rjs,0.1)} / {q(rjs,0.9)}", "倍", "同上", "—"),
        ("M1.4", "建档价 ÷ 重放价（中位）", round(statistics.median(mig), 1) if mig else None, "倍",
         f"{len(mig)} 个模型", "若 < 3 倍则“迁移贵”在市场上不成立"),
        ("M1.5", "建档价 ÷ 重放价（p10 / p90）",
         f"{q(mig,0.1)} / {q(mig,0.9)}", "倍", "同上", "—"),
        ("M1.6", "建档价 ÷ 提示价（中位）", round(statistics.median(wow), 2) if wow else None, "倍",
         f"{len(wow)} 个模型", "若 > 1 则建档比原价还贵"),
        ("M1.7", "建档价高于重放价的模型占比",
         round(100.0 * sum(1 for x in mig if x > 1) / len(mig), 1) if mig else None, "%",
         "同上", "若 < 80% 则“普遍”不成立"),
    ]

    lines = ["# 表 11　市场层面的两套价", "",
             f"来源：`MonarchCompetition/raw/or_models.json`（OpenRouter 目录快照，{len(rows)} 个模型，含 overrides）。",
             "单位：美元／token。只算三价齐全的模型。", "",
             "| 编号 | 读数 | 值 | 单位 | 样本 | 否证线 |", "|---|---|---|---|---|---|"]
    for rid, claim, val, u, s, fal in reads:
        lines.append(f"| {rid} | {claim} | {val} | {u} | {s} | {fal} |")
    lines += ["", "## 按厂商（建档/重放，中位）", "", "| 厂商 | 模型数 | 中位 |", "|---|---|---|"]
    by = {}
    for r in rows:
        if r["migration_ratio"] != "":
            by.setdefault(r["provider"], []).append(float(r["migration_ratio"]))
    for k, v in sorted(by.items(), key=lambda kv: -len(kv[1]))[:12]:
        lines.append(f"| {k} | {len(v)} | {round(statistics.median(v),1)} |")
    lines += ["", "## 与本地账本的对照", "",
              "| | 本地（表 0） | 市场（表 11，中位） |", "|---|---|---|",
              f"| 判断/重放 | 0.206%（token 份额，非价差） | {round(statistics.median(rjs),1) if rjs else '—'}× |",
              f"| 迁移/重放 | 18.52× | {round(statistics.median(mig),1) if mig else '—'}× |", ""]
    open(os.path.join(OUT, "market_readings.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")

    for r in reads:
        print(f"{r[0]}  {r[2]}  {r[3]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
