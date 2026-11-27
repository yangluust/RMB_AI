# 检验「水平有没有持续偏离」：方法、结果与建议

日期：2026-11-22
数据：日度 FD，2017-01-04 至 2021-12-31，n=1,215 个 fixing days。
代码与输出：`ci_analysis/09_level_deviation.py`、`ci_analysis/10_level_figure.py`；结果在 `ci_analysis/output/level_*`、`output/fig_level_deviation.png`。

---

## 0. 结论先行

**要检验「水平有没有持续偏离」，正确的对象不是 iid，而是条件均值的局部移动。** 推荐的主方法是：

> **2-state（或 3-state）Markov-switching 模型，允许 regime-specific mean 和 variance，并保留 AR(1) 误差；用 BIC 比较 1/2/3 个 regime，用平滑后验概率度量「当前处于持续偏离 regime」的概率；再用校准的 mean-shift scan / change-point 检验作为稳健性和日期确认。**

数据结果：**持续偏离确实存在，但它是 state-dependent 的**——高波动、压力期的 FD 均值约为 **−2.83 bp/day**（低波动期为 +0.37），持续期约 **8 天**；这个 stress regime 与 2017-05 逆周期因子、2018-06/2019-08 贸易战、2020-02 疫情等事件高度对齐。但**纯水平移动（方差不变）的模型并不被支持**（标准化后的 mean-switching 模型 BIC 反而比 AR(1) 差）。所以：

- 如果「政策信号」定义为「高波动/压力期 fixing 相对规则持续偏强」，数据支持这个现象；
- 如果定义为「与波动率无关的、纯粹的水平移动」，数据不支持；
- 无论哪种，iid 检验都不是合适的工具；校准的 mean-shift scan / change-point / HMM 才是。

---

## 1. 把「持续偏离」定义成可检验的对象

设日度 FD 为 \(d_t\)。零假设：

\[
H_0:\quad d_t=\mu+u_t,
\]

其中 \(u_t\) 是**允许序列相关、异方差、厚尾**的噪声；\(\mu\) 是基线（见下）。备择假设：

\[
H_1:\quad \text{存在区间 }[a,b],\ \text{使得 } E[d_t]=\mu+\delta,\ \delta\neq 0.
\]

也就是说，**持续偏离 = 条件均值在某个区间内发生了移动**，而不是「波动变得不 iid」。

这里有一个必须先决定的口径：

- **\(\mu=0\)**：假设双支柱规则是无偏的；那么全样本均值 −0.70 bp/day 本身就是一个「永久偏离」（见 3.1）。
- **\(\mu\) 估计为全样本均值**：允许规则存在系统性偏差；检验的是**局部偏离**（相对于平均偏差的 episode）。

两者回答不同问题。本文建议主检验用 **\(\mu=0\)**（规则无偏）做全局检验，用 **\(\mu\) 估计**做局部 episode 检验；并在结果中同时报告。

> **为什么不是 iid 检验**：持续的政策偏离可以是 iid 的（例如连续一个月每天 \(+0.7\) bp 的常数偏移，窗口内就是 iid，只是均值不同）；而本项目的 FD 是滚动回归残差，噪声本身有 ACF(1)=0.31、LRV 乘数 3.5、波动率聚集。iid 检验会同时**漏掉真信号、误报噪声**。详见 `window_scan_L_evaluation.md` 与 `CPR_cumulative_CI_evaluation.md`。

---

## 2. 方法菜单（从简单到完整）

### A. 全局 HAC 均值检验

最直接：用 Newey-West/HAC 标准误检验 \(H_0:\mu=0\)。

- **优点**：一行代码；对序列相关/异方差稳健；给出「整个样本是否存在永久偏离」的答案。
- **缺点**：只有一个数；无法告诉你是哪段时间、持续多久；对局部 episode 没有功效。

### B. 校准的 mean-shift scan（固定 L / 多尺度）

对每个窗口长度 \(L\)、每个起点 \(t\)，计算标准化窗口均值

\[
Z_t(L)=\frac{\sum_{\tau=t}^{t+L-1}(d_\tau-\mu)}{\sqrt{L\cdot \widehat{LRV}}},
\]

统计量 \(M(L)=\max_t |Z_t(L)|\)；多尺度版本 \(M=\max_L M(L)\)。零分布用 **circular block bootstrap**（保留序列相关、厚尾、波动率聚集）校准；p 值 = bootstrap 中 \(M\ge M_{obs}\) 的比例。

