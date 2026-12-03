# FD20 state replication

已实际构建五项预测行为、12 张图。Low/Mid/High 是有符号指标的 q25/q75 分组。

FD 使用插值＋28 观测短段填补版本。存在事后信息；它是回顾性 state 指标。

各模块继承原结果定义、权重和固定效应。只保留 state 完整的日期；与原波动率图的样本可能不同。

| 模块 | 实际估计行数 | 日期数 |
|---|---:|---:|
| Revision Frequency | 243,696 | 1,176 |
| Revision Size | 4,551 | 773 |
| Forecast Accuracy | 227,037 | 1,153 |
| Forecast Disagreement | 243,696 | 1,176 |
| Consensus Alignment | 243,696 | 1,176 |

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

