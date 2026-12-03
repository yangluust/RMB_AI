# A. L-spline C-kink 与 B. M2 intensive state：思维逻辑与工作内容详解

日期：2026-11-26  
范围：`Baseline Regression M2 L-spline C-kink (Extensive)/`、`Baseline Regression M2 intensive state/`，以及它们依赖的 M2 基线、三个 state 对照表、lag-20 benchmark 和 `ci_analysis` 评估 memo。  
写法：只读核对，不重估任何回归；所有数字都能在对应 `output/results/` 或模块文档里复核。审计口径的问题另见 `../lumpy forecast in CNY:USD/审计核对_2026-11-26.md`。

状态更新（2026-12-03）：下文 B 部分的正文仍是 2026-11-26 的核对，数字以当时保存的输出为准。当前 intensive state 阶梯见该模块的 `RESULTS.md`。signed 状态系数按保存文件是四份：含 `vol_z` 的 −39.33（t −2.26，`output/with_vol_z_archive/`）；去掉 `vol_z`、仍用 Lbin、季初回填的 −18.75（t −1.20，不显著，`output/lbin_ladder_archive/`）；同一回填样本上换成样条的 −18.81（t −1.19，不显著，`output/results/spline/state_robustness.csv`，28 行里 3 行 p<0.05，停止回填后未重跑）；当前样条、季初缺失不回填的 −43.61（t −2.52，n = 3,630）。−18.81 与 −18.75 是两份估计。Gelbach 分解已停用。C-kink 与 intensive margin 没有改。

---

## 0. 一页版

| | A：L-spline C-kink | B：M2 intensive state |
|---|---|---|
| 在回答什么 | 机构是不是"带内不反应、只有超出噪声带才反应"？ | 市场波动状态会不会改变修订幅度、以及修订对累计偏离的敏感度？ |
| 为什么做 | 导师"1.96σ√m 95% 噪声带"提案被评估为不可直接使用，需要换成可检验的写法 | 导师"状态/变点"思路，需要先把"状态"从直觉变量变成可测量的变量 |
| 主检验 | 折线回归：β₁（带内斜率）=0、β₂（带外额外斜率）=0、β₁=β₂（无 kink） | I2：state×Z⁺、state×Z⁻ 的交互（预注册 two-sided，不按符号挑） |
| 方法骨架 | S0 精确复现 M2 → S1 样条 L → S2 kink → S3 样条+kink → S4 L 不变性；另加带宽敏感性和分箱 profile | 三张 state 对照表选状态 → I0 精确复现 intensive M2 → I1 状态主效应 → I2 交互 → I3 kink×state；5 种状态测量做稳健性 |
| 结果一句话 | 带内≈0（p≈.78–.82）；带外 +0.0036~0.0037（t≈1.9，双尾 p≈.053–.060）；"无 kink" p≈.21，不能拒绝线性；带宽敏感性否掉"1.96 特殊" | 交互全 null（跨 5 种状态）；level 上有"高波动 → signed size 更负、absY 更大"，但 raw 方向是反的、对控制集敏感；Dd 主导 |
| 作者自己的结论 | **suggestive support, not confirmation** | **state 影响 level/构成、不改变 FD slope**（更严格地说：只有"不改变 slope"是稳的） |
| 证据强度 | 方向一致、统计上边际、阈值故事被自己的稳健性否掉 | 主检验 null 比较干净；level 结论是条件描述、不稳 |

**如果只记一句话**：这两个模块都是"把导师的强叙事（阈值/状态）变成可证伪的计量约束"，并且都诚实地报告了"没有通过确认性检验"。A 模块证明的是"数据与'带内不反应'不矛盾，但同样与线性不矛盾"；B 模块证明的是"没有 state-dependent FD 弹性的证据"。项目的主结果仍然是 M2 的负向累计关联，两个扩展都没有把它升级成结构性结论。

---

## 1. 它们在项目里的位置：一条从 M2 到两个扩展的链条

项目的数据链（简化）：

```text
Bloomberg 原始预测 + CPR 篮子 memo
  → FD 构造（30 日滚动双支柱规则的日度残差；单位 bp）
  → 累计 FD 面板（since-reset 的净累计，100bp 单位）
  → 行为 FE 面板 + 审计后的修订面板
  → 基线回归样本：2017-01-04–2021-12-31，232,178 行 / 1,216 个 fixing dates / 4,398 次修订
```

在这个样本上先有四个基线模型（extensive margin，LPM）：

- M1：累计 Z（正负分开），不控制久期；
- **M2：累计 Z + 8 个 Lbin 虚拟变量（主规格）**；
- M3：日度 Z + Lbin；
- M4：只放 Lbin。

M2 的核心发现：

| 结果 | 系数 | t | 读法 |
|---|---:|---:|---|
| Du（上调概率）on Z⁻ | +0.001537 | 2.61 | 负向累计偏离越大，上调概率越高 |
| Du on Z⁺ | −0.000173 | −0.09 | 正向侧无关联 |
| Dminus（Du−Dd）on Z⁻ | +0.001495 | 1.99 | 净效应同向、边际 |
| Dd（下调概率） | 均不显著 | — | 下调渠道没有独立信号 |

单位：Z 以 100bp 为单位，所以 +0.0015 表示"累计负向偏离多 100bp，上调概率高约 0.15 个百分点"（Du 基准率 0.72%，Dd 1.17%）。系数不大，但方向稳定，是后面所有扩展要保护或挑战的对象。

然后导师提出两个想法：

1. **想法一（阈值/信号）**：把累计偏离超出随机游走 95% 噪声带（±1.96σ_LR√m）的部分当作"政策信号"，预期机构只对带外部分反应，而且反应不随累计长度 L 变化。
2. **想法二（状态/变点）**：政策信号可能是局部的、状态依赖的；应该用扫描/变点/HMM 去识别"状态"。

项目先做了**想法评估**（`ci_analysis/CPR_cumulative_CI_evaluation.md`、`window_scan_L_evaluation.md`），结论是两条都不能直接照做：

- 想法一的 95% 带在数据上覆盖率只有约 81%（不是 95%），修正 null 后带外修订只剩 193 次；阈值化丢掉了 65%–96% 的变异；"带外"不提高修订概率（1.93% vs 1.89%）；excess 的 L 不变性被拒绝。**建议：主规格仍是 M2；把"带外=信号"降级为诊断/事件工具；另加一个 kink 规格直接检验"带内不反应、带外反应"。**
- 想法二的"固定窗口 + iid 检验挑 L"不成立：iid 检验对"常数政策偏离"没有功效，对滚动残差又会误报；观测到的拒绝率和 block-bootstrap null 几乎一样（L=63：34.1% vs 34.2%）。**建议：换成均值移动 scan / 变点 / HMM。**

**A 模块就是"另加一个 kink 规格"这句话的落地；B 模块就是"状态"这句话的落地。** 所以两个模块不是临时起意，而是评估 memo 里已经写好的下一步。

---

## 2. 共同的脚手架：理解两个模块的钥匙

### 2.1 估计引擎：LPM + 高维 FE 吸收 + date-clustered CR1

两个模块都用 `code/lib/bridge.py`（项目共享引擎），不是标准的 reghdfe/stata：

- 三维固定效应：`company`（机构）、`decision_quarter`（观测季度）、`horizon_bin`（期限分箱）；
- 做法：迭代去均值（`absorb`，tol 1e-10，最多 500 轮）把 FE 吸收掉，再对去均值后的数据做 OLS；
- 标准误：date 聚类 CR1（CGM），小样本因子 `(n−1)/(n−k−Σ(l−1))`，t 分布自由度 = 聚类数−1（1,216 个 date cluster，t 用 1,215）；
- Wald 检验：χ² 分布（单约束时与系数表 t 检验的 p 几乎一样）；
- 报告 within R²（对去均值后的 y）。

为什么用 LPM 而不是 logit：M2 基线就是 LPM；FE 这么多，logit 会有 incidental parameters 和完全预测问题；LPM 的系数直接读作"概率的百分点"，而且 S0/I0 要逐系数复现基线，估计器必须一致。代价是线性概率模型在边界附近可能不严谨——这是所有基线模块共同的方法论选择，不是这两个扩展引入的。

