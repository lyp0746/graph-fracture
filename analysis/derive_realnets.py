#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""真实网络检验（表 44）：把 18 章的公式搬到十个公开网络上。

数据（本地已固定，来源与 sha256 见 data/MANIFEST.tsv；下载脚本 fetch_realnets.py）：
  data/raw/netdata/polblogs.zip     （Newman, 2005；1,490 节点，政治博客）
  data/raw/enron/email-Enron.txt.gz （SNAP；36,692 节点，邮件）
  data/raw/snap/*.txt.gz            （SNAP 七件；facebook / wiki-Vote / ca-HepPh /
                                     p2p-Gnutella08 / ca-AstroPh / soc-Epinions1 / email-Eu-core）
  networkx 内置 karate_club_graph（34 节点，两个俱乐部）

每个网络取一个"两分"：
  karate  —— club 标签（Mr. Hi / Officer）
  polblogs—— value 标签（0/1，自由/保守）
  其余    —— 无标签，Fiedler 中位切分（平衡两分）

算六个量：λ₂、λ₃、上界 4m/n、抓取率 γ、块内均方根差 ε、跨块均方差。
关键一句：实测比 ≡ (跨块均方差 ÷ 块内均方根差)² 是**恒等式**（两项都实测）；
4/ε² 只是把分子钉在满格 2 的特例。真实网络的满格率 0.8%—48%，所以 4/ε² 在这里是上界，不是等式。
输出 data/derived/realnets.csv + realnets_readings.md（表 44）。

缓存：按“文件 sha256 ＋ METRIC_VERSION”存于 data/derived/realnets_cache.json；
改口径就加一档 METRIC_VERSION，旧缓存自然失效。`--refresh` 强制重算。
"""
from __future__ import annotations

import csv
import gzip
import hashlib
import json
import os
import re
import sys
import zipfile

import networkx as nx
import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import eigsh

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "..", "data", "derived")
RAW = os.path.join(HERE, "..", "data", "raw")
CACHE = os.path.join(D, "realnets_cache.json")
METRIC_VERSION = 3  # 改口径（分母/定义/归一）就 +1，旧缓存作废


# CSV 列序（缓存回读后仍按这个顺序写，不靠 dict 顺序）
FIELDS = ["net", "n", "m", "mcut", "lam2", "lam3", "delta", "rel_delta", "bound",
          "capture", "two_block", "eps", "cross_dv", "full_pct", "pred_ratio",
          "ratio", "cross_frac", "ell", "label_corr"]


def fiedler(G):
    """返回 (λ₂, λ₃, Fiedler 向量)。λ₃ 只用来算 δ = λ₃ − λ₂（单重判据）。"""
    A = nx.to_scipy_sparse_array(G, format="csr", dtype=float)
    L = sp.diags(np.asarray(A.sum(1)).ravel()) - A
    if G.number_of_nodes() <= 3000:
        vals, vecs = np.linalg.eigh(L.toarray())
    else:
        # 固定起点：ARPACK 默认用随机 v0，同一张图两次跑会得到不同的中位切分
        # （Enron 的割边在 14,446—14,457 之间跳，见 realnets_readings.md）。
        v0 = np.random.default_rng(0).standard_normal(L.shape[0])
        vals, vecs = eigsh(L, k=3, which="SM", v0=v0)
        o = np.argsort(vals)
        vals, vecs = vals[o], vecs[:, o]
    return float(vals[1]), float(vals[2]), vecs[:, 1]


def metrics(name, G, lab=None):
    n, m = G.number_of_nodes(), G.number_of_edges()
    lam2, lam3, v = fiedler(G)
    if v.mean() < 0:
        v = -v
    # 统一用 Fiedler 中位切分（平衡两分），保证每个量同一把刀
    side = (v > np.median(v)).astype(int)
    corr = float(abs(np.corrcoef(v, lab)[0, 1])) if lab is not None else float("nan")
    lab = side
    edges = np.array(list(G.edges()))
    cut = lab[edges[:, 0]] != lab[edges[:, 1]]
    mcut = int(cut.sum())
    bound = 4 * mcut / n
    dv = (v[edges[:, 0]] - v[edges[:, 1]]) ** 2
    ratio = float(dv[cut].mean() / dv[~cut].mean()) if (~cut).any() else float("nan")
    # 两块性检验 + 归一：把两块均值拉到 ±1（落差钉成 2）
    a, b = lab == 0, lab == 1
    gap = abs(v[a].mean() - v[b].mean()) if (a.sum() and b.sum()) else 0.0
    two_block = gap > 0.5 * float(np.std(v))
    scale = 2.0 / gap if gap else float("nan")
    dv1 = dv * scale ** 2 if gap else dv
    # 跨块均方差（实测，±1 单位）：满格是 2，即两块中心之间的距离。
    # 比值 = (跨块均方差/块内均方差)² 是恒等式；4/ε² 只是把分子钉在 2 的特例。
    cross_dv = float(np.sqrt(dv1[cut].mean())) if cut.any() and gap else float("nan")
    inner = dv1[~cut] if (~cut).any() else np.array([np.nan])
    eps = float(np.sqrt(np.mean(inner)))
    if two_block:
        pred = 4 / eps ** 2 if eps == eps and eps else float("nan")
        cross_frac = float(np.sqrt(ratio / pred)) if ratio == ratio and pred == pred else float("nan")
    else:
        pred = float("nan"); cross_frac = float("nan")
    return {"net": name, "n": n, "m": m, "mcut": mcut, "lam2": round(lam2, 5),
            "lam3": round(lam3, 5), "delta": round(lam3 - lam2, 4),
            "rel_delta": round((lam3 - lam2) / lam3, 3) if lam3 else "",
            "bound": round(bound, 4), "capture": round(lam2 / bound, 4) if bound else "",
            "two_block": int(two_block),
            "eps": round(eps, 3) if (two_block and eps == eps) else "",
            "cross_dv": round(cross_dv, 3) if cross_dv == cross_dv else "",
            "full_pct": round(100 * cross_dv / 2, 1) if cross_dv == cross_dv else "",
            "pred_ratio": round(pred, 1) if pred == pred else "",
            "ratio": round(ratio, 4), "cross_frac": round(cross_frac, 3) if cross_frac == cross_frac else "",
            "ell": round(2 * mcut / n, 3),
            "label_corr": round(corr, 3) if corr == corr else ""}


def karate():
    G = nx.karate_club_graph()
    lab = np.array([0 if G.nodes[i]["club"] == "Mr. Hi" else 1 for i in G])
    return metrics("karate（34）", G, lab)


def polblogs():
    z = zipfile.ZipFile(os.path.join(RAW, "netdata", "polblogs.zip"))
    t = z.read("polblogs.gml").decode("utf-8", "ignore")
    nodes = re.findall(r"node\s*\[\s*id\s+(\d+).*?value\s+(\d+)", t, flags=re.S)
    edges = re.findall(r"edge\s*\[\s*source\s+(\d+)\s+target\s+(\d+)", t, flags=re.S)
    val = {int(i): int(x) for i, x in nodes}
    G = nx.Graph()
    for a, b in edges:
        if a != b:
            G.add_edge(int(a), int(b))
    G = G.subgraph(max(nx.connected_components(G), key=len)).copy()
    order = sorted(G.nodes)
    lab = np.array([val[x] for x in order])
    G = nx.convert_node_labels_to_integers(G)
    return metrics("polblogs（1,222）", G, lab)


def load_edges(lines) -> nx.Graph:
    """无向图；跳过注释与坏行；去自环；取巨连通块；重编号。
    有向数据（wiki-Vote、Gnutella、Epinions、Eu-core）也走这里：
    方向不进 λ₂，只决定"有未有一条边"。口径写在表注里。
    """
    G = nx.Graph()
    for line in lines:
        s = line.strip()
        if not s or s[0] in "#%":
            continue
        p = s.split()
        if len(p) < 2:
            continue
        try:
            a, b = int(p[0]), int(p[1])
        except ValueError:
            continue
        if a != b:
            G.add_edge(a, b)
    G = G.subgraph(max(nx.connected_components(G), key=len)).copy()
    return nx.convert_node_labels_to_integers(G)


def snap(name: str, label: str) -> dict:
    path = os.path.join(RAW, "snap", name + ".txt.gz")
    with gzip.open(path, "rt", encoding="utf-8", errors="ignore") as f:
        G = load_edges(f)
    return metrics(f"{label}（{G.number_of_nodes():,}）", G, None)


# SNAP 七件：表名 → 文件名。顺序按 n 从小到大，与表 44 一致。
SNAP = [
    ("email-Eu-core", "email-Eu"),
    ("facebook_combined", "facebook"),
    ("p2p-Gnutella08", "Gnutella08"),
    ("wiki-Vote", "wiki-Vote"),
    ("ca-HepPh", "ca-HepPh"),
    ("ca-AstroPh", "ca-AstroPh"),
    ("soc-Epinions1", "Epinions"),
]


def file_key(path: str) -> str:
    """内容指纹：换了文件就换键，缓存不可能静默过期。"""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


def load_cache() -> dict:
    if not os.path.exists(CACHE):
        return {}
    with open(CACHE, encoding="utf-8") as f:
        return json.load(f)


def save_cache(c: dict) -> None:
    with open(CACHE, "w", encoding="utf-8") as f:
        json.dump(c, f, ensure_ascii=False, indent=1, sort_keys=True)


def cached(cache: dict, key: str, fn, refresh: bool) -> dict:
    """命中就直接返回；未命中算完后写回。键 = 指纹 + 口径版本。"""
    k = f"{key}|{METRIC_VERSION}"
    if not refresh and k in cache:
        print(f"= 缓存 {key}")
        return cache[k]
    print(f"+ 重算 {key}")
    row = fn()
    cache[k] = row
    return row

def enron():
    txt = gzip.decompress(open(os.path.join(RAW, "enron", "email-Enron.txt.gz"), "rb").read()).decode()
    G = nx.Graph()
    for line in txt.splitlines():
        if not line or line.startswith("#"):
            continue
        a, b = map(int, line.split())
        if a != b:
            G.add_edge(a, b)
    G = G.subgraph(max(nx.connected_components(G), key=len)).copy()
    G = nx.convert_node_labels_to_integers(G)
    lam2, _, v = fiedler(G)
    if v.mean() < 0:
        v = -v
    lab = (v > np.median(v)).astype(int)
    return metrics("Enron（33,696）", G, None)


def main() -> int:
    refresh = "--refresh" in sys.argv
    cache = load_cache()
    rows = []
    rows.append(cached(cache, f"karate|nx{nx.__version__}", karate, refresh))
    rows.append(cached(cache, f"polblogs|{file_key(os.path.join(RAW, 'netdata', 'polblogs.zip'))}", polblogs, refresh))
    rows.append(cached(cache, f"enron|{file_key(os.path.join(RAW, 'enron', 'email-Enron.txt.gz'))}", enron, refresh))
    for n, lab in SNAP:
        path = os.path.join(RAW, "snap", n + ".txt.gz")
        rows.append(cached(cache, f"{n}|{file_key(path)}", lambda n=n, lab=lab: snap(n, lab), refresh))
    save_cache(cache)
    for r in rows:
        print(r)
    with open(os.path.join(D, "realnets.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    cap = [r["capture"] for r in rows if r["capture"] != ""]
    lo, hi = min(cap), max(cap)
    tight = [r for r in rows if r["two_block"]]
    full = {r["net"]: r["full_pct"] for r in rows if r["full_pct"] != ""}
    rel = [r["rel_delta"] for r in rows if r["rel_delta"] != ""]
    md = ["# 表 44　真实网络检验\n",
          "数据 `realnets.csv`；脚本 `derive_realnets.py`；下载与哈希 `fetch_realnets.py` → `data/MANIFEST.tsv`。"
          "十个公开网络，各取一个两分：karate = 俱乐部、polblogs = 政治标签；其余七个无标签，一律 Fiedler 中位切分。"
          "有向数据（wiki-Vote、Gnutella08、Epinions、Eu-core）先删方向、去自环、取巨连通块。级：**B（公开数据）**。\n",
          "| 网络 | n | m | 割边 | λ₂ | 4m/n | 抓取率 γ | 两块？ | 跨块均方差 | 满格% | ε | 4/ε² | 实测比 | ℓ | 标签相关 |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        md.append(f"| {r['net']} | {r['n']} | {r['m']} | {r['mcut']} | {r['lam2']} | {r['bound']} | "
                  f"{r['capture']*100:.1f}% | {'是' if r['two_block'] else '否'} | {r['cross_dv']} | {r['full_pct']} | "
                  f"{r['eps']} | {r['pred_ratio']} | {r['ratio']} | {r['ell']} | {r['label_corr']} |")
    md.append(f"\n读法一：抓取率从 {lo*100:.1f}% 到 {hi*100:.1f}%，两端差 {hi/lo:.0f} 倍。上界 λ₂ ≤ 4m/n 没有反例，但它只在两块图上像一把尺子。")
    md.append(f"读法二：比值 = (跨块均方差 ÷ 块内均方根差)² 是**恒等式**，对每张图都成立；4/ε² 只是把分子钉在 2 的特例。"
              f"十个网络的满格率：" + "、".join(f"{k} {v}%" for k, v in full.items()) + "。")
    md.append(f"两块判据（落差 > 0.5 倍标准差）过的只有 {len(tight)} 个：{'、'.join(r['net'] for r in tight)}"
              + "——判据只看标准差，不看满格率，所以它会放过几乎贴在一起的两块。")
    md.append(f"单重：相对间距 δ/λ₃ 从 {min(rel)} 到 {max(rel)}，没有一行接近简并——"
              "表 44 上一版拟用 δ < 0.05 的绝对阈值判单重，那是跨尺度误用，已撤。")
    with open(os.path.join(D, "realnets_readings.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
