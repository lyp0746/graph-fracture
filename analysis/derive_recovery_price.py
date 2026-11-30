#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""重连阻抗（表 1）：断一次，恢复要付多少。

口径见 analysis/PROTOCOL-recovery.md。
输出：
  data/derived/pi_recovery.csv        一次断供一行
  data/derived/pi_recovery_readings.md  汇总
"""
from __future__ import annotations

import csv
import json
import os
import statistics
from collections import defaultdict

OUT = r"D:\0_Article\graph-fracture\data\derived"


def num(x, d=0.0):
    try:
        return float(x)
    except (TypeError, ValueError):
        return d


def unit_price(r):
    t = num(r["tok_in"]) + num(r["tok_out"]) + num(r["tok_cache_r"]) + num(r["tok_cache_w"])
    return (num(r["cost_usd"]) / t) if t else None


def cache_share(r):
    cr, ti = num(r["tok_cache_r"]), num(r["tok_in"])
    return cr / (cr + ti) if (cr + ti) else None


def pct(a, b):
    return round(100.0 * a / b, 2) if b else None


def main() -> int:
    rows = list(csv.DictReader(open(os.path.join(OUT, "pi_calls.csv"), encoding="utf-8-sig")))
    by = defaultdict(list)
    for r in rows:
        by[r["session_file"]].append(r)

    events = []
    for sid, calls in by.items():
        calls.sort(key=lambda r: int(r["call_idx"]))
        n = len(calls)
        for i, r in enumerate(calls):
            if r["is_req_error"] != "1":
                continue
            # 断前窗口：之前至多 3 次、且缓存读 > 0、且非错误
            pre = []
            j = i - 1
            while j >= 0 and len(pre) < 3:
                q = calls[j]
                if q["is_req_error"] != "1" and num(q["tok_cache_r"]) > 0:
                    pre.append(q)
                j -= 1
            if not pre:
                continue
            # 断后：第一次成功调用
            k = i + 1
            streak = 0
            while k < n and calls[k]["is_req_error"] == "1":
                streak += 1
                k += 1
            if k >= n:
                continue
            post = calls[k]

            pu = [unit_price(q) for q in pre if unit_price(q)]
            qu = unit_price(post)
            if not pu or not qu:
                continue
            pre_unit = statistics.mean(pu)
            z = qu / pre_unit if pre_unit else None

            cb = [cache_share(q) for q in pre if cache_share(q) is not None]
            cache_before = statistics.mean(cb) if cb else None
            cache_after = cache_share(post)

            # 复原：从断后开始，缓存份额回到断前 90%
            restore = 20
            if cache_before:
                for m in range(k, min(n, k + 20)):
                    cs = cache_share(calls[m])
                    if cs is not None and cs >= 0.9 * cache_before:
                        restore = m - k
                        break

            events.append({
                "session_file": sid[:34],
                "call_idx": int(r["call_idx"]),
                "streak": streak,
                "err": (r["error_message"] or "")[:40].replace(",", " "),
                "pre_unit_usd_per_tok": round(pre_unit, 10),
                "post_unit_usd_per_tok": round(qu, 10),
                "z": round(z, 3) if z else "",
                "cache_before": round(cache_before, 4) if cache_before is not None else "",
                "cache_after": round(cache_after, 4) if cache_after is not None else "",
                "cache_lost": int(cache_after == 0 and (cache_before or 0) > 0.5),
                "restore_calls": restore,
            })

    os.makedirs(OUT, exist_ok=True)
    if events:
        with open(os.path.join(OUT, "pi_recovery.csv"), "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(events[0].keys()))
            w.writeheader()
            for e in events:
                w.writerow(e)

    zs = sorted(e["z"] for e in events if e["z"] != "")
    rc = sorted(e["restore_calls"] for e in events)
    lost = sum(e["cache_lost"] for e in events)
    streak1 = sum(1 for e in events if e["streak"] == 0)

    def q(v, p):
        return v[min(len(v) - 1, int(len(v) * p))] if v else None

    readings = [
        ("T1.1", "重连阻抗 Z（中位）", round(statistics.median(zs), 2) if zs else None, "倍",
         f"{len(zs)} 次可配对断供",
         "Z 中位落在 0.8–1.25 之间则作废"),
        ("T1.2", "重连阻抗 Z（p90）", round(q(zs, 0.9), 2) if zs else None, "倍",
         "同上", "若 p90 与中位差不到 1.5 倍，则“长尾”不成立"),
        ("T1.3", "断后缓存被清空的比例", pct(lost, len(events)), "%",
         f"{lost} / {len(events)}",
         "若 < 5% 则“断供即失缓存”不成立"),
        ("T1.4", "复原到断前九成缓存所需调用数（中位）",
         round(statistics.median(rc), 1) if rc else None, "次",
         f"{len(rc)} 次事件",
         "若中位 = 1 则“重连有长尾”不成立"),
        ("T1.5", "断供后立刻再断的比例", pct(len(events) - streak1, len(events)), "%",
         f"{len(events) - streak1} / {len(events)}",
         "若为 0 则“断裂会连击”不成立"),
        ("T1.6", "断前缓存份额（中位）",
         round(statistics.median([e["cache_before"] for e in events if e["cache_before"] != ""]), 4)
         if events else None, "份额", f"{len(events)} 次", "若 < 0.8 则“稳态靠缓存”在断点处不成立"),
    ]

    lines = ["# 表 1　重连阻抗", "",
             f"事件：{len(events)} 次可配对的断供（总断供 317 次，部分缺断前窗口或断后无成功调用）。", "",
             "| 编号 | 读数 | 值 | 单位 | 样本 | 否证线 |", "|---|---|---|---|---|---|"]
    for rid, claim, val, u, s, fal in readings:
        lines.append(f"| {rid} | {claim} | {val} | {u} | {s} | {fal} |")
    lines += ["", "## 断供原因与 Z 的关系（描述性，不作结论）", "",
              "| 原因 | 次数 | Z 中位 |", "|---|---|---|"]
    byerr = defaultdict(list)
    for e in events:
        byerr[e["err"]].append(e["z"])
    for k in sorted(byerr, key=lambda x: -len(byerr[x]))[:6]:
        v = [x for x in byerr[k] if x != ""]
        lines.append(f"| {k or '(空)'} | {len(byerr[k])} | {round(statistics.median(v), 2) if v else ''} |")
    open(os.path.join(OUT, "pi_recovery_readings.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")

    json.dump({"events": len(events), "readings": readings},
              open(os.path.join(OUT, "pi_recovery_readings.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    for rid, claim, val, u, s, fal in readings:
        print(f"{rid}  {val}  {u}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