为什么按 date 聚类：同一天的所有机构共享 FD、市场收益、篮子流、波动率这些日度变量，误差在日期内相关。两向聚类（date × company）在 spec 里承诺过，但**实际只跑了 date**（见 §3.9、§4.8）。

### 2.2 精确复现门（S0 / I0）：为什么 max|diff| = 0 很重要

两个模块的第一件事都不是估新模型，而是把**原来的 M2 原封不动重估一遍**，和保存的 `results.json` 逐系数比较，容差 1e-8，不过就 `raise SystemExit` 中止。

```text
S0：max|coef diff| = 0.000e+00  PASS（232,178 行）
I0：max|coef diff| = 0.0        PASS（4,398 次修订）
```

这证明的是：**数据合并、样本过滤、Lbin 重编码、控制变量、FE、聚类这一整套管道没有坏**。于是后面 S1–S4 / I1–I3 与基线的差异，可以全部归因于"换了 exposure 的写法"，而不是"样本悄悄变了"。

一个必须知道的限定：S0 和 M2 共用同一个 `bridge.py`，所以 S0 验证的是"数据 + 包装"，**不是独立估计器**。更硬的验证是用 R/Stata 重估一遍；`verify_models.py` 在 spec 里承诺过，但两个模块都没写。

### 2.3 阶梯规格 + 预注册 + 全报告

- **阶梯规格**：每次只改一个东西（L 的写法、C 的写法、state 的进入方式），看结论是否稳定。这是"规格曲线"的简化版。
- **预注册**：A 模块预注册主侧=负向、主 kink 结点=1.96、主样条结点=10/30/70/150、主结果=S3；B 模块预注册主状态=`rt_state2`、主模型=I2、主系数=λ₊/λ₋、two-sided。目的都是防止"看到结果再挑符号/挑规格"。
- **全报告**：A 报告 5 个带宽的全部估计、所有分箱；B 报告 5 种状态测量。作者在文档里明确写"no selection on p-values"。

### 2.4 共同的方法论姿态：在固定样本上做"可证伪"的设计

日度 FD 到 2021 年结束，样本是固定的，**再多的规格也创造不出新的功效**。所以两个模块的策略不是"找一个显著的规格"，而是"先写清楚什么结果算支持、什么算反对，然后照实报告"。A 的 `ROBUSTNESS_SPECIFICATION.md` 甚至事前写了"什么算支持 / 什么算反对"，B 的 spec 写了"不得因为 I3 更显著就把它升为主规格"。这是这两个模块最值得保留的部分。

---

## 3. 模块 A：L-spline C-kink（Extensive）

### 3.1 起点：导师的 95% 噪声带提案

把日度 FD 写成"信号 + 误差"：

```text
d_t = s_t + ε_t,  ε_t ~ iid(0, σ²)
```

对机构 i、目标 T、日期 t，从上次修订 reset 到 t−1 的累计偏离为 Z = Σd_τ，m = L−1（L 是距上次修订的 fixing days）。在 s_t ≡ 0 的零假设下：

```text
Z ~ N(0, mσ²)  →  95% 区间 = ±1.96σ√m
```

导师的提案是：定义 `X = sign(Z)·max(|Z| − 1.96σ√m, 0)`，用 X 替代 Z 进回归，并预期 X 的系数与 L 无关（L-invariance）。

这份提案其实包含两个**可以分开检验**的断言：

- **(A) 行为假设**：机构只对带外部分反应，带内不反应；
- **(B) 识别假设**：反应系数与 L 无关，所以不同 L 的观测可以 pool。

评估 memo 的贡献就是把这两条拆开，分别打。

### 3.2 为什么不能照做：想法一评估的五条硬事实

| 事实 | 数字 | 后果 |
|---|---|---|
| iid null 被数据拒绝 | 名义 95% 带的实际覆盖率约 **80.8%**；19.2% 落在带外，其中 **91% 在下方** | "超出=信号"会把约 1/5 的观测标成信号，几乎全是负向 drift |
| 修正 null 后带外样本太少 | LRV+drift 修正后覆盖率 95.7%，但带外修订只有 **193 / 4,398**（正向 16） | 阈值化的回归没有功效；"不显著"不能解读为"没信号" |
| 带外不提高修订概率 | P(update\|outside)=1.93% vs P(update\|inside)=1.89%，比值 1.02 | "带外=信号"的直接含义在原始数据里就看不到 |
| L 不变性被拒 | excess × Lbin 的 Wald：Du 侧 p=0.0013 / 0.0079 / 0.0001 | 断言 (B) 不成立；"响应与 L 无关"不是数据的性质 |
| 阈值化丢变异、且是 generated regressor | X 的方差只有 Z 的 4%–35%；同时放 Z 和 X 后都不显著 | excess 没有提供独立于 raw cumulative 的新信息；σ 和阈值都是估出来的，标准误不能用普通 OLS |

结论：**"超出 95% 带=政策信号"不能当主回归变量，只能当诊断/事件工具。** 但注意——这不等于"机构对噪声带没有反应"这个经济学直觉错了；错的是"先二值化、再回归"这个实现。memo 因此给出了两条替代：(i) 主规格不动，仍是 M2；(ii) 加一个**折线（kink）规格**，把"带内斜率为 0"变成待检验约束，而不是先验强加。

### 3.3 重新设计：把"阈值"从二值化改成折线结点

这是 A 模块最核心的一步。定义（逐行，c 随该行的 L 变化）：

```text
c   = 1.96 · (σ_LR/100) · √(L−1)          # Z 的单位是 100bp
W   = min(Z, c)                           # 带内成分（被截断）
X   = max(Z − c, 0)                       # 带外超额
W + X = Z                                 # 恒等式
```

正负分开就是 W⁺、X⁺、W⁻、X⁻。把 W 和 X 同时放进回归：

```text
Y = α + β₁⁺W⁺ + β₁⁻W⁻ + β₂⁺X⁺ + β₂⁻X⁻ + f(L) + γ'Controls + FE + ε
```

- β₁ = **带内斜率**；
- β₂ = **带外额外斜率**；
- β₁+β₂ = **带外总斜率**。

三个可检验约束，正对应三个断言：

| 检验 | 原假设 | 对应的问题 |
|---|---|---|
| β₁ = 0 | 带内没有反应 | 导师说的"带内不反应" |
| β₂ = 0 | 带外没有额外反应 | "只有带外才反应" |
| β₁ = β₂ | 没有 kink，退化为线性（即 M2） | "折线比一条直线更好吗" |

**"好结果"长什么样**（事前写在 spec §4）：β₁≈0、β₂>0、且 S2 和 S3 的系数接近。反过来，如果 β₂=0 或 β₁=β₂ 不能拒绝，就不能声称存在阈值。

为什么不用"带外虚拟变量"（X=1{outside}）？三个原因：

1. 项目把导师的假设操作化为**反应强度**（斜率）在带外更大，而不是"带外有一个水平跳"；阶跃变量测的是水平差，和这个操作化不匹配。
2. 带外只有 4%–6% 的观测（修正 null 后 193 次修订），二值化后的系数没有功效。
3. 二值化把带外的"多大"信息全扔了，而 kink 用的是连续的超额幅度。

为什么加 **L 的自然三次样条**？M2 的 Lbin 是 8 个粗糙阶梯。如果负向累计系数只是因为 Lbin 的阶梯形状不对，换成灵活样条应该会把它杀掉。规格阶梯就是围绕这个怀疑设计的：

| 规格 | L 的处理 | C 的处理 | 作用 |
|---|---|---|---|
| **S0** | Lbin 虚拟变量 | 线性 Z⁺、Z⁻ | 精确复现 M2（验证门） |
| **S1** | 自然三次样条（内部结点 10/30/70/150） | 线性 Z⁺、Z⁻ | M2 的结论是不是 Lbin 的 artifact？ |
| **S2** | Lbin | kink W/X | kink 本身（不换 L 的写法） |
| **S3** | 样条 | kink W/X | **主检验**：kink 在灵活 L 下是否存活 |
| **S4** | 样条 | kink × L 分组 | L 不变性：kink 斜率在久期分组间是否同质 |

为什么结点固定而不是估：c 由理论给出（random walk 的 95% 分位），估它会引入选择问题；所以主结点固定 1.96，另外用 1.0/1.5/2.58/3.0 做敏感性。样条结点 10/30/70/150 也是事先定好的，不按结果调。

