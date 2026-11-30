#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""外部网络取样：下载 → 校验 → 登记（表 44 的扩样）。

只做三件事，不做分析（分析在 derive_realnets.py）：
  1. 按 NET 清单下载到 data/raw/snap/<file>；
  2. 就地算 bytes / sha256，与本地已有文件比对（不同则报错，不覆盖）；
  3. 追加 data/MANIFEST.tsv 一行（task_id 已在则跳过，幂等）。

用法：
    python analysis/fetch_realnets.py            # 全部
    python analysis/fetch_realnets.py --check    # 只校验本地文件与 MANIFEST 是否一致

口径：SNAP 快照按原文件取，不改边集；去重、对称化、取巨连通块都在 derive_realnets.py 里做，
因为那是"分析口径"，要能在正文里写明。级：B（公开数据）。
"""
from __future__ import annotations

import csv
import gzip
import hashlib
import io
import os
import sys
import urllib.request
from datetime import datetime, timezone

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
RAW = os.path.join(ROOT, "data", "raw", "snap")
MANIFEST = os.path.join(ROOT, "data", "MANIFEST.tsv")

# (task_id, 文件名, SNAP 路径, 说明)
NET = [
    ("snap_facebook_combined", "facebook_combined.txt.gz", "facebook_combined.txt.gz",
     "SNAP facebook；4,039 节点、88,234 无向边；十个 ego 网络的合并；无标签"),
    ("snap_wiki_vote", "wiki-Vote.txt.gz", "wiki-Vote.txt.gz",
     "SNAP wiki-Vote；7,115 节点、103,689 有向边（u→v 表示 u 投给 v）；无标签"),
    ("snap_ca_hepph", "ca-HepPh.txt.gz", "ca-HepPh.txt.gz",
     "SNAP ca-HepPh；12,008 节点、118,521 无向边；高能物理论文合著；无标签"),
    ("snap_p2p_gnutella08", "p2p-Gnutella08.txt.gz", "p2p-Gnutella08.txt.gz",
     "SNAP p2p-Gnutella08；6,301 节点、20,777 有向边；Gnutella 文件共享；近似树"),
    ("snap_ca_astroPh", "ca-AstroPh.txt.gz", "ca-AstroPh.txt.gz",
     "SNAP ca-AstroPh；18,772 节点、198,110 无向边；天体物理论文合著；无标签"),
    ("snap_soc_epinions1", "soc-Epinions1.txt.gz", "soc-Epinions1.txt.gz",
     "SNAP soc-Epinions1；75,879 节点、508,837 有向边；信任网络；无标签"),
    ("snap_email_eu_core", "email-Eu-core.txt.gz", "email-Eu-core.txt.gz",
     "SNAP email-Eu-core；1,005 节点、25,571 有向边；欧洲研究机构邮件；无标签（部门标签本轮未用）"),
]

BASE = "https://snap.stanford.edu/data/"
HEADER = ["task_id", "kind", "url", "fetched_at_utc", "status", "bytes", "sha256", "note"]


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def quick_check(path: str) -> str:
    """解压一遍，确认不是半截文件。返回行数。"""
    with gzip.open(path, "rb") as f:
        n = sum(1 for _ in f)
    return n


def read_manifest() -> list[dict]:
    """读 MANIFEST。表头丢了就补一行回来（历史上出过一次）。"""
    if not os.path.exists(MANIFEST):
        return []
    with open(MANIFEST, encoding="utf-8-sig", newline="") as f:
        text = f.read()
    if not text.startswith("task_id\t"):
        text = "\t".join(HEADER) + "\r\n" + text
    return list(csv.DictReader(io.StringIO(text), delimiter="\t"))


def append_manifest(row: dict) -> None:
    rows = read_manifest()
    for r in rows:
        if r["task_id"] == row["task_id"]:
            print(f"= manifest 已有 {row['task_id']}，跳过")
            return
    new = not rows
    with open(MANIFEST, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=HEADER, delimiter="\t", lineterminator="\r\n")
        if new:
            w.writeheader()
        w.writerows(rows)
        w.writerow(row)
    print(f"+ manifest {row['task_id']}")


def fetch(task_id: str, name: str, snap: str, note: str) -> dict:
    os.makedirs(RAW, exist_ok=True)
    path = os.path.join(RAW, name)
    url = BASE + snap
    if os.path.exists(path):
        size = os.path.getsize(path)
        digest = sha256(path)
        print(f"= 本地已有 {name}（{size:,} B），复用")
        status = 200
    else:
        body, status = b"", 0
        for attempt in range(1, 4):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "graph-fracture/1.33"})
                with urllib.request.urlopen(req, timeout=180) as r:
                    body, status = r.read(), r.status
                break
            except Exception as e:  # 半截读、超时：重来一次
                print(f"! 第 {attempt} 次失败（{type(e).__name__}），重试")
                if attempt == 3:
                    raise
        size = len(body)
        digest = hashlib.sha256(body).hexdigest()
        with open(path, "wb") as f:
            f.write(body)
        print(f"+ 下载 {name}：{status}，{size:,} B，sha256 {digest[:12]}…")
    lines = quick_check(path)
    print(f"  解压通过：{lines:,} 行")
    return {"task_id": task_id, "kind": "txt.gz", "url": url,
            "fetched_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "status": status, "bytes": size, "sha256": digest,
            "note": f"{note}；{lines:,} 行"}


def main() -> int:
    only_check = "--check" in sys.argv
    have = {r["task_id"]: r for r in read_manifest()}
    bad = 0
    for task_id, name, snap, note in NET:
        path = os.path.join(RAW, name)
        if only_check:
            if not os.path.exists(path):
                print(f"! 缺文件 {name}")
                bad += 1
                continue
            row = have.get(task_id)
            if not row:
                print(f"! manifest 缺行 {task_id}")
                bad += 1
                continue
            got = sha256(path)
            ok = got == row["sha256"] and os.path.getsize(path) == int(row["bytes"])
            print(("=" if ok else "!") + f" {name} sha256 {got[:12]}… "
                  f"{'一致' if ok else '与 MANIFEST 不符'}")
            bad += 0 if ok else 1
        else:
            append_manifest(fetch(task_id, name, snap, note))
    print(f"共 {len(NET)} 件，异常 {bad}")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
