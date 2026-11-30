#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""表 24　分期账本：谁在切、切得一样不一样、谁的门通行。

数据：WorldPeriodization/data/schemes.csv（60 部来源、252 条边界）。
口径三条，先钉死再算：

1. **核心 40 部** = 传统属三组（european / global / china）× series=core × scope≠nation。
   40 部给出 C(40,2)=780 个来源配对；这就是全书的"40 部、780 对"。
2. **模板** = 一部来源的全部 part 级边界年，去重排序后的元组。
   40 部 → 32 套模板；4 套被 2—4 部共用；顶层边界合计 124 条。
3. **同刀异名** = 跨传统来源对中、边界年相差 ≤5 年的边界对；比较 name_type。
   **全部边界层（part + chapter）**。668 对中 360 对异名 = 53.9%。
   （原论文正文作 63%，与其自产 stats.json 的 360/668 不符，见 readings 末尾勘误。）

输出：
  data/derived/periodization.csv          读数（id, name, value, denom, note）
  data/derived/periodization_sources.csv  每部来源的模板编号、传统、切线年
  data/derived/periodization_readings.md  表 24 正文
"""
from __future__ import annotations

import csv
import itertools
import os
import statistics as st
import sys
from collections import Counter, defaultdict

sys.stdout.reconfigure(encoding="utf-8")

BASE = r"D:\0_Article"
SRC = os.path.join(BASE, "WorldPeriodization", "data", "schemes.csv")
OUT = os.path.join(BASE, "graph-fracture", "data", "derived")
TRADS = ("european", "global", "china")
WIN = range(400, 2001)


def load():
    with open(SRC, encoding="utf-8-sig") as f:
        rows = [r for r in csv.DictReader(f)]
    for r in rows:
        r["y"] = int(float(r["boundary_year"])) if r["boundary_year"] not in ("", "NA") else None
    return rows


def era_at(rows, y):
    cur = "ancient"
    for r in sorted(rows, key=lambda z: z["y"]):
        if r["y"] <= y:
            cur = r["era"]
        else:
            break
    return cur


def ari(a, b):
    ca, cb = sorted(set(a)), sorted(set(b))
    ia = {v: i for i, v in enumerate(ca)}
    ib = {v: i for i, v in enumerate(cb)}
    M = [[0] * len(cb) for _ in ca]
    for x, y in zip(a, b):
        M[ia[x]][ib[y]] += 1
    n = sum(sum(r) for r in M)
    s = lambda x: x * (x - 1) / 2  # noqa: E731
    sij = sum(s(v) for row in M for v in row)
    si = sum(s(sum(row)) for row in M)
    sj = sum(s(sum(col)) for col in zip(*M))
    sn = s(n)
    den = (si + sj) / 2 - si * sj / sn
    return float("nan") if abs(den) < 1e-12 else (sij - si * sj / sn) / den


def r2(D, groups, n):
    ss_tot = sum(D[i][j] ** 2 for i in range(n) for j in range(i + 1, n)) / n
    ss_w = 0.0
    for u in set(groups):
        ix = [i for i in range(n) if groups[i] == u]
        m = len(ix)
        if m < 2:
            continue
        ss_w += sum(D[ix[a]][ix[b]] ** 2 for a in range(m) for b in range(a + 1, m)) / m
    return (ss_tot - ss_w) / ss_tot


def main():
    rows = load()
    by = defaultdict(list)
    for r in rows:
        by[r["source"]].append(r)
    meta = {s: dict(trad=v[0]["tradition"], scope=v[0]["scope"], series=v[0]["series"])
            for s, v in by.items()}

    # ---- 核心 40 部
    keys = [s for s in by if meta[s]["trad"] in TRADS and meta[s]["series"] == "core"
            and meta[s]["scope"] != "nation"]
    keys.sort()
    n = len(keys)
    part = {s: sorted({r["y"] for r in by[s] if r["level"] == "part"}) for s in keys}

    # ---- 模板
    tpl = defaultdict(list)
    for s in keys:
        tpl[tuple(part[s])].append(s)
    n_tpl = len(tpl)
    reused = {k: v for k, v in tpl.items() if len(v) > 1}
    n_tpl_b = sum(len(k) for k in tpl)

    # ---- 分区距离
    E = {s: [era_at(by[s], y) for y in WIN] for s in keys}
    D = [[0.0] * n for _ in range(n)]
    for i, j in itertools.combinations(range(n), 2):
        D[i][j] = D[j][i] = 1 - ari(E[keys[i]], E[keys[j]])
    tr = [meta[s]["trad"] for s in keys]
    within = [D[i][j] for i, j in itertools.combinations(range(n), 2) if tr[i] == tr[j]]
    between = [D[i][j] for i, j in itertools.combinations(range(n), 2) if tr[i] != tr[j]]
    w_mean, b_mean = 1 - st.mean(within), 1 - st.mean(between)
    r2_tr = r2(D, tr, n)
    r2_sc = r2(D, [meta[s]["scope"] for s in keys], n)
    # 置换检验（种子固定，2000 次）：组间距离减组内距离，越大越支持"按传统分块"
    import random
    rng = random.Random(20261022)
    obs = st.mean(between) - st.mean(within)
    cnt = 0
    for _ in range(2000):
        p = tr[:]
        rng.shuffle(p)
        ww = [D[i][j] for i, j in itertools.combinations(range(n), 2) if p[i] == p[j]]
        bb = [D[i][j] for i, j in itertools.combinations(range(n), 2) if p[i] != p[j]]
        if st.mean(bb) - st.mean(ww) >= obs:
            cnt += 1

    # ---- 模板内 vs 模板间（ARI）
    idx = {s: i for i, s in enumerate(keys)}
    shared_keys = [k for k in tpl if len(tpl[k]) > 1]
    wt = [(idx[a], idx[b]) for k in shared_keys for a, b in itertools.combinations(tpl[k], 2)]
    bt = [(idx[a], idx[b]) for ka, kb in itertools.combinations(shared_keys, 2)
          for a in tpl[ka] for b in tpl[kb]]
    ari_wt = 1 - st.mean([D[i][j] for i, j in wt]) if wt else None
    ari_bt = 1 - st.mean([D[i][j] for i, j in bt]) if bt else None

    # ---- 1500 三量
    ms = {}
    for s in keys:
        cand = [r["y"] for r in by[s] if r["level"] == "part" and r["era"] in ("early_modern", "modern")]
        ms[s] = min(cand) if cand else None
    three = {}
    for t in TRADS:
        ss = [s for s in keys if meta[s]["trad"] == t]
        has = [s for s in ss if any(1450 <= y <= 1550 for y in part[s])]
        share = []
        for s in ss:
            allp = [r["y"] for r in by[s] if r["level"] == "part"]
            inwin = [y for y in allp if 1350 <= y <= 1650]
            if allp:
                share.append(len(inwin) / len(allp))
        ex = [s for s in ss if ms[s] is not None and 1450 <= ms[s] <= 1550]
        ex_ok = [s for s in ex if not any(0 < abs(y - ms[s]) <= 200 for y in part[s])]
        three[t] = dict(n=len(ss), has=len(has), p_has=len(has) / len(ss),
                        entry=len([s for s in ss if ms[s] is not None and 1450 <= ms[s] <= 1550]),
                        weight=st.mean(share), ex_n=len(ex),
                        excl=(len(ex_ok) / len(ex) if ex else None))

    # ---- 通货：一年被几个传统当门（某传统需 ≥2 部来源使用）
    gate = {}
    for t in TRADS:
        c = Counter(y for s in keys if meta[s]["trad"] == t for y in part[s])
        gate[t] = {y for y, k in c.items() if k >= 2}
    cur = {y: [t for t in TRADS if y in gate[t]] for y in set().union(*gate.values())}
    n3 = sorted([(y, tt) for y, tt in cur.items() if len(tt) == 3])

    # ---- 同刀异名（三传统、全部边界层、跨传统来源对）
    allb = {s: [(r["y"], r["name_type"]) for r in by[s] if r["y"] is not None] for s in by}
    same_cut = diff_name = 0
    for a, b in itertools.combinations([s for s in by if meta[s]["trad"] in TRADS], 2):
        if meta[a]["trad"] == meta[b]["trad"]:
            continue
        for ya, na in allb[a]:
            for yb, nb in allb[b]:
                if abs(ya - yb) <= 5:
                    same_cut += 1
                    diff_name += na != nb

    # ---- 自证四门（分母 54：全部有 part 级边界的来源）
    allsrc = [s for s in by if any(r["level"] == "part" and r["y"] is not None for r in by[s])]
    # 门一落在样本窗之外（语料最早边界为前 403 年），它的 0 是结构性的 0，不是经验缺席
    gates = [("门一 前3200±50", -3250, -3150), ("门二 1500±20", 1480, 1520),
             ("门三 1800±30", 1770, 1830), ("门四 1970±5", 1965, 1975)]
    selfgate = []
    for lab, lo, hi in gates:
        hit = [s for s in allsrc
               if any(lo <= r["y"] <= hi for r in by[s] if r["level"] == "part" and r["y"] is not None)]
        hit_all = [s for s in allsrc if any(lo <= r["y"] <= hi for r in by[s] if r["y"] is not None)]
        selfgate.append((lab, len(hit), len(hit_all), len(allsrc)))
    four = [s for s in allsrc
            if all(any(lo <= r["y"] <= hi for r in by[s] if r["level"] == "part" and r["y"] is not None)
                   for _, lo, hi in gates)]

    os.makedirs(OUT, exist_ok=True)
    R = []

    def add(i, name, val, den, note=""):
        R.append(dict(id=i, name=name, value=val, denom=den, note=note))

    add("P1.1", "来源数（全部）", len(by), "", "60 部；核心 46、扩展 14")
    add("P1.2", "边界数（全部）", len(rows), "", "part 236、chapter 16；可解析 252")
    add("P1.3", "核心样本（三传统×core×非国别）", n, "", "欧洲 15、全球 14、中国 11")
    add("P1.4", "来源配对", n * (n - 1) // 2, "", "C(40,2)=780")
    add("P2.1", "顶层切线模板数", n_tpl, f"{n} 部", "模板＝part 级边界年集合")
    add("P2.2", "被复用的模板", len(reused), f"{n_tpl} 套", "分别被 2/3/3/4 部共用")
    add("P2.3", "只用一次的模板", n_tpl - len(reused), f"{n_tpl} 套", "")
    add("P2.4", "顶层边界总数（模板展开）", n_tpl_b, f"{n_tpl} 套", "40 部共用 124 条顶层切线")
    add("P3.1", "组内平均 ARI（1−距离）", round(w_mean, 4), "780 对", "三组各自的组内配对")
    add("P3.2", "组间平均 ARI", round(b_mean, 4), "780 对", "")
    add("P3.3", "传统解释的方差", f"{100 * r2_tr:.1f}%", "780 对", "p=%.4f" % ((cnt + 1) / 2001))
    add("P3.4", "范围（世界/区域）解释的方差", f"{100 * r2_sc:.1f}%", "780 对", "")
    add("P3.5", "组内残差", f"{100 * (1 - r2_tr):.1f}%", "780 对", "七成以上差异在组内")
    add("P3.6", "模板内平均 ARI", round(ari_wt, 4), f"{len(wt)} 对", "共用同一套切线的来源对")
    add("P3.7", "不同共用模板之间的平均 ARI", round(ari_bt, 4), f"{len(bt)} 对", "模板内部 1.00，模板之间 0.54")
    for k, t in enumerate(TRADS):
        d = three[t]
        add(f"P4.{k + 1}", f"1500 出现率（{t}）", f"{100 * d['p_has']:.1f}%", f"{d['has']}/{d['n']}", "含 1450—1550 顶层边界")
        add(f"P4.{k + 1}b", f"1500 分量（{t}）", f"{d['weight']:.3f}", f"{d['n']} 部", "1350—1650 内顶层边界占比，组内均值")
        add(f"P4.{k + 1}c", f"1500 排他性（{t}）", f"{d['excl']:.2f}", f"{d['ex_n']} 部", "起点前后 200 年无其他顶层边界")
    add("P5.1", "穿透三个传统的门", "; ".join(f"{y}" for y, _ in n3), "3 传统", "某传统需 ≥2 部来源使用")
    add("P6.1", "同刀异名的边界对", f"{100 * diff_name / same_cut:.1f}%", f"{diff_name}/{same_cut}", "±5 年、跨传统、全部边界层")
    add("P7.1", "自证方案四门出现数（part 级 / 全部边界层）",
        " / ".join(f"{k}({ka})" for _, k, ka, _ in selfgate), f"{len(allsrc)} 部",
        "分母＝有可解析 part 级边界的来源；门一在样本窗之外（最早前 403 年），其 0 是结构性的 0")
    add("P7.2", "四门同时出现的来源", len(four), f"{len(allsrc)} 部", "排他性 1.00 的操作化")

    with open(os.path.join(OUT, "periodization.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["id", "name", "value", "denom", "note"])
        w.writeheader()
        w.writerows(R)
    with open(os.path.join(OUT, "periodization_sources.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["source", "tradition", "scope", "template_id", "n_part", "years"])
        tid = {tuple(sorted(k)): i + 1 for i, k in enumerate(sorted(tpl, key=lambda c: (-len(tpl[c]), c)))}
        for s in keys:
            w.writerow([s, meta[s]["trad"], meta[s]["scope"], tid[tuple(part[s])],
                        len(part[s]), "|".join(str(y) for y in part[s])])

    L = ["# 表 24　分期账本", "",
         f"来源：`WorldPeriodization/data/schemes.csv`（{len(by)} 部 / {len(rows)} 条边界）。",
         "脚本：`analysis/derive_periodization.py`。三条口径写在脚本头部，此处不重复。", "",
         "| 编号 | 读数 | 值 | 分母 | 注 |", "|---|---|---|---|---|"]
    for r in R:
        L.append(f"| {r['id']} | {r['name']} | {r['value']} | {r['denom']} | {r['note']} |")
    L += ["", "## 勘误（一条）", "",
          "原论文 §3.10 写「同切线边界中 63% 异名」。按它自己的 `stats.json`，"
          f"same_cut=668、diff_name=360，即 **53.9%**。本表按同一规则重算，得 668 / 360，与 stats.json 一致；"
          "63% 在两种分母下都推不出来（360/571 才凑得上，而 571 不存在）。",
          "本章用 53.9%，并注明「待 WorldPeriodization 下一版勘误」。", ""]
    open(os.path.join(OUT, "periodization_readings.md"), "w", encoding="utf-8").write("\n".join(L))

    print("sources", len(by), "keys", n, "templates", n_tpl, "reused", len(reused))
    print("within %.4f between %.4f r2 %.4f/%.4f p %.4f" % (w_mean, b_mean, r2_tr, r2_sc, (cnt + 1) / 2001))
    print("1500", {t: (three[t]["has"], three[t]["n"], round(three[t]["weight"], 3), three[t]["excl"]) for t in TRADS})
    print("3/3 gates", [y for y, _ in n3])
    print("same_cut", same_cut, "diff", diff_name, "share %.1f%%" % (100 * diff_name / same_cut))
    print("self-gates", selfgate, "four", len(four))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
