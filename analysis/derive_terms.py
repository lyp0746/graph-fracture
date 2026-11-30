#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""术语表与主题索引：从正文反查"首现"与"出现节"，定义由人写、位置由脚本算。

为什么要脚本：手写的索引一定漂——节号一改就全错。这里的位置全部从 `source/ch*.md`
现算，词表里只放人写的"一句定义"。

输出（都是 `source/back_*.md`，可重跑）：
  source/back_glossary.md  一 词（一句定义 + 首现）／二 符号（原符号表保留）
  source/back_index.md     主题索引（词 + 节号列表，最多 12 节）
  data/derived/terms.csv   机读版：term / first / sections / kind

用法：
  python analysis/derive_terms.py            # 落盘
  python analysis/derive_terms.py --check    # 只打印，不写

口径：
  · 只查 `source/ch*.md`；卷首与附录的提及不计入"首现"。
  · 首现 = 第一次落在正文里的位置，给"章.节"；节号取该行之前最近的 `## N.M`。
  · 一个词若第一次出现在引用块（题记／场景）里，仍算——但要人看一眼是否算"定义"。
"""
from __future__ import annotations

import csv
import glob
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
SRC = os.path.join(ROOT, "source")
D = os.path.join(ROOT, "data", "derived")

# (词, 一句定义, 检索正则)  定义句不超过一行；给的是"本书里的意思"，不是词典义。
TERMS = [
    ("两本账", "Vol 与 Cap 天生两套；差额 Δ 不会消失，只会换出口。", r"两本账"),
    ("接缝", "块与块之间那条要核对、要签字、要计税的边。", r"接缝"),
    ("容量", "一条缝能吃多少次核实；未自测，只有 B 级代理区间（E.7）。", r"容量"),
    ("负载 L", "Vol ÷ Cap；平均口径，不是峰值。L = 1 是平均线。", r"负载"),
    ("格数 k", "把世界切成几块；码的粗细。", r"格数"),
    ("单缝容量 c", "一条缝能吃多少次核实；判据口径按对数计；E.7 三档代理 ρ·r/b。", r"单缝容量"),
    ("孤岛数 K_island", "图碎成几块；K_island ≈ k/(2√c)。", r"K_island"),
    ("码的上限 K_code", "五道防线串联取 min，结果是个位数。", r"K_code"),
    ("首断线", "k = 2√c：第一刀断的地方，不是平均线。", r"首断线"),
    ("平均线", "L = 1，即 k = 2c；100 个线状格子里 44 格已经碎了。", r"平均线"),
    ("稠密相／稀疏相", "ℓ/N 趋于常数／趋于零；负载对 N 的指数分别是 2 与 1。", r"稠密相"),
    ("边界层厚度 ℓ", "每点的外部（跨块）伙伴数；ℓ/N→0 为稀疏相。", r"边界层"),
    ("代数连通度 λ₂", "拉普拉斯矩阵第二小特征值；谱给的最便宜割。", r"λ₂"),
    ("两块性 S", "λ₃/λ₂；两块糊成一块时 S 趋 1。", r"两块性"),
    ("抓取率 γ", "λ₂ ÷ (4m/n)；上界被用掉的比例，0.5%—91.7%。", r"抓取率"),
    ("满格率", "跨块均方差 ÷ 2；合成哑铃 100%，真实网络 0.8%—48%。", r"满格率"),
    ("上界族", "4m/n、4W/n、缩点取等、有向减半——四个版本。", r"上界族"),
    ("一阶摄动", "加一条边时 Δλ₂ 的首项 = (v_i − v_j)²。", r"一阶摄动"),
    ("割条件", "把 L 写成多商品流：每条缝的需求不超过它的容量。", r"割条件"),
    ("flow-cut gap", "谱松弛解与整数割解之间的差距；一般图 O(log k)。", r"flow-cut gap"),
    ("441", "一条跨块边折合多少条内部边；是 256—806 那条带的中位读数。", r"441"),
    ("690", "名义值，不是上界；只是把 441 放进带的上半段。", r"690"),
    ("暗流", "不走账面的往来；1% 的捷径接住 23.9% 的流量。", r"暗流"),
    ("捷径", "直连两块的一条边；每多一条，边际递减。", r"捷径"),
    ("捕获率 κ", "一条捷径平均接住多少分之一的需求对；1/κ ≈ 73。", r"捕获率"),
    ("有效指数 m′", "检出律里的指数；不是常数，随 (q, x) 变。", r"m′"),
    ("覆盖率", "n/P，抽查条数占池子的比例；检出只认它。", r"覆盖率"),
    ("冷调用", "上下文要重建的那一次调用；单价比稳态高一个量级。", r"冷调用"),
    ("重连阻抗 Z", "断供后每 token 单价 ÷ 断供前；中位 1.006。", r"重连阻抗"),
    ("冷热单价比", "冷启动 ÷ 稳态；18.52。", r"冷热"),
    ("囚禁强度", "迁移价 ÷ 中断价 ≈ 18.4；单价比，不是账单比。", r"囚禁强度"),
    ("迁移", "把工作搬到另一处；账上通常只有单价，没有人工。", r"迁移"),
    ("重配面", "一次搬家要重新确认的文件数；119。", r"重配面"),
    ("断供", "请求失败后的挂起；不销毁状态，只花时间。", r"断供"),
    ("窗口 W／时标比 R", "W = β₂ − β₁ 是差值口径；R = β₂/β₁ 是比值口径。", r"窗口"),
    ("行为零／结构零／窗零", "零的三种来历：真没发生／定义上不可能／落在样本窗之外。", r"结构零"),
    ("证据分级", "A 官方可复现／B 稳定公开估计／C 稀疏·构造·思辨。", r"证据分级"),
    ("否证线", "每章末尾那几条：什么读数会让本章作废。", r"否证线"),
    ("元审计", "把这套理论自己的主张拿来查一遍。", r"元审计"),
    ("会师", "两侧的判据在同一处合上：k ≤ 2√c。", r"会师"),
    ("枢纽章", "把散在各章的推导收进来、一次讲透的那一章。", r"枢纽"),
    ("长时段", "几百年才动一次的量；本书只能量书，量不到世界。", r"长时段"),
    ("分辨率", "一部书切几刀、每档多少年；T/k。", r"分辨率"),
    ("整数刀／事件刀", "断代砍在整数年（1000、1500）还是砍在账本归零处。", r"整数刀"),
    ("同刀异名", "同一条边界在不同书里叫不同名字；53.9%。", r"同刀异名"),
    ("词层／桶层", "同一个词的年跨度（0 年）与同一个桶的起点差（524 年）。", r"桶层"),
    ("多值度", "一个词同时指几个年份。", r"多值度"),
    ("边缘", "新码先在边上出现：改一次，账只记在自己那一段。", r"边缘"),
    ("补丁", "原地修；钱花在接缝上还是堤身里。", r"补丁"),
    ("级联", "一条边断了，负荷转给邻居，邻居再断。", r"级联"),
    ("恢复", "断后重建；枢纽直连能到 106%，因为它换了一条路。", r"恢复"),
    ("不动点", "同一处反复断，是判据的不动点，不是损伤累积。", r"不动点"),
    ("承载力代理量", "λ₂、跨块边数、最小割、最大介数——四个名字，一个半是量。", r"承载力"),
    ("不对易", "先拆后补与先补后拆，12 个种子给 12 张图。", r"不对易"),
    ("缩点", "把一块压成一个点；重数保不保，答案差 6 倍。", r"缩点"),
    ("六核心", "看见／记住／跟上／选择／讲述／临界：全系列共用轴。", r"六核心"),
    ("判断份额", "判断次数 ÷ 调用次数；0.206%。", r"判断份额"),
    ("五种零", "本书对零的五种读法；不把零当读数。", r"五种零"),
    ("活跃时间", "真正在处理的时间，不是墙钟；8.90% 的分母。", r"活跃时间"),
    ("快照", "账本的一个截止时刻；不同快照的数不可混报。", r"快照"),
    ("介数 bc", "一条边被多少条最短路穿过；接缝的代理之一。", r"介数"),
    ("最小割", "把图切成两半要断的最少边数；本书里恒为 1。", r"最小割"),
    ("熔解", "两块在谱上糊成一块的过程；七成在稀疏连接时就已走完。", r"熔解"),
    ("六步断裂", "哑铃图上从第一刀到全断的步数；算术结果，不是概率。", r"六步"),
    ("复发", "同一位置再断；92.8% 是判据的不动点。", r"复发"),
    ("单价与账单", "同一个价的两个分母：每 token 的价与全年账单，差一个量级。", r"账单"),
    ("盲区", "查不到的池子；盲区的价由覆盖率决定。", r"盲区"),
    ("时间账", "与价格账并列的第二本账；断供记在这一本上。", r"时间账"),
    ("两端", "两侧共用的界面：k ≤ 2√c 是一侧的首断线、另一侧的角点解。", r"两端"),
    ("漂移", "连续、无阈值的变化；幂律描述它。", r"漂移"),
    ("跳变", "事件式变化：级联、恢复，用事件表描述。", r"跳变"),
    ("评价权", "判定什么算合格、谁有资格获得资源的裁决权。", r"评价权"),
    ("换算率", "两本账之间的折算比；改它，账就转手。", r"换算率"),
    ("可检测阈值", "信息够不够分辨两块：(p̃−q̃)² > 2(p̃+q̃)。", r"可检测"),
    ("可测性三档", "直接／间接／不可测，按三样（测量、仪器、可重复读数）齐全程度分。", r"可测性"),
    ("退避", "失败后按 2、4、8 秒翻倍重试；75% 的等待落在这三个值上。", r"退避"),
    ("满格", "两块均值拉到 ±1 后，跨块边的落差上限 2。", r"满格"),
    ("临界慢化", "逼近临界点时扰动衰减变慢；在本书里就是 λ₂ → 0。", r"临界慢化"),
    ("接线柱", "两侧接头的界面：κ* = 2c/(d ln2)。", r"接线柱"),
    ("三族分工", "边界由选择、容量、位置三样定；本书握容量族。", r"三族"),
    ("漂移／阈值／跳变", "变化的三种形态，各有各的数学对象与否证线。", r"跳变"),
]


def chapters() -> list[tuple[str, str]]:
    return [(os.path.basename(f), open(f, encoding="utf-8").read())
            for f in sorted(glob.glob(os.path.join(SRC, "ch*.md")))]


def locate(text: str, pat: str, ch_no: int) -> tuple[str, list[str]]:
    """返回（首现位置 "章.节"，该词出现过的节列表）。"""
    first = ""
    secs: list[str] = []
    cur = f"{ch_no}.0"
    for line in text.split("\n"):
        m = re.match(r"^## (\d+)\.(\d+)\s", line)
        if m:
            cur = f"{m.group(1)}.{m.group(2)}"
        if line.lstrip().startswith((">", "**【钩子】")):
            continue  # 题记／场景／钩子不算"首现"：钩子是给下一章的指路
        if re.search(pat, line):
            if not first:
                first = cur
            if cur not in secs:
                secs.append(cur)
    return first, secs


def main() -> int:
    chs = chapters()
    rows = []
    for term, definition, pat in TERMS:
        first, secs = "", []
        for name, text in chs:
            no = int(re.search(r"ch(\d+)", name).group(1))
            f, s = locate(text, pat, no)
            if f and not first:
                first = f
            secs += [x for x in s if x not in secs]
        if not first:
            print(f"! 未在正文找到：{term}")
        rows.append({"term": term, "definition": definition, "first": first,
                     "nsections": len(secs), "sections": "；".join(secs[:12])})

    if "--check" in sys.argv:
        for r in rows:
            print(f"{r['term']}\t{r['first']}\t{r['nsections']}")
        return 0

    os.makedirs(D, exist_ok=True)
    with open(os.path.join(D, "terms.csv"), "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["term", "definition", "first", "nsections", "sections"])
        w.writeheader()
        w.writerows(rows)

    # 一　词表
    gl = ["# 术语表", "",
          "> 两条入口。**一 词**：本书自造或改写过含义的词，每条一句定义 + 首现；"
          "**二 符号**：全局记号的短表，与各章「本章记号」框互为切片（冲突时以章内框为准）。",
          ">",
          "> 首现给的是**第一次被用到**的位置，不是被定义的位置；只写章号的，落在该章第一节之前（题记与记号框）。",
          "",
          "## 一　词", ""]
    def fmt(x: str) -> str:
        return x.replace(".0", "") if x.endswith(".0") else x

    for r in rows:
        gl.append(f"**{r['term']}**　{r['definition']}（首现 {fmt(r['first'])}；{r['nsections']} 节）")
        gl.append("")
    gl.append("## 二　符号")
    gl.append("")

    # 保留原符号表（从旧文件里取 | 记号 | 那一段）
    old = os.path.join(SRC, "back_glossary.md")
    if os.path.exists(old):
        t = open(old, encoding="utf-8").read()
        m = re.search(r"(\| 记号 \|.*\Z)", t, flags=re.S)
        if m:
            gl.append("| 记号 | 中文名 | 定义 | 出现 |")
            gl.append("|---|---|---|---|")
            gl.append(m.group(1).split("\n", 2)[2])
    open(os.path.join(SRC, "back_glossary.md"), "w", encoding="utf-8", newline="").write(
        "\r\n".join(gl) + "\r\n")

    # 二　主题索引
    ix = ["# 主题索引", "",
          "> 只收关键概念与地标；数字后的「N.M」是节号，回正文即可。"
          "表与图的索引见 39.2 与卷首表 R.3；词的定义见术语表。",
          "> 节号由 `analysis/derive_terms.py` 从正文现算——改节号后重跑这条命令，索引不会漂。"
          "每词最多列 12 处（首现必在其中）；全表见 `data/derived/terms.csv`。",
          ""]
    for r in rows:
        if r["sections"]:
            raw = [x for x in r["sections"].split("；")]
            keep = [x for x in raw if not x.endswith(".0")][:12] or raw[:1]
            secs = "；".join(fmt(x) for x in keep)
            ix.append(f"**{r['term'].split(' ')[0]}**　{secs}")
            ix.append("")
    open(os.path.join(SRC, "back_index.md"), "w", encoding="utf-8", newline="").write(
        "\r\n".join(ix) + "\r\n")

    print(f"词 {len(rows)} 条；索引 {sum(1 for r in rows if r['sections'])} 条")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
