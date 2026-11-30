#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""跨模型迁移成本（表 14）：同一段前缀，先冷后热，再换模型。

设计：
  非随机题——前缀里埋一个随机 nonce，保证第一次调用必然"冷"（缓存里没有这段）。
  同一 nonce 的第二次调用必然"热"（命中缓存）。
  换模型后，同一 nonce 又是"冷"（缓存按模型分区）。
  所以：冷价 = 迁移价，热价 = 稳态价。

读数：
  热/冷单价之比；缓存命中份额；换模型 vs 不换模型的实付差。

口径见 analysis/PROTOCOL-crossmodel.md。
输出 data/derived/crossmodel.csv + crossmodel_readings.md
"""
from __future__ import annotations

import csv
import json
import os
import random
import re
import time
import urllib.request

OUT = r"D:\0_Article\graph-fracture\data\derived"
KEY = os.environ.get("OPENAI_API_KEY", "")
URL = "https://api.deepseek.com/chat/completions"
BOOK = r"D:\0_Article\resolution-grain\source\ch01.html"
CHARS = 40000
PRICE = {
    "deepseek-flash": {"in": 0.3, "out": 1.2, "cache": 0.006},
    "deepseek-v4-pro": {"in": 1.32, "out": 3.96, "cache": 0.044},
}


def strip_html(p: str) -> str:
    s = open(p, encoding="utf-8").read()
    s = re.sub(r"<script.*?</script>|<style.*?</style>", " ", s, flags=re.S)
    s = re.sub(r"<[^>]+>", "", s)
    s = re.sub(r"\s+", " ", s)
    return s.strip()


def call(model: str, ctx: str, tag: str) -> dict:
    body = {
        "model": model,
        "messages": [{"role": "user", "content": ctx + "\n\n问题：这段文字属于哪一章？只回答章名，不要解释。"}],
        "max_tokens": 40,
        "temperature": 0,
    }
    req = urllib.request.Request(
        URL, data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + KEY})
    t0 = time.time()
    d = json.load(urllib.request.urlopen(req, timeout=300))
    dt = time.time() - t0
    u = d.get("usage", {})
    hit = u.get("prompt_cache_hit_tokens")
    miss = u.get("prompt_cache_miss_tokens")
    pt = u.get("prompt_tokens")
    ct = u.get("completion_tokens")
    p = PRICE[model]
    if hit is None:
        cost_in = (pt or 0) * p["in"] / 1e6
    else:
        cost_in = ((hit or 0) * p["cache"] + (miss or 0) * p["in"]) / 1e6
    cost = cost_in + (ct or 0) * p["out"] / 1e6
    return {
        "tag": tag, "model": model, "seconds": round(dt, 1),
        "prompt_tokens": pt, "cache_hit": hit, "cache_miss": miss,
        "completion_tokens": ct,
        "cost_usd": round(cost, 8),
        "answer": (d["choices"][0]["message"].get("content") or "").strip()[:40],
    }


def main() -> int:
    text = strip_html(BOOK)
    nonce = "%08x" % random.getrandbits(32)
    ctx = f"[会话标识 {nonce}]\n" + text[:CHARS]

    rows = []
    for model in ("deepseek-flash", "deepseek-v4-pro"):
        rows.append(call(model, ctx, f"{model}-cold"))
        time.sleep(1.0)
        rows.append(call(model, ctx, f"{model}-warm"))
        time.sleep(1.0)

    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "crossmodel.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        for r in rows:
            w.writerow(r)

    by = {r["tag"]: r for r in rows}

    def unit(r):
        t = (r["prompt_tokens"] or 0) + (r["completion_tokens"] or 0)
        return r["cost_usd"] / t if t else None

    fa_c, fa_w = by["deepseek-flash-cold"], by["deepseek-flash-warm"]
    pr_c, pr_w = by["deepseek-v4-pro-cold"], by["deepseek-v4-pro-warm"]

    hits = {r["tag"]: (r["cache_hit"], r["cache_miss"]) for r in rows}

    lines = ["# 表 14　跨模型迁移成本", "",
             f"前缀：`resolution-grain/source/ch01.html` 去标签，取前 {CHARS} 字符；"
             f"随机标识 `{nonce}` 保证首调用必冷。",
             "每个模型两次：冷（新前缀）→ 热（同前缀）。", "",
             "| 调用 | 提示 token | 缓存命中 | 未命中 | 输出 | 时长 | 实付 |",
             "|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['tag']} | {r['prompt_tokens']} | {r['cache_hit']} | {r['cache_miss']} | "
                     f"{r['completion_tokens']} | {r['seconds']}s | ${r['cost_usd']:.6f} |")

    ratio_f = (unit(fa_c) / unit(fa_w)) if (unit(fa_c) and unit(fa_w)) else None
    ratio_p = (unit(pr_c) / unit(pr_w)) if (unit(pr_c) and unit(pr_w)) else None
    mig = (fa_c["cost_usd"] / fa_w["cost_usd"]) if fa_w["cost_usd"] else None

    lines += ["", "## 读数", "",
              "| 读数 | 值 |", "|---|---|",
              f"| 同模型冷/热单价之比（flash） | {round(ratio_f,2) if ratio_f else '—'}× |",
              f"| 同模型冷/热单价之比（pro） | {round(ratio_p,2) if ratio_p else '—'}× |",
              f"| 冷调用的实付 / 热调用的实付（flash） | {round(mig,2) if mig else '—'}× |",
              f"| 热调用缓存命中份额（flash） | "
              f"{round(100*(fa_w['cache_hit'] or 0)/max(1,fa_w['prompt_tokens'] or 1),1)}% |",
              f"| 换模型（flash→pro）后的单价倍数 | "
              f"{round(unit(pr_w)/unit(fa_w),2) if (unit(pr_w) and unit(fa_w)) else '—'}× |",
              f"| 总花费 | ${sum(r['cost_usd'] for r in rows):.4f} |", ""]
    open(os.path.join(OUT, "crossmodel_readings.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")

    for r in rows:
        print(r["tag"], r["prompt_tokens"], "hit", r["cache_hit"], "miss", r["cache_miss"],
              "out", r["completion_tokens"], "cost", r["cost_usd"])
    print("ratio flash", ratio_f, "pro", ratio_p, "mig", mig)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
