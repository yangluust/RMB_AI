# 当前 FD：唯一每日 primary 与三种累计指标

每日 primary：**1,250 天有效，1 天缺失**。包含 28 条短段残差填补与 18 条插值。

[每日数据](../output/daily_fd_primary.csv)

| 累计指标 | 有效记录 | 定义 |
|---|---:|---|
| [net](output/net/cumulative_fd_panel.csv.gz) | 238,869 | 每日有符号 FD 求和，允许正负抵消 |
| [daily_absolute](output/daily_absolute/cumulative_fd_panel.csv.gz) | 238,869 | 每日先取绝对值，再求和 |
| [daily_absolute_intensity](output/daily_absolute_intensity/cumulative_fd_panel.csv.gz) | 233,481 | Daily Absolute / 区间预期定盘天数；零长度或累计缺失时仍缺失 |

三个表都包含同样的机构—目标—观察日记录，包括未调整预测的记录。以上可用数量不是回归样本量。

日度模型和既有回归没有重新估计。旧版本位于 ../appendix/retired_versions/，属于历史附录。

构建：`python ../code/build_primary_fd.py`；独立核对：`python ../code/verify_primary_fd.py`。
