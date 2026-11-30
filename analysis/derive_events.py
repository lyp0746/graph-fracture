#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把日志抽成一张事件长表：一次断供／一次工具失败／一次裁剪，各一行。

输出 data/derived/pi_events.csv
  session_file, call_idx, ts_utc, kind, detail, tool

kind ∈ {req, tool, ctx}
  req  = stopReason=error
  tool = toolResult.isError
  ctx  = context_edit
call_idx = 该事件发生时已经发生的模型调用数（1 起）。

快照：日志在长，同一次抽取必须钉在同一个截止时刻上。
  python analysis/derive_events.py --until 2026-11-27T16:16:22Z
不加 --until 则取全部（会随日志增长而变，不可与已冻结的 pi_calls.csv 对齐）。
"""
from __future__ import annotations

import argparse
import csv
import json
import os
from datetime import datetime

ROOT = r"C:\Users\16103\.pi\agent\sessions"
OUT = r"D:\0_Article\graph-fracture\data\derived"


def ts_of(o):
    s = o.get("timestamp")
    if isinstance(s, str):
        return s
    if isinstance(s, (int, float)):
        return datetime.utcfromtimestamp(s / 1000).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
    return ""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--until", default="",
                    help="只取该 UTC 时刻（含）之前的事件，如 2026-11-27T16:16:22Z")
    until = ap.parse_args().until

    rows = []
    for dirpath, _d, files in os.walk(ROOT):
        for fn in files:
            if not fn.endswith(".jsonl"):
                continue
            path = os.path.join(dirpath, fn)
            n_call = 0
            with open(path, "r", encoding="utf-8", errors="replace") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        o = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    tso = ts_of(o)
                    if until and tso and tso > until:
                        break
                    t = o.get("type")
                    if t == "context_edit":
                        rows.append({"session_file": fn, "call_idx": n_call, "ts_utc": tso,
                                     "kind": "ctx", "detail": "", "tool": ""})
                        continue
                    if t != "message":
                        continue
                    m = o.get("message")
                    if not isinstance(m, dict):
                        continue
                    role = m.get("role")
                    if role == "assistant":
                        n_call += 1
                        if m.get("stopReason") == "error":
                            rows.append({"session_file": fn, "call_idx": n_call, "ts_utc": tso,
                                         "kind": "req", "detail": (m.get("errorMessage") or "")[:60],
                                         "tool": ""})
                    elif role == "toolResult" and m.get("isError"):
                        rows.append({"session_file": fn, "call_idx": n_call, "ts_utc": tso,
                                     "kind": "tool",
                                     "detail": _flat(m.get("content")),
                                     "tool": m.get("toolName") or ""})

    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "pi_events.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["session_file", "call_idx", "ts_utc", "kind", "detail", "tool"])
        w.writeheader()
        for r in rows:
            w.writerow(r)
    print("events", len(rows))
    return 0


def _flat(content):
    if isinstance(content, str):
        return content[:60].replace("\n", " ")
    if isinstance(content, list):
        for b in content:
            if isinstance(b, dict) and b.get("type") == "text":
                return (b.get("text") or "")[:60].replace("\n", " ")
    return ""


if __name__ == "__main__":
    raise SystemExit(main())