- **优点**：直接检验「某个区间均值是否偏离」；给出 episode 日期；block bootstrap 自动处理多重检验和依赖。
- **缺点**：需要选 L 网格；多尺度校正会损失功效；对「均值和波动率同时变化」的 regime 只能部分捕捉；窗口重叠。
- **变体**：把 \(d_t\) 用局部波动率 \(\sigma_t\)（EWMA/滚动 sd）标准化后再做 scan，检验「以噪声为单位」的水平偏离；这会改变加权，可能发现不同 episode（见 3.2）。

### C. Sup-Wald 变点检验 / Binary Segmentation

对未知 break \(b\)，检验 \(\mu_1=\mu_2\)：

\[
\sup_b \frac{(\bar d_{1:b}-\bar d_{b+1:n})^2}{\widehat{LRV}\,(1/b+1/(n-b))}.
\]

用 block bootstrap 校准 sup 统计量；若显著，估计 break date；再对子样本递归做 binary segmentation，得到多个 segment 和每段均值/持续期。

- **优点**：不需要预设 L；直接估计 break 日期和 segment 均值；是标准的结构变化检验（Andrews, Bai-Perron 家族）。
- **缺点**：对**暂时性**（pulse）偏离不如 scan 有效；对多个 break 的推断是近似的；需要 min segment 长度和 trim。

### D. Markov-switching / HMM（推荐主方法）

\[
d_t=\mu_{s_t}+\phi(d_{t-1}-\mu_{s_{t-1}})+\varepsilon_t,\qquad
\varepsilon_t\sim N(0,\sigma^2_{s_t}),\qquad
s_t\in\{0,1\}
\]

用 EM/MLE 估计；报告：

- regime means \(\mu_0,\mu_1\)、vol \(\sigma_0,\sigma_1\)、转移概率、expected durations；
- smoothed probability \(\Pr(s_t=1\mid \text{data})\)；
- BIC/AIC 比较 1/2/3 个 regime（1 个 regime 即 AR(1)）；
- 可用 bootstrap LR 检验 regime 数（非标准 null，因为转移概率在边界上）。

- **优点**：直接对应「有些区间是正常、有些区间有政策信号」的表述；给出概率而非硬分类；同时允许均值和方差变化；可估计持续期；平滑概率可直接作为回归的 signal 代理。
- **缺点**：regime 数选择、局部最优、均值/方差混淆；估计出的 regime 可能反映波动率/市场状态，而不一定是政策；需要外部 validation。

### E. 其他可选

- **State-space / local-level model**：\(d_t=\mu_t+\varepsilon_t\)，\(\mu_t=\mu_{t-1}+\eta_t\)；适合渐变偏离，但不容易做「持续偏离」的正式检验。
- **Bayesian change-point / spike-and-slab**：给出每个时点「有 level shift」的后验概率；需要额外实现。

---

## 3. 数据结果

### 3.1 全局 HAC 均值检验

| 序列 | mean | NW se | t | p |
|---|---:|---:|---:|---:|
| raw（bp/day） | −0.696 | 0.336 | **−2.07** | **0.038** |
| volatility-standardised | 0.062 | 0.057 | 1.09 | 0.276 |

- raw：**边际显著**的永久负偏离（−0.70 bp/day；5 年累计约 −850 bp）。
- 标准化后：不显著。说明这个负均值主要由**高波动期**驱动，而不是一个全天候的常数偏移。

### 3.2 校准的 mean-shift scan

block bootstrap（B=999，block=21）的 p 值：

| L | raw max\|z\| | raw p | std max\|z\| | std p |
|---:|---:|---:|---:|---:|
| 21 | 4.97 | 0.237 | 3.49 | 0.469 |
| 42 | **5.13** | **0.025** | 3.59 | 0.153 |
| 63 | 4.41 | 0.055 | 3.10 | 0.343 |
| 90 | 3.83 | 0.084 | 3.25 | 0.172 |
| 126 | 3.75 | 0.069 | 3.02 | 0.217 |
| 180 | 3.37 | 0.095 | 3.19 | 0.097 |
| 252 | 2.97 | 0.141 | 2.65 | 0.265 |
| **multi-scale** | 5.13 | **0.180** | 3.59 | 0.472 |

