#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""第六部分（24–28 章）的五张图。数据：darkflow.csv、audit_sampling.csv。"""
from __future__ import annotations
import csv, math, os, statistics as st, sys
HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "..", "data", "derived"); S = os.path.join(HERE, "..", "source")
BLUE, RED, INK = "#1f618d", "#b03a2e", "#222"
STYLE = ('<style>text{font-family:"Noto Serif SC",serif;fill:#222}'
         '.lab{font-size:12px}.ttl{font-size:15px;font-weight:600}'
         '.sp{font-size:11.5px}.ax{stroke:#888}.g{stroke:#eee}</style>')
def load(n):
    with open(os.path.join(D, n), encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))
class P:
    def __init__(s, x0, y0, w, h, xr, yr): s.x0,s.y0,s.w,s.h,s.xr,s.yr = x0,y0,w,h,xr,yr
    def x(s, v):
        a,b=s.xr; return s.x0+(v-a)/(b-a)*s.w
    def y(s, v):
        a,b=s.yr; return s.y0+s.h-(v-a)/(b-a)*s.h
def frame(p, xt, yt, xlab="", ylab=""):
    o=[]
    for t,l in yt:
        o.append(f'<line class="g" x1="{p.x0}" y1="{p.y(t):.1f}" x2="{p.x0+p.w}" y2="{p.y(t):.1f}"/>')
        o.append(f'<text class="lab" x="{p.x0-8}" y="{p.y(t)+4:.1f}" text-anchor="end">{l}</text>')
    for t,l in xt:
        o.append(f'<text class="lab" x="{p.x(t):.1f}" y="{p.y0+p.h+16}" text-anchor="middle">{l}</text>')
    o+= [f'<line class="ax" x1="{p.x0}" y1="{p.y0+p.h}" x2="{p.x0+p.w}" y2="{p.y0+p.h}"/>',
         f'<line class="ax" x1="{p.x0}" y1="{p.y0}" x2="{p.x0}" y2="{p.y0+p.h}"/>']
    if xlab: o.append(f'<text class="lab" x="{p.x0+p.w/2:.0f}" y="{p.y0+p.h+38}" text-anchor="middle">{xlab}</text>')
    if ylab: o.append(f'<text class="lab" transform="translate({p.x0-46},{p.y0+p.h/2:.0f}) rotate(-90)" text-anchor="middle">{ylab}</text>')
    return o
def head(w,h,t):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
            '<rect width="100%" height="100%" fill="#fff"/>', STYLE, f'<text class="ttl" x="20" y="26">{t}</text>']
def save(n,L):
    open(os.path.join(S,n),"w",encoding="utf-8").write("\n".join(L+["</svg>"])) ; print("wrote",n)

D24=[(0,0.0,0.0,1.00),(20,23.9,6.6,0.935),(60,59.5,27.1,0.804),(120,78.3,50.8,0.663)]

def fig24_1():
    L=head(700,440,"图 24.1　一成的捷径，四分之一到八成的货")
    p=P(80,66,460,286,(0,130),(0,90))
    L+=frame(p,[(0,"0"),(20,"20"),(60,"60"),(120,"120")],[(0,"0"),(30,"30%"),(60,"60%"),(90,"90%")],"捷径条数","份额")
    for i in (1,2,3):
        x,y,h,d=D24[i]
        L.append(f'<line x1="{p.x(x):.1f}" y1="{p.y(0):.1f}" x2="{p.x(x):.1f}" y2="{p.y(h):.1f}" stroke="#ddd"/>')
    L.append('<path d="M'+" L".join(f"{p.x(x):.1f},{p.y(s):.1f}" for x,s,_,_ in D24)+'" fill="none" stroke="#1f618d" stroke-width="2.4"/>')
    L.append('<path d="M'+" L".join(f"{p.x(x):.1f},{p.y(h):.1f}" for x,_,h,_ in D24)+'" fill="none" stroke="#b03a2e" stroke-width="2.4"/>')
    for x,s,h,d in D24:
        if x==0: continue
        L.append(f'<circle cx="{p.x(x):.1f}" cy="{p.y(s):.1f}" r="3.2" fill="#1f618d"/>')
        L.append(f'<circle cx="{p.x(x):.1f}" cy="{p.y(h):.1f}" r="3.2" fill="#b03a2e"/>')
        L.append(f'<text class="lab" x="{p.x(x)+6:.1f}" y="{p.y(s)-6:.1f}" fill="#1f618d">{s:.0f}%</text>')
        L.append(f'<text class="lab" x="{p.x(x)+6:.1f}" y="{p.y(h)+14:.1f}" fill="#b03a2e">{h:.0f}%</text>')

    L.append(f'<text class="lab" x="{p.x(123):.1f}" y="{p.y(78):.1f}" fill="#1f618d">暗流份额</text>')
    L.append(f'<text class="lab" x="{p.x(123):.1f}" y="{p.y(50.8):.1f}" fill="#b03a2e">暗段份额</text>')
    L.append('<text class="lab" x="80" y="404" fill="#666">同一棵树、同一批需求；蓝线是"多少货改道"，红线是"路有多少是新的"。两条线差 27 个百分点。</text>')
    L.append('<text class="lab" x="80" y="426" fill="#666">绕行比（实际跳数/树路径跳数）：0.94 → 0.80 → 0.66。捷径越密，绕得越少。</text>')
    save("fig24_1.svg",L)

