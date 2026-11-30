# assets/

**本仓不另存图。** 理由：派生件只存一处（`AGENTS.md` §11）。

- 图（41 张 SVG）在 `source/fig*.svg`，与正文同目录，正文用相对路径 `![图 x.y](figxy_1.svg)` 引用；
- 图的生成脚本在 `analysis/make_fig_*.py`（按部分：`part3/part4/p3/p4/p6/p7`），重跑后直接写回 `source/`；
- 样式（若将来需要 HTML/PDF）请新建 `assets/css/`，**不要**把 SVG 复制到这里——复制一份就会有两份图，改一张就漂一次。

对照姊妹篇（`resolution-grain/`）：那一本的 `assets/{css,svg,charts}` 服务于 HTML→PDF 流水线；本仓的流水线是 Markdown→合册（`build_markdown.py`），不需要这一步。
