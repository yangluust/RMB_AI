# Forecast Accuracy

本文件夹按会议约 29:11 的理解重建两组图：

1. 对每个 `institution × quarter × horizon` 单元先计算
   `MSE = mean(error^2)`，再计算 `raw RMSE = sqrt(MSE)`；
2. 以这些 raw RMSE 为因变量做加权 fixed-effects 回归；
3. 使用回归拟合值作为 `FE-adjusted RMSE`，不再对拟合值开平方。

因此，本版本和之前的 raw-only 版本不同：最终主图显示的是 **FE-adjusted RMSE**，而不是 raw RMSE。负的 adjusted RMSE 会原样保留并标记；不会裁剪为零。它表示线性 FE 模型在 RMSE 尺度上的拟合值，不代表原始 RMSE 为负。

- 季度图：控制 institution 和 horizon FE，展示 quarter 的 FE-adjusted RMSE；蓝线是 observation-date 的滞后 20 日波动率。
- Horizon 图：控制 institution 和 observation quarter FE，展示 horizon × volatility state 的 FE-adjusted RMSE。
- 两个回归都按底层 institution-target-date 观测数加权。
- 时间 FE 使用 observation date 的 calendar quarter；没有加入 target FE 或月度 time FE。

这是会议录音形成的研究规格理解，不是 Isaac 原始程序的确证。会议没有明确披露聚合单元、权重和 FE 后标准化方式，因此本实现将这些选择记录在 `config/forecast_accuracy.json` 和运行元数据中。

运行：

```bash
python3 "Replica of Issac‘s 2.5——Prediction influenced by volatility/Forecast Accuracy/code/build_forecast_accuracy.py"
```
