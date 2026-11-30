#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""第 7 章：手脚的分类账。用的是同一本 pi 账（表 0）。

量四件：
  1. 块内闭环有多快（缓存命中、每次调用的时长）
  2. 块外的把握有多大（工具失败率、按工具分）
  3. 失灵长什么样（失败文本归类）
  4. 失灵之后等多久（重试等待、断供耗时占比）

输出 data/derived/hands_readings.md
"""
from __future__ import annotations

import csv
import os
import re
import statistics as st
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "..", "data", "derived")


def load(name):
    with open(os.path.join(D, name), encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def classify(detail: str) -> str:
    d = detail.lower()
    d2 = d.replace(" ", "").replace("\x00", "")
    if d2.startswith("wsl:") or ("localhost" in d2 and "wsl" in d2):
        return "环境警告（WSL 代理）"
    if d.startswith("/usr/bin/env") or d.startswith("#!") or "=== " in d[:8]:
        return "脚本输出（被记成事件）"
    if "could not find the exact text" in d or "could not find edits" in d:
        return "编辑没对上"
    if "no such file" in d or "cannot access" in d or "not found" in d or "cannot remove" in d:
        return "路径不存在"
    if "permission denied" in d:
        return "权限"
    if "traceback" in d or "syntaxerror" in d or "error:" in d:
        return "脚本报错"
    if "timed out" in d or "timeout" in d or "code 124" in d:
        return "超时"
    if "cannot connect" in d or "connection" in d or "network" in d or "resolve" in d:
        return "网络"
    if "exited with code" in d or "exit code" in d:
        return "非零退出"
    return "其它"


def main() -> int:
    S = load("pi_sessions.csv")
    C = load("pi_calls.csv")
    E = load("pi_events.csv")
    R = load("pi_retry.csv")

    tool_calls = sum(int(r["n_tool"] or 0) for r in S)
    tool_err = sum(int(r["n_tool_err"] or 0) for r in S)
    cache = [float(r["cache_ratio"]) for r in S if r["cache_ratio"] not in ("", "None")]
    dur = [float(r["duration_ms"]) for r in C if r["duration_ms"] not in ("", "None")]
    tooluse = sum(1 for r in C if r["stop_reason"] == "toolUse")
    T = [r for r in E if r["kind"] == "tool"]
    by_tool = Counter(r["tool"] for r in T)
    by_class = Counter(classify(r["detail"]) for r in T)
    waits = [float(r["wait_s"]) for r in R if r["wait_s"] not in ("", "None")]
    attempts = [int(r["attempt"]) for r in R if r["attempt"] not in ("", "None")]
    sess_err = [int(r["n_tool_err"] or 0) for r in S]

    L = ["# 第 7 章读数：手脚的分类账", "",
         "> 数据：表 0 同一本 pi 账（`pi_sessions.csv`、`pi_calls.csv`、`pi_events.csv`、`pi_retry.csv`）。",
         "> 生成：`python analysis/derive_hands.py`。级：**A（本机日志）**，但只对一个用户、一年、一种用法有效。", "",
         "| 编号 | 读数 | 值 | 否证线 |", "|---|---|---|---|"]
    L.append(f"| H1 | 块内缓存命中（会话中位） | **{100*st.median(cache):.1f}%** | <90% |")
    L.append(f"| H2 | 单次调用时长（中位 / 90 分位） | {st.median(dur):.0f} ms / {st.quantiles(dur, n=10)[8]:.0f} ms | — |")
    L.append(f"| H3 | 调用里要动手的占比（stop_reason=toolUse） | **{100*tooluse/len(C):.1f}%**（{tooluse:,}/{len(C):,}） | <20% |")
    L.append(f"| H4 | 动手的失败率（工具调用计） | **{100*tool_err/tool_calls:.2f}%**（{tool_err:,}/{tool_calls:,}） | 按任务去重后 <1% |")
    L.append(f"| H5 | 每个会话的工具失败数（中位 / 最多） | {st.median(sess_err):.0f} / {max(sess_err)} | — |")
    turns = sum(int(r["n_user"] or 0) for r in S)
    calls = sum(int(r["n_call"] or 0) for r in S)
    L.append(f"| H6 | 失败集中在哪只手 | bash **{100*by_tool['bash']/len(T):.1f}%**；edit {100*by_tool['edit']/len(T):.1f}%；read {100*by_tool['read']/len(T):.1f}%；write {100*by_tool['write']/len(T):.1f}% | 若均匀分布则无「手」可言 |")
    L.append(f"| H7 | 每个用户回合的调用数 | **{calls/turns:.2f}**；乘以 4.6% = 每回合约 **{calls/turns*0.046:.2f}** 次事件 | <0.2 |")
    L.append(f"| H8 | 单次调用墙钟（中位 / 90 分位；最后一句另计） | {st.median(dur)/1000:.1f} s / {st.quantiles(dur,n=10)[8]/1000:.1f} s；总结句 {st.median([float(r['duration_ms']) for r in C if r['stop_reason']!='toolUse' and r['duration_ms'] not in ('','None')])/1000:.1f} s | — |")
    L.append("")
    L.append("## 失灵长什么样")
    L.append("")
    L.append("| 类别 | 次数 | 占比 |")
    L.append("|---|---|---|")
    for k, v in by_class.most_common():
        L.append(f"| {k} | {v} | {100*v/len(T):.1f}% |")
    L.append("")
    L.append("## 失灵之后等多久")
    L.append("")
    L.append(f"- 重试记录 {len(waits)} 条；等待中位 **{st.median(waits):.1f} 秒**，90 分位 {st.quantiles(waits, n=10)[8]:.1f} 秒。")

    L.append("- 断供自身耗时占活跃时间 7.00%、重试等待 1.90%，合计 8.90%（表 5，同一快照）。")
    txt = "\n".join(L) + "\n"
    with open(os.path.join(D, "hands_readings.md"), "w", encoding="utf-8") as f:
        f.write(txt)
    print(txt.encode("utf-8", "replace").decode("utf-8", "replace"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
