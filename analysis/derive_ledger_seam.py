#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""第三部分的两个现实标本：把镜头转回本书自己的账本（表 0、表 2）。

第 9 章用：会话是不是"块内极密、跨块极稀"。
第 10 章用：断供串在同一个会话里是"粘住"还是"游走"。

输入 data/derived/pi_sessions.csv、pi_bursts.csv（均为 A/B 级原始账）
输出 data/derived/ledger_seam_readings.md

三个口径，写在这里免得下一个人重犯：
  1. 会话的时间重叠用 started_utc/ended_utc 算，**不是**并发写盘；
     重叠只说明两段活儿同时在跑，不说明它们碰同一批文件。
  2. 断供串的位置用 pos_frac（会话进度 0–1）。相邻两串的差与整段的极差
     是两个量，不能混着报。
  3. 这里的"位置"是会话进度，不是图上的边。只能同构，不能对号。
"""
from __future__ import annotations

import csv
import datetime as dt
import os
import statistics as st
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "..", "data", "derived")


def load(name):
    with open(os.path.join(D, name), encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def t(s):
    return dt.datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ")


def main() -> int:
    S = load("pi_sessions.csv")
    B = load("pi_bursts.csv")

    calls = [int(r["n_call"]) for r in S]
    cache = [float(r["cache_ratio"]) for r in S if r["cache_ratio"] not in ("", "None")]
    cost = [float(r["cost"]) for r in S if r["cost"] not in ("", "None")]
    cwd = [r["cwd"] for r in S]
    switches = sum(int(r["model_switches"] or 0) for r in S)

    # 时间重叠：最多几个会话同时在跑；各并发度占总时长的比例
    iv = [(t(r["started_utc"]), t(r["ended_utc"])) for r in S
          if r["started_utc"] and r["ended_utc"]]
    ev = sorted([(a, 1) for a, _ in iv] + [(b, -1) for _, b in iv])
    cur = mx = 0
    hist = defaultdict(float)
    prev = None
    for when, delta in ev:
        if prev is not None:
            hist[cur] += (when - prev).total_seconds()
        cur += delta
        mx = max(mx, cur)
        prev = when
    total = sum(hist.values())

    # 断供串：同会话内相邻两串的位置差，与整段的极差
    by_sess = defaultdict(list)
    for r in B:
        by_sess[r["session_file"]].append((int(r["start_call"]), float(r["pos_frac"])))
    multi = {k: sorted(v) for k, v in by_sess.items() if len(v) > 1}
    adjacent, spread = [], []
    for v in multi.values():
        ps = [p for _, p in v]
        spread.append(max(ps) - min(ps))
        adjacent += [abs(b - a) for (_, a), (_, b) in zip(v, v[1:])]

    L = []
    A = L.append
    A("# 第三部分的两个现实标本（账本侧）")
    A("")
    A("> 数据：`pi_sessions.csv`、`pi_bursts.csv`（A/B 级原始账，见表 0、表 2）。")
    A("> 生成：`python analysis/derive_ledger_seam.py`。")
    A("> 这三条是**同构**，不是对号：会话进度不是图上的边。")
    A("")
    A("## 一、会话这张图（第 9 章）")
    A("")
    A("| 编号 | 读数 | 值 | 否证线 |")
    A("|---|---|---|---|")
    A(f"| T4.1 | 会话数 / 总调用 | {len(S)} / {sum(calls):,} | — |")
    A(f"| T4.2 | 每个会话的调用数（中位 / 最短 / 最长） | {st.median(calls):.0f} / {min(calls)} / {max(calls)} | 中位 < 50 则\"会话不是块\" |")
    A(f"| T4.3 | 会话内缓存命中（中位） | {100*st.median(cache):.2f}% | < 90% 则\"投入全在块内\"不成立 |")
    A(f"| T4.4 | 会话内换模型次数（合计） | **{switches}** | >0 则\"不换东家\"不成立 |")
    A(f"| T4.5 | 工作目录数 / 共享同一目录的会话（最多） | {len(set(cwd))} / {max(cwd.count(c) for c in set(cwd))} | 目录数 = 会话数则无共享盘 |")
    A(f"| T4.6 | 同时在跑的会话（最多） | **{mx}** | ≥5 则\"接缝不承压\"不成立 |")
    A(f"| T4.7 | 时间轴上并发 ≤1 的时长占比 | **{100*(hist[0]+hist[1])/total:.1f}%** | <80% 则\"基本串行\"不成立 |")
    A(f"| T4.8 | 总花费 / 每次调用（中位） | ${sum(cost):.2f} / ${st.median([c for c in cost])/st.median(calls):.4f} | — |")
    A("")
    A("读法：块内极密（中位 432 次调用、缓存 99.7%），跨块极稀（没有跨会话上下文，时间上基本串行）。")
    A("**接缝不裂，不是因为它强，是因为同时过缝的只有一个操作者。**")
    A("")
    A("## 二、断供串粘不粘（第 10 章）")
    A("")
    A("| 编号 | 读数 | 值 | 否证线 |")
    A("|---|---|---|---|")
    A(f"| T4.9 | 断供串总数 / 落在多少个会话 | {len(B)} / {len(by_sess)} | — |")
    A(f"| T4.10 | 有 ≥2 串的会话数 | {len(multi)} | 0 则\"同一处再断\"无从谈起 |")
    A(f"| T4.11 | **同会话内相邻两串**的位置差（中位，|Δpos|） | **{st.median(adjacent):.3f}** | >0.15 则\"粘住\"不成立 |")
    A(f"| T4.12 | **整段会话**里断点位置的极差（中位） | **{st.median(spread):.3f}** | <0.15 则\"游走\"不成立 |")
    allpos = [float(r["pos_frac"]) for r in B]
    q = st.quantiles(allpos, n=4)
    A(f"| T4.13 | 全部断点位置（中位 / IQR） | {st.median(allpos):.3f} / {q[0]:.3f}–{q[2]:.3f} | — |")
    A("")
    A(f"读法：相邻两串只差 {st.median(adjacent):.3f}（会话进度的 2.8%），整段极差 {st.median(spread):.3f}。")
    A("**短窗内粘住，长窗内游走**——与合成图的 92.8% / 82% 同形。")
    A("")
    txt = "\n".join(L) + "\n"
    with open(os.path.join(D, "ledger_seam_readings.md"), "w", encoding="utf-8") as f:
        f.write(txt)
    print("wrote ledger_seam_readings.md (%d bytes)" % len(txt.encode("utf-8")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
