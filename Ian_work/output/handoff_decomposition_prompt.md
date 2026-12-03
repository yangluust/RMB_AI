> **CORRECTION (2026-11-20):** The original Section 2/3 decomposition is superseded. A−T is divided by **active rows**, not revisions; the revision-cell panel is ~75.8% empty. See `Ask Gemini/decomposition_20261120/01_CORRECTION_AFTER_GEMINI.md` for the verified correction and revised plan.

# Handoff: aggregate A−T vs conditional individual probability

## Part A — 具体怎么执行

### 0. 先固定两个事实

- **Aggregate A−T**：slices 的 extensive finding，在负向 deviation 侧强；定义为
  \[
  A-T_t=\frac{\#Against_t-\#Trust_t}{\#Revisions_t}.
  \]
- **M2/M3**：individual Du/Dd LPM，控制 age/Lbin + controls + FE 后很弱；M2 只剩 Du Z−，M3 全 null。
- **Age**：Lbin 是核心 state variable；M4 显示 age profile 很强。

### 1. 定位并复现 aggregate A−T

先不要重建。找到你已经跑出强结果的 slices replication 代码/输出，记录：

- 精确样本：日期范围、forecaster/target 限制、是否 conditional on revisions；
- 回归：\(A-T_t\) 对 lagged CPR deviation、controls、FE；
- N、dates、系数、t、R²；
- Against/Trust 的 sign convention；
- 权重：按 revision count 还是等权。

输出 `aggregate_at.csv`：date, CPR_lag, A_T, revisions, controls, FE。

### 2. 构造 date × Lbin 的 age-cell panel

对每个 date \(t\) 和 Lbin \(b\)：

- \(R_{bt}\)：该 cell 的修订数；
- \(U_{bt},D_{bt}\)：上调/下调数；
- \(d_{bt}=(U_{bt}-D_{bt})/R_{bt}\)：cell 内净方向份额；
- \(s_{bt}=R_{bt}/R_t\)：该 age bin 在修订样本中的权重。

合并 lagged CPR、controls、FE。输出 `age_cell_panel.csv.gz`。

关键：这个面板必须和 aggregate A−T 用**同一批 revisions、同一日期、同一 CPR lag**。

### 3. 估 within-age direction response

对每个 age bin，或 pooled with Lbin×CPR：

\[
d_{bt}=\alpha_b+\beta_b CPR_{t-1}+X_{bt}'\gamma+FE+\varepsilon_{bt}.
\]

- 权重：\(R_{bt}\)（因为 aggregate A−T 是按 revision count 加权）；
- 得到 \(\beta_b\)：同一个 age bin 内部，CPR 对方向份额的效应。

### 4. 估 age composition response

\[
s_{bt}=\alpha_b+\delta_b CPR_{t-1}+X_{bt}'\gamma+FE+\varepsilon_{bt}.
\]

- 份额之和为 1；可用 baseline-category OLS、log-ratio，或 multinomial logit；
- 得到 \(\delta_b\)：CPR 是否改变“哪个 age bin 进入修订样本”。

### 5. 分解

用样本均值 \(\bar s_b,\bar d_b\)：

\[
\beta^{actual}\approx \sum_b \bar s_b\beta_b+\sum_b \bar d_b\delta_b.
\]

- 第一项：**within-age direction**；
- 第二项：**age composition**；
- 报告各自占比 + bootstrap CI（按 date 重抽样）。

两个 counterfactual 互相验证：

1. **固定 age 构成**：
   \[
   A-T_t^{fixed}=\sum_b \bar s_b d_{bt}.
   \]
   对 CPR 回归，得到 \(\beta^{within}\)；composition share \(=1-\beta^{within}/\beta^{actual}\)。

2. **固定方向份额**：
   \[
   A-T_t^{comp}=\sum_b s_{bt}\bar d_b.
   \]
   对 CPR 回归，得到 \(\beta^{comp}\)。

如果固定 age 后 A−T 的 CPR 系数大幅衰减，就说明 aggregate extensive effect 主要来自 composition。

### 6. Individual bridge：conditional on D=1

M2/M3 现在是 **unconditional Du/Dd**；A−T 是 **conditional on revisions**。要加两个 bridge：

1. **Any-revision**：
   \[
   D_{it}=\alpha+\beta CPR_{t-1}+X_{it}'\gamma+FE+\varepsilon_{it},
   \]
   加/不加 Lbin。

2. **Direction conditional on D=1**：
   \[
   U_{it}=\alpha+\beta CPR_{t-1}+X_{it}'\gamma+FE+\varepsilon_{it},
   \quad D_{it}=1,
   \]
   其中 \(U=1\) 上调、0 下调；加/不加 Lbin。

比较：

- any-revision 的 \(\beta\) 是否被 Lbin 吸收 → “谁修订” channel；
- conditional direction 的 \(\beta\) 是否被 Lbin 吸收 → “修订后往哪走” channel；
- 两者与 A−T decomposition 的 within/composition 对齐。

### 7. Robustness

- Age bins vs age FE vs continuous L；
- 权重：revision-count vs equal-row；
- 排除 2020 / 分年份；
- 替代 A−T 定义（all forecasts vs revisions）；
- CPR vs FD regressor；
- lead CPR placebo；
- cluster by date，bootstrap by date/forecaster；
- 报告 same-sample 版本，避免 composition/sample 混淆。

### 8. 交付物

新建独立 module，例如：

```text
decomposition_at_vs_individual/
  README.md
  code/build_aggregate_at.py
  code/build_age_cells.py
  code/run_decomposition.py
  config/decomposition.json
  output/aggregate_at.csv
  output/age_cell_panel.csv.gz
  output/results.json
  output/RESULTS.md
  output/fig_at_fixed_age.png
  output/fig_within_vs_composition.png
```

不要覆盖 M2/M3 现有结果。

---

## Part B — 新对话框 handoff prompt

把下面整段粘贴到新对话框：

```text
你在 /Users/ianwang/Desktop/lumpy forecast CNY:USD Nov 2026 继续一个研究项目。先读这份 handoff，不要重述历史，直接进入任务。

【任务】
解释一个看似矛盾的结果，并做 decomposition：
- slices 的 aggregate A−T extensive finding，在我们的样本里复现得强，且 negative-deviation side only；
- 但 M2/M3 的 conditional individual Du/Dd 很弱：M2 只剩 Du Z− +0.154 (t=2.61)，net +0.150 (t=1.99)；M3 daily Z 全 null。
核心问题：aggregate extensive effect 里，有多少是 within-age direction response，有多少是 age composition / who revises？

【已定事实，不要重跑】
- c=0.4221；cleaned M2 已完成，路径：Baseline Regression cleaned M2 (pooled c)/
- M1–M4 已修复 controls；M1 是独立规格，不是 legacy net Z 的 replication，不要把它当 replication。
- M4 age profile 很强：Dd 峰值 +1.997 (16.22)，Du +1.222 (12.46)；Du−Dd 全负。
- Z–L diagnostic：Zcum− 的 R²(Lbin)=0.331；Zcum+=0.028；Zdaily±≈0.0005。cumulative Z− 机械继承 age，daily 不继承。
- 不要使用旧 no-controls 数值；不要覆盖 M2/M3/cleaned M2 结果。

【关键文件】
- M2 parent: Baseline Regression extensive margin/output/parent_diagnostics.csv.gz
  （232,178 base rows / 1,216 dates / 4,398 revisions；含 Du,Dd,D,Zcum±,Zdaily±,L,Lbin,G±,prior,R±,B±,vol_z,FE）
- M2 results: Baseline Regression extensive margin/M2 Cumulative Z plus L/output/results.json
- M3 results: Baseline Regression extensive margin/M3 Daily Z plus L/output/results.json
- M4 results: Baseline Regression extensive margin/M4 L only/output/results.json
- 21d / intensive: Baseline Regression 21d rolling/、Baseline Regression M2 intensive margin/
- Z–L deck: output/z_l_ppt/
- 设计背景: docs/probability_model_review.md
- Legacy slices/net-Z reference（只读）: /Users/ianwang/Desktop/lumpy forecast in CNY:USD legacy ver/Baseline Regression 20261015ver net Z/

【先做什么】
1. 先定位我已经跑出强 A−T 结果的 replication 代码/输出；记录 exact spec：sample, CPR lag, Against/Trust sign, controls, FE, weights, N/dates, coefficient/t。
2. 给我一页 decomposition design：estimands、sample、formulas、data needs、预计输出。不要先改任何现有结果。
3. 确认后，新建独立 module `decomposition_at_vs_individual/`，按下面执行。

【执行步骤】
A. 构造 date × Lbin age-cell panel：
   R_bt, U_bt, D_bt, d_bt=(U-D)/R, s_bt=R_bt/R_t；merge lagged CPR/controls/FE。必须和 aggregate A−T 同一批 revisions、同一日期、同一 lag。
B. within-age direction：
   d_bt = α_b + β_b CPR_{t-1} + X'γ + FE + ε；权重 R_bt；得到 β_b。
C. composition：
   s_bt = α_b + δ_b CPR_{t-1} + X'γ + FE + ε；得到 δ_b。
D. decompose：
   β_actual ≈ Σ_b \bar s_b β_b + Σ_b \bar d_b δ_b。
   两个 counterfactual：
   - fixed age: A-T_t^fixed = Σ_b \bar s_b d_bt，对 CPR 回归得 β_within；
   - fixed direction: A-T_t^comp = Σ_b s_bt \bar d_b。
   报告 within/composition share + bootstrap CI（按 date 重抽样）。
E. individual bridge：
   - any-revision LPM：D_it 对 CPR + controls + FE，加/不加 Lbin；
   - direction conditional on D=1：U_it 对 CPR + controls + FE，加/不加 Lbin（U=1 上调，0 下调）。
   注意：M2/M3 是 unconditional Du/Dd，不是 conditional direction；不要直接拿它们和 A−T 对齐。
F. robustness：age bins vs age FE vs continuous L；revision-count vs equal-row weights；排除 2020；alternative A−T；lead CPR placebo；cluster/bootstrap。

【约束】
- 使用 /usr/local/bin/python3.13；gzip 输出用 mtime=0；新 module 不要覆盖已有结果。
- 不做 causal claim；这是 descriptive decomposition。
- 不要重新估计 c，不要重新跑 cleaned M2，不要改 M1–M4。
- 回复保持简洁；先给 design，确认后再写代码/跑结果。
```