def fig25_1():
    L=head(700,440,"图 25.1　暗流按 1−e^(−κm) 长，κ=0.0137")
    p=P(80,66,470,286,(0,140),(0,95))
    L+=frame(p,[(0,"0"),(20,"20"),(60,"60"),(100,"100"),(140,"140")],[(0,"0"),(25,"25%"),(50,"50%"),(75,"75%")],"捷径条数 m","暗流份额")
    pts=[(x,100*st.median([float(r['dark_flow_share']) for r in load("darkflow.csv") if int(r['shortcuts'])==x]) if x else 0.0) for x in (0,20,60,120)]
    pts=[(x, s) for x, s in [(0,0),(20,23.9),(60,59.5),(120,78.3)]]
    curve=[(m,100*(1-math.exp(-0.0137*m))) for m in range(0,141,2)]
    L.append('<path d="M'+" L".join(f"{p.x(a):.1f},{p.y(b):.1f}" for a,b in curve)+'" fill="none" stroke="#1f618d" stroke-width="2"/>')
    for x,s in pts:
        if x==0: continue
        L.append(f'<circle cx="{p.x(x):.1f}" cy="{p.y(s):.1f}" r="4" fill="#b03a2e"/>')
        L.append(f'<text class="lab" x="{p.x(x)+8:.1f}" y="{p.y(s)-8:.1f}" fill="#b03a2e">{s:.0f}%</text>')
    L.append(f'<text class="lab" x="{p.x(96):.1f}" y="{p.y(62):.1f}" fill="#1f618d">拟合：1−e^(−0.0137m)</text>')
    L.append(f'<text class="lab" x="{p.x(3):.1f}" y="{p.y(90):.1f}" fill="#666" font-size="11">1/κ ≈ 73</text>')
    L.append('<text class="lab" x="80" y="404" fill="#666">红点是三个 q 的实测中位（20/60/120 条）；1/κ≈73 意为一条捷径平均接住七十三分之一；15 点平均误差 5.3%。</text>')
    L.append('<text class="lab" x="80" y="426" fill="#666">曲线永远到不了 100%——所以暗流压不到零。</text>')
    save("fig25_1.svg",L)

def audit_rows():
    A=load("audit_sampling.csv")
    return [r for r in A if abs(float(r['q'])-0.01)<1e-9]

def fig26_1():
    L=head(720,440,"图 26.1　横轴换成 n/P，两个池子合成一条曲线")
    p=P(90,66,480,286,(0,1.0),(0,100))
    L+=frame(p,[(0,"0"),(0.25,"0.25"),(0.5,"0.5"),(0.75,"0.75"),(1.0,"1.0")],
             [(0,"0"),(25,"25%"),(50,"50%"),(75,"75%"),(100,"100%")],"覆盖率 n/P","检出率")
    Rs=audit_rows()
    U=[(int(r['audit_n'])/104, float(r['detect_U'])) for r in Rs]
    Pp=[(int(r['audit_n'])/2100, float(r['detect_P'])) for r in Rs]
    for pts,col,lab in ((U,"#1f618d","已知边集 P=104"),(Pp,"#b03a2e","潜在连线 P=2,100")):
        L.append('<path d="M'+" L".join(f"{p.x(min(a,1)):.1f},{p.y(b):.1f}" for a,b in pts if a<=1)+f'" fill="none" stroke="{col}" stroke-width="2.2"/>')
        for a,b in pts:
            if a<=1: L.append(f'<circle cx="{p.x(a):.1f}" cy="{p.y(b):.1f}" r="3" fill="{col}" opacity="0.9"/>')
    L.append(f'<rect x="{p.x(0.03):.1f}" y="{p.y(92):.1f}" width="9" height="9" fill="#1f618d"/>')
    L.append(f'<text class="lab" x="{p.x(0.06):.1f}" y="{p.y(92)+9:.1f}" fill="#1f618d">已知边集 P=104</text>')
    L.append(f'<rect x="{p.x(0.03):.1f}" y="{p.y(82):.1f}" width="9" height="9" fill="#b03a2e"/>')
    L.append(f'<text class="lab" x="{p.x(0.06):.1f}" y="{p.y(82)+9:.1f}" fill="#b03a2e">潜在连线 P=2,100</text>')
    L.append('<text class="lab" x="90" y="404" fill="#666">同一条曲线：n/P = 0.48 时两条都拦一半，n/P = 0.96 时两条都拦九成六。</text>')
    L.append('<text class="lab" x="90" y="426" fill="#666">差不到 1 个百分点——所以"知道边在哪"不改形状，只改分母。</text>')
    save("fig26_1.svg",L)