### 3.4 工作内容：代码和数据流

**(1) `code/build_regressors.py`（约 210 行）**

- 从 M2 parent 读 232,178 行（只读，不改 M2 模块）；
- 重算日度 FD 的长期方差：2017-01-04–2021-12-31，n=1,215，sd=6.2232bp，Bartlett LRV（B=21）乘数 3.5319 → **σ_LR = 11.6955bp**；和 `config/knots.json` 对到 1e-8，不符就报错；
- 算 c = 1.96·(σ_LR/100)·√(L−1)（即 0.229232·√m），以及 1.5/2.0/2.58 三个敏感性结点；
- 算 W/X（正负各一套）；
- 用 patsy 的 `cr` 生成自然三次样条基（内部结点 10/30/70/150；6 列去掉 1 列 + 常数项，满秩 6）；
- **审计**（这些是真正保证结果可信的部分）：
  - W+X=Z 恒等式最大误差 < 1e-10；
  - c 公式重算误差 < 1e-10；
  - 样条设计矩阵满秩（rank=6）；
  - analysis sample 无缺失、Lbin 计数、X 的非零占比；
  - 输出 `parent_with_regressors.csv.gz`、`regressor_audit.json`、`kink_by_lbin.csv`、`spline_basis_audit.csv`。

**(2) `code/run_models.py`（约 260 行）**

- 合并 parent 和 regressors（1:1，丢行即报错）；
- 重算 Lbin 虚拟变量（不信任 merge 顺序）；
- S0 与保存的 M2 `results.json` 逐系数比较（Du/Dd/Dminus 三个 outcome），记录 `s0_validation.json`；不过门就 abort，不跑 S1–S3；
- 估计 S1–S3，Wald 检验 8 类（负向 within/extra/no-kink、正向、joint），输出 `coefficients_all.csv`、`key_coefficients.csv`、`kink_tests.csv`；
- 写 `run_metadata.json`（输入 SHA-256、样本、规格、复现门结果）。

**(3) `code/run_s4_l_invariance.py`**

- 四组：1–15 / 16–42 / 43–105 / 106+ fixing days；
- 每组各自的 W⁻、X⁻ 斜率 + **组别基线虚拟变量** + 样条；
- 联合 Wald：组内斜率相等、带外斜率相等、联合相等、带外总斜率相等；
- 注意：粗分组 + 组 dummies 是**事后改的**（预注册是 kink × 8 个 Lbin）。作者在 RESULTS 里承认：不加 dummies 的旧版会在短 L 组给出显著负 β₁ 并拒绝同质性，加 dummies 后消失——那是省略组基线造成的 artifact。旧版没有归档，这是审计的 P0-2。

**(4) `robustness check/`**

- `run_band_sensitivity.py`：m ∈ {1.0, 1.5, 1.96, 2.58, 3.0}，每个 m 重建 W/X、重估 S3，报 β₁、β₂、等号检验 p、带外占比；15 行结果（3 outcome × 5 band）。
- `run_binned_profile.py`：按 r = Z⁻/c(1.96) 分 6 箱（[0,0.5)、[0.5,1)、[1,1.5)、[1.5,2)、[2,3)、[3,∞)），报每箱 N、日期数、平均修订率、date-clustered 95% CI；无控制、无 FE，纯描述。
- 两张图。注意：分箱 profile **静默丢掉 5,287 个 L=1 行**（c=0 → r=∞），所以 N 合计 226,891 而不是 232,178；[3,∞) 只有 3 个观测。

**(5) 覆盖事实（决定可识别性）**

| 侧 | X>0 的行数 | 占比 | 说明 |
|---|---:|---:|---|
| 负向 X⁻ | 13,895 | 5.98% | 主检验有足够尾部 |
| 正向 X⁺ | 481 | 0.21% | 21 个日期、8 个 target、25 家公司；集中在 2017-09-11–19、2019-07-09、2019-07-18–08-06；L>42 后 X⁺ 全为 0 |

所以**主检验只能是负向**；正向是附录/描述，不能解读为"正侧没有反应"。

### 3.5 结果与读法

**S0：** 三个 outcome 全部逐系数 0 差异，验证门 PASS。

**S1（样条替代 Lbin）：**

- Du 的 Z⁻：0.001537 → **0.001653（t 2.42）**；
- Dminus 的 Z⁻：0.001495 → **0.002015（t 2.34）**；
- Z⁺ 仍然 null。
- 读法：**M2 的负向关联不是 Lbin 阶梯造成的**，换成灵活久期基线后甚至略强。这是继续做 kink 的前提。

**S2/S3（负向 kink，主检验）：**

| 规格 | outcome | W⁻（带内） | X⁻（带外超额） | X⁻ 95% CI | 双尾 p |
|---|---|---:|---:|---|---:|
| S2（Lbin） | Du | 0.000279（t 0.28） | **0.003590（t 1.88）** | [−0.00014, 0.00732] | 0.0597 |
| **S3（样条）** | **Du** | **0.000268（t 0.23）** | **0.003698（t 1.94）** | [−0.00004, 0.00744] | **0.0529** |
| S3 | Dd | −0.000680（t −0.49） | 0.000158（t 0.12） | [−0.00241, 0.00273] | 0.904 |
| S3 | Dminus | 0.000948（t 0.56） | 0.003540（t 1.57） | [−0.00088, 0.00796] | 0.117 |

假设检验：

| 规格 | outcome | 带内=0 | 带外额外=0 | 无 kink（β₁=β₂） |
|---|---|---:|---:|---:|
| S2 | Du | p 0.782 | p 0.060 | p 0.214 |
| S3 | Du | p 0.815 | p 0.053 | p 0.208 |
| S3 | Dminus | p 0.577 | p 0.117 | p 0.466 |

**怎么读这些数：**

1. **带内斜率确实接近 0**：0.00027（每 100bp 多 0.027pp），p 0.78–0.82。这个方向与导师的假设一致。
2. **带外额外斜率方向为正但只是边际**：0.00370 意味着带外每多 100bp 负向偏离，上调概率 +0.37pp；带外总斜率 = β₁+β₂ = **0.00397**，约 0.40pp/100bp。对比：带内 0.027pp/100bp，M2 全程平均 0.154pp/100bp。也就是"带内几乎平、带外明显陡"的形状。
3. **但 CI 很宽**：[−0.00004, 0.00744]。单尾 p≈0.026–0.030 只是"方向性描述"，预注册的判据是双尾；不能事后改成单尾当确认。
4. **最关键的否定性结果：无 kink 检验 p≈0.21，不能拒绝"一条直线"。** 数据同时与"带内平、带外陡"和"从头到尾缓慢上升"相容。这是"带内≈0"不能升级为"确认带内不反应"的根本原因——**一个几乎水平的低斜率 + 尾部凸起，本来就和线性很难区分。**
5. S2 vs S3 几乎一样 → kink 不是 Lbin 的 artifact；但这只是排除了一种解释，不是确认。
6. S4：四组分别估，Du 只有 43–105 组的 X⁻ 显著（0.0097，t 2.04）；联合等号检验 Du p=0.318（within 0.838 / extra 0.180 / total 0.126）、Dminus p=0.164、Dd p=0.441 → **不能拒绝 L 不变性**，但也没有功效去拒绝异质性。S4 没有让 kink 更清楚，只说明"与共同斜率不矛盾"。

### 3.6 稳健性：为什么它否掉了"1.96 特殊"

**(1) 带宽敏感性（S3，负向，Du）：**

| m | 带外占比 | β₂⁻ | p | 等号检验 p |
|---:|---:|---:|---:|---:|
| 1.00 | 18.35% | 0.002294 | **0.0237** | 0.315 |
| 1.50 | 9.73% | 0.002607 | 0.0610 | 0.374 |
| **1.96** | **5.98%** | **0.003698** | **0.0526** | **0.208** |
| 2.58 | 3.89% | 0.006277 | 0.0475 | 0.108 |
| 3.00 | 2.71% | 0.009924 | **0.0397** | 0.0689 |