- raw 在 **L=42** 显著（p=0.025），检出区间 **2019-07-31 至 2019-10-10**（贸易战升级/破 7 前后），方向为负（实际 fixing 比规则更强）。
- 但**多尺度校正后 p=0.18**：如果允许搜索 L，这个 episode 不再显著。这是「选 L」问题的直接体现。
- 标准化后**没有 p<0.05 的 episode**（最小 p=0.097，L=180）：说明这个水平偏离与高波动期共同出现；一旦按局部波动率重新加权，它就不再显著。

### 3.3 Sup-Wald 变点检验

| 序列 | sup-Wald | p | 95% crit | 结论 |
|---|---:|---:|---:|---|
| raw | 3.62 | 0.48 | 9.06 | 无单一均值 break |
| std | 10.98 | **0.025** | 9.26 | break at **2021-03-30**；之前 mean −0.08，之后 +0.44（sd units） |

- raw 没有单一永久 break；这与「偏离是暂时性 episode」一致，change-point（step）检验不适合 pulse。
- 标准化后 2021-03-30 的 break 是低波动期的正水平移动（2021 年 FD 均值 +0.31 bp/day）；样本只有 187 天，且对标准化敏感，需谨慎解释。

### 3.4 HMM：持续偏离是 state-dependent 的

| 模型 | llf | BIC | regime means | durations |
|---|---:|---:|---|---|
| AR(1)（raw） | −3884.7 | 7790.6 | — | — |
| **2-state mean+var（raw）** | −3631.5 | **7312.6** | **+0.37 / −2.83** | **16.2 / 8.3 天** |
| 3-state mean+var（raw） | −3579.1 | 7250.4 | −0.13 / +0.58 / −5.41 | 15.4 / 12.2 / 4.7 天 |
| AR(1)（std） | −1870.3 | 3761.9 | — | — |
| 2-state mean-only, const var（std） | −1867.3 | 3777.2 | +0.20 / −0.06 | 1.0 / 1.2 天 |
| 2-state mean+var（std） | −1642.7 | 3335.1 | +0.18 / −0.34 | 13.1 / 3.8 天 |

读法：

1. **2-state mean+var 远好于 AR(1)**（BIC 7313 vs 7791）：数据强烈支持「正常 vs 压力」两个 regime。
2. **压力 regime 的均值是 −2.83 bp/day，波动率约 9.1 bp/day（正常 regime 2.9）**；持续期约 8 天。按 80 天的 episode 算，累计偏离约 −230 bp，经济量级很大。
3. **纯水平移动（mean-only, constant variance）不被支持**：在标准化序列上，2-state mean-only 的 BIC（3777）反而比 AR(1)（3762）差，均值差只有 0.26、duration≈1 天。也就是说，**水平偏离和波动率是绑在一起的**；不能把它当成「与波动率无关的纯 level shift」。
4. 3-state 的 BIC 更低（7250），第三个 regime 均值 −5.41、duration 4.7 天；可能是危机 episode（2019-08、2020-03）。但 regime 越多越容易过拟合，正文建议以 2-state 为主、3-state 作 robustness。
5. 压力 regime 的 episode 与已知事件高度对齐：**2017-05-09–06-05（逆周期因子引入）、2018-06-19–07-25（贸易战升级）、2019-04-18–08-15、2019-08-23–09-27（破 7）、2020-02-03–04-15（疫情）**。这支持「压力期政策让 fixing 相对规则偏强」的解释，但也可能反映规则在压力期的模型误差。

![level deviation](output/fig_level_deviation.png)

*图：上——日度 FD、2-state HMM stress regime（红色阴影，P>0.5 且持续 ≥8 天）、校准 scan 检出区间（2019-07-31–2019-10-10）；下左——stress regime 平滑概率；下右——各 L 的 scan max|z| 与 95% 临界值（raw vs 标准化）。*

---

## 4. 推荐的做法

### 4.1 主方法：2-state Markov-switching

1. 估计 2-state mean+var+AR(1) 模型（raw FD）；报告 regime means、vol、durations、转移矩阵、smoothed probabilities；BIC/AIC 与 1-state AR(1) 对比；3-state 作 robustness。
2. 用 regime probability 作为「持续偏离」的连续度量；而不是硬切 0/1。注意：**回归里要用 filtered probability（只用 t 及以前的信息）或滞后一期，不要用 smoothed probability**——smoothed 用了未来信息，会造成 look-ahead。
3. 对 regime 数做 bootstrap LR 或 BIC；报告 2 vs 3 的敏感性。
4. 用已知事件做 external validation（2017-05、2018-06、2019-08、2020-02）；如果 HMM 概率不能对齐这些事件，说明它抓的是别的（如波动率/市场状态）。

