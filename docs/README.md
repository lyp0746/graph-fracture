# docs 说明

本仓的规范文档都在 `analysis/`（历史原因：先有 analysis，后有 docs 约定）。这里只做一张索引，不搬文件——搬会打断正文与交接单里的相对路径。

| 要找什么 | 去哪 |
|---|---|
| 术语与符号（给读者的一页纸） | `docs/TERMS.md` |
| 骨架（八部分 39 章） | `analysis/SKELETON-v3.md` |
| 公理到定理 | `analysis/DERIVATION.md` |
| 事实册（232 条，带级与否证线） | `analysis/FACTS.md` |
| 预注册协议（7 份） | `analysis/PROTOCOL-*.md` |
| 逐章交接与封签 | `analysis/HANDOFF-PART3.md` |
| 总账索引 | `analysis/INDEX-BOOK.md` |
| 审计报告 | `analysis/AUDIT.md` |
| 总册（对外） | `MASTER.md`（仓根） |
| 版本流水 | `versions/CHANGELOG.md` |
| 校对清单 | `校对清单.md`（仓根） |

约定：新写的规范进 `analysis/`，文件名全大写（`SKELETON`、`FACTS`、`AUDIT-*`）；一次性脚本进 `analysis/`，可重跑；构建包装在 `scripts/`。
