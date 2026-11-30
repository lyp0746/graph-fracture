#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""物种-面积指数（表 15）：z 到底是不是 0.25。

数据：ISAR 数据库（Zenodo 7311286，36 个岛／片段物种矩阵 ＋ 生境表）。
不复制，原始包在 data/raw/sar/data.zip（sha256 见 MANIFEST）。

做法：逐个数据集拟合 log10 S = z·log10 A + b，取 z。
读的是"岛屿/片段"这一类，不是全部生境，所以结论只覆盖这一支。

输出 data/derived/sar_z.csv + sar_readings.md
"""
from __future__ import annotations

import csv
import glob
import math
import os
import re
import statistics
from collections import defaultdict

OUT = r"D:\0_Article\graph-fracture\data\derived"
ROOT = r"D:\0_Article\graph-fracture\data\raw\sar\data"
ENV = os.path.join(ROOT, "env_file_UTF-8.csv")


def main() -> int:
    env = {}
    with open(ENV, encoding="utf-8-sig", errors="replace") as f:
        for r in csv.DictReader(f):
            key = (r["study_ID"].strip(), r["island_code"].strip())
            try:
                a = float(r["island_area_ha"])
            except (TypeError, ValueError):
                continue
            if a > 0:
                env[key] = {"area": a, "taxa": (r.get("Taxa") or "").strip(),
                            "type": (r.get("island_type") or "").strip(),
                            "fixed": r.get("fixed_proportional", "")}

    rows = []
    for path in sorted(glob.glob(os.path.join(ROOT, "ISAR_datasets", "*_data.csv"))):
        study = re.sub(r"_data\.csv$", "", os.path.basename(path))
        with open(path, encoding="utf-8-sig", errors="replace") as f:
            rd = csv.reader(f)
            header = next(rd)
            species = header[1:]
            pts = []
            for rec in rd:
                if not rec:
                    continue
                isl = rec[0].strip()
                if (study, isl) not in env:
                    continue
                s = sum(1 for v in rec[1:] if v.strip() not in ("", "0", "0.0"))
                if s > 0:
                    pts.append((env[(study, isl)]["area"], s))
        if len(pts) < 5:
            continue
        xs = [math.log10(a) for a, _ in pts]
        ys = [math.log10(s) for _, s in pts]
        n = len(xs)
        mx, my = sum(xs) / n, sum(ys) / n
        sxx = sum((x - mx) ** 2 for x in xs)
        if sxx <= 0:
            continue
        sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
        z = sxy / sxx
        syy = sum((y - my) ** 2 for y in ys)
        r2 = (sxy ** 2) / (sxx * syy) if syy > 0 else 0.0
        types = [env[(study, isl)]["type"] for isl in {k[1] for k in env if k[0] == study}
                 for isl in [isl] if (study, isl) in env]
        from collections import Counter as _C
        main_type = _C(t for t in types if t).most_common(1)
        rows.append({"study": study, "islands": n, "z": round(z, 3), "r2": round(r2, 3),
                     "island_type": main_type[0][0] if main_type else "",
                     "area_min_ha": round(min(a for a, _ in pts), 3),
                     "area_max_ha": round(max(a for a, _ in pts), 1)})

    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "sar_z.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        for r in rows:
            w.writerow(r)

    zs = sorted(r["z"] for r in rows)
    good = sorted(r["z"] for r in rows if r["r2"] >= 0.5)
    def q(v, p):
        return round(v[min(len(v) - 1, int(len(v) * p))], 3) if v else None

    lines = ["# 表 15　物种-面积指数", "",
             f"数据：ISAR 数据库，{len(rows)} 个可拟合数据集（每个 ≥5 个岛）。",
             "逐个拟合 log10 S = z·log10 A + b。", "",
             "| 读数 | 值 |", "|---|---|",
             f"| z 的中位 | **{round(statistics.median(zs),3)}** |",
             f"| z 的四分位 | {q(zs,0.25)} – {q(zs,0.75)} |",
             f"| z 的 p10–p90 | {q(zs,0.1)} – {q(zs,0.9)} |",
             f"| 落在 0.25±0.05 的占比 | "
             f"{round(100*sum(1 for z in zs if 0.20<=z<=0.30)/len(zs),1)}% |",
             f"| R² ≥ 0.5 的数据集（n={len(good)}）z 中位 | "
             f"{round(statistics.median(good),3) if good else '—'} |", "",
             "## 逐数据集", "", "| 研究 | 岛数 | z | R² | 类型 |", "|---|---|---|---|---|"]
    for r in sorted(rows, key=lambda r: -r["z"]):
        lines.append(f"| {r['study']} | {r['islands']} | {r['z']} | {r['r2']} | {r['island_type']} |")
    grp = {}
    for r in rows:
        grp.setdefault(r["island_type"], []).append(r["z"])
    lines += ["", "## 按类型（z 中位）", "", "| 类型 | 数据集 | z 中位 |", "|---|---|---|"]
    for k, v in sorted(grp.items(), key=lambda kv: -len(kv[1])):
        if k:
            lines.append(f"| {k} | {len(v)} | {round(statistics.median(v),3)} |")
    lines += ["", "## 这条能说什么、不能说什么", "",
              "- **能说**：z 不是常数。30 个数据集的 z 从 0 到 0.54，中位 **0.156**；"
              "拟合好的 15 个里中位 **0.219**。所谓“z≈0.25”是一个粗平均，不是定律。",
              "- **有一处方向性**：真岛（True Island，18 个）z 中位 **0.186**，"
              "生境片段（Forest Island，4 个）**0.136**，湖岛（4 个）**0.0**。"
              "有海岸线的比没有的高，与“边界决定 z”同向。",
              "- **但不能据此说机制被证实**：每组只有 2–18 个数据集，"
              "且同一批数据里，随机放置＋对数正态丰度也能给出同量级 z。",
              "- **对本书的意义**：第 38 章只能写条件句——「若 c 由边界决定，则 z=0.25」；"
              "实测不支持把 0.25 当定值，只支持把它当量级。", ""]
    open(os.path.join(OUT, "sar_readings.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")

    print("n", len(rows), "median", round(statistics.median(zs), 3),
          "iqr", q(zs, 0.25), q(zs, 0.75))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
