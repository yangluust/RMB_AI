# CNY/USD 预测研究项目

2026-10-27：加入汇率波动率后的两项断点分析已重新执行并通过独立核验。原回归整体变化显著，但 c 相等检验未拒绝；直接曲线检验未选中显著断点。结果与限制以各模块当前报告为准。连续趋势及2/3/4/5点对照现已单独更新；滚动预测清洗与七组配对回归也已更新；年度清洗回归和PPT尚未更新。

2026-10-25 更新：两组 baseline 已按 h ≤ 252、basket 缺失日贡献记零重新估计并验证。
净累计组共同样本 232,178 条（修改 4,398 条）；平均每日绝对组共同样本 226,891 条（修改 4,391 条）。
当前详情见项目 `docs/baseline_basket_zero_expansion_handoff.md`。
现有 34 页主 PPT、10 页 cleaned-forecast PPT 和年度 c 清洗回归仍对应扩样前数据；本次没有重建它们，不能把其旧数字当作新 baseline。


更新日期：2026-10-25（香港时间）。本页描述当前目录；历史运行的数字以各自保存结果为准。

项目已完成数据视图、预测行为分析和多组回归，不再处于“仅建立资料起点”的阶段。
FD（Fixing Deviation，中间价相对模型预测的偏离）目前只有一个日度主版本、三个累计指标。
当前主演示文稿为 34 页。先读本页，再按任务查看[文档索引](docs/README.md)。

## 当前主要入口

