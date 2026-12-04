# 历史规格：最初 30 条训练期残差填补

> 文档核对：2026-10-17。本页保留最初填补阶段的规则。页内“初始 R1 28 条留空”只适用于该历史版本；当前主版本后来已加入 28 条短段残差和 18 天插值。当前定义见 [primary_fd_specification.md](primary_fd_specification.md)。本页旧 `output/in_sample_filled/` 和 `archive/` 路径的实际文件现位于 `../appendix/retired_versions/` 对应位置；下文命令是历史记录，不是当前运行入口。

本版是对保留缺口版的独立补充。沿用 CPR memo 给出的 regime 日期、方程、
`next_fixing_date` 分段、30 条有效观测、252 fixing-day horizon，以及原始缺失和日历排除规则。
这不是重新用 adjusted R² 识别制度日期。CPR memo 见项目 `reference/20250513CPR_RA_Memo.pdf`，
§5.4–5.6（制度划分）、§6（每个 subperiod 内独立训练和预测）。训练期填补来自教授会议要求。

## 填补规则

1. 每个连续制度段独立处理。同名 R2/R3 再出现也不借用更早时段。
2. 段内有效观测至少为 30 条时，只用最初 30 条拟合一次带截距的 OLS（最小二乘回归）。
   用该次拟合得到这 30 条的 fitted value（拟合值），逐条计算“实际值 − 拟合值”。
   这些是 `in_sample_warmup`（训练期样本内残差），不是零填补或插值。
3. 从第 31 条开始，继续使用此前 30 条的滚动样本外残差，数值与修复后保留缺口版一致。
4. 不足 30 条的短段继续留空。当前初始 R1 只有 28 条有效观测，因此不拟合 R1；
   不缩短窗口，不借用其他段，不用另一种方程替代。
5. 原始资料缺失、日期错位、制度范围以外和无 canonical next fixing 的行不填。

有效观测由共享实现 `prepare_daily_transitions` 决定。DT、NT、Close、篮子和实际
下一 fixing 的当前排除规则完全沿用。不可用行不占训练窗口的观测数。

每条日度残差保存训练日期、段编号、方程、系数、R² 和 adjusted R²。
`residual_origin` 区分训练期填补和滚动预测；`residual_available_fixing_date`
表示计算该残差所需信息最早齐全的 fixing 日期。训练期前 29 条会用到段内后来的信息，
第 30 条仍是样本内拟合，但没有使用它之后的信息。本版用于事后分析，不能称为实时 surprise。

## 累计和样本

沿用共享累计函数：对上一 forecast reset 之后、当前观察日之前的 fixing 日求和，
即 `previous_reset < tau <= t-1`。即使在填补版，只要区间中还有不可用日度残差，
累计值仍缺失。不存在把未知残差设为零的操作。

累计字段使用独立名称 `Z_FD_market_residual_in_sample_filled_tm1_log` 和 `_bp`。
`market_residual_interval_in_sample_days_tm1` 记录区间中有几条来自训练期填补。
`market_residual_interval_uses_in_sample_tm1` 标记区间是否包含它们。
原来已经可用的累计值应完全保持一致；原来不可用的一部分会因训练期填补而变得可用。

完整面板的粒度和主键为 `date × company × target_id`。
日度表的粒度为一条可计算的 fixing 残差，主键为 `fixing_date`。
源行状态表是一条收到的 predictor row，主键为 `predictor_date`。
制度审计表是一条配置中的连续制度段，主键为 `regime_segment_id`。
这些均为派生分析输出，不写入原始资料或 canonical cleaned fact layer。
`revision_sample_h252.csv.gz` 的事件口径仍为打包面板的 `revision_event`，不是回归最终样本。

## 路径和运行

配置：`config/in_sample_filled_pipeline.json` 读取原来的 `config/strict_pipeline.json`，
避免复制制度日期和方程。运行 `python3 code/run_in_sample_filled_pipeline.py`。
新结果在 `output/in_sample_filled/`；保留缺口版 `data/`、`output/strict_*` 以及已有回归不覆盖。

运行记录保存有效配置、输入和共享代码 hashes、实际环境、文件保护校验、
独立数值验证和实际数据生成的 codebook。当前环境没有锁文件，实际 Python 版本与项目声明不同，
按实际运行记录报告。本次没有安装依赖或变更环境。

## 验证要求

- 小样本检查：已知系数和非零样本内残差；同名制度段独立拟合；不足 30 条仍缺失；
  恰好 30 条可以填补；源缺失不填；第 31 条以后与保留缺口版一致；未来信息标签正确。
- 实际数据检查：每个训练期窗口均属当前段；用独立正规方程重新核对训练期拟合；
  带截距 OLS 的训练残差和及其与解释变量的乘积接近零。
- 与保存的修复后 strict 日度和累计结果核对共同日期/观测值。
- 对所有不同 reset 区间直接逐日求和，核对累计数值、缺失和训练期填补计数。
- 原始输入、保留缺口输出、历史回归及其他受保护文件 hashes 不变。

Baseline、interaction 和 Two-Part 已按两版数据分别重跑。当前结果参见项目根目录
`docs/baseline_fd_version_rerun_handoff.md`、`docs/two_part_fd_version_rerun_handoff.md`。
两版 FD 描述分布也已单独生成，入口为 `code/run_zfd_distribution_versions.py`。
最新模块状态见项目根 `docs/z_freshness_sync_handoff.md`。

本次只同步进度文字，不改变上述填补规则。填补运行时的原规格保存在
`archive/preset_freshness_before_update/docs/in_sample_filled_specification.md`；
现有 diagnostics.json 的 specification_hash 和全部数据保持不变。
当前 SOURCE_MANIFEST 总清单覆盖本说明；填补运行清单固定引用其执行时规格。
