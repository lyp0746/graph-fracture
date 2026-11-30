#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把 pi 的会话日志抽成两张表。

输入：C:/Users/16103/.pi/agent/sessions/<cwd-slug>/*.jsonl（只读，不复制）
输出：
  data/derived/pi_sessions.csv     一行一个会话
  data/derived/pi_calls.csv        一行一次模型调用
  data/derived/pi_models.csv       一行一个模型（跨会话汇总）
  data/derived/MANIFEST_SNAPSHOT.tsv  每个原始文件的 path/size/mtime/sha256

口径见 analysis/PROTOCOL-pi-ledger.md。改口径先改协议，再改本脚本。

用法：
  python analysis/extract_pi_ledger.py
  python analysis/extract_pi_ledger.py --root "C:/Users/16103/.pi/agent/sessions" --out data/derived
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone

DEFAULT_ROOT = r"C:\Users\16103\.pi\agent\sessions"
DEFAULT_OUT = r"D:\0_Article\graph-fracture\data\derived"


def sha256_file(path: str, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def parse_ts(s: str | None) -> datetime | None:
    if not s:
        return None
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None


def new_session(path: str, cwd: str) -> dict:
    return {
        "session_file": os.path.basename(path),
        "session_id": "",
        "cwd": cwd,
        "started_utc": "",
        "ended_utc": "",
        "duration_min": "",
        "models": Counter(),
        "model_switches": 0,
        "n_system": 0,
        "n_user": 0,
        "n_call": 0,
        "n_tool": 0,
        "n_tool_err": 0,
        "n_req_err": 0,
        "n_ctx_edit": 0,
        "tok_in": 0,
        "tok_out": 0,
        "tok_cache_r": 0,
        "tok_cache_w": 0,
        "tok_reason": 0,
        "tok_total": 0,
        "cost": 0.0,
        "peak_ctx": 0,
        "peak_ctx_call": "",
        "first_fail_call": "",
        "first_fail_kind": "",
        "first_tool_err_call": "",
        "first_req_err_call": "",
        "first_ctx_call": "",
        "err_reason": Counter(),
        "_start": None,
        "_end": None,
        "_last_model": "",
    }


def add_msg(sess: dict, obj: dict) -> dict | None:
    """吃一条 message，必要时返回一行 call 记录。"""
    m = obj.get("message")
    if not isinstance(m, dict):
        return None
    role = m.get("role")
    ts = parse_ts(obj.get("timestamp"))
    if ts:
        if sess["_start"] is None or ts < sess["_start"]:
            sess["_start"] = ts
        if sess["_end"] is None or ts > sess["_end"]:
            sess["_end"] = ts

    if role == "system":
        sess["n_system"] += 1
        return None
    if role == "user":
        sess["n_user"] += 1
        return None
    if role == "toolResult":
        sess["n_tool"] += 1
        if m.get("isError"):
            sess["n_tool_err"] += 1
            if sess["first_tool_err_call"] == "":
                sess["first_tool_err_call"] = sess["n_call"]
            if sess["first_fail_call"] == "":
                sess["first_fail_call"] = sess["n_call"]
                sess["first_fail_kind"] = "tool"
        return None
    if role != "assistant":
        return None

    sess["n_call"] += 1
    idx = sess["n_call"]
    model = m.get("model") or m.get("modelId") or ""
    if model:
        sess["models"][model] += 1
        if sess["_last_model"] and model != sess["_last_model"]:
            sess["model_switches"] += 1
        sess["_last_model"] = model

    u = m.get("usage") or {}
    tin = int(u.get("input") or 0)
    tout = int(u.get("output") or 0)
    tcr = int(u.get("cacheRead") or 0)
    tcw = int(u.get("cacheWrite") or 0)
    tre = int(u.get("reasoning") or 0)
    ttot = int(u.get("totalTokens") or (tin + tout + tcr + tcw))
    cost = float((u.get("cost") or {}).get("total") or 0.0)

    sess["tok_in"] += tin
    sess["tok_out"] += tout
    sess["tok_cache_r"] += tcr
    sess["tok_cache_w"] += tcw
    sess["tok_reason"] += tre
    sess["tok_total"] += ttot
    sess["cost"] += cost

    ctx = tin + tcr + tcw
    if ctx > sess["peak_ctx"]:
        sess["peak_ctx"] = ctx
        sess["peak_ctx_call"] = idx

    stop = m.get("stopReason") or ""
    if stop == "error":
        sess["n_req_err"] += 1
        if sess["first_req_err_call"] == "":
            sess["first_req_err_call"] = idx
        msg = (m.get("errorMessage") or "").strip()
        if not msg:
            reason = "other"
        elif "timed out" in msg.lower() or "timeout" in msg.lower():
            reason = "timeout"
        elif "connection" in msg.lower() or "terminated" in msg.lower():
            reason = "connection"
        elif "risk" in msg.lower() or "content" in msg.lower():
            reason = "refused"
        else:
            reason = "other"
        sess["err_reason"][reason] += 1
        if sess["first_fail_call"] == "":
            sess["first_fail_call"] = idx
            sess["first_fail_kind"] = "req"

    return {
        "session_file": sess["session_file"],
        "session_id": sess["session_id"],
        "cwd": sess["cwd"],
        "call_idx": idx,
        "timestamp_utc": obj.get("timestamp", ""),
        "provider": m.get("provider", ""),
        "model": model,
        "tok_in": tin,
        "tok_out": tout,
        "tok_cache_r": tcr,
        "tok_cache_w": tcw,
        "tok_reason": tre,
        "tok_total": ttot,
        "cost_usd": round(cost, 8),
        "ctx_tok": ctx,
        "stop_reason": stop,
        "is_req_error": int(stop == "error"),
        "error_message": (m.get("errorMessage") or "")[:200],
        "duration_ms": m.get("durationMs", ""),
        "thinking_level": m.get("thinkingLevel", ""),
    }


def scan(root: str, outdir: str) -> None:
    os.makedirs(outdir, exist_ok=True)
    files: list[str] = []
    for dirpath, _dirnames, filenames in os.walk(root):
        for fn in filenames:
            if fn.endswith(".jsonl"):
                files.append(os.path.join(dirpath, fn))
    files.sort()

    sessions: list[dict] = []
    calls: list[dict] = []
    models: dict[str, dict] = defaultdict(
        lambda: {"calls": 0, "tok_in": 0, "tok_out": 0, "tok_cache_r": 0,
                 "tok_cache_w": 0, "cost": 0.0, "req_err": 0, "sessions": set()}
    )

    for path in files:
        cwd_slug = os.path.basename(os.path.dirname(path))
        sess = new_session(path, cwd_slug)
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    obj = json.loads(line)
                except json.JSONDecodeError:
                    continue
                t = obj.get("type")
                if t == "session":
                    sess["session_id"] = obj.get("id") or sess["session_id"]
                elif t == "context_edit":
                    sess["n_ctx_edit"] += 1
                    if sess["first_ctx_call"] == "":
                        sess["first_ctx_call"] = sess["n_call"]
                    if sess["first_fail_call"] == "":
                        sess["first_fail_call"] = sess["n_call"]
                        sess["first_fail_kind"] = "ctx"
                elif t == "message":
                    row = add_msg(sess, obj)
                    if row:
                        calls.append(row)
                        mm = models[row["model"] or "(unknown)"]
                        mm["calls"] += 1
                        mm["tok_in"] += row["tok_in"]
                        mm["tok_out"] += row["tok_out"]
                        mm["tok_cache_r"] += row["tok_cache_r"]
                        mm["tok_cache_w"] += row["tok_cache_w"]
                        mm["cost"] += row["cost_usd"]
                        mm["req_err"] += row["is_req_error"]
                        mm["sessions"].add(sess["session_file"])

        if not sess["session_id"]:
            sess["session_id"] = sess["session_file"].split("_")[-1].replace(".jsonl", "")
        if sess["_start"] and sess["_end"]:
            sess["started_utc"] = sess["_start"].astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            sess["ended_utc"] = sess["_end"].astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            sess["duration_min"] = round((sess["_end"] - sess["_start"]).total_seconds() / 60, 1)

        sess["models_used"] = "|".join(m for m, _ in sess["models"].most_common())
        sess["n_models"] = len(sess["models"])
        sess["cache_ratio"] = round(
            sess["tok_cache_r"] / (sess["tok_cache_r"] + sess["tok_in"]), 4
        ) if (sess["tok_cache_r"] + sess["tok_in"]) else ""
        sess["cost_per_call"] = round(sess["cost"] / sess["n_call"], 6) if sess["n_call"] else ""
        sess["cost_per_user"] = round(sess["cost"] / sess["n_user"], 6) if sess["n_user"] else ""
        sess["calls_per_user"] = round(sess["n_call"] / sess["n_user"], 2) if sess["n_user"] else ""
        sess["tok_per_call"] = round(sess["tok_total"] / sess["n_call"], 1) if sess["n_call"] else ""
        sess["err_reason"] = "|".join(f"{k}:{v}" for k, v in sess["err_reason"].most_common())
        sess.pop("_start", None)
        sess.pop("_end", None)
        sess.pop("_last_model", None)
        sess.pop("models", None)
        sessions.append(sess)

    sfields = [
        "session_file", "session_id", "cwd", "started_utc", "ended_utc", "duration_min",
        "models_used", "n_models", "model_switches",
        "n_system", "n_user", "n_call", "n_tool", "n_tool_err", "n_req_err", "n_ctx_edit",
        "tok_in", "tok_out", "tok_cache_r", "tok_cache_w", "tok_reason", "tok_total",
        "cost", "cache_ratio", "cost_per_call", "cost_per_user", "calls_per_user", "tok_per_call",
        "peak_ctx", "peak_ctx_call", "first_fail_call", "first_fail_kind",
        "first_tool_err_call", "first_req_err_call", "first_ctx_call", "err_reason",
    ]
    with open(os.path.join(outdir, "pi_sessions.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=sfields, extrasaction="ignore")
        w.writeheader()
        for s in sessions:
            w.writerow(s)

    cfields = list(calls[0].keys()) if calls else []
    with open(os.path.join(outdir, "pi_calls.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cfields)
        w.writeheader()
        for r in calls:
            w.writerow(r)

    mrows = []
    for name, d in sorted(models.items(), key=lambda kv: -kv[1]["cost"]):
        mrows.append({
            "model": name,
            "sessions": len(d["sessions"]),
            "calls": d["calls"],
            "tok_in": d["tok_in"],
            "tok_out": d["tok_out"],
            "tok_cache_r": d["tok_cache_r"],
            "tok_cache_w": d["tok_cache_w"],
            "cost": round(d["cost"], 6),
            "req_err": d["req_err"],
            "cache_ratio": round(d["tok_cache_r"] / (d["tok_cache_r"] + d["tok_in"]), 4)
            if (d["tok_cache_r"] + d["tok_in"]) else "",
        })
    with open(os.path.join(outdir, "pi_models.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(mrows[0].keys()) if mrows else ["model"])
        w.writeheader()
        for r in mrows:
            w.writerow(r)

    snap = []
    tot_bytes = 0
    for path in files:
        st = os.stat(path)
        tot_bytes += st.st_size
        snap.append({
            "path": path.replace("\\", "/"),
            "bytes": st.st_size,
            "mtime_utc": datetime.fromtimestamp(st.st_mtime, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "sha256": sha256_file(path),
        })
    with open(os.path.join(outdir, "MANIFEST_SNAPSHOT.tsv"), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["path", "bytes", "mtime_utc", "sha256"], delimiter="\t")
        w.writeheader()
        for r in snap:
            w.writerow(r)

    n_err_req = sum(1 for c in calls if c["is_req_error"])
    summary = {
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "root": root,
        "n_files": len(files),
        "bytes": tot_bytes,
        "n_sessions": len(sessions),
        "n_calls": len(calls),
        "n_user": sum(s["n_user"] for s in sessions),
        "n_tool": sum(s["n_tool"] for s in sessions),
        "n_tool_err": sum(s["n_tool_err"] for s in sessions),
        "n_req_err": n_err_req,
        "n_ctx_edit": sum(s["n_ctx_edit"] for s in sessions),
        "tok_total": sum(s["tok_total"] for s in sessions),
        "tok_cache_r": sum(s["tok_cache_r"] for s in sessions),
        "tok_in": sum(s["tok_in"] for s in sessions),
        "cost_usd": round(sum(s["cost"] for s in sessions), 6),
        "cache_ratio": round(
            sum(s["tok_cache_r"] for s in sessions)
            / max(1, sum(s["tok_cache_r"] + s["tok_in"] for s in sessions)), 4),
        "span": [min((s["started_utc"] for s in sessions if s["started_utc"]), default=""),
                 max((s["ended_utc"] for s in sessions if s["ended_utc"]), default="")],
    }
    with open(os.path.join(outdir, "pi_sessions_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)
    print(json.dumps(summary, ensure_ascii=False, indent=1))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=DEFAULT_ROOT)
    ap.add_argument("--out", default=DEFAULT_OUT)
    a = ap.parse_args()
    if not os.path.isdir(a.root):
        print(f"找不到日志目录：{a.root}", file=sys.stderr)
        return 2
    scan(a.root, a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