### 4.2 辅助检验：校准 scan / change-point

- 用 **multi-scale scan** 做「是否存在局部偏离」的正式检验，报告 p 值和 episode 日期；**同时报告单 L 和 multi-scale**，避免只挑显著的 L。
- 用 **sup-Wald/binary segmentation** 做「是否有永久/多个 break」的检验；对暂时性 episode 用 scan，不硬套 change-point。
- 用 raw 和 volatility-standardised 两个版本，明确它们回答的问题不同：raw = 绝对 bp 偏离；standardised = 以局部噪声为单位的偏离。

### 4.3 在修订回归里怎么用

- 把 filtered/lagged \(\hat p_t\)（或 2-state stress indicator）作为 policy-signal 代理放入 M2：\(Y=\alpha+\beta \hat p_t+\gamma'X+\mu_i+\lambda_{q(t)}+\eta_h+\varepsilon\)。
- 由于 \(\hat p_t\) 是 generated regressor，标准误要用 **bootstrap**（按 date / institution×target spell 重采样，重估 HMM+回归）。
- 必须控制 **vol_z、R/B、G** 等市场/共识变量；如果 \(\hat p_t\) 的系数在加入这些控制后消失，说明它主要代理压力/波动率，而不是独立的政策信号。
- 可以用 kink 规格（见 `CPR_cumulative_CI_evaluation.md`）在 cumulative FD 上检验「带内不反应」；HMM 概率作为另一种 signal 度量，二者对照。
- 不要用硬选出的 episode 做 OLS 而不做 selection correction；用概率或 sample splitting。

### 4.4 解释边界

- 本文的 FD 是「实际 fixing − 双支柱规则」；持续偏离既可能是**政策信号**（逆周期/防贬值），也可能是**规则在压力期的模型误差**。仅凭 FD 序列无法区分。
- 要把它称为「政策信号」，需要外部证据：央行沟通、逆周期因子公告、中间价形成机制变化、外汇储备/干预数据，或高频/日内数据。
- 若审稿人问「为什么是政策而不是模型误差」，目前的答案是：HMM episode 与已知政策/压力事件对齐，但这是 **suggestive, not definitive**。

---

## 5. 局限与注意事项

1. **均值 vs 方差混淆**：2-state 模型的 mean 和 variance 同时切换；纯 mean-only 模型不被支持。因此「政策信号」的 level 效应与波动率/压力状态在本数据中不可完全分离。
2. **regime 数选择**：BIC 偏好 3-state；2-state 更简约、更易解释。正文以 2-state 为主，3-state 作 robustness；不要只报 BIC 最小的模型而不讨论可解释性。
3. **局部最优**：HMM 的 EM 对初值敏感；用多个 `search_reps`，报告收敛；不同初值下的 regime 排序可能交换（按 mean 排序后报告）。
4. **多重检验**：scan 的 L=42 单点显著，但 multi-scale p=0.18；不要只报单点 p 值。change-point 的 break date 也有选择后推断问题。
5. **标准化敏感**：volatility-standardised 与 raw 的结论不同；这不是 bug，而是两个不同的经济对象。预先说明用哪一个，另一个做 robustness。
6. **全局 vs 局部 baseline**：\(\mu=0\) 与 \(\mu=\bar d\) 的结论不同；必须明确。
7. **样本外/稳定性**：2017–2021 只有 5 年；HMM 的 regime 参数可能由少数 episode 驱动。报告 drop-2019/drop-2020 的敏感性。
8. **Generated regressor**：HMM 概率、scan episode indicator 都是估计出来的；回归推断要 bootstrap。

---

## 6. 文件

- `09_level_deviation.py`：全局 HAC、校准 scan、sup-Wald/binary segmentation、HMM（raw/std）
- `10_level_figure.py`：图
- `output/level_scan.csv`：各 L 的 scan 统计量与 p 值
- `output/level_scan_episodes.json`：95% 检出 episode
- `output/level_change_points.json`：sup-Wald、break date、segments
- `output/level_hmm.json`：HMM 参数、BIC、regime means/durations、episode
- `output/hmm_*_p.csv`：各 HMM 的 smoothed stress probability
- `output/fig_level_deviation.png`：图

复现：`cd ci_analysis && /usr/local/bin/python3.13 09_level_deviation.py && /usr/local/bin/python3.13 10_level_figure.py`（只读 `../lumpy forecast CNY:USD Nov 2026` 的数据）。
