# Trend20 state replication

2026-10-16：共识对齐季度图仅显示 gap 系数与95%置信区间；蓝色指标线、右轴和相关系数标注已移除。期限/state图保持原样。系数未重估。
已实际构建五项预测行为、12 张图。独立数值验证和六页 PDF 逐页目视检查均已通过。

[打开六页 PDF 图集](output/pdf/state_chartbook.pdf) · [打开图表浏览页](output/index.html)Low/Mid/High 是有符号指标的 q25/q75 分组。

Trend20 = log(P[t-1]) - log(P[t-21])；正值表示 USD/CNY 上升，即人民币贬值。

各模块继承原结果定义、权重和固定效应。只保留 state 完整的日期；与原波动率图的样本可能不同。

| 模块 | 实际估计行数 | 日期数 |
|---|---:|---:|
| Revision Frequency | 302,201 | 1,441 |
| Revision Size | 5,731 | 968 |
| Forecast Accuracy | 285,664 | 1,418 |
| Forecast Disagreement | 302,201 | 1,441 |
| Consensus Alignment | 302,201 | 1,441 |

图表目录：

## Revision Frequency

![revision_frequency_across_quarters_h252](Revision Frequency/output/revision_frequency_across_quarters_h252.png)

![revision_frequency_by_horizon_state_h252](Revision Frequency/output/revision_frequency_by_horizon_state_h252.png)


## Revision Size

![revision_size_across_quarters_h252](Revision Size/output/revision_size_across_quarters_h252.png)

![revision_size_by_horizon_state_h252](Revision Size/output/revision_size_by_horizon_state_h252.png)


## Forecast Accuracy

![forecast_accuracy_across_quarters_h252](Forecast Accuracy/output/forecast_accuracy_across_quarters_h252.png)

![forecast_accuracy_by_horizon_state_h252](Forecast Accuracy/output/forecast_accuracy_by_horizon_state_h252.png)


## Forecast Disagreement

![forecast_disagreement_across_quarters_h252](Forecast Disagreement/output/forecast_disagreement_across_quarters_h252.png)

![forecast_disagreement_by_horizon_state_h252](Forecast Disagreement/output/forecast_disagreement_by_horizon_state_h252.png)


## Consensus Alignment

![consensus_downward_effect_across_quarters_h252](Consensus Alignment/output/consensus_downward_effect_across_quarters_h252.png)

![consensus_downward_effect_by_horizon_state_h252](Consensus Alignment/output/consensus_downward_effect_by_horizon_state_h252.png)

![consensus_upward_effect_across_quarters_h252](Consensus Alignment/output/consensus_upward_effect_across_quarters_h252.png)

![consensus_upward_effect_by_horizon_state_h252](Consensus Alignment/output/consensus_upward_effect_by_horizon_state_h252.png)

