# 分歧、准确性与波动率诊断

本模块解释两条季度相关性为何不同。它在相同预测、相同行和相同日期×目标单元上比较，并精确分解平方误差。本诊断保留原始分歧，用于固定效应实施前的误差分解。当前主图已由父模块改为季度＋期限固定效应；本诊断的旧图基准明确读取历史快照，不读取当前FE曲线作为原始分歧。输入、原准确性与所选历史基准均受保护。

阅读入口：output/diagnostic_report.html。原始机器结果为output/results.json、quarterly_diagnostics.csv和correlations.csv。研究定义见docs/specification.md，参数见config/diagnostics.json。逐行数据和单元数据是诊断分析输出，不是新的cleaned fact layer。

从已验证的当前项目根目录执行，按以下顺序构建：

1. /usr/local/bin/python3.13 "Replica of Issac‘s 2.5——Prediction influenced by volatility/Forecast Disagreement/Accuracy Volatility Diagnostics/code/run_diagnostics.py"
2. /usr/local/bin/python3.13 "Replica of Issac‘s 2.5——Prediction influenced by volatility/Forecast Disagreement/Accuracy Volatility Diagnostics/code/verify_diagnostics.py"
3. /usr/local/bin/python3.13 "Replica of Issac‘s 2.5——Prediction influenced by volatility/Forecast Disagreement/Accuracy Volatility Diagnostics/code/build_report.py"

build_report.py先核对结果身份，再生成可复用PNG/PDF图和含动态数字的Quarto源，最后渲染HTML。当前Python没有Jupyter内核；数字由外部Python预生成到QMD，Quarto只负责排版。未新增环境安装或依赖锁，不代表原始数据上游已完整重建。

构建后视觉核对HTML及两张图；code/inspect_report.mjs使用本机已有浏览器运行环境保存截图并检查图片、表格和横向溢出。report_metadata.json每次重建先把视觉状态设为pending。仅在实际看过新截图和图形后记录passed。

archive/exploratory_probe_20261008是本次先期探索，非权威结果。尤其不可从未统一目标覆盖的probe_lag_all_quarters.csv引用误差分解。复现或解释只使用output下正式结果。
