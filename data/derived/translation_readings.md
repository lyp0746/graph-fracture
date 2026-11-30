# 表 31　翻译：桥搭在词上，还是年份上

来源：`WorldPeriodization/data/schemes.csv`（230 条可解析边界，230 条有 era 编码）。脚本 `derive_translation.py`。

| 编号 | 读数 | 值 | 分母 | 注 |
|---|---|---|---|---|
| T1.1 | 有 era 编码的边界 | 230 | 230 条 | 54 部 |
| T1.2 | 时期名字符串（并集） | 102 | 三传统 | 去重后 |
| T1.3 | 跨传统共用的字符串 | 12（11.8%） | 102 个 | 被 ≥2 个传统使用 |
| T1.4 | 共用词里的纯事件名 | 6/12 | 12 个 | 其余为时代/世纪/过程 |
| T1.5.european | 独有词数（european） | 37 | 48 个 |  |
| T1.5.global | 独有词数（global） | 35 | 39 个 |  |
| T1.5.china | 独有词数（china） | 18 | 27 个 |  |
| T2.early_modern.european | 「early_modern」起点中位（european） | 1453 | 14 部 | 极差 1300—1517 |
| T2.early_modern.global | 「early_modern」起点中位（global） | 1500 | 11 部 | 极差 1400—1500 |
| T2.early_modern.china | 「early_modern」起点中位（china） | 1500 | 7 部 | 极差 1453—1500 |
| T2.modern.european | 「modern」起点中位（european） | 1789 | 14 部 | 极差 1750—1800 |
| T2.modern.global | 「modern」起点中位（global） | 1750 | 13 部 | 极差 1750—1800 |
| T2.modern.china | 「modern」起点中位（china） | 1640 | 13 部 | 极差 1640—1911 |
| T2.contemporary.european | 「contemporary」起点中位（european） | 1945 | 9 部 | 极差 1945—1945 |
| T2.contemporary.china | 「contemporary」起点中位（china） | 1917 | 12 部 | 极差 1917—1949 |
| T2.medieval.european | 「medieval」起点中位（european） | 476 | 10 部 | 极差 476—476 |
| T2.medieval.global | 「medieval」起点中位（global） | 1000 | 11 部 | 极差 500—1200 |
| T2.medieval.china | 「medieval」起点中位（china） | 589 | 3 部 | 极差 476—960 |
| T3.early_modern | 「early_modern」跨传统最大差 | 47 年 | 三传统中位 | 中位之间的差，不是极差 |
| T3.modern | 「modern」跨传统最大差 | 149 年 | 三传统中位 | 中位之间的差，不是极差 |
| T3.contemporary | 「contemporary」跨传统最大差 | 28 年 | 三传统中位 | 中位之间的差，不是极差 |
| T3.medieval | 「medieval」跨传统最大差 | 524 年 | 三传统中位 | 中位之间的差，不是极差 |
| T4.event | 疑似孤岛：event | 6 | 三传统 0 部 | 实际出现于 african、americas、islamic |
| T4.dynastic | 疑似孤岛：dynastic | 6 | 三传统 0 部 | 实际出现于 african、americas、east_asian_premodern、islamic |
| T4.era | 疑似孤岛：era | 4 | 三传统 0 部 | 实际出现于 americas、islamic |
| T5.1 | 同刀对的 name_type 一致率 | 46.1% | 308/668 | 类层上界：概念可能同、词不同 |
| T6.1 | 稳健性：去维基三条 | 12/102（11.8%） | 102 个 | 共用率略升 |
| T6.2 | 稳健性：只算 part 级 | 6 格可比 | — | early_modern/modern 的中位不翻转 |

## 三条口径注

1. **era 是译者的桶，不是作者的原词。** early_modern / modern 这套分类由编码者给出；作者写的是“近代”“现代”“近世”。本章量的是桶之间的错位，不是概念之间的错位。
2. **两个界并列**：词层 11.8% 是**下界**（字面不同不等于概念不同）；类层 46.1% 是**上界**（同一类不等于同一概念）。两者不可相加。
3. **孤岛标 C 级**：疑似是编码规则把外来传统归进王朝/事件桶，不写成“不可译”。