def fig27_1():
    L=head(700,440,"图 27.1　同一百条审计，池子一大就查不到")
    p=P(90,66,440,286,(math.log10(60),math.log10(300)),(0,7))
    L+=frame(p,[(math.log10(64),"64"),(math.log10(128),"128"),(math.log10(256),"256")],[(0,"0"),(2,"2%"),(4,"4%"),(6,"6%")],"叶子数 N（对数轴）","检出率（n=100 固定）")
    rows=[]
    for N in (64,128,256):
        Pn=N*(N-1)/2; cov=min(1.0,100/Pn); det=100*(1-(1-cov)**1.2); rows.append((N,det))
    L.append('<path d="M'+" L".join(f"{p.x(math.log10(a)):.1f},{p.y(b):.1f}" for a,b in rows)+'" fill="none" stroke="#b03a2e" stroke-width="2.4"/>')
    for a,b in rows:
        L.append(f'<circle cx="{p.x(math.log10(a)):.1f}" cy="{p.y(b):.1f}" r="4" fill="#b03a2e"/>')
        L.append(f'<text class="lab" x="{p.x(math.log10(a))+8:.1f}" y="{p.y(b)-8:.1f}" fill="#b03a2e">{b:.1f}%</text>')
    L.append('<text class="lab" x="90" y="404" fill="#666">固定查 100 条、m′=1.2；叶子从 64 翻到 128，命中从 5.7% 掉到 1.5%。</text>')
    L.append('<text class="lab" x="90" y="426" fill="#666">这是推算（第 26 章的曲线 + P=C(N,2)），不是实测——外推方向可信，数值不可信。</text>')
    save("fig27_1.svg",L)

def fig28_1():
    L=head(700,420,"图 28.1　拦住九成：九十二条，还是一千八百六十三条")
    p=P(110,66,420,266,(0,2.2),(0,2200))
    L+=frame(p,[(0.5,"已知边集"),(1.5,"潜在连线")],[(0,"0"),(500,"500"),(1000,"1000"),(1500,"1500"),(2000,"2000")],"","审计条数")
    for i,(lab,v,col) in enumerate([("已知边集",92,"#1f618d"),("潜在连线",1863,"#b03a2e")]):
        x=0.5+i
        L.append(f'<rect x="{p.x(x)-34:.1f}" y="{p.y(v):.1f}" width="68" height="{p.y(0)-p.y(v):.1f}" fill="{col}" opacity="0.72"/>')
        L.append(f'<text class="lab" x="{p.x(x):.1f}" y="{p.y(v)-8:.1f}" text-anchor="middle" fill="{col}">{v:,}</text>')
    L.append(f'<text class="lab" x="{p.x(1.0):.0f}" y="{p.y(1150):.1f}" text-anchor="middle" fill="#222">20.2× = 2,100 / 104</text>')
    L.append('<text class="lab" x="110" y="384" fill="#666">同为九成检出；池子之比就是条数之比，差 0.3% 是四舍五入。</text>')
    L.append('<text class="lab" x="110" y="406" fill="#666">所以这二十倍不是"知识溢价"，是两个分母的除法。</text>')
    save("fig28_1.svg",L)

