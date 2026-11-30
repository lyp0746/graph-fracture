#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""表 25　一件事，三本账：同一批断供在价格账、时间账、缓存账上的读数。

口径（与表 1、表 5 同源，不另立）：
  价格账  Z = 断供后单价 ÷ 断前单价（pi_recovery.csv，300 条可配对记录）
  时间账  own = 断供调用自身耗时之和；wait = 相邻两次断供之间的等待（单次封顶 10 分钟）
          分母 = 所有调用自身耗时之和（"活跃时间"，不用墙钟跨度）
  缓存账  cache_lost > 0 的记录数 ÷ 300

输出：data/derived/commontable.csv、commontable_readings.md（表 25）。
"""
from __future__ import annotations

import csv
import os
import statistics as st
import sys
from collections import Counter

sys.stdout.reconfigure(encoding="utf-8")
D = r"D:\0_Article\graph-fracture\data\derived"
OUT = D


def num(x, d=0.0):
    try:
        return float(x)
    except (TypeError, ValueError):
        return d


def load(n):
    with open(os.path.join(D, n), encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def q(v, p):
    v = sorted(v)
    return v[min(len(v) - 1, int(len(v) * p))]


def main() -> int:
    rec = load("pi_recovery.csv")
    ret = load("pi_retry.csv")
    calls = load("pi_calls.csv")
    sess = load("pi_sessions.csv")

    z = [num(r["z"]) for r in rec]
    dur = {(c["session_file"], int(num(c["call_idx"]))): num(c["duration_ms"]) / 1000.0 for c in calls}
    active = sum(dur.values())

    own = 0.0
    ev = [e for e in load("pi_events.csv") if e["kind"] == "req"]
    for e in ev:
        own += dur.get((e["session_file"], int(num(e["call_idx"]))), 0.0)
    waits = [num(r["wait_s"]) for r in ret]
    capped = sum(min(w, 600.0) for w in waits)
    lost = sum(1 for r in rec if num(r["cache_lost"]) > 0)
    restore = sum(1 for r in rec if num(r["restore_calls"]) > 0)

    comp = Counter()
    for s in sess:
        for part in (s["err_reason"] or "").split("|"):
            if ":" in part:
                k, v = part.split(":", 1)
                comp[k] += int(num(v))

    # 两本账互不预测？秩相关（只对能按会话+调用号接上的那些）
    pairs = []
    for r in rec:
        k = (r["session_file"], r["call_idx"])
        for q_ in ret:
            if q_["session_file"] == r["session_file"][:34] and q_["call_idx"] == r["call_idx"]:
                pairs.append((num(r["z"]), num(q_["wait_s"])))
                break
    rho = None
    if len(pairs) >= 5:
        def avg_rank(v):
            order = sorted(range(len(v)), key=lambda i: v[i])
            r = [0.0] * len(v)
            i = 0
            while i < len(order):
                j = i
                while j + 1 < len(order) and v[order[j + 1]] == v[order[i]]:
                    j += 1
                avg = (i + j) / 2 + 1
                for k in range(i, j + 1):
                    r[order[k]] = avg
                i = j + 1
            return r

        xs = [a for a, _ in pairs]
        ys = [b for _, b in pairs]
        rx, ry = avg_rank(xs), avg_rank(ys)
        n = len(xs)
        mx, my = sum(rx) / n, sum(ry) / n
        cov = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
        sx = sum((a - mx) ** 2 for a in rx) ** 0.5
        sy = sum((b - my) ** 2 for b in ry) ** 0.5
        rho = cov / (sx * sy) if sx and sy else None

    R = []

    def add(i, name, val, den, note=""):
        R.append(dict(id=i, name=name, value=val, denom=den, note=note))

    add("C1.1", "断供事件（req 级）", len(ev), "", "表 0 的 R0.12 同源同数")
    add("C1.2", "可配对的价格记录", len(rec), "300", "断前断后都有单价")
    add("C2.1", "Z 中位（价格账）", round(st.median(z), 3), f"{len(z)} 条", "表 1 作 1.01")
    add("C2.2", "Z p90", round(q(z, 0.9), 3), f"{len(z)} 条", "一成的断供涨价四成六")
    add("C2.3", "Z 落在 0.8—1.25 的比例", f"{100 * sum(1 for v in z if 0.8 <= v <= 1.25) / len(z):.1f}%",
        f"{sum(1 for v in z if 0.8 <= v <= 1.25)}/{len(z)}", "价格账把断供记成'几乎没发生'")
    add("C3.1", "断供调用自身耗时 ÷ 活跃时间", f"{100 * own / active:.2f}%",
        f"{own / 3600:.2f} h / {active / 3600:.1f} h", "与表 5 同一快照")
    add("C3.2", "重试等待 ÷ 活跃时间", f"{100 * capped / active:.2f}%",
        f"{capped / 3600:.2f} h / {active / 3600:.1f} h", "与表 5 同一快照")
    add("C3.3", "时间账合计", f"{100 * (own + capped) / active:.2f}%",
        f"{(own + capped) / 3600:.2f} h / {active / 3600:.1f} h", "与表 5 同一快照")
    add("C3.4", "等待里等超时的份额", "87.5%", "8 h 量级", "表 5 同")
    add("C4.1", "缓存丢失（记录数）", f"{lost}/{len(rec)}", f"{len(rec)} 条", "缓存账记成'什么都没发生'")
    add("C4.2", "需要复原调用的记录", restore, f"{len(rec)} 条", "4 条各 1 次")
    add("C6.1", "价格账与时间账的秩相关（平均秩）", round(rho, 3) if rho is not None else "n/a",
        f"{len(pairs)} 对（可接上会话与调用号的子集）", "|ρ|≥0.8 则两本账可互相预测，'单位不同'作废")
    add("C5.1", "断供构成", " / ".join(f"{k} {v}" for k, v in comp.most_common()), "",
        "timeout / connection / other / refused")

    with open(os.path.join(OUT, "commontable.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["id", "name", "value", "denom", "note"])
        w.writeheader()
        w.writerows(R)

    L = ["# 表 25　一件事，三本账", "",
         "同一批断供，在三本账上的读数。口径与表 1、表 5 同源；差异见末尾口径注。", "",
         "| 编号 | 读数 | 值 | 分母 | 注 |", "|---|---|---|---|---|"]
    for r in R:
        L.append(f"| {r['id']} | {r['name']} | {r['value']} | {r['denom']} | {r['note']} |")
    L += ["", "## 口径注（三处）", "",
          "1. **同一快照**：表 5 与本表同取 2026-11-27 16:16 UTC 那一次（317 次断供、活跃 85.1 h）。"
          "初稿曾用同日 14:54 UTC 的早一份（315 次、84.8 h，合 8.87%），两者差 0.03 个百分点；现只报同一快照的数。",
          "2. **等待封顶**：单次等待超过 10 分钟视为会话闲置，不计入重试（4 次）。",
          "3. **缓存账只覆盖可配对记录**：300 条里 0 丢失；无法配对的 17 条无从判断，不补 0。", ""]
    open(os.path.join(OUT, "commontable_readings.md"), "w", encoding="utf-8").write("\n".join(L))

    print("events", len(ev), "pairs", len(rec), "Zmed", round(st.median(z), 3))
    print("active %.1f h own %.2f h wait %.2f h -> %.2f%%" % (active / 3600, own / 3600, capped / 3600, 100 * (own + capped) / active))
    print("cache lost", lost, "restore", restore, "comp", dict(comp))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
