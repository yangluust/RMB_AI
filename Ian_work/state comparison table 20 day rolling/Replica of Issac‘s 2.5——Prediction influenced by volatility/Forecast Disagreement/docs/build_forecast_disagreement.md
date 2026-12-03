# Forecast Disagreement：季度与期限固定效应

这是2026-10-08用户批准的当前规格，覆盖此前无固定效应的主版本。此前的原始分歧实现、图、结果和执行身份保存于项目archive/disagreement_before_quarter_horizon_fe_20261008。原始输入未改变。

## 输入、样本与单元定义

输入仍为活跃Consensus Alignment面板和其metadata。使用2016Q1–2021Q4风险集、剩余期限不超过252个定盘交易日、可观察的沿用机构预测。不要求数值修订，也不要求目标实际值已覆盖。首次报告没有沿用预测时不补值；观察日波动率缺失的日期按原规则排除。

一条原始分析记录是date × company × target_id，主键唯一。一个分歧单元是date × target_id。单元内所有机构具有同一观察日、目标、期限和波动状态；至少两家机构。原始分歧D为沿用预测自然对数的样本标准差（分母N−1）乘10,000，单位为对数基点bp。它在固定效应调整前计算。不得先对机构预测去机构均值。

季度q由当前观察日date确定。期限组h沿用horizon_month_21d = ceil(horizon_fixing_days / 21)，不是自然月，也不是target FE。波动状态s沿用可用不同观察日期的滞后20日市场收益率标准差分位数：low <= q25、high > q75，其余mid。阈值、人群、原始分歧及季度蓝色波动率序列都保持原有口径。

这些是研究者派生分析输出，不新增或重构cleaned fact layer。

## by time：季度图

在原始date × target单元上估计：

D = 常数 + 季度效应(q) + 期限效应(h) + 残差。

每个单元权重为1。季度是要展示的类别，期限是要调整的类别。以全体保留单元的期限占比作为共同权重，对每个季度计算模型预测均值。这样保留季度变化，同时消除季度间期限构成差别。

展示值为常数 + 该季度效应 + 共同期限权重下的期限效应平均值。不能把季度效应扣掉，再把残差按季度平均作为曲线。季度波动率仍是原有不同观察日期的等权均值，不做固定效应调整。

## by state：期限×波动状态曲线

在同一批原始单元上估计：

D = 常数 + 季度效应(q) + 期限×波动状态效应(h,s) + 残差。

联合类别(h,s)等价于保留期限主效应、波动状态主效应及其交互项。它允许三条状态曲线具有不同形状；不强制三条曲线平行。季度是要调整的类别，联合类别(h,s)是要展示的类别。

以同一批保留单元的季度占比作为共同季度权重，生成每个(h,s)的预测均值。全模型不含机构FE或目标FE。两类图分别估计；它们共享样本、原始D与固定效应标准化实现，不声称两个不同展示模型共享同一组系数。

## 估计与解释

共享实现code/fe_standardization.py使用含常数与省略参考类别的分类变量最小二乘。检验满秩、与独立正规方程拟合值的一致性和残差正交性。独立保存验证还用scipy QR求解器和按类别聚合后以单元数加权的模型作对照。

调整始终在原始分歧的bp尺度。调整后不再开根号、不截断、不取绝对值。若调整均值为负，保留并记录，这属于线性标准化水平，不应解释为原始标准差为负。当前图是描述性点估计，不新增标准误、显著性或因果结论。

部分季度×期限×状态没有观测，尤其最短期限较稀疏。共同权重下的完整展示依赖模型的可加季度效应；不补造原始单元。output/forecast_disagreement_support_h252.csv记录包括零支持组合的完整支持表；最短期限仍用空心点表示。

## 结果与主外键

- forecast_disagreement_cells_h252.csv：原始分歧与显示类别；主键date/target_id。
- forecast_disagreement_across_quarters_h252.csv：主键quarter。forecast_disagreement_fe_bp为当前曲线；raw字段仅为审计原始均值。
- forecast_disagreement_by_horizon_volatility_h252.csv：主键horizon_month_21d/volatility_state_tminus1。fe字段为当前三条曲线；raw字段仅为审计。
- forecast_disagreement_*_coefficients_h252.csv：主键term，各图模型独立保存。
- forecast_disagreement_*_model_cells_h252.csv：主键date/target_id；与原始分歧单元一一对应，保留拟合值和残差。
- forecast_disagreement_*_standardization_weights_h252.csv：主键factor/level，保存共同权重。
- 实际数据codebook保存定义、单位、类型、缺失、唯一值与统计量。
- forecast_disagreement_metadata.json保存有效配置、输入/代码/规格/结果身份、实际环境、样本、模型与检查。SOURCE_MANIFEST.csv是当前模块清单。

当前机器结果以fe字段为准。此前Accuracy Volatility Diagnostics仍解释原始口径的分歧/误差会计分解；其修改前基准明确读取快照，不能把原始0.68类相关性误标为当前FE季度图。

## 执行与核对

在项目根目录运行现有build_forecast_disagreement.py；--config可明确指定配置。然后运行code/validate_forecast_disagreement.py。构建后查看两张PNG与PDF，并记录实际视觉核对。

原始输入、其他四项事实、Baseline、Two-Part、FD受保护。此次授权覆盖Disagreement当前结果与相关说明、六页图集中的新图。当前环境如无Git或依赖锁，记录事实，不伪称已建立。此修改不改变机构级原始预测、样本定义或上游数据构造。

output/fe_change_audit/protection_before.json保留修改前保护身份，不改写为新的基准。两份相关清单仅更新项目AGENTS与会议说明的校验值；原清单保存在manifest_snapshots，变更逐行列于authorized_manifest_updates.json。code/protection_audit.py只允许列明的说明文档记录变化，所有其他清单行与科学资产仍必须匹配原身份。若再次修改这些说明，先运行code/sync_document_inventories.py，再重建或验证。
