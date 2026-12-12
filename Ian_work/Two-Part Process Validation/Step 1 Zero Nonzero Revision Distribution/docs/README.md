# Step 1：修订分布核查

文档核对：2026-10-17。此步骤核查首次报告、同值更新和数值修订，不估计回归。
历史共享重跑结果在本步骤 `output/fd_version_reruns/`；最初 `output/` 根部结果也保留。
HTML 报告、样本和环境记录属于对应运行，不能把两个位置混为同一次执行。

模块现位于 `Baseline Regression/Two-Part Process Validation/`。
Step 1 的入口文件是 `analyze_step1.py`；实际处理代码在 `code/`。
总运行器和后续步骤仍有按旧目录深度推导项目根路径的问题。
目前不提供可直接重跑的承诺，见项目 [KNOWN_ISSUES.md](../../../../KNOWN_ISSUES.md)。

`--skip-render` 只跳过报告渲染，不能修复路径或补齐来源。
任何获准的新运行都应保存其输入身份、参数、环境和核对记录，保留原始资料与历史结果。
