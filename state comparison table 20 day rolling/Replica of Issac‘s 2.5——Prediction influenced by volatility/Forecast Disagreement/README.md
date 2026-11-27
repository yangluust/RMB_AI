# Forecast Disagreement

当前版本已采用季度time FE（观察季度固定效应）与horizon FE（预测期限固定效应）。先在同一天、同一目标的机构预测中计算原始标准差，再在分歧的基点尺度调整。

- by time：展示相同期限构成下的季度分歧。
- by state：展示相同季度构成下的期限×波动状态分歧，保留不同状态曲线的形状。

不加入机构或目标固定效应。样本、沿用预测、波动状态阈值和蓝色波动率曲线保持原口径。两张图、CSV和metadata已在原路径覆盖无FE主版本。fe字段是当前曲线；raw字段仅用于审计。

从项目根目录运行：

```bash
/usr/local/bin/python3.13 "Replica of Issac‘s 2.5——Prediction influenced by volatility/Forecast Disagreement/code/build_forecast_disagreement.py"
/usr/local/bin/python3.13 "Replica of Issac‘s 2.5——Prediction influenced by volatility/Forecast Disagreement/code/validate_forecast_disagreement.py"
```

规格：docs/build_forecast_disagreement.md。当前交接：项目docs/forecast_disagreement_fe_handoff.md。输出和实际数据字典：output/。旧无FE版本仅为内部历史快照：项目archive/disagreement_before_quarter_horizon_fe_20261008。

Accuracy Volatility Diagnostics为固定效应实施前原始误差构成的独立诊断，其旧图基准已指向快照。它不替代当前分歧曲线。