| 要查看的内容 | 入口与状态 |
| --- | --- |
| Cleaned forecast：共同系数 c | [模块说明](<Cleaned forecast showing real belief/Consensus Coefficient c Estimation/README.md>)／[已验证回归结果](<Cleaned forecast showing real belief/Consensus Coefficient c Estimation/output/consensus_coefficient/RESULTS.md>)：共同 c 及[分年估计和年度差异检验](<Cleaned forecast showing real belief/Annual Heterogeneity test on Consensus Coefficient c/output/annual_consensus_coefficient/RESULTS.md>)已完成并独立复核；利差、美元指数、VIX 并列控制，不采用增长预期差。年度 c 清洗后的净 FD 回归另列；旧 Baseline 保留。 |
| 居中12自然月 c | [模块](<Consensus Coefficient c - Time Variation and Structural Breaks/Plotting 12-month Rolling c /README.md>)／[曲线与结果](<Consensus Coefficient c - Time Variation and Structural Breaks/Plotting 12-month Rolling c /RESULTS.md>)：前后各6个自然月、包含当日，只估计完整窗口；逐点95%区间和有效修改数已估计验证。滚动阶段本身不包含断点检验；原分年 c 不变。 |
| c 原始回归断点检验 | [模块](<Consensus Coefficient c - Time Variation and Structural Breaks/Structural Break Tests for c/README.md>)／[结果](<Consensus Coefficient c - Time Variation and Structural Breaks/Structural Break Tests for c/RESULTS.md>)：已完成并独立验证。整体关系变化显著；数量选择触及允许上限，c 的搜索校正检验未达5%显著。 |
| 滚动 c 清洗预测 | [模块](<Consensus Coefficient c - Time Variation and Structural Breaks/Cleaned forecasts by time-varing c/README.md>)／[结果](<Consensus Coefficient c - Time Variation and Structural Breaks/Cleaned forecasts by time-varing c/RESULTS.md>)：报告级、日度持有及双端可用修改量已构建验证；第一年不转换，无共同 c 补值，七组配对下游回归已另行更新。 |
| 滚动 c：七组回归 | [模块](<Consensus Coefficient c - Time Variation and Structural Breaks/Cleaned Forecast Regression using Rolling c/README.md>)／[结果](<Consensus Coefficient c - Time Variation and Structural Breaks/Cleaned Forecast Regression using Rolling c/RESULTS.md>)：Raw／Cleaned七组配对回归及方向重分类补充表已完成并独立验证；固定c条件下推断。 |
| 年度 c 清洗后的净 FD 回归 | [主表：固定原始方向](<Cleaned forecast showing real belief/Cleaned Forecast Regression using Year-Specific c/Main — Same Reports, Original Directions/RESULTS.html>)／[补充表：清洗后重新分组](<Cleaned forecast showing real belief/Cleaned Forecast Regression using Year-Specific c/Supplement — Reclassified by Cleaned Directions/RESULTS.html>)：四种幅度模型各自 Raw／Cleaned 对照已完成并验证；年度 c 固定条件下推断。 |
| 项目操作规则 | [AGENTS.md](AGENTS.md)；读取相关模块自己的说明后再操作。 |
| 当前数据与累计指标 | [唯一日度 FD 与三种累计指标](docs/fd_primary_consolidation_handoff.md)。三种指标是带符号净累计、每日绝对值累计、平均每日绝对值。 |
| 上一交易日 FD 回归（非累计） | [Previous-day baseline](<Baseline Regression previous-day (non-cunulative)/README.md>)／[结果](<Baseline Regression previous-day (non-cunulative)/RESULTS.md>)：七项模型已独立验证；三项信号统一取上一交易日，真实缺失剔除。 |
| 累计／单日固定共同样本对照 | [结果](<Cumulative vs Previous-day — Common Sample/RESULTS.html>)／[交接](<Cumulative vs Previous-day — Common Sample/docs/handoff.md>)：228,454条共同父样本、4,358次修改；两版各7项已重跑并独立验证。原有两版结果保留，三项信号仍同时沿用各自窗口。 |
| 净累计 FD 回归 | [Net baseline](<Baseline Regression 20261015ver net Z/README.md>)：三项概率模型、一项有符号幅度模型、三项绝对幅度模型已有保存结果。 |
| 平均每日绝对 FD 回归 | [Normalized absolute baseline](<Baseline Regression normalized absolute Z/README.md>)：七项模型已有保存结果；不额外加入区间长度控制变量。 |
| 较早的两版 FD 回归 | [Baseline Regression](<Baseline Regression/README.md>)：保留缺口版与训练期填补版，保留各自当时的输入，不能称为当前日度主版本的新估计。 |
| Two-Part 分析 | [两部分分析](<Baseline Regression/Two-Part Process Validation/README.md>)：修订分布、共同样本边际效应和两部分模型的保存结果。旧运行入口有目录迁移问题，见[已知问题](KNOWN_ISSUES.md)。 |
| 预测行为图与状态指标 | [文档索引的图表部分](docs/README.md#预测行为与图表)，区分波动率、20 日净 FD 和 20 日市场回报三类状态。 |
| 当前演示文稿 | [PowerPoint](output/presentations/fd_research_presentation.pptx)／[PDF](output/pdf/fd_research_presentation.pdf)，均为 34 页。主文件登记在 `report/config/presentation_master.json`。 |
| 本次文档检查 | [检查说明](docs/markdown_audit_20261017.md)与[逐文件清单](docs/markdown_inventory.md)。 |

以上“已有结果”表示文件及既有运行记录存在，不表示本次重跑了分析。

## 目录职责

| 目录或文件 | 用途 |
| --- | --- |
| `input/original/` | 不可变原始预测 CSV 和市场工作簿。 |
| `input/received/` | 收到的资料，包括已加工的篮子工作簿和会议原件。 |
| `reference/` | 论文、CPR memo、原版 notebooks 及版本登记。当前 Lumpy Forecasts 论文由 `reference/PAPER_VERSIONS.json` 选择。 |
| `cleaned/` | 从现有加工面板整理的规范事实快照和维度表；不是从缺失的篮子原始资料重新构建。见[层级说明](cleaned/README.md)。 |
| `Fixed Effects: institution, quarter and horizon/` | 固定效应分析视图；固定效应是用于控制机构、观察季度和预测期限差异的分类变量。 |
| `(preset)Cumulative Fixing Deviation between two adjustments/` | 日度 FD 主文件、三个累计指标、来源和区间构造。其 `appendix/` 保存退役版本。 |
| 各 `Baseline Regression…/` 目录 | 各自的规格、代码、配置、分析样本和估计结果；不是可互换的副本。两组累计基准采用 basket 缺失日贡献记零；新增 previous-day 非累计组严格剔除缺失。 |
| 三个 `Replica of Issac‘s 2.5…/` 目录 | 波动率、20 日净 FD、20 日市场回报下的预测行为图及验证记录。净 FD 目录名末尾保留一个空格。 |
| `report/` | 报告与演示文稿生成代码、配置和构建记录。见[报告目录说明](report/README.md)。 |
| `docs/` | 当前入口和按阶段保存的交接说明；历史交接不自动代表当前状态。 |
| `output/` | 跨模块报告、图集和主演示文稿；各分析模块也有自己的 `output/`。 |
| `archive/`、模块内 `appendix/` | 历史资料、冻结运行和修改前快照。 |
| `tests/` | 项目层合同检查；模块内另有测试。保存的通过记录不等于现在所有入口都可运行。 |
| `tmp/`、隐藏缓存目录 | 临时构建与预览文件，不是权威研究结果。 |
| `SOURCE_MANIFEST.csv` | 2026-09-28 的 123 份资料迁入清单，不是全项目最新结果清单。 |
| `pyproject.toml`、`runtime_manifest.json` | 依赖声明和历史运行环境快照；没有完整环境锁。 |

## 来源与边界

实际路径为 `/Users/ianwang/Desktop/lumpy forecast in CNY:USD`；Finder 显示 `CNY/USD`。
`lumpy forecast in CNY:USD legacy` 是只读历史项目，不作为当前代码或结果来源。
2026-09-28 已迁入的原始资料快照仍受保护；当时 123 份文件复制前后校验一致，这是历史复制记录。

`input/original/bloomberg/` 包含 114 个机构预测 CSV 和两个市场工作簿。
`input/received/cpr_memo/new_pillar1724.xlsx` 已含加工变量，不能称为上游原始篮子数据。
`reference/cpr_memo_source/` 的三个 notebooks 仅作历史定义证据，不是当前可直接执行的流程。

CPR memo 所述的完整 CFETS 日内篮子资料仍未补齐。缺少的来源包括 `CleanedCFETS`、
08:30／17:30 手工核查工作簿和部分分段 pillar 文件。当前结果不等于完整上游复现。
现有缺口、旧脚本路径和环境限制统一列在 [KNOWN_ISSUES.md](KNOWN_ISSUES.md)。