- 符号全为正：**"负向尾部有正响应"这件事是稳的**。
- 但 β₂ **随带宽单调上升**（0.0023 → 0.0099），等号检验 p **单调下降**（0.315 → 0.069）。如果真有一个 1.96 的折点，c ≥ 1.96 之后带外斜率应该大致不变；实际不是。
- 这个模式的正确读法：**数据更像"平滑/凸的响应"，而不是"在 1.96 处的一次折弯"。** 带宽越大，X 只覆盖更极端的尾部，折线的"带外斜率"自然更陡。
- 顺带：1.0 和 3.0 的 p 比 1.96 还小。如果按 p 值挑阈值，会挑到别的值——这正是"阈值不唯一"的含义。

**(2) 分箱 profile（负向，Du）：**

| 箱 | N | 日期 | 修订率 | 95% CI |
|---|---:|---:|---:|---|
| [0,0.5) | 183,359 | 1,204 | 0.637% | [0.560%, 0.714%] |
| [0.5,1) | 29,637 | 646 | **1.181%** | [0.911%, 1.451%] |
| [1,1.5) | 7,366 | 389 | 0.855% | [0.517%, 1.193%] |
| [1.5,2) | 4,453 | 303 | 0.808% | [0.318%, 1.300%] |
| [2,3) | 2,073 | 68 | **2.750%** | [1.557%, 3.943%] |
| [3,∞) | 3 | 1 | 0 | — |

- 不是"带内平、带外升"：先升（[0.5,1)）、再降（[1,2)）、再跳（[2,3)）。
- [2,3) 只有 2,073 行 / 68 个日期，CI 很宽；[3,∞) 只有 3 个观测。
- 它是未调整的描述（混合了 L、target、horizon 构成），不是正式检验；但作为 model-free 检查，它**没有**在 1.96 附近显示出清晰的断点。

**(3) 多重比较：** `kink_tests.csv` 有 48 个检验、`key_coefficients.csv` 36 个系数、带宽敏感性 15 个 p 值。如果按 Bonferroni（0.05/200 ≈ 0.00025）或甚至 Holm 来要求，**没有一项能过**。所以"X⁻ 的 p≈0.05"必须放在"我做了很多检验"的语境里读；这也是作者不把它写成确认的原因之一。

### 3.7 作者自己的结论与下一步

`RESULTS.md` §4/§6 的原话：

- 负向 kink "directionally consistent with the professor's hypothesis"，但 "only marginal"；
- "cannot be distinguished from a linear slope"；
- "the honest summary: **suggestive support, not confirmation**"；
- robustness "do not justify a unique 1.96 threshold / sharp two-state story"；"more consistent with a smoothly increasing/convex relationship"；
- 下一步不是在这个样本上继续加规格，而是提高功效/换识别：pooled one-sided negative kink 作为主检验、正侧改成 episode-level 分析、换带宽/测量。

这句话"**more specifications will not create the missing power**"是整个模块里最重要的方法论判断。它把"再加一个规格看看"这条路关掉了，也解释了为什么作者没有继续调参。

### 3.8 已知问题（读结果时要打折的地方）

| 问题 | 事实 | 影响 |
|---|---|---|
| S4 是事后规格 | 预注册 `specs.json` 写 kink×8 Lbin；实际是四粗组 + 事后加的 group dummies；旧版未归档 | "L-invariance 不能拒绝"建立在事后规格上；审计 P0-2 |
| S0 不是独立验证 | S0 与 M2 共用 `bridge.py` | 验证的是数据/包装，不是估计器 |
| 两向聚类未跑 | spec 承诺 date×company；实际 `cluster: ["date"]` | 标准误可能偏小 |
| 样条结点敏感性未跑 | `knots.json` 有 3/5 knots 配置；`output/results` 无对应文件 | "样条选择不影响结论"未兑现 |
| `verify_models.py` 不存在 | 两个模块的 spec 都要求独立 verifier | 独立复核缺位 |
| binned profile 丢 L=1 | 5,287 行因 c=0 被静默丢弃，N=226,891 | 描述性检查的样本不是全样本 |
| 正侧 episode 数表述不一 | 输出有 3 行（两个 cluster + 一个单日），RESULTS 写 "two episodes" | 细节不一致 |
| config 与实跑带宽不一致 | config 写 [1.5, 2.0, 2.58]；实跑 [1.0, 1.5, 1.96, 2.58, 3.0] | 文档漂移 |
| 状态段过时 | README/SPEC 仍写 builder "to be run/validated" | 文档漂移（审计 P2） |

这些大部分在模块文档里被承认或可复核；**S4 的事后性**是唯一没有在 RESULTS 里充分披露的结构性问题。

---

## 4. 模块 B：M2 intensive state

### 4.1 起点：从"是否修订"到"修订多少"

M2 extensive 的因变量是"是否修订"（0/1）。Intensive margin 换一个样本：**条件在 D=1（确实发生修订）**，问"这次修订多大"。4,398 次修订（Du 1,681 / Dd 2,717），762 个日期，79 家公司，20 个季度，2017-01-12–2021-12-28。Y = 10,000·(ln F_t − ln F_{t−1})，单位 bp，均值 −32.6bp，SD 286.4bp。

Intensive 基线（同样 RHS/FE/controls，date-clustered CR1）：

| 项 | 系数（bp） | t |
|---|---:|---:|
| Z⁺ | **−49.08** | −2.02 |
| Z⁻ | **+18.88** | 2.20 |

- 读法：累计正向偏离越大，修订越偏负（往回修）；累计负向偏离越大，修订越偏正。
- **但基线模块自己就警告**：|Y| 上这两个系数都不显著（Z⁺ +5.73，t 0.25；Z⁻ +11.89，t 1.43），所以 signed 的结果**部分是方向构成**（上调 vs 下调的混合），不是"修订规模更大"。这一点很重要，因为 B 模块后面也会遇到同一个问题。

B 的问题：**市场波动状态（state）会不会改变修订行为？** 拆成两个层次：

- **level**：高波动状态下的修订规模/方向构成是否不同？（I1）
- **slope**：状态是否改变"修订幅度对累计 FD 的敏感度"？（I2，**预注册的主检验**）

预注册的决定很明确：主状态 `rt_state2`、主模型 I2、主系数 λ₊/λ₋、two-sided、不按符号挑、I3 只是扩展不得因为更显著而升级。

### 4.2 第一步工作：三张 state 对照表（+ lag-20 benchmark）

**为什么先做对照表？** state 不是一个可以直接观测的变量，而是一个构造："波动状态"可以从季度已实现波动、20 日滚动波动、市场收益 HMM、日度 FD HMM 等不同角度定义。选错了，后面的交互项就没有意义。所以先把候选 state 放在同一个框架下比较，再选主状态。

**共同框架**：借用 Isaac 论文的五条事实（Facts I–V）作为外部验证标准——

1. 高波动 → 修订频率更高？
2. 高波动 → 修订幅度更大？
3. 高波动 → 与共识更不一致（alignment 更低）？
4. 高波动 → 预测更不准（RMSE 更高）？
5. 高波动 → 分歧（disagreement）更大？

五个 outcome 在同一 panel 上算：Revision Frequency、Revision Size（平均绝对修订 bp）、Forecast Accuracy（RMSE bp）、Forecast Disagreement（同日×target 的横截面 SD）、Consensus Alignment（下调修订对共识 gap 的斜率）。每个 state 都做 real_time（当期至今）和 lag（上一期）两个时序口径，以及 filtered/smoothed/top30%/2-state/3-state 等变体。

共同的 panel：307,758 行、5,868 次修订、24 个季度（2016Q1–2021Q4）、1,461 个观测日。**注意：这个 panel 和下游回归的 232,178 行 / 4,398 次修订 / 2017–2021 不是同一个样本**——这是审计 P0-4 的核心。

**(1) 季度波动（qvol）表**

- 定义：季度内日度对数收益的标准差 ×10,000（bp）；2-state = 全样本前 30% 的季度为高（24 个季度 → 7 个高，cutoff **27.63bp**）；3-state = q25/q75（19.91 / 28.16bp）。
- real-time 状态：从当季开始到 t−1 的已实现波动；至少 10 个日收益，否则用上一季度标签（spec 写 5，代码 `MIN_QTD=10`，见 §4.8）。
- 结果（real_time，高 − 低）：Size **+76.3bp（SE 11.5）**、Disagreement **+55.9（2.4）**、Accuracy **−46.6（6.7）**、Frequency **0.00（0.12）**、Consensus −0.0004（0.0002，p≈0.06）。
- 关键警告：**lag 口径下 Size 反号**（−19.3），说明"高波动修订更大"这个结果对时序口径敏感；3-state 下 Size/Disagreement/Consensus 单调，Frequency 单调反向。
- 这已经暴露了一个重要事实：**论文的 Fact I（频率）和 Fact IV（精度）在本项目复现不出来**；Fact II（规模）、V（分歧）、部分 Fact III（alignment）复现。

