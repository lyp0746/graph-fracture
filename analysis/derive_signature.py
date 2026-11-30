#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""表 27　跨格签名：两本账上都签名的人，有几个？

三重口径，任一跨格即算签名：
  会话内   同一会话里出现过 ≥2 个 provider（或 ≥2 个 model）
  跨会话   按开始时间排序，相邻两会话的 model 集合不同
  缓存     复原调用发生在不同 provider 之间

另记两处局部性：工作目录、并发。
输出 data/derived/signature.csv、signature_readings.md（表 27）。
"""
from __future__ import annotations

import csv
import os
import sys
from collections import Counter, defaultdict
from datetime import datetime

sys.stdout.reconfigure(encoding="utf-8")
D = r"D:\0_Article\graph-fracture\data\derived"
OUT = D


def load(n):
    with open(os.path.join(D, n), encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def parse(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def main() -> int:
    S = load("pi_sessions.csv")
    C = load("pi_calls.csv")
    R = load("pi_recovery.csv")

    prov = defaultdict(set)
    mods = defaultdict(set)
    for c in C:
        prov[c["session_file"]].add(c["provider"])
        mods[c["session_file"]].add(c["model"])

    n_sess = len(S)
    multi_prov = sum(1 for s in S if len(prov.get(s["session_file"], ())) > 1)
    multi_mod = sum(1 for s in S if len(mods.get(s["session_file"], ())) > 1)

    S.sort(key=lambda r: r["started_utc"])
    sets = [tuple(sorted(mods.get(r["session_file"], ()))) for r in S]
    changes = [(i, sets[i], sets[i + 1]) for i in range(len(sets) - 1) if sets[i] != sets[i + 1]]

    # 缓存复原：同一会话只有一个 provider 时，复原天然不跨供应商
    sess_prov = {s["session_file"]: prov.get(s["session_file"], set()) for s in S}
    cross_cache = 0
    for r in R:
        # 记录里没有 provider 列；用会话级 provider 集合判断"能否跨"
        if len(sess_prov.get(r["session_file"], set())) > 1:
            cross_cache += 1

    cwd = Counter(s["cwd"] for s in S)
    dirs = cwd.most_common()

    # 并发：墙钟 vs 活跃并集
    ev = []
    for s in S:
        ev.append((parse(s["started_utc"]), 1))
        ev.append((parse(s["ended_utc"]), -1))
    ev.sort()
    cur, last, span, union, one = 0, ev[0][0], 0.0, 0.0, 0.0
    mx = 0
    for t, d in ev:
        dt = (t - last).total_seconds()
        if cur >= 1:
            span += 0
            union += dt
            if cur == 1:
                one += dt
        if cur <= 1:
            span += dt
        cur += d
        mx = max(mx, cur)
        last = t
    # 上面的 span 只在 cur<=1 时累加，需单独算总跨度
    total_span = (ev[-1][0] - ev[0][0]).total_seconds()

    strict = multi_prov + multi_mod
    loose = strict + len(changes)

    Rd = []

    def add(i, name, val, den, note=""):
        Rd.append(dict(id=i, name=name, value=val, denom=den, note=note))

    add("G1.1", "会话内跨供应商", f"{multi_prov}/{n_sess}", f"{n_sess} 会话", "任一会话出现 ≥2 个 provider")
    add("G1.2", "会话内换模型", f"{multi_mod}/{n_sess}", f"{n_sess} 会话", "任一会话出现 ≥2 个 model")
    add("G2.1", "相邻会话的模型集变化", f"{len(changes)}/{n_sess - 1}", f"{n_sess - 1} 个相邻对",
        "唯一一次是首个会话（v4-flash），此后 67 个会话同模型")
    add("G3.1", "跨供应商的缓存复原", f"{cross_cache}/{len(R)}", f"{len(R)} 条复原记录", "结构性 0：全账只有一个 provider")
    add("G4.1", "工作目录数", len(cwd), "", "最多一个目录 44/68")
    add("G4.2", "最大目录的会话份额", f"{dirs[0][1]}/{n_sess}", f"{n_sess} 会话", dirs[0][0])
    add("G5.1", "并发 ≤1 的份额（墙钟）", f"{100 * span / total_span:.1f}%",
        f"{total_span / 3600:.0f} h", "分母含夜间与闲置")
    add("G5.2", "并发 ≤1 的份额（活跃并集）", f"{100 * one / union:.1f}%",
        f"{union / 3600:.1f} h", "分母是至少有一个会话在跑的时间")
    add("G5.3", "最大并发会话数", mx, "", "")
    add("G6.1", "签名率（严格）", f"{strict}/{n_sess}", f"{n_sess} 会话", "会话内跨格")
    add("G6.2", "签名率（放宽）", f"{loose}/{n_sess}（{100 * loose / n_sess:.1f}%）", f"{n_sess} 会话",
        "含跨会话的模型集变化")

    with open(os.path.join(OUT, "signature.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["id", "name", "value", "denom", "note"])
        w.writeheader()
        w.writerows(Rd)

    L = ["# 表 27　跨格签名", "",
         f"来源：`pi_sessions.csv`、`pi_calls.csv`、`pi_recovery.csv`（{n_sess} 会话）。",
         "口径：三重（会话内／跨会话／缓存），任一跨格即算签名。", "",
         "| 编号 | 读数 | 值 | 分母 | 注 |", "|---|---|---|---|---|"]
    for r in Rd:
        L.append(f"| {r['id']} | {r['name']} | {r['value']} | {r['denom']} | {r['note']} |")
    L += ["", "## 两处口径注", "",
          "1. **签名率 0 是结构性的**：全账只有一个 provider（deepseek），所以\"跨供应商\"这一档在数据上不可能发生。"
          "0/68 说的是这台机器上只有一格，不是组织里没人签名。",
          "2. **并发两个分母**：墙钟 2,480 h 含夜间，得 97.6%；活跃并集 829.6 h 得 92.8%。同一个结论，两个都报。", ""]
    open(os.path.join(OUT, "signature_readings.md"), "w", encoding="utf-8").write("\n".join(L))

    print("sessions", n_sess, "multi_prov", multi_prov, "multi_mod", multi_mod, "changes", len(changes))
    print("dirs", len(cwd), "top", dirs[0], "wall %.1f%% union %.1f%% max %d"
          % (100 * span / total_span, 100 * one / union, mx))
    print("strict", strict, "loose", loose)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
