# -*- coding: utf-8 -*-
"""make_cover.py — 生成满版 A4 封面（系列统一浅色模板，与《粗码》同一版式）。

版式照《粗码》`assets/svg/cover.svg` 的骨架：
  顶部金线 → 系列署名行 → 大字书名（下压一道金线）→ 副题
  → 右侧刻度 + 四条被切断的横线（本书的“缝”） → 英文题名 → 作者 → 页脚。
  封面上不放公式、不放口号：系列封面只负责把书放在那里。

与《粗码》的差别只在一处母题：横线在 x=520 处断开，竖缝从断口穿过——
“切开之后，那道缝自己会怎样”。其余坐标、字号、颜色全部沿用系列。

输出：assets/svg/cover.svg（viewBox 1000×1414，px 尺寸，A4 满版）
用法：python analysis/make_cover.py
"""
import json
import os

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, "assets", "svg", "cover.svg")
B = json.load(open(os.path.join(HERE, "source", "book.json"), encoding="utf-8"))

PAPER, GOLD, INK, SUB, FAINT = "#f7f4ec", "#b8862f", "#1c1c1c", "#3a3a3a", "#8a8378"
W, H = 1000, 1414


def motif():
    """系列刻度（右）＋ 四条被切断的横线（下左）＋ 一道竖缝。"""
    o = []
    # 右：两组刻度，密的短、疏的长（与《粗码》同一组坐标）
    o.append('<g stroke="#d8cfbc" stroke-width="1.2" opacity="0.85">')
    for i in range(8):
        x = 700 + i * 24
        y2 = 620 if i % 2 == 0 else 600
        o.append(f'<line x1="{x}" y1="470" x2="{x}" y2="{y2}"/>')
    o.append('</g>')
    o.append('<g stroke="#c9bda3" stroke-width="1.2" opacity="0.9">')
    for i in range(4):
        x = 700 + i * 42
        o.append(f'<line x1="{x}" y1="740" x2="{x}" y2="820"/>')
    o.append('</g>')
    # 下左：四条横线，在 x=520 处断开（缝）
    for i, (y, xr) in enumerate(((640, 880), (664, 820), (688, 760), (712, 700))):
        o.append(f'<line x1="72" y1="{y}" x2="520" y2="{y}" stroke="#e2dac9" stroke-width="1"/>')
        o.append(f'<line x1="548" y1="{y}" x2="{xr}" y2="{y}" stroke="#e2dac9" stroke-width="1"/>')
    # 竖缝：从断口穿过，带一点弯
    o.append(f'<path d="M534,600 C528,650 540,700 532,760" fill="none" stroke="{GOLD}" stroke-width="2.2"/>')
    return o


def main():
    title = B.get("title", "裂图")
    sub = B.get("subtitle", "")
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">',
         '<style>text{font-family:"Times New Roman","SimSun",serif}</style>',
         f'<rect width="{W}" height="{H}" fill="{PAPER}"/>',
         f'<rect x="0" y="0" width="{W}" height="10" fill="{GOLD}"/>']
    # 系列署名行
    o.append(f'<text x="72" y="120" font-size="19" fill="#8a6d2f" letter-spacing="3">'
             f'有限系统的取舍　THE TRADEOFFS OF FINITE SYSTEMS</text>')
    # 书名（大字）＋ 金线 ＋ 副题
    o.append(f'<text x="72" y="360" font-size="150" font-weight="700" fill="{INK}" letter-spacing="10">{title}</text>')
    o.append(f'<line x1="76" y1="382" x2="600" y2="382" stroke="{GOLD}" stroke-width="2"/>')
    o.append(f'<text x="76" y="450" font-size="25" fill="{SUB}">{sub}</text>')
    # 母题
    o += motif()
    # 英文题名（两行：题名 / 副题）
    o.append(f'<text x="76" y="960" font-size="22" fill="#6b6255" letter-spacing="1">{B.get("title_en","")}</text>')
    o.append(f'<text x="76" y="1000" font-size="15" fill="{FAINT}">{B.get("subtitle_en","")}</text>')
    # 作者与页脚
    o.append(f'<text x="72" y="1150" font-size="30" fill="{INK}">{B.get("author","")}　著</text>')
    o.append(f'<text x="72" y="1370" font-size="16" fill="#8a6d2f">{B.get("date","")[:4]} · {B.get("license","")}</text>')
    o.append("</svg>")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w", encoding="utf-8", newline="\n").write("\n".join(o))
    print("wrote", OUT, os.path.getsize(OUT) // 1024, "KB")


if __name__ == "__main__":
    main()