**(2) 市场收益 HMM 表**

- 为什么用 HMM：波动是潜在状态，HMM 用状态依赖的均值和方差去拟合日度收益。
- 主模型 order 0（`MarkovRegression`，state-specific mean+variance，常数转移）；order 1（共同 AR 系数）作稳健性。BIC 选 order 0（−149.39 vs −149.08）。
- 高波动状态 sd 0.370% vs 低 0.146%（方差比约 6.4），持续期 5.08 vs 9.50 天；**这是一个短促的波动尖峰状态，不是季度级 regime**。
- 主状态：滞后的 filtered P(high)>0.5（real-time）；top30%、smoothed、order1、季度聚合作稳健性。
- 结果（主）：Size **+54.8（11.6）**、Frequency **+0.26（0.14，边际）**、Disagreement **+17.2（2.8）**、Accuracy +6.0（7.1，零）、Consensus 方向反了且不显著。
- 季度聚合后（7 个高季度：2018Q1–Q4、2020Q1、2020Q4、2021Q1）：Size **+74.4**、Disagreement **+47.6**、Consensus **−0.0008**（显著），与季度波动/lag-20 几乎一样。季度聚合概率和已实现季度波动的相关是 **0.919**。
- 模块自己的结论："**state frequency and aggregation matter more than the specific estimator**"——日频 HMM 状态太短太噪，季度聚合后才像"论文里的波动 regime"。

**(3) 日度 FD HMM 表**

- 为什么做：把之前项目里"日度 FD 的水平偏离 HMM"工作迁移到同一框架。2-state HMM、AR(1) 共同系数、状态依赖均值+方差。
- 状态解释：calm（均值 +0.369bp/day，sd 2.89）vs **stress（均值 −2.832bp/day，sd 9.13）**；持续期 16.2 / 8.3 天；stress 概率均值 0.330；BIC 7312.64（3-state 更低 7250.44，留给下一步）。
- 结果：Size **+26.6（13.6，边际）**、Disagreement **+28.7（3.2）**、Frequency +0.08（0.15）、Accuracy −4.1（8.2）、Consensus −0.0003（ns）。信号比三个波动类状态都弱。
- 模块自己的结论：**FD-HMM 不是市场波动状态，而是"政策偏离/压力"状态**（stress 期 = FD 低均值 + 高方差，与逆周期因子/贸易战/疫情等事件对齐），它与修订可能机械相关，因此**没有进入主状态，也没有进入 B 的稳健性表**（B 的稳健性状态是 lag、expanding、HMM 季度、lag-20 四个）。

**(4) lag-20 benchmark（不是独立文件夹）**

- 用 FE 面板里的 `px_close_1d_volatility_20d_lag1_fixing_day` 做季度均值，top 30% 切（28.22bp，7 个高季度）。
- 结果：Size **+88.9（12.6）**、Disagreement +47.3、Consensus −0.0008。
- 与季度波动高状态重叠 6/7、季度相关 0.94 → **季度波动不是特殊构造**；Fact I/IV 不复现也不是"用了季度而不是 20 日"造成的。
- 这个 benchmark 直接放在 qvol 表下面，没有单独建 comparison table；`state comparison table 20 day rolling/` 文件夹实际装的是 Isaac 复刻模块，是对照表的数据来源之一，不是一个对照表。

**(5) 五状态共同样本对照（FD-HMM 表的 B 部分）**

2017–2021 共同样本上，五个 state 的 high−low：

| Outcome | 季度波动 | lag-20 | 市场 HMM（日） | 市场 HMM（季度） | FD-HMM |
|---|---:|---:|---:|---:|---:|
| Frequency | 0.04 | 0.09 | 0.23 | −0.06 | 0.08 |
| Size | **79.4** | **84.3** | **56.8** | **67.9** | 26.6 |
| Accuracy | **−75.5** | **−46.0** | −12.3 | **−33.7** | −4.1 |
| Disagreement | **55.7** | **44.2** | **14.9** | **44.5** | **28.7** |
| Consensus | **−0.0006** | **−0.0009** | 0.0000 | **−0.0009** | −0.0003 |

**这张表是 state 选择工作的真正产出**：

- Size 和 Disagreement 在所有波动类状态里方向一致且显著 → Fact II/V 是稳的；
- Frequency 全部接近 0、Accuracy 全部负/零 → **Fact I/IV 在 FX/fixing 上不复现**，不是 state 测量的问题；
- 日频 HMM 的 Size/Disagreement 明显比其他状态小 → 状态频率/聚合比估计方法更重要；
- FD-HMM 最弱且概念不同 → 被排除。

### 4.3 从对照表到主状态的选择逻辑

主状态选 **`rt_state2`（季度波动 2-state，current-quarter-to-date，全样本 top-30% cutoff）**，理由：

1. **可实时观测**：qtd 已实现波动是每天都能算的；HMM 的 filtered 概率也可以实时，但依赖全样本估计的参数，解释更绕。
2. **信号强且与论文事实对齐**：Size +76.3、Disagreement +55.9，是几个状态里最干净的之一。
3. **测量简单、可复制**：一个阈值 + 一个波动率，不需要 HMM 拟合。
4. **HMM 季度只作 measurement robustness**：因为 HMM 参数是全样本估计的，且季度聚合本身用了整季平均（有前视），不能进主表。
5. **FD-HMM 排除**：它是政策偏离状态，不是外生的市场波动状态；与修订可能机械相关。

这个选择逻辑本身是合理的，但审计发现它**没有完全兑现**：

- 阈值是**全样本**的（27.63bp），不是 real-time 的 expanding/rolling cutoff → 主规格不是完全实时；
- 对照表用 307,758 行 / 5,868 次修订 / 含 2016；回归用 232,178 / 4,398 / 2017–2021 → 选 state 的证据和用 state 的样本不一致；
- HMM 参数全样本、smoothed 用未来信息（只作描述）；
- 没有做跨 state 的一致性统计（κ / agreement / confusion）——"高波动"在不同定义下是否指同一批日期，没有量化。

### 4.4 第二步工作：intensive state 回归 I0–I3

**样本构建（`code/build_state_sample.py`）**

- 源样本：`Baseline Regression M2 intensive margin/output/signed_revision_sample.csv.gz`（D=1，4,398 行）；
- 从 M2 parent 合并 L、Zcum（同 key，1:1，丢行即报错）；
- 从 `state comparison table quaterly volatility/output/state_daily.csv` 按 date 合并 `qtd_vol_bp`、`rt_state2`、`lag_state2`、`state2_lag20`；
- 从 HMM 季度表按 `decision_quarter` 合并 `hmm_q_top30`；
- 用 `state_quarters.csv` 的 `full_vol_bp` 构造 expanding cutoff（只用之前季度、至少 8 个季度；qtd 缺失时退回 lag）；
- 构造 kink 变量（c=1.96·σ_LR/100·√(L−1)）、state×Z/W/X 交互、|Y|、1%/99% winsor 版本；
- 写 `state_sample_audit.json`（n、日期、Du/Dd、各状态计数、X⁺/X⁻ 非零数、knot 范围）。

审计数字：n=4,398，dates=762，Du=1,681，Dd=2,717，main state low 2,774 / high 1,624（high 占 **36.9%**，不是 30%），X⁺ 非零 **4**，X⁻ 非零 260，knot 0–5.717，winsor 边界 p1=−742.31 / p99=830.41。

**模型阶梯（`code/run_models.py`）**

| 模型 | exposure | 作用 |
|---|---|---|
| I0 | Z⁺、Z⁻ + Lbin + controls + FE | 精确复现 intensive M2（验证门，max diff 0） |
| I1 | + state_high | 状态主效应：level 是否移动 |
| **I2** | + state_high + state×Z⁺ + state×Z⁻ | **主检验**：FD 斜率是否随状态变 |
| I3 | W⁻、X⁻、state_high、state×W⁻、state×X⁻ + Lbin + controls | 扩展：负向 kink 是否 state-dependent；正侧 X⁺ 只有 4 个修订，不可估 |

