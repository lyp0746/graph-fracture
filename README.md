# 裂图 · Graph Fracture

**切开之后，那道缝自己会怎样**
*What the Seam Does After the Cut*

> **系列**：《有限系统的取舍》双子篇之一（《粗码》／《裂图》），与《粗码》**互为背景**——两本独立成书，可各自先读；不是续集，不是上下篇。
> **DOI**：[10.5281/zenodo.24681386](https://doi.org/10.5281/zenodo.24681386)（概念 DOI [10.5281/zenodo.24681385](https://doi.org/10.5281/zenodo.24681385)）
> **当前版本**：**2026-11-30**
> **2026-12-19 本地修订**：正文补读法／回指／记号边界（见 `versions/CHANGELOG.md`）；本仓 GitHub Release 重建为 `2026-12-19`；Zenodo 未发。
——**8 部分 39 章**；正文 **261,758 汉字**；**45 图／46 张底稿表（0—45）＋61 张印张表（46—106）**；印刷版 **728 页**（A4）、电子阅读版 **1,031 页**（B5）；EPUB／网页版／Markdown 齐备。
> **许可**：CC BY 4.0 ｜ **下载**：见 [Releases](../../releases)，先看 `graph-fracture-print.pdf`（印刷版）。
> **可视化阅读台**：`graph-fracture-reader.html`（三档阅读＋章末审问卡＋公式推演）与 `graph-fracture-explorer.html`（章际引用／附录台账／图件账），均为离线单文件。

---

## English summary

**What it is.** A falsifiable book about what happens to a graph *after* it is cut. Its twin volume, *Coarse Codes*, asks how finely a code can cut; this book asks what the seam does on its own — how it loads, breaks, reroutes, and is audited.

**The axiom.** Every complex system keeps two ledgers: **Vol**, what actually happened, and **Cap**, what can be counted and checked. Their difference Δ does not vanish; it changes exit — dark flow, delay, fracture, or absorption by someone else. Divide the two and you get the seam load:

```
L = Vol / Cap
```

**The boundaries.** Three lines, none asserted, all recomputable:

```
L = 1                 average line
k ≤ 2√c               first-break line (peak load);  K_island ≈ k / (2√c)
n / P                 audit coverage line
```

**The meeting point with the twin.** The continuous side's interior solution meets this book's corner solution only under the quantified rate–distortion version:

```
κ* = 2c / (d ln2)     (c = 25, d = 1/12  →  κ* = 866)
```

Below κ* the coarse interior solution rules and the seam has spare capacity; above it the ceiling bites and the system falls to the corner — not a smooth transition, but K_island islands.

**What it does not claim.** No new first principle, no population parameters, no prediction of dates, no policy prescription. Every number is graded A (official/reproducible) / B (stable public estimate) / C (sparse, constructed, speculative); conclusion strength never exceeds evidence strength. Every chapter ends with what would refute it; Appendix F collects the refutation lines, Appendix D the errata and retractions.

**Read it in five minutes.** Ch. 1 (two ledgers, five people), Ch. 3 (the ratio L), Ch. 18 (spectrum: one flat line, one steep), Ch. 26 (sampling has no threshold), Ch. 38 (the meeting point), Ch. 39 (where the book stops).

---

## 一、这本书在讲什么 ｜ What this book is about

复杂系统的账天生两本：一本记实际发生的往来（Vol），一本记能被计入、能核对的部分（Cap）。差 Δ 不会消失，只会换出口。把差换成比值 L = Vol / Cap，系统就能比较；把比值换成边界，就能问“它还撑得住吗”。

> **不是“图会不会断”，而是“断在哪条边、代价落在谁账上、还接不接得回去”。**

八部分沿一根层轴展开：舞台（两本账与一个比值）→ 个人（切、记、忘、出手、分身）→ 过缝的价（中断、迁移、囚禁、补丁落点）→ 群体（共账、转移、跨格、谁付账、维护）→ 演化（谱、窗口、两块性、级联、重连）→ 社会（暗流、抽样、巡审、池子、证据、可测）→ 文明（断代、模板、分辨率、词、边缘、多值）→ 边界（缺的三处、会师、停在哪）。

四层不是阶梯，是一张有环的图：上行送参数，下行换可行集；第五部分不是第五层，是四层共用的运动方程。

---

## 二、读数 ｜ By the numbers

| 项 | 值 |
|---|---|
| 章 | 39（8 部分；1—39 无空缺） |
| 正文 | 261,758 汉字 |
| 图 / 表 | 45 图；底稿表 0—45（46 张）＋印张表 46—106（61 张，逐张有题注） |
| 印刷版 / 阅读版 | A4 728 页 / B5 1,031 页 |
| EPUB / Markdown | 113 条目 / 61 件 |
| 承重读数 | 68 会话、30,694 次调用、$367.65；133 个真实网络；252 条断代边界；18 对语言版本；12 万条词条两年对照 |
| 否证线 | 每章末尾列，附录 F 收总表；附录 D 记 18 份勘误、5 条撤回 |

---

## 三、怎么读 ｜ How to read

- **故事轨**：第 1、9、13、18、24、31、37、39 章的场景。
- **证据轨**：第 2、3、18、26、38 章，各章表与图，以及每个 `datasrc` 注。
- **三条路线**：诊断线（1→3→13→16→24→27→38）、推导线（2→3→18→38→37）、账本线（9→10→11→12→24→30→39）。
- 详见卷首《怎么读这本书》与书末《阅读指南》。

---

## 四、可视化阅读台 ｜ Reading console

两个文件都是**离线单文件**，断网可开：

| 文件 | 用途 |
|---|---|
| `graph-fracture-reader.html` | 三档阅读（骨架／阅读／全展）＋ 39 张章末审问卡＋**∑ 公式推演** |
| `graph-fracture-explorer.html` | 章际引用 3D 螺旋、部×部柱阵、附录台账、图件账＋**∑ 公式推演** |

公式推演三张卡：`L = Vol / Cap`、`k ≤ 2√c`（带 K–k 曲线）、`κ* = 2c/(d ln2)`（内点／角点判定）。

---

## 五、仓库地图 ｜ Repository map

| 路径 | 内容 |
|---|---|
| `source/` | **唯一正文来源**：`book.json`、`parts.json`、`ch01–ch39.html`、卷首／附录／后置页、图 `fig*.svg` |
| `data/derived/` | 61 个 CSV 与同名 `*_readings.md`（人读版）；原始数据登记在 `data/MANIFEST.tsv` |
| `analysis/` | `derive_*.py`（每张表的来源）、审计、协议、推导、事实册、交接 |
| `assets/` | `css/`、`svg/`、`charts/`（PNG）、阅读页与结构地图 |
| `interactive/` | 结构地图与阅读页的生成物（与 `assets/` 同源） |
| `scripts/` | `build.sh`、`validate.sh`、`selfcheck.sh`、`release.sh`、`build_release.py` |
| `docs/` | `TERMS.md`、`DATA-GAPS.md`、`REQUESTS.md`、`RELEASE-NOTES.md` |
| `MASTER.md` | 一页看全书：状态、结构、读数、边界、未决 |
| `output/`·`release/` | 构建产物与投递包（不入版本；见 Releases） |

---

## 六、常用命令 ｜ Commands

```bash
PY="/mnt/d/0_Code/Iris Series/.venv/Scripts/python.exe"

"$PY" analysis/audit_midterm.py      # 禁词 / 图链 / XML / 引用 / 表号 / 字数
bash scripts/validate.sh             # CSV / 哈希 / 图 XML / 表号 / 章数
bash scripts/build.sh                # 印刷版 → 电子版 → EPUB → Markdown
bash scripts/release.sh              # release/：PDF/EPUB/HTML/MD/可视化 + MANIFEST + SHA256SUMS
```

---

## 七、边界与纪律 ｜ Boundaries and discipline

- **结论强度 ≤ 证据强度**：A 官方可复现／B 稳定公开估计／C 稀疏·构造·思辨；C 级一律写成条件句。
- **位置算得出来，时刻算不出来**：本书给受力判据与断裂位置，不预测哪一年断。
- **生物与生态案例是同构检验，不是隐喻装饰**：每条带一个可算量与一条否证线。
- **2025—2026 的产业事件**：核到公开原始记录之前一律 C 级，只作注记。
- **本书也是粗码**：第 39 章把这本书自己放上桌，列五种零、十八份勘误与 232 条事实自审。

---

## 八、引用 ｜ Cite

> 李毅芃（2026）.《裂图：切开之后，那道缝自己会怎样》. GitHub.
> Li Yipeng (2026). *Graph Fracture: What the Seam Does After the Cut*. GitHub.

DOI：[10.5281/zenodo.24681386](https://doi.org/10.5281/zenodo.24681386)（概念 DOI [10.5281/zenodo.24681385](https://doi.org/10.5281/zenodo.24681385)）。若引用某次具体修订，请附 tag（例如 `2026-11-30`）。

**许可**：正文与图件 CC BY 4.0；代码 MIT（见 `LICENSE`、`LICENSE-MIT`）。