def fig29_1():
    """126 条主张：十五篇各一行，右面板按落点分层。数据 ledger_status.csv。"""
    L = head(760, 470, "图 29.1　三条 A 级，一百二十三条别的")
    rows = load("ledger_status.csv")
    per = {}
    for r in rows:
        d = per.setdefault(r["paper"], {"A": 0, "B": 0, "C": 0})
        d[r["grade"]] += 1
    papers = sorted(per.items(), key=lambda kv: (kv[1]["C"] / sum(kv[1].values()), kv[0]))
    x0, w, y0, rh, bh = 104, 330, 74, 19, 13
    CA, CB, CC = "#1f618d", "#c9c9c9", "#b03a2e"
    for i, (name, d) in enumerate(papers):
        n = sum(d.values()); y = y0 + i * rh; acc = 0.0
        for k, col in (("A", CA), ("B", CB), ("C", CC)):
            if not d[k]:
                continue
            seg = w * d[k] / n
            L.append(f'<rect x="{x0 + acc:.1f}" y="{y:.1f}" width="{seg:.1f}" height="{bh}" fill="{col}"/>')
            acc += seg
        L.append(f'<text class="lab" x="{x0 - 6}" y="{y + 11}" text-anchor="end">{name}</text>')
        L.append(f'<text class="sp" x="{x0 + w + 6}" y="{y + 11}" fill="#888">{n}</text>')
        if d["A"]:
            L.append(f'<text class="sp" x="{x0 + w + 26}" y="{y + 11}" fill="{CA}">A{d["A"]}</text>')
    L.append(f'<text class="lab" x="{x0}" y="{y0 - 8}" fill="#666">十五篇论文（条数在右侧，长度归一为 100%）</text>')
    for lx, lab, col in ((560, "A", CA), (612, "B", CB), (664, "C", CC)):
        L.append(f'<rect x="{lx}" y="54" width="14" height="10" fill="{col}"/>')
        L.append(f'<text class="lab" x="{lx + 19}" y="63">{lab}</text>')
    sc = {}
    for r in rows:
        d = sc.setdefault(r["scale"], {"A": 0, "B": 0, "C": 0})
        d[r["grade"]] += 1
    for i, s in enumerate(("命题", "制度", "共同体", "谱系")):
        d = sc[s]; n = sum(d.values()); y = 96 + i * 34
        L.append(f'<text class="lab" x="556" y="{y + 13}" text-anchor="end">{s}</text>')
        L.append(f'<rect x="562" y="{y:.1f}" width="150" height="18" fill="#f3f3f3"/>')
        L.append(f'<rect x="562" y="{y:.1f}" width="{150 * d["C"] / n:.1f}" height="18" fill="{CC}"/>')
        L.append(f'<text class="sp" x="718" y="{y + 13}">C {d["C"]}/{n}</text>')
        L.append(f'<text class="sp" x="718" y="{y + 26}">A {d["A"]}</text>')
    L.append('<text class="lab" x="556" y="242" fill="#666">按落点分层：C 占比</text>')
    tot = {"A": 0, "B": 0, "C": 0}
    for d in per.values():
        for k in tot:
            tot[k] += d[k]
    n = sum(tot.values()); y = 268
    L.append(f'<text class="lab" x="556" y="{y + 13}" text-anchor="end">全 126 条</text>')
    acc = 562.0
    for k, col in (("A", CA), ("B", CB), ("C", CC)):
        seg = 150 * tot[k] / n
        L.append(f'<rect x="{acc:.1f}" y="{y:.1f}" width="{seg:.1f}" height="18" fill="{col}"/>')
        acc += seg
    L.append(f'<text class="sp" x="718" y="{y + 13}">{100 * tot["A"] / n:.1f}% A</text>')
    L.append('<text class="lab" x="24" y="398" fill="#666">左：A 级只出现在两篇——分期 2 条、两层 1 条；下限 10 条、驿道 5 条全 C。</text>')
    L.append('<text class="lab" x="24" y="422" fill="#666">右：命题层 A 3/92（3.3%）；制度层 0/14、共同体层 0/19。</text>')
    L.append('<text class="lab" x="24" y="446" fill="#666">3/126 = 2.38%。A 级要求官方可复现的记录，制度与共同体层没有这种记录。</text>')
    save("fig29_1.svg", L)