另外两个描述性输出：

- **方向分解**：I2 分别在 Du=1 和 Dd=1 子样本上估（不是主检验，只是看构成）；
- **状态稳健性**（`run_state_robustness.py`）：5 种状态测量（main/lag/expanding/HMM 季度/lag-20）× I1/I2 × Y/|Y|，共 28 行。

### 4.5 结果与读法

**I1（状态主效应）：**

| outcome | state_high | SE | t | p |
|---|---:|---:|---:|---:|
| Y（signed，bp） | **−39.33** | 17.38 | −2.26 | 0.024 |
| absY（绝对值，bp） | **+28.92** | 15.12 | 1.91 | 0.056 |

**I2（主检验）：**

| outcome | state | state×Z⁺ | state×Z⁻ |
|---|---:|---:|---:|
| Y | −45.21（t −2.32） | 32.95（t 0.60） | 7.01（t 0.44） |
| absY | 29.83（t 1.61） | −41.06（t −0.65） | 2.59（t 0.17） |

**方向分解（I2，Du / Dd 子样本）：**

| 方向 | state_high | state×Z⁺ | state×Z⁻ | n |
|---|---:|---:|---:|---:|
| Du | −9.46（t −0.32） | −47.54（t −0.40） | −11.14（t −0.42） | 1,681 |
| Dd | **−57.69（t −3.36）** | 75.29（t 1.15） | 18.66（t 1.28） | 2,717 |

**I3（负向 kink × state）：**

| 项 | 估计 | t | p |
|---|---:|---:|---:|
| W⁻（带内） | 30.75 | 2.11 | 0.035 |
| X⁻（带外） | 21.27 | 0.39 | 0.697 |
| state×W⁻ | 27.61 | 1.25 | 0.210 |
| state×X⁻ | −34.57 | −0.58 | 0.564 |

**怎么读：**

1. **主检验 I2 是 null**：交互项小且不显著。所以"state 改变 FD 斜率"在这个数据里**没有证据**。这是 B 模块最干净的结论，而且在 5 种 state 测量下都成立（见下）。
2. **I1 有一个 level 差**：高波动状态下，signed size 平均低 39bp（更负），|Y| 高 29bp（更大，边际）。这两件事要一起读：**不是"修订更大所以更负"，而是"绝对规模略大 + 方向构成更偏下调"**。
3. **方向分解解释了 I1**：Dd 子样本的 state 效应 −57.7（t −3.36），Du 子样本 −9.5（ns）。高波动时下调修订更负 → signed 均值下降；同时绝对规模略升。**"driven by Dd"是描述性分解，不是检验**——Du−Dd 系数差 48.2、SE≈34，不显著（审计 P0-3 指出没有正式做 equality test）。
4. **I3 是扩展不是主结果**：W⁻ 显著（30.75，t 2.11）说明 intensive margin 上带内累计偏离与修订幅度正相关；但 X⁻ 和交互都不显著。I3 的 |Y| 版本里有一个 **state×W⁻ = 54.18（p 0.016）** 没有写进 RESULTS.md（审计 D4）。这提醒：I3 的表格是选报的，不是完整的。
5. **状态稳健性：**

| 状态 | I1 Y | I1 absY | I2 Y state×Z⁺ | I2 Y state×Z⁻ |
|---|---:|---:|---:|---:|
| 主 `rt_state2` | −39.33（−2.26） | +28.92（1.91） | 32.95（0.60） | 7.01（0.44） |
| expanding `exp_state2` | −27.86（−1.36） | +33.10（2.03） | 21.61（0.39） | 6.47（0.40） |
| lag `lag_state2` | 不可识别（季度 FE） | 不可识别 | 65.22（1.00） | 22.98（1.16） |
| HMM `hmm_q_top30` | 不可识别（季度 FE） | 不可识别 | 19.37（0.38） | −6.96（−0.41） |
| lag-20 `lag20_state2` | 不可识别（季度 FE） | 不可识别 | 49.73（1.08） | −17.65（−0.98） |

- I2 在全表几乎都是 null；唯一例外是 lag-20 的 |Y| state×Z⁺ = −97.15（t −2.08，p 0.038），在 28 个检验里孤立，不能当模式。
- 季度级状态（lag/HMM/lag-20）的**主效应被 quarter FE 吸收**，只剩交互可识别；所以"状态主效应"的比较只在 `rt_state2` 和 `exp_state2` 两个有 within-quarter 变化的测量上做得了。

### 4.6 为什么"state 影响水平"这句话要打折

这是 B 模块最容易被误读的地方。用户看到的版本是"高波动状态下，修订幅度更负（−39.3bp）但绝对值更大（+28.9bp）"。更准确的读法是：

**(1) 这个"−39.3"是控制后的条件系数，不是原始均值差。**

原始 D=1 样本里：

| 组别 | 高状态 | 低状态 | 高−低 |
|---|---:|---:|---:|
| mean Y（signed，bp） | +5.00 | −54.56 | **+59.56** |
| mean absY（bp） | 264.21 | 179.38 | **+84.83** |

也就是说：**未经控制时，高波动状态的 signed 修订平均更"正"（更少下调/更多上调），而不是更负。** 加上 M2 的完整控制集后，系数才变成 −39.3 ——**方向反了**。

**(2) 这个反号是"控制集组合"的产物，不是稳健事实。** 内部复核（`审计核对_2026-11-26.md` §3.1，未保存成输出文件）的结果：

| 规格 | state_high（Y） | t |
|---|---:|---:|
| 完整控制（I1） | −39.33 | −2.26 |
| 去掉 `vol_z` | −18.75 | −1.20 |
| 去掉 Z± | −27.02 | −1.63 |
| 只留 FE + Lbin + state | **+32.29** | 1.51 |

换句话说：**"高波动 → 更负的 signed size"不是数据里的原始事实，而是"控制集里放了什么"的函数。** 审计把它列为 P0：README/RESULTS 没有披露这一点。

**(3) 为什么会反号？** 高波动时期同时伴随着：更多下调修订（方向构成变化）、更大的共识 gap（G⁻）、更大的累计偏离（Z⁻）、更高的 vol_z。这些变量与 state 和 Y 都相关。控制它们之后，state 系数测的是"在同样的 FD/共识/波动控制下，高波动季度里的条件均值差"——这是一个很窄的、依赖函数形式的对象，不再是"高波动时修订更负"这种直觉陈述。

**(4) 所以 defensible 的结论只有两条：**

- **I2：没有 state-dependent FD 斜率的证据**（这个跨 5 种状态都稳）；
- **描述性**：高波动状态下，Dd 的修订规模更负、|Y| 略大；但这是条件构成描述，对控制集敏感，不能写成稳健事实。

`RESULTS.md` 的 "state affects the level/composition of size" 这句，严格说应该降级为 "we find a conditional level difference that is concentrated in Dd, but it reverses sign relative to the raw difference and is sensitive to the control set"。

### 4.7 识别与样本的硬约束

1. **quarter FE 会吸收任何季度级 state 的主效应。** 这是为什么主状态必须是 qtd（季度内变化）的；但 qtd 的阈值又是全样本的 → 主规格不是完全 real-time。这两个约束是相互拉扯的。
2. **样本不一致。** state 表：307,758 行 / 5,868 次修订 / 24 个季度（含 2016）；回归：232,178 行 / 4,398 次修订 / 2017–2021。选 state 的证据不能直接支撑用 state 的回归。
3. **17.46% 的行（768 / 4,398）用了 lag fallback**（qtd 日收益 < 10 天），其中 241 行 n_prev=0。这些行不是真正的 qtd 状态。
4. **expanding state 前 8 个季度没有 cutoff**：全部 2017 年的 1,069 次修订被机械地归为 low。expanding 稳健性在 2017 年是无效的。
5. **high 占比 36.9% 而不是 30%**：30% 是季度层面（7/24），行层面因为高波动季度观测更多、qtd 状态在季度内切换，占比更高。
6. **HMM 参数、阈值都是全样本估计的** → look-ahead；smoothed 概率直接用未来信息（只作描述）。

### 4.8 已知问题

