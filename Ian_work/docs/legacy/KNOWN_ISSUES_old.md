# 已知问题与解释边界

更新日期：2026-10-25（香港时间）。项目已有分析和估计结果；本页区分已经落实的口径与仍未解决的问题。

## 当前需要保留的问题

1. **目录迁移后，部分旧代码仍用旧位置。** `Two-Part Process Validation/` 实际位于 `Baseline Regression/Two-Part Process Validation/`。但波动率分析的 Revision Frequency、Revision Size，以及两个新状态模块的代码或配置仍引用根目录旧路径；Two-Part 总运行器还把其上一级 `Baseline Regression/` 当成项目根目录。相关保存结果仍在，不能据此宣称这些入口当前可直接重跑。这是旧目录迁移问题，本次 baseline 扩样没有修复这些旧入口。
2. **外部审计目录当前不可用。** 旧交接引用的 `/Users/ianwang/Desktop/lumpy forecast in CNY:USD availability audit/` 在本次检查时不存在。`report/output/authorized_estimation_report.md` 是已保存的报告；目前不能从该外部路径重新生成或验证其完整来源链。
3. **上游篮子原始资料不完整。** 收到的 `new_pillar1724.xlsx` 是加工结果。缺少 memo 所述日内报价、部分中间表，以及权重、报价方向和时间戳说明。不能宣称已从完整原始资料复现篮子或 pillar。
4. **日期错位审计不等于找回原始报价。** [报价日期交接](docs/fd_quote_alignment_handoff.md)区分了篮子表漏行与中国非 fixing 日。后来的插值补的是模型预测水平，不是恢复真实市场报价。不能把跨区间的夜间因子改挂到单日。
5. **FD 使用了事后信息。** 当前日度主版本含训练期残差、28 条初始短段填补和 18 天插值，仍有一个缺口。来源及信息日期标签必须保留；不能称为实时 surprise（当时即可观测的意外变化）或已识别的政策冲击。
6. **运行环境和版本管理尚未完整锁定。** 根目录没有 `uv.lock` 或 Git 仓库。`runtime_manifest.json` 是 2026-10-03 快照，不代表所有后续运行；实际依赖版本以每次运行记录为准，部分与根目录声明不同。局部报告已有 Quarto 文件，不代表全项目具备统一构建环境。
7. **旧身份清单不能当作本次验证。** 保存的验证记录对应当时输入、代码与说明。已有记录披露 preset 清单与根 `AGENTS.md` 的身份不一致；本次文档修改也会使引用旧文档校验值的清单出现差异。2026-10-25 已重新估计并验证两组 baseline；旧运行身份仍保留，原始来源和无关分析不变。具体文档变化见[本次检查](docs/markdown_audit_20261017.md)。

## 已落实、仍需遵守的口径

- USD/CNY 是每美元对应的人民币数；数值上升表示人民币贬值。观察日、最后一次预测调整日、预测目标日是不同时间。
- FE（fixed effects，固定效应）中的观察季度不是目标日期。机构／季度／期限控制随具体规格而定，不能自动加上 target FE（预测目标固定效应）。
- 首次报告、重复同值事件和数值调整分别处理。旧 Baseline 与 Two-Part 保留各自已声明的修订定义，不能混用。
- Memo 的 DT／NT（白天／夜间篮子隐含成分）已进入 pillar；不能写成“模型没有篮子运动”。东京 08:30／17:30 对应北京／香港 07:30／16:30，但这不自动确定 Bloomberg close 的实际定价时点。
- Regime（制度方程分段）不是低／中／高波动状态。连续分段各自训练，即使方程标签重复，也不借用更早同名段。当前日期规则由 preset 配置记录，不因本次文档更新重新识别。
- 当前累计指标是净累计、每日绝对值累计、平均每日绝对值。每日绝对值累计不等于净累计的绝对值；平均值只除以完整区间的预期 fixing 天数。
- 当前净累计 FD 和平均每日绝对 FD 两组新基准回归已有保存结果。更早的两版 Baseline／Two-Part 仍保留其原输入身份，不会因主版本选择而自动变成新估计。
- 日频资料不能识别同日内先后顺序。现有回归解释为条件关联；非显著结果不能证明效应为零或两个系数相等。

2026-09-28 的 legacy 会议复盘只是历史起点。当前状态应按[文档索引](docs/README.md)进入对应模块，不再使用“未执行 Step 1”的全项目描述。

## 2026-10-25 当前结果与旧展示的边界

两组 baseline 已使用 h ≤ 252 和 basket 缺失日贡献记零重跑。该规则是缺失处理假设，不是恢复原始篮子报价；FD 和市场缺口处理不变。旧 baseline 字节保存在 archive/baseline_basket_zero_expansion_20261025/before/，当前保护规则登记于 config/baseline_basket_zero_expansion.json。

现有主 PPT、cleaned-forecast PPT 及年度 c 清洗后的预测回归未扩样。其历史数字仍属于原样本，不代表新 baseline；旧配置若直接指向被覆盖的 baseline 文件，需要明确选择保留的旧输入，不能改写旧身份记录。

`Baseline Regression 20261015ver net Z/code/verify_layout.py` 固定比较旧目录迁移时的规格和数值，不适合作为扩样后的验证入口。当前使用各家族独立 verifier 及 code/verify_size_analysis.py；旧迁移记录保留历史身份。
