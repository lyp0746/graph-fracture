#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""第四部分（13 章）：一件事，三本账。数据：commontable.csv、pi_recovery.csv。"""
from __future__ import annotations
import csv
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "..", "data", "derived")
S = os.path.join(HERE, "..", "source")
from make_fig_p6 import BLUE, RED, STYLE, P, head, save  # noqa: E402


def load(n):
    with open(os.path.join(D, n), encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def fig13_1():
    L = head(780, 470, "图 13.1　同一批断供，三本账，三个数")
    rec = load("pi_recovery.csv")
    z = [float(r["z"]) for r in rec]
    x0, x1 = 126, 700
    bx, bw = 124, 560

    # —— 价格账
    ytop, ybot = 92, 196
    lo, hi = 0.5, 2.1

    def Y(v):
        return ybot - (min(max(v, lo), hi) - lo) / (hi - lo) * (ybot - ytop)

    L.append(f'<rect x="{x0}" y="{Y(1.25):.1f}" width="{bw}" height="{Y(0.8) - Y(1.25):.1f}" fill="#eef3f7"/>')
    for gy, lab in ((1.0, "1.0"), (1.5, "1.5"), (2.0, "2.0")):
        L.append(f'<line x1="{x0}" y1="{Y(gy):.1f}" x2="{x0 + bw}" y2="{Y(gy):.1f}" stroke="#eee"/>')
        L.append(f'<text class="sp" x="{x0 - 8}" y="{Y(gy) + 4:.1f}" text-anchor="end" fill="#999">{lab}</text>')
    for i, v in enumerate(z):
        xx = x0 + bw * i / max(len(z) - 1, 1)
        L.append(f'<circle cx="{xx:.1f}" cy="{Y(v):.1f}" r="1.9" fill="{BLUE}" opacity="0.55"/>')
    L.append(f'<line x1="{x0}" y1="{Y(1.006):.1f}" x2="{x0 + bw}" y2="{Y(1.006):.1f}" stroke="{BLUE}" stroke-width="1.6" stroke-dasharray="6 4"/>')
    L.append(f'<text class="lab" x="{x0 + bw + 8}" y="{Y(1.006) + 4:.1f}" fill="{BLUE}">中位 1.01</text>')
    L.append(f'<text class="lab" x="{x0 + bw + 8}" y="{Y(1.46) + 4:.1f}" fill="{BLUE}">p90 1.46</text>')
    L.append(f'<text class="sp" x="{x0 + bw + 8}" y="{Y(0.8) + 4:.1f}" fill="#7d9bb0">±25% 带</text>')
    L.append(f'<text class="lab" x="20" y="{ytop + 8}">价格账</text>')
    L.append(f'<text class="sp" x="20" y="{ytop + 24}" fill="#888">单位：token 单价</text>')

    # —— 时间账
    y2 = 236
    total, own, wait = 85.1, 5.96, 1.62
    w_own = bw * own / total
    w_wait = bw * wait / total
    L.append(f'<rect x="{x0}" y="{y2}" width="{bw}" height="20" fill="#f2f2f2" stroke="#e2e2e2"/>')
    L.append(f'<rect x="{x0}" y="{y2}" width="{w_own:.1f}" height="20" fill="{RED}"/>')
    L.append(f'<rect x="{x0 + w_own:.1f}" y="{y2}" width="{w_wait:.1f}" height="20" fill="{RED}" opacity="0.55"/>')
    L.append(f'<line x1="{x0 + w_own + w_wait:.1f}" y1="{y2 - 6}" x2="{x0 + w_own + w_wait:.1f}" y2="{y2 + 26}" stroke="#999"/>')
    L.append(f'<text class="sp" x="{x0 + w_own + w_wait + 8:.1f}" y="{y2 - 12}" fill="{RED}">5.96 + 1.62 = 7.57 h</text>')
    L.append(f'<text class="sp" x="{x0 + w_own + w_wait + 8:.1f}" y="{y2 + 8}" fill="{RED}">= 85.1 h 的 8.9%</text>')
    L.append(f'<text class="sp" x="{x0 + bw}" y="{y2 + 36}" text-anchor="end" fill="#999">灰条＝其余 77.5 h 的活跃时间</text>')
    L.append(f'<text class="lab" x="20" y="{y2 + 8}">时间账</text>')
    L.append(f'<text class="sp" x="20" y="{y2 + 24}" fill="#888">单位：秒</text>')

    # —— 缓存账
    y3 = 330
    n = 300
    cols, rows = 100, 3
    cw = 5.4
    for i in range(n):
        c, r = i % cols, i // cols
        L.append(f'<rect x="{x0 + c * cw:.1f}" y="{y3 + r * 12}" width="4.2" height="9" fill="#9fc0d6"/>')
    L.append(f'<text class="lab" x="{x0 + 100 * cw + 10:.1f}" y="{y3 + 12}" fill="{BLUE}">0 / 300 丢失</text>')
    L.append(f'<text class="sp" x="{x0 + 100 * cw + 10:.1f}" y="{y3 + 28}" fill="#888">4 条各复原 1 次</text>')
    L.append(f'<text class="lab" x="20" y="{y3 + 10}">缓存账</text>')
    L.append(f'<text class="sp" x="20" y="{y3 + 26}" fill="#888">单位：token 复用</text>')

    L.append('<text class="lab" x="20" y="404" fill="#666">同一批 317 次断供：价格账把它记成"几乎没发生"（201/300 落在 ±25% 内），</text>')
    L.append('<text class="lab" x="20" y="428" fill="#666">时间账记成 8.9% 的干活时间，缓存账记成 0/300。三个数都对——单位不同。</text>')
    L.append('<text class="sp" x="20" y="452" fill="#999">横轴：按时间顺序排列的 300 条可配对记录。数据 analysis/derive_commontable.py。</text>')
    save("fig13_1.svg", L)




def fig14_1():
    L = head(780, 470, "图 14.1　三条通道：省在一边，付在另一边")
    rows = [
        ("供应商", "省的：重算与赔付", "（价格账只记 +0.6%）", "价格账不通",
         "用户", "付的：8.90% 的活跃时间", "其中 87.5% 在等超时"),
        ("维护方", "省的：跨块边", "（一条折 441 条内部边）", "应力留在原缝",
         "接缝", "付的：92.8% 在同一处再断", "断点不搬：1 处 vs 15 处"),
        ("审计方", "省的：核验预算", "（把 64 格并成 8 格）", "合并单元",
         "全网", "付的：1,988 对进入盲区", "= 98.6%（共 2,016 对）"),
    ]
    for i, (lt, l1, l2, ch, rt, r1, r2) in enumerate(rows):
        y = 62 + i * 110
        L.append(f'<rect x="24" y="{y}" width="172" height="80" rx="3" fill="#f7f9fb" stroke="#dbe4ea"/>')
        L.append(f'<text class="lab" x="36" y="{y + 24}">{lt}</text>')
        L.append(f'<text class="sp" x="36" y="{y + 44}" fill="#555">{l1}</text>')
        L.append(f'<text class="sp" x="36" y="{y + 62}" fill="#888">{l2}</text>')
        L.append(f'<line x1="204" y1="{y + 40}" x2="272" y2="{y + 40}" stroke="#9a9a9a"/>')
        L.append(f'<path d="M272,{y + 40} l-7,-4 l0,8 z" fill="#9a9a9a"/>')
        L.append(f'<text class="sp" x="238" y="{y + 32}" text-anchor="middle" fill="#777">{ch}</text>')
        L.append(f'<rect x="286" y="{y}" width="222" height="80" rx="3" fill="#fbeeec" stroke="#e8cfcb"/>')
        L.append(f'<text class="lab" x="298" y="{y + 24}">{rt}</text>')
        L.append(f'<text class="sp" x="298" y="{y + 44}" fill="#8c3b2e">{r1}</text>')
        L.append(f'<text class="sp" x="298" y="{y + 62}" fill="#8c3b2e">{r2}</text>')

    L.append('<text class="lab" x="540" y="96" fill="#666">三种转移，不是三种腐败。</text>')
    L.append('<text class="sp" x="540" y="116" fill="#666">一条是账不通，</text>')
    L.append('<text class="sp" x="540" y="134" fill="#666">一条是应力没处走，</text>')
    L.append('<text class="sp" x="540" y="152" fill="#666">一条是分母被改小。</text>')
    L.append('<text class="sp" x="540" y="186" fill="#999">三条都无需恶意：</text>')
    L.append('<text class="sp" x="540" y="204" fill="#999">只要账不共，</text>')
    L.append('<text class="sp" x="540" y="222" fill="#999">成本就落在</text>')
    L.append('<text class="sp" x="540" y="240" fill="#999">记了它的那本账上。</text>')

    L.append('<text class="lab" x="24" y="404" fill="#666">三个数不可相加：8.90% 是一次中断占活跃时间；92.8% 是 24 轮里同一处再断的比例；98.6% 是未被核对的对数占比。</text>')
    L.append('<text class="lab" x="24" y="428" fill="#666">硬度也不同：第一条 A 级（本机日志），后两条 C 级（合成图与推算）。本章不给合计数，只给三条通道。</text>')
    L.append('<text class="sp" x="24" y="452" fill="#999">数据：表 25、表 4、第 27 章 27.4 节；脚本 analysis/derive_commontable.py、make_fig_p4.py。</text>')
    save("fig14_1.svg", L)




def fig16_1():
    import math

    L = head(780, 470, "图 16.1　四个名字，两个量：代理之间的一致是口径造的")
    R = load("scar_cycles.csv")
    p = P(96, 76, 500, 292, (math.log10(0.062), math.log10(0.72)),
          (math.log10(360), math.log10(4200)))
    for gy in (500, 1000, 2000, 4000):
        L.append(f'<line class="g" x1="{p.x0}" y1="{p.y(math.log10(gy)):.1f}" x2="{p.x0 + p.w}" y2="{p.y(math.log10(gy)):.1f}"/>')
        L.append(f'<text class="lab" x="{p.x0 - 8}" y="{p.y(math.log10(gy)) + 4:.1f}" text-anchor="end" fill="#888">{gy}</text>')
    for gx in (0.075, 0.1, 0.2, 0.4):
        L.append(f'<line class="g" x1="{p.x(math.log10(gx)):.1f}" y1="{p.y0}" x2="{p.x(math.log10(gx)):.1f}" y2="{p.y0 + p.h}"/>')
        L.append(f'<text class="lab" x="{p.x(math.log10(gx)):.1f}" y="{p.y0 + p.h + 18}" text-anchor="middle" fill="#888">{gx}</text>')
    L.append(f'<line class="ax" x1="{p.x0}" y1="{p.y0 + p.h}" x2="{p.x0 + p.w}" y2="{p.y0 + p.h}"/>')
    L.append(f'<line class="ax" x1="{p.x0}" y1="{p.y0}" x2="{p.x0}" y2="{p.y0 + p.h}"/>')
    L.append(f'<text class="lab" x="{p.x0 + p.w / 2:.0f}" y="{p.y0 + p.h + 32}" text-anchor="middle">λ₂（对数轴）</text>')
    L.append(f'<text class="lab" transform="translate({p.x0 - 52},{p.y0 + p.h / 2:.0f}) rotate(-90)" text-anchor="middle">bc₁ 最大介数（对数轴）</text>')
    for r in R:
        x = p.x(math.log10(float(r["lambda2"])))
        y = p.y(math.log10(float(r["bc"])))
        col = BLUE if r["arm"] == "A" else RED
        L.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="1.7" fill="{col}" opacity="0.5"/>')
    L.append(f'<text class="sp" x="{p.x0 + 10}" y="{p.y(math.log10(1700)):.1f}" fill="{BLUE}">A 臂：λ₂ 几乎不动</text>')
    L.append(f'<text class="sp" x="{p.x(math.log10(0.16)):.1f}" y="{p.y(math.log10(700)):.1f}" fill="{RED}">B 臂：λ₂ 涨五倍</text>')

    bx = 628
    L.append(f'<text class="lab" x="{bx}" y="96" fill="#666">秩相关（bc₁, λ₂）</text>')
    for i, (lab, v, col) in enumerate((("合并 576 行", "−0.907", "#333"), ("A 臂 288 行", "−0.46", BLUE), ("B 臂 288 行", "−0.945", RED))):
        L.append(f'<text class="sp" x="{bx}" y="{122 + i * 22}" fill="{col}">{lab}</text>')
        L.append(f'<text class="sp" x="{bx + 96}" y="{122 + i * 22}" fill="{col}">{v}</text>')
    L.append(f'<text class="sp" x="{bx}" y="212" fill="#666">预注册线 0.90：触发</text>')
    L.append(f'<text class="sp" x="{bx}" y="232" fill="#666">但只在合并口径下</text>')
    L.append(f'<text class="sp" x="{bx}" y="264" fill="#666">λ₂ 对 m：0.940</text>')
    L.append(f'<text class="sp" x="{bx}" y="282" fill="#666">R² 0.999</text>')
    L.append(f'<text class="sp" x="{bx}" y="312" fill="#666">最小割：恒为 1</text>')

    L.append('<text class="lab" x="24" y="424" fill="#666">五七六个点，两臂：A 臂在左边一团（λ₂ 0.074—0.078），B 臂沿对角线散开（0.096—0.62）。</text>')
    L.append('<text class="lab" x="24" y="448" fill="#666">合并口径的 −0.907 是两团之间的距离撑出来的；臂内只剩 −0.46。代理一致，是口径的性质，不是量的性质。</text>')
    save("fig16_1.svg", L)


def _mini(L, x, y, n, broken=True, red_one=False, thick=False, hub=False):
    """两块 + n 条桥。broken: 一条断开；red_one: 一条标红；thick: 加粗；hub: 顶部斜连。"""
    w, h, gap = 54, 40, 26
    L.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4" fill="#eef3f7" stroke="#c9d6df"/>')
    L.append(f'<rect x="{x + w + gap}" y="{y}" width="{w}" height="{h}" rx="4" fill="#eef3f7" stroke="#c9d6df"/>')
    ys = [y + h * (i + 1) / (n + 1) for i in range(n)]
    for i, yy in enumerate(ys):
        col = "#9fb6c6"
        wd = 4.2 if thick else 1.4
        if broken and i == 0:
            L.append(f'<line x1="{x + w}" y1="{yy:.1f}" x2="{x + w + gap / 2 - 3}" y2="{yy:.1f}" stroke="{RED}" stroke-width="1.8"/>')
            L.append(f'<line x1="{x + w + gap / 2 + 3}" y1="{yy:.1f}" x2="{x + w + gap}" y2="{yy:.1f}" stroke="{RED}" stroke-width="1.8"/>')
            continue
        if red_one and i == 0:
            col = RED
        L.append(f'<line x1="{x + w}" y1="{yy:.1f}" x2="{x + w + gap}" y2="{yy:.1f}" stroke="{col}" stroke-width="{wd}"/>')
    if hub:
        L.append(f'<path d="M{x + w},{y + 2} Q{x + w + gap / 2},{y - 26} {x + w + gap},{y + 2}" fill="none" stroke="{RED}" stroke-width="2.2"/>')


def fig17_1():
    L = head(780, 470, "图 17.1　三种省法，三种下一轮")
    rows = [
        ("内部加固", "省：跨块边的建设费", "付：应力留在原缝",
         dict(n=3, broken=True, red_one=False), dict(n=3, red_one=True), "复发 92.8%（接缝臂 17.4%）", "断点 24 轮里只有 1 处"),
        ("hub 重连", "省：重构路由的协调", "付：新边自己成断口",
         dict(n=3, broken=True), dict(n=3, hub=True, red_one=False), "12/12 新边成最大介数", "新断口 1.569×，独吞 38.8%"),
        ("集中加宽", "省：多点协调", "付：4.14× 封顶",
         dict(n=6), dict(n=3, thick=True), "6 条桥加宽：3.08×", "摊到 54 条：7.83×；无穷宽：4.14×"),
    ]
    for i, (name, saves, cost, before, after, r1, r2) in enumerate(rows):
        y = 74 + i * 116
        L.append(f'<text class="lab" x="24" y="{y + 10}">{name}</text>')
        L.append(f'<text class="sp" x="24" y="{y + 28}" fill="#666">{saves}</text>')
        L.append(f'<text class="sp" x="24" y="{y + 44}" fill="{RED}">{cost}</text>')
        _mini(L, 210, y, **before)
        L.append(f'<line x1="358" y1="{y + 20}" x2="398" y2="{y + 20}" stroke="#9a9a9a"/>')
        L.append(f'<path d="M398,{y + 20} l-7,-4 l0,8 z" fill="#9a9a9a"/>')
        _mini(L, 412, y, **after)
        L.append(f'<text class="sp" x="210" y="{y + 56}" fill="#999">第 1 轮</text>')
        L.append(f'<text class="sp" x="412" y="{y + 56}" fill="#999">第 24 轮</text>')
        L.append(f'<text class="sp" x="552" y="{y + 14}" fill="#8c3b2e">{r1}</text>')
        L.append(f'<text class="sp" x="552" y="{y + 32}" fill="#666">{r2}</text>')
    L.append('<text class="lab" x="24" y="424" fill="#666">三种省法省的不是钱，是同一样东西：一次跨格的谈判——内部加固不必问对面，hub 只连两个最大的点，集中加宽不必协调五十四处。</text>')
    L.append('<text class="lab" x="24" y="448" fill="#666">而第 15 章说，这本书里没有一个跨格签名的人（0/68）。省下来的那一刀，正好落在没有人负责的那一格上。</text>')
    save("fig17_1.svg", L)


def main():
    fig13_1()
    fig14_1()
    fig15_1()
    fig16_1()
    fig17_1()
    return 0



def fig15_1():
    from datetime import date
    from collections import Counter

    L = head(780, 470, "图 15.1　一年，一格：六十八个会话，零次跨格")
    S = load("pi_sessions.csv")
    d0, d1 = date(2026, 8, 16), date(2026, 11, 27)
    x0, x1 = 96, 716

    def X(s):
        d = date.fromisoformat(s[:10])
        return x0 + (d - d0).days / (d1 - d0).days * (x1 - x0)

    L.append(f'<rect x="{x0}" y="104" width="{x1 - x0}" height="46" fill="#f4f7fa"/>')
    L.append(f'<text class="sp" x="{x0 + 6}" y="98" fill="#7d9bb0">deepseek（唯一供应商，68/68 会话）</text>')
    for r in S:
        xx = X(r["started_utc"])
        v4 = r["models_used"] != "deepseek-flash"
        L.append(f'<line x1="{xx:.1f}" y1="112" x2="{xx:.1f}" y2="142" stroke="{RED if v4 else BLUE}" stroke-width="{2.6 if v4 else 1.8}" opacity="{1 if v4 else 0.75}"/>')
    for m, lab in ((8, "08-16"), (9, "09-15"), (10, "10-15"), (11, "11-15")):
        d = date(2026, m, 16 if m == 8 else 15)
        L.append(f'<text class="sp" x="{X(d.isoformat()):.1f}" y="166" text-anchor="middle" fill="#999">{lab}</text>')
    L.append(f'<text class="sp" x="{X("2026-08-16") + 8:.1f}" y="134" fill="{RED}">首会话 v4-flash，此后 67 个同模型</text>')

    dirs = Counter(r["cwd"] for r in S).most_common()
    L.append('<text class="lab" x="24" y="222">工作目录（10 个）</text>')
    scale = 380 / dirs[0][1]
    for i, (cwd, n) in enumerate(dirs):
        y = 236 + i * 17
        seg = [s for s in cwd.split("--") if s]
        last = seg[-1].rsplit("-", 1)[-1] if seg else cwd
        L.append(f'<text class="sp" x="292" y="{y + 10}" text-anchor="end">{last}</text>')
        L.append(f'<rect x="300" y="{y}" width="{n * scale:.1f}" height="11" fill="{BLUE}" opacity="0.55"/>')
        L.append(f'<text class="sp" x="{300 + n * scale + 6:.1f}" y="{y + 10}" fill="#666">{n}</text>')

    L.append('<text class="lab" x="24" y="430" fill="#666">68 个会话、一个供应商、一台机器、一个人：会话内跨供应商 0/68，跨供应商缓存复原 0/300。</text>')
    L.append('<text class="lab" x="24" y="452" fill="#666">44 个会话挤在同一个目录；并发 ≤1 占 97.6%（墙钟）／92.8%（活跃并集）。</text>')
    save("fig15_1.svg", L)


if __name__ == "__main__":
    raise SystemExit(main())