| 问题 | 事实 | 影响 |
|---|---|---|
| I3 漏报 | absY 的 state×W⁻ = 54.18（p 0.016）未写进 RESULTS | 扩展结果选择性报告 |
| Du−Dd 差异未检验 | "driven by Dd" 只是分样本描述；差 48.2、SE≈34，不显著 | 构成故事没有统计支撑 |
| 无 run_metadata | intensive 模块没有记录命令/时间/哈希 | 复现性弱于 A 模块 |
| README 声称的 `kink_tests.csv` 不存在 | 文件系统里没有 | 文档与输出不一致 |
| spec 与代码不一致 | spec 写 min 5 个日收益，代码 `MIN_QTD=10` | fallback 规则描述错误 |
| 无 `verify_models.py` | spec 要求独立 verifier | 独立复核缺位 |
| 两向聚类未跑 | spec 承诺 date×company | 标准误问题 |
| 空目录 | `docs/`、`output/figures/` 为空 | 交付物不完整 |
| 阈值/HMM 全样本 | 见 §4.7 | look-ahead |
| 2017 机械 low | 见 §4.7 | expanding 稳健性无效 |

---

## 5. 合起来：证据地图（能写什么、不能写什么）

| 主张 | 支持证据 | 强度 | 不能说什么 |
|---|---|---|---|
| 负向累计偏离与上调概率正相关 | M2（0.00154，t 2.61）；S1 换成样条后 0.00165（t 2.42）；S0 复现门 PASS | **较稳**（M2 主结果，两个扩展都没有推翻） | 不能说因果；不能说"机构对政策信号反应" |
| 带内斜率接近 0 | S3 W⁻ 0.00027，p 0.78–0.82；5 个带宽下 β₁ 都在 ±0.00045 | 与数据一致 | 不能说"证明了带内不反应"——线性模型同样不能被拒绝（p 0.21） |
| 带外额外斜率为正 | S3 X⁻ 0.00370（t 1.94，p 0.053）；5 个带宽符号全正；Dminus 同向 | 方向稳、显著边际 | 不能当确认；正侧完全不可识别（481 行/21 天/两个 episode） |
| 1.96 是特殊阈值 | 带宽敏感性：β₂ 随 c 单调升（0.0023→0.0099）；分箱非单调；等号 p 随 c 下降 | **被数据反对** | 不能写 "sharp threshold at 1.96"；更像 smooth/convex |
| 响应与 L 无关（L-invariance） | S4 联合等号不拒绝（Du joint p 0.318）；但 S4 是事后规格、旧版未归档 | 弱（不能拒绝 ≠ 支持） | 不能说"证明了 L 不变性"；没有功效检测异质性 |
| state 改变 FD 斜率 | I2 交互全 null（跨 5 种 state 测量）；唯一孤立例外 lag20 | **较稳的 null** | 不能写 "state-dependent response" |
| state 影响修订水平/构成 | I1 −39.3（t −2.26）、absY +28.9（t 1.91）；Dd 主导 | **脆弱**：raw +59.6 反号；去 vol_z 后 −18.75（ns）；只留 FE+Lbin+state 时 +32.29 | 不能写"高波动 → 更负修订"作为稳健事实；不能写"state 影响水平"而不加条件 |
| 论文五事实在本项目复现 | Size/Disagreement 全 state 正向；Frequency/Accuracy 不复现 | 较稳的描述性 | 不能把 Fact I/IV 的失败解释成 state 测量问题（四个 state 都一样） |

**如果现在要写一页 paper 的"结果"段，建议的三句话：**

1. "控制久期后，负向累计偏离与上调概率正相关（M2：0.00154，t 2.61），换成灵活久期样条后稳健（0.00165，t 2.42）；正向侧无关联。"
2. "把 1.96σ_LR√m 噪声带作为折线结点，带内斜率接近 0（p≈0.8），带外额外斜率方向为正但只是边际（0.0037，t 1.94，双尾 p 0.053）；'无 kink'检验不能拒绝（p 0.21），且带外斜率随带宽单调上升、原始分箱非单调，因此数据更像平滑/凸响应，而不是 1.96 处的 sharp threshold。"
3. "在 intensive margin（D=1）上，没有证据表明市场波动状态改变修订幅度对累计 FD 的弹性（I2 交互全 null，跨 5 种状态测量）；高波动状态下 Dd 的修订更负、|Y| 略大，但该水平差在控制前后方向相反、对控制集敏感，只能作为条件描述。"

**一页纸（`band_inaction_region_one_pager.docx` / `make_one_pager.py`）的位置**：它是这两个模块的下游传播物，不是模块本身。审计发现它的 fresh/stale 系数（fresh_neg −0.0091、Xminus_fresh −0.0876、Xminus_stale +0.0035）和"30 stale / 0 fresh"**在整个磁盘上找不到生成代码或输出**，只硬编码在 `make_one_pager.py`；本该存放该诊断的 `Baseline Regression M2 C-kink Band Diagnostics/` 是空目录。而且一页纸没有引用 A 模块 robustness 的负结果（1.96 不特殊、分箱非单调、无 kink p≈0.21）。所以**一页纸不能作为 A/B 模块结论的证据**；以模块的 RESULTS.md / ROBUSTNESS_RESULTS.md 为准。

---

## 6. 文件地图与复核路线

### 6.1 先看哪些文件（不重跑）

**A 模块** `Baseline Regression M2 L-spline C-kink (Extensive)/`

| 文件 | 看什么 |
|---|---|
| `REGRESSION_SPECIFICATION.md` | 设计、预注册、检验定义、限制 |
| `RESULTS.md` | 全部结果 + §6 稳健性更新 + §7 S4 |
| `output/results/s0_validation.json` | 复现门（max_abs_diff=0） |
| `output/results/key_coefficients.csv` | S0–S3 关键系数（36 行） |
| `output/results/kink_tests.csv` | 48 个 Wald 检验（primary 列） |
| `output/band_sensitivity.csv` | 5 个带宽 × 3 outcome |
| `robustness check/ROBUSTNESS_RESULTS.md` | 负结果的完整叙述 |
| `robustness check/output/binned_profile.csv` | 分箱 profile |
| `output/regressors/regressor_audit.json` | 恒等式/满秩/覆盖审计 |
| `output/regressors/kink_by_lbin.csv` | 各 Lbin 的 X 覆盖 |
| `output/regressors/positive_exceedance_episodes.csv` | 正侧 3 个 episode |
| `output/results/S4_l_invariance/` | 分组估计 + 等号检验 |
| `output/results/run_metadata.json` | 输入 SHA-256、规格、样本 |

**B 模块** `Baseline Regression M2 intensive state/`

| 文件 | 看什么 |
|---|---|
| `REGRESSION_SPECIFICATION.md` | 状态定义、I0–I3、预注册 |
| `RESULTS.md` | I0–I3 + 方向分解 + §7 状态稳健性 |
| `output/results/i0_validation.json` | 复现门 |
| `output/results/I1_state_main/results.json` | −39.33 / +28.92 |
| `output/results/I2_state_interactions/results.json` | 交互 null |
| `output/results/I3_kink_extension/results.json` | W/X/state 交互（含未报告的 absY 项） |
| `output/results/direction_composition.csv` | Du/Dd 分样本 |
| `output/results/state_robustness.csv` | 5 种状态 × I1/I2 |
| `output/state_sample_audit.json` | 样本、状态计数、X 覆盖、winsor |

**state 对照表**

| 文件夹 | 看什么 |
|---|---|
| `state comparison table quaterly volatility/README.md` + `comparison_table.md` | 主状态定义、五事实、real-time/lag、lag-20 benchmark |
| `state comparision table HMM （market return volatility）/comparison_table_hmm.md` | HMM 诊断、filtered/smoothed/top30%/季度聚合 |
| `state comparison table HMM （daily FD）/comparison_table_fdhmm.md` | FD-HMM 诊断 + **五状态共同样本对照表**（B 部分） |
| `state comparison table 20 day rolling/` | Isaac 2.5 复刻模块（对照表的数据来源），不是对照表本身 |

**上游逻辑**

| 文件 | 看什么 |
|---|---|
| `../lumpy forecast in CNY:USD/ci_analysis/CPR_cumulative_CI_evaluation.md` | 想法一的完整评估、为什么改 kink |
| `../lumpy forecast in CNY:USD/ci_analysis/window_scan_L_evaluation.md` | 想法二的评估、为什么换 scan/HMM |
| `../lumpy forecast in CNY:USD/审计核对_2026-11-26.md` | 外部审计的逐条核对（P0 清单） |
| `../lumpy forecast in CNY:USD cwd/ci_analysis/` 里的 `导师讨论两个想法_评价与实施计划.pdf`、`Intensive_Margin_State_Restriction.pdf` | B 模块的讨论/来源材料（本文档未展开，仅作 provenance） |

