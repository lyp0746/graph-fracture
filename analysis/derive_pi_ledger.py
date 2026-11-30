#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""在 pi_sessions.csv / pi_calls.csv 上算“表 0”的读数。

一条结果一个读数，每个读数带：值、样本、口径、否证线。
输出 data/derived/pi_ledger_readings.json 与 .md（正文表 0 的底稿）。

用法：
  python analysis/derive_pi_ledger.py
"""
from __future__ import annotations

import csv
import json
import os
import statistics
from collections import Counter, defaultdict

OUT = r"D:\0_Article\graph-fracture\data\derived"


def load(name):
    with open(os.path.join(OUT, name), encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def num(x, default=0.0):
    try:
        return float(x)
    except (TypeError, ValueError):
        return default


def pct(a, b):
    return round(100.0 * a / b, 3) if b else None


def main() -> int:
    S = load("pi_sessions.csv")
    C = load("pi_calls.csv")

    tok_in = sum(num(r["tok_in"]) for r in S)
    tok_out = sum(num(r["tok_out"]) for r in S)
    tok_cr = sum(num(r["tok_cache_r"]) for r in S)
    tok_cw = sum(num(r["tok_cache_w"]) for r in S)
    tok_all = tok_in + tok_out + tok_cr + tok_cw
    cost = sum(num(r["cost"]) for r in S)
    n_call = len(C)
    n_user = sum(int(num(r["n_user"])) for r in S)
    n_tool = sum(int(num(r["n_tool"])) for r in S)
    n_tool_err = sum(int(num(r["n_tool_err"])) for r in S)
    n_req_err = sum(int(num(r["n_req_err"])) for r in S)
    n_ctx = sum(int(num(r["n_ctx_edit"])) for r in S)

    # 冷启动：每个会话的第一次调用（cacheRead 必为 0 或极小）
    first_cost = first_tok = 0.0
    warm_cost = warm_tok = 0.0
    seen = set()
    for r in C:
        sid = r["session_file"]
        t = num(r["tok_in"]) + num(r["tok_out"]) + num(r["tok_cache_r"]) + num(r["tok_cache_w"])
        c = num(r["cost_usd"])
        if sid not in seen:
            seen.add(sid)
            first_cost += c
            first_tok += t
        else:
            warm_cost += c
            warm_tok += t

    def per_million(c, t):
        return round(1e6 * c / t, 4) if t else None

    # 上下文峰值
    peaks = sorted(int(num(r["peak_ctx"])) for r in S)
    # 首次失效位置
    ff = [int(num(r["first_fail_call"])) for r in S if r["first_fail_call"] != ""]

    # 断供原因构成
    err_mix = Counter()
    for r in S:
        for part in (r["err_reason"] or "").split("|"):
            if part:
                k, _, v = part.partition(":")
                err_mix[k] += int(num(v))

    readings = [
        {
            "id": "R0.1",
            "claim": "全部再生成本里，判断的份额",
            "value": pct(tok_out, tok_all),
            "unit": "输出 token / 全部 token，%",
            "sample": f"{len(S)} 会话 / {n_call} 次调用",
            "note": "输出 23.9M，缓存读 11.72B。判断份额不到千分之三。",
            "falsifier": "若剔除缓存读后，输出份额升到 10% 以上，则“几乎全是重放”不成立。",
        },
        {
            "id": "R0.2",
            "claim": "缓存命中率（重放靠什么撑着）",
            "value": pct(tok_cr, tok_cr + tok_in),
            "unit": "%",
            "sample": f"{len(S)} 会话",
            "note": "每 1000 个被读入的 token，997 个来自缓存。",
            "falsifier": "若任一主要会话的缓存率低于 90%，则口径需按会话拆开。",
        },
        {
            "id": "R0.3",
            "claim": "每百万 token 的实际支出",
            "value": per_million(cost, tok_all),
            "unit": "USD / 1M token",
            "sample": f"${cost:.2f} / {tok_all/1e9:.2f}B token",
            "note": "含缓存价。",
            "falsifier": "若把缓存读按原价重算，单价会跳一个量级；这一条只在缓存有效期内成立。",
        },
        {
            "id": "R0.4",
            "claim": "冷启动与稳态的单价比",
            "value": round(per_million(first_cost, first_tok) / per_million(warm_cost, warm_tok), 2)
            if warm_tok else None,
            "unit": "倍",
            "sample": f"{len(seen)} 个会话的首调用 vs 其余",
            "note": "换供应商、清上下文、断供重启，付的是首调用价。",
            "falsifier": "若首调用单价不高于稳态的 3 倍，则“缓存即人质”不成立。",
        },
        {
            "id": "R0.5",
            "claim": "手脚失灵率",
            "value": pct(n_tool_err, n_tool),
            "unit": "失败工具调用 / 全部工具调用，%",
            "sample": f"{n_tool_err} / {n_tool}",
            "note": "一次工具失败后面往往跟着 1–3 次重试，故以调用计而非以任务计。",
            "falsifier": "若按任务计（去重后）低于 1%，则“手脚常失灵”是重试放大的错觉。",
        },
        {
            "id": "R0.6",
            "claim": "断供率",
            "value": pct(n_req_err, n_call),
            "unit": "请求错误 / 全部调用，%",
            "sample": f"{n_req_err} / {n_call}",
            "note": "样本里 314 次，集中在 3 个会话。",
            "falsifier": "若剔除这 3 个会话后仍高于 0.5%，则是常态而非事故。",
        },
        {
            "id": "R0.7",
            "claim": "记忆被裁的频率",
            "value": pct(n_ctx, n_call),
            "unit": "上下文编辑 / 全部调用，%",
            "sample": f"{n_ctx} / {n_call}",
            "note": "平均每 112 次调用裁一次；长会话里最高 55 次。",
            "falsifier": "若裁剪后紧接着出现两次以上同类错误，则“裁剪致失忆”可测。",
        },
        {
            "id": "R0.8",
            "claim": "上下文峰值",
            "value": peaks[-1] if peaks else None,
            "unit": "token",
            "sample": f"中位 {peaks[len(peaks)//2]}，p90 {peaks[int(len(peaks)*0.9)]}，最大 {peaks[-1]}",
            "note": "接近百万上下文。",
            "falsifier": "若峰值与成本不相关（相关系数 < 0.3），则“长上下文驱动成本”不成立。",
        },
        {
            "id": "R0.9a",
            "claim": "入口就失败（第 1 次调用即工具报错）的会话占比",
            "value": pct(sum(1 for r in S if r["first_tool_err_call"] == "1"), len(S)),
            "unit": "%",
            "sample": f"{sum(1 for r in S if r['first_tool_err_call'] == '1')} / {len(S)}",
            "note": "多数是路径写法：先试 /d/ 再退回 /mnt/d/。第一米不是能力边界，是惯例边界。",
            "falsifier": "若抽样看首条错误信息，路径类不到一半，则“惯例边界”说法作废。",
        },
        {
            "id": "R0.9b",
            "claim": "中段首次断供的位置（第 2 次调用起）",
            "value": (lambda v: round(statistics.median(v), 1) if v else None)(
                [int(num(r["first_req_err_call"])) for r in S
                 if r["first_req_err_call"] != "" and int(num(r["first_req_err_call"])) >= 2]),
            "unit": "调用序号（中位）",
            "sample": f"{sum(1 for r in S if r['first_req_err_call'] not in ('', '1'))} 个会话有中段断供",
            "note": "撑到一百多次才开始断，说明断供不是入口问题。",
            "falsifier": "若断供位置与会话长度无关（相关系数 < 0.3），则不是“越长越断”。",
        },
        {
            "id": "R0.9c",
            "claim": "第一次被裁记忆的位置",
            "value": (lambda v: round(statistics.median(v), 1) if v else None)(
                [int(num(r["first_ctx_call"])) for r in S if r["first_ctx_call"] != ""]),
            "unit": "调用序号（中位）",
            "sample": f"{sum(1 for r in S if r['first_ctx_call'] != '')} 个会话被裁过",
            "note": "被裁的意思是：前面的账不再原样在场。",
            "falsifier": "若裁剪后的下一轮错误率与裁剪前持平，则“裁剪致失忆”不可测。",
        },
        {
            "id": "R0.12",
            "claim": "断供的构成",
            "value": " | ".join(f"{k}:{v}" for k, v in err_mix.most_common()),
            "unit": "次数",
            "sample": f"{sum(err_mix.values())} 次",
            "note": "timeout 与 connection 合起来占多数；refused 是云端主动拒绝。",
            "falsifier": "若 refused 占比为 0，则“云端会拒”一说不成立。",
        },
        {
            "id": "R0.10",
            "claim": "一个用户轮换来多少次模型调用",
            "value": round(n_call / n_user, 2) if n_user else None,
            "unit": "次 / 轮",
            "sample": f"{n_call} / {n_user}",
            "note": "这是“手脚”在跑，不是“脑”在跑。",
            "falsifier": "若按项目拆分后中位数低于 5，则是少数长任务拉高了均值。",
        },
        {
            "id": "R0.11",
            "claim": "供应商切换次数",
            "value": sum(int(num(r["model_switches"])) for r in S),
            "unit": "次",
            "sample": f"{len(S)} 会话，2 个模型",
            "note": "零。可传递性在账面上存在，在行为上没有行使。",
            "falsifier": "若把跨会话的模型更替算作切换，则为 1 次（deepseek-flash → deepseek-v4-flash）。",
        },
    ]

    json.dump({"generated": "auto", "readings": readings}, open(
        os.path.join(OUT, "pi_ledger_readings.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    lines = ["# 表 0　pi 账本读数", "",
             f"样本：{len(S)} 个会话，{n_call} 次模型调用，{n_user} 个用户轮，{n_tool} 次工具调用。",
             f"区间：2026-08-16 至 2026-11-27。总支出 ${cost:.2f}。", "",
             "| 编号 | 读数 | 值 | 单位 | 口径 | 否证线 |",
             "|---|---|---|---|---|---|"]
    for r in readings:
        lines.append(f"| {r['id']} | {r['claim']} | {r['value']} | {r['unit']} | {r['sample']} | {r['falsifier']} |")
    open(os.path.join(OUT, "pi_ledger_readings.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")

    for r in readings:
        print(f"{r['id']:6s} {str(r['value']):>10s} {r['unit']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