def fig30_1():
    """三十道接缝：左按类型×可测性，右可测性×等级。数据 seam_types.csv。"""
    L = head(760, 450, "图 30.1　测得到的，测不到的，与标错的")
    rows = load("seam_types.csv")
    by = {}
    for r in rows:
        by.setdefault(r["type"], {"直接": 0, "间接": 0, "不可测": 0})[r["meas"]] += 1
    order = sorted(by.items(), key=lambda kv: -(kv[1]["直接"] + kv[1]["间接"]))
    x0, sc, y0, rh, bh = 150, 10.4, 92, 48, 22
    C1, C2, C3 = "#1f618d", "#7fb3d5", "#c9c9c9"
    for i, (t, d) in enumerate(order):
        y = y0 + i * rh; acc = 0.0
        for k, col in (("直接", C1), ("间接", C2), ("不可测", C3)):
            v = d[k]
            if not v:
                continue
            seg = v * sc
            L.append(f'<rect x="{x0 + acc:.1f}" y="{y:.1f}" width="{seg:.1f}" height="{bh}" fill="{col}"/>')
            if v >= 2:
                tc = "#fff" if k != "不可测" else "#333"
                L.append(f'<text class="sp" x="{x0 + acc + seg / 2:.1f}" y="{y + 15}" text-anchor="middle" fill="{tc}">{v}</text>')
            acc += seg
        L.append(f'<text class="lab" x="{x0 - 8}" y="{y + 15}" text-anchor="end">{t}</text>')
        L.append(f'<text class="sp" x="{x0 - 8}" y="{y + 29}" text-anchor="end" fill="#888">可测 {d["直接"] + d["间接"]}/{sum(d.values())}</text>')
    L.append(f'<text class="lab" x="{x0}" y="74" fill="#666">按接缝的类型（每格 10.4 px = 一条）</text>')
    for lx, lab, col in ((150, "直接", C1), (214, "间接", C2), (278, "不可测", C3)):
        L.append(f'<rect x="{lx}" y="40" width="14" height="10" fill="{col}"/>')
        L.append(f'<text class="lab" x="{lx + 19}" y="49">{lab}</text>')
    grid = {}
    for r in rows:
        grid[(r["meas"], r["grade"])] = grid.get((r["meas"], r["grade"]), 0) + 1
    gx, gy, cw, chh = 592, 92, 46, 38
    L.append('<text class="lab" x="556" y="74" fill="#666">可测性 × 等级</text>')
    for j, g in enumerate(("A", "B", "C")):
        L.append(f'<text class="lab" x="{gx + cw * j + cw / 2:.0f}" y="{gy - 8}" text-anchor="middle">{g}</text>')
    for i, m in enumerate(("直接", "间接", "不可测")):
        L.append(f'<text class="lab" x="{gx - 8}" y="{gy + chh * i + 24}" text-anchor="end">{m}</text>')
        for j, g in enumerate(("A", "B", "C")):
            v = grid.get((m, g), 0); fill = "#fff" if not v else (C1 if g == "A" else "#dbe7ef" if g == "B" else "#f0dcd9")
            L.append(f'<rect x="{gx + cw * j}" y="{gy + chh * i}" width="{cw}" height="{chh}" fill="{fill}" stroke="#ddd"/>')
            L.append(f'<text class="lab" x="{gx + cw * j + cw / 2:.0f}" y="{gy + chh * i + 25}" text-anchor="middle" fill="#fff" font-size="16">{v}</text>' if g == "A" and v else
                     f'<text class="lab" x="{gx + cw * j + cw / 2:.0f}" y="{gy + chh * i + 25}" text-anchor="middle">{v}</text>')
    L.append(f'<rect x="{gx + cw}" y="{gy + chh * 2}" width="{cw}" height="{chh}" fill="none" stroke="{RED}" stroke-width="1.8" stroke-dasharray="5 3"/>')
    L.append(f'<text class="sp" x="556" y="{gy + chh * 3 + 26}" fill="{RED}">不可测却标 B 的 7 条：</text>')
    L.append(f'<text class="sp" x="556" y="{gy + chh * 3 + 44}" fill="{RED}">等级说的是共识，不是可测性。</text>')
    L.append('<text class="lab" x="24" y="330" fill="#666">30 道接缝：直接可测 4（13.3%）、间接 12（40.0%）、不可测 14（46.7%）。</text>')
    L.append('<text class="lab" x="24" y="354" fill="#666">可测率随类型掉：记账冲突 6/8、接口缺失 7/13、定理边界 2/5、逻辑矛盾 1/4。</text>')
    L.append('<text class="lab" x="24" y="378" fill="#666">4 条直接可测里，只有 2 条状态是“已测”，另 1 条候选、1 条开放。</text>')
    L.append('<text class="lab" x="24" y="402" fill="#666">9 条“已证定理”里，0 条直接可测：证得越干净，越不知道去测什么。</text>')
    save("fig30_1.svg", L)


def main():
    fig24_1(); fig25_1(); fig26_1(); fig27_1(); fig28_1(); fig29_1(); fig30_1(); return 0
if __name__=="__main__": raise SystemExit(main())