### 6.2 建议阅读顺序

1. `ci_analysis/CPR_cumulative_CI_evaluation.md` 的 §0–§5（理解为什么有 A 模块）；
2. A 模块 `REGRESSION_SPECIFICATION.md` → `RESULTS.md` → `ROBUSTNESS_RESULTS.md`（理解 A 的设计和自否）；
3. A 模块 `kink_tests.csv` + `band_sensitivity.csv` + `binned_profile.csv`（自己验证一遍"1.96 不特殊"）；
4. `state comparison table quaterly volatility/README.md`（理解五事实框架）；
5. B 模块 `REGRESSION_SPECIFICATION.md` → `RESULTS.md`；
6. B 模块 `state_robustness.csv` + `direction_composition.csv` + `I3 results.json`（理解 null 和脆弱性）；
7. `审计核对_2026-11-26.md` §P0（理解哪些结论不能外推）。

### 6.3 如果要重跑

A：

```sh
cd ".../Nov 2026/Baseline Regression M2 L-spline C-kink (Extensive)"
/usr/local/bin/python3.13 code/build_regressors.py
/usr/local/bin/python3.13 code/run_models.py
/usr/local/bin/python3.13 code/run_s4_l_invariance.py
cd "robustness check" && /usr/local/bin/python3.13 code/run_band_sensitivity.py && /usr/local/bin/python3.13 code/run_binned_profile.py
```

B：

```sh
cd ".../Nov 2026/Baseline Regression M2 intensive state"
/usr/local/bin/python3.13 code/build_state_sample.py
/usr/local/bin/python3.13 code/run_models.py
```

注意：重跑会覆盖 `output/`；A 的 `run_metadata.json` 和 B 的样本 gz 建议先备份。gzip 的 mtime 不是 0，所以字节级重建不保证。

---

## 7. 如果继续做

**A 模块（作者自己给的下一步 + 审计建议）**

1. 把 **pooled one-sided negative kink** 作为主检验（正侧只有 epilogue，不参与功效计算）；
2. 正侧改成 **episode-level** 分析（2017-09、2019-07/08 两个 cluster + 单日），不要用连续 X⁺；
3. 换 band/measurement：LRV+drift、EWMA/GARCH 条件波动、经验分位数；
4. 补 **spline 结点敏感性**（3/5 knots）和 **two-way clustering**；
5. 归档旧版 S4（8-Lbin / 四组无 dummies），把"事后改规格"变成透明记录；
6. 报告 Holm/Bonferroni 校正后的 p 值。

**B 模块**

1. **共同样本 + past-only cutoff + past-only HMM + 排除 18 个插值日** 重跑 state 表和 intensive state（审计 P0-4/P1-8）；
2. 正式做 **Du−Dd equality test**（P0-3）；
3. state 改成真正 real-time（expanding/rolling cutoff），并把 2017 的机械 low 修掉；
4. 补 `run_metadata.json`、`verify_models.py`、README 声称的 `kink_tests.csv`；
5. 报告 I3 的完整结果（包括 |Y| 的 state×W⁻）；
6. 考虑把 FD-HMM（政策压力）作为独立维度，而不是市场波动的替代。

**共同**

- 保存 fresh/stale diagnostic（一页纸可信度的前提）；
- 统一 top-level README/AGENTS 的状态（现在还写着"baseline 未估计"）；
- 清理空目录（`C-kink Band Diagnostics`、`output/baseline_regression`、intensive 的 `docs/figures`）。

---

## 附录 A：公式卡

```text
# M2（extensive）
Y ∈ {Du, Dd, Du−Dd} = α + β+·Z+ + β−·Z− + Σ_b δ_b·1{L∈b} + γ'Controls + FE + ε
Z = (1/100)·Σ_{τ∈(reset, t−1]} FD_bp(τ)          # 100bp 单位
Controls: G+, G−, prior_log, R+, R−, B+, B−, vol_z
FE: company + decision_quarter + horizon_bin
Inference: date-clustered CR1, t(G−1)

# kink（A）
c = 1.96·(σ_LR/100)·√(L−1),  σ_LR = 11.6955bp
W± = min(Z±, c),  X± = max(Z± − c, 0),  W± + X± = Z±
Y = α + β₁+W+ + β₁−W− + β₂+X+ + β₂−X− + f(L) + γ'Controls + FE + ε
检验: β₁=0; β₂=0; β₁=β₂
S1: f(L) = natural cubic spline, knots 10/30/70/150
S4: 分组 (1–15, 16–42, 43–105, 106+) 各自的 W−/X− 斜率 + 组 dummies + spline

# intensive（B）
Y = 10000·(ln F_t − ln F_{t−1}), 样本 D=1（4,398）
I0: Y = α + β+Z+ + β−Z− + Lbin + γ'Controls + FE + ε
I1: + θ·S
I2: + λ+·S·Z+ + λ−·S·Z−        # 主检验
I3: + W−, X−, S·W−, S·X−        # 扩展
S = 1{rt_state2 = high}，rt_state2 = qtd 已实现波动 > 全样本 top-30% cutoff (27.63bp)
```

## 附录 B：数字速查

**A**

| 项 | 值 |
|---|---:|
| 样本 | 232,178 行 / 1,216 dates / 84 公司 / 20 季度 |
| 修订数 | 4,398（Du 0.72%，Dd 1.17%） |
| σ_LR | 11.6955bp（sd 6.2232，LRV 乘数 3.5319） |
| c | 0.229232·√(L−1)（100bp 单位） |
| X⁻>0 | 13,895（5.98%） |
| X⁺>0 | 481（0.21%），21 dates，8 targets，25 公司 |
| S0 max diff | 0.0 |
| S1 Du Z⁻ | 0.001653（t 2.42） |
| S3 Du W⁻ / X⁻ | 0.000268（t 0.23）/ 0.003698（t 1.94，p 0.0529） |
| S3 Dminus X⁻ | 0.003540（t 1.57，p 0.117） |
| 无 kink p | 0.208（Du，S3） |
| 带宽敏感性 β₂ | 0.002294 → 0.009924（m=1.0 → 3.0） |
| 分箱修订率 | 0.637 / 1.181 / 0.855 / 0.808 / 2.750 / 0% |
| S4 joint equality p | Du 0.318；Dminus 0.164；Dd 0.441 |

**B**

| 项 | 值 |
|---|---:|
| 样本 | 4,398 修订 / 762 dates / 79 公司 / 20 季度 / Y 均值 −32.6bp，SD 286.4bp |
| I0 max diff | 0.0 |
| I1 Y / absY | −39.33（t −2.26）/ +28.92（t 1.91） |
| I2 state×Z⁺ / state×Z⁻ | 32.95（t 0.60）/ 7.01（t 0.44） |
| Dd state / Du state | −57.69（t −3.36）/ −9.46（t −0.32） |
| I3 W⁻ / X⁻ / state×W⁻ / state×X⁻ | 30.75（2.11）/ 21.27（0.39）/ 27.61（1.25）/ −34.57（−0.58） |
| I3 absY state×W⁻（未报告） | 54.18（SE 22.41，p 0.0159） |
| raw high−low Y | +59.56（高 +5.00，低 −54.56） |
| raw high−low absY | +84.83 |
| 高状态占比 | 36.9%（1,624 / 4,398） |
| lag fallback | 768 / 4,398 = 17.46% |
| state 表样本 | 307,758 行 / 5,868 修订 / 24 季度 |
| qvol cutoff | 27.63bp；7/24 高 |
| lag-20 cutoff | 28.22bp；与 qvol 重叠 6/7，相关 0.94 |
| market HMM | BIC −149.39；sd 0.370% vs 0.146%；duration 5.08 vs 9.50 天；季度聚合 7 高季度，与 qvol 相关 0.919 |
| FD-HMM | BIC 7312.64；calm 2.89bp vs stress 9.13bp；mean +0.369 vs −2.832；duration 16.2 vs 8.3 天；stress prob 0.330 |
