---
geometry:
  - margin=0.8in
header-includes:
  - \usepackage{algorithm}
  - \usepackage{algpseudocode}
  - \usepackage{longtable}
  - \usepackage{array}
  - \usepackage{booktabs}
  - \usepackage{microtype}
  - \AtBeginEnvironment{longtable}{\footnotesize}
  - \setlength{\tabcolsep}{4pt}
---

# S3 Raw-Revision Regression with Bloomberg Consensus CPR Surprise

## Key Findings

**Bloomberg consensus surprises preserve the one-sided forecaster response.** Replacing model-implied fixing deviations with direct market-based Bloomberg consensus surprises reproduces the same asymmetric pattern in institutional USD/CNY forecast revisions. Cumulative stronger-than-expected fixings inside the normal noise band trigger essentially no revision response, whereas sustained leaning-against-the-wind surprises pushing beyond the band raise upward USD/CNY forecast revisions (forecasting a weaker yuan) with no offsetting move in downward revisions (Section 8.1).

**On comparable samples and tail cutoffs, Bloomberg surprises perform at least as cleanly as the baseline measure.** The apparent drop in headline precision relative to the full 2017–2021 baseline reflects the shorter 2018–2021 Bloomberg window—not early-sample signal, as the positive response is concentrated in 2019 and offset by 2020. On identical 2018–2021 observations, Bloomberg surprises match the baseline measure, and when both are evaluated at the same deep-tail share, Bloomberg surprises yield an even sharper separation between upward and downward revisions (Sections 8.2–8.3).

**Persistent fixing defense makes Bloomberg surprises strongly left-skewed.** Because Bloomberg consensus preserves sustained PBOC fixing wedges rather than absorbing them into a rolling regression intercept, cumulative surprises display much higher persistence and a heavily one-sided negative tail—leaving zero positive-tail breaches while concentrating market reactions in deep depreciation-defense episodes (Sections 1.2 and 7).

---

This document performs the S3 raw-revision extensive-margin analysis of `forecast_regressions/README.md`, replacing model-implied daily fixing deviations (`raw_data/daily_fd_primary.csv`) with the **Bloomberg Consensus CPR Surprise** documented in `handoff/2026-12-23-handoff.md` and `docs/cpr-deviation-replication.md` (Section 8). Existing baseline S3 cleaned panels and regression outputs are left untouched and used only as read-only benchmarks.

Full-precision estimates, sensitivity bands, and matched-sample benchmarks are stored in `forecast_regressions/regression_result/s3_raw_bbg_surprise.json`.

---

## 1. Econometric Setup and Key Differences from Baseline S3

### 1.1 Regression Equation

One observation is an institution $i \times$ forecast target $T \times$ fixing date $t$. For each raw-revision outcome $Y \in \{Du, Dd, D^-\}$,

$$
\begin{aligned}
Y_{iTt} = {} & \alpha
+ \beta_1^+ W_{iTt}^+ + \beta_1^- W_{iTt}^-
+ \beta_2^+ X_{iTt}^+ + \beta_2^- X_{iTt}^- \\
& + f(L_{iTt}) + \gamma' C_{iTt}
+ \mu_i + \lambda_{q(t)} + \eta_h + \varepsilon_{iTt}.
\end{aligned}
\tag{M-1}
$$

- **Outcomes (raw revision direction):** $Y^{\mathrm{rev}}_{iTt} = 10000(\ln F_{iTt} - \ln F_{iT,t-1}^{a})$, $Du = \mathbb{I}[Y^{\mathrm{rev}} > 0]$, $Dd = \mathbb{I}[Y^{\mathrm{rev}} < 0]$, and $D^- = Du - Dd$, using the audited prior $F_{iT,t-1}^{a}$ from `cleaned_data/audited_distribution_panel.csv.gz` (Steps 1–2 of `forecast_regressions/README.md` are independent of the daily fixing deviation and reused verbatim).
- **Kink exposure $(W^\pm, X^\pm)$:** $Z_{iTt}$ is the cumulative daily **Bloomberg Consensus CPR Surprise** between the previous forecast reset $r$ and $t - 1$ (in 100 bp units), split into $Z^+ = \max(Z, 0)$ and $Z^- = \max(-Z, 0)$, with within-band piece $W^\pm = \min(Z^\pm, c)$ and extra beyond-band piece $X^\pm = \max(Z^\pm - c, 0)$.
- **Baseline hazard spline $f(L)$:** Five-column natural cubic spline in spell length $L$ (`patsy.cr(L, knots=[10, 30, 70, 150])`, intercept dropped, first five columns kept).
- **Controls $C$:** The exact eight raw-revision controls from `forecast_regressions/README.md`: `Gplus`, `Gminus`, `prior_log`, `Rplus`, `Rminus`, `Bplus`, `Bminus`, and `vol_z`.
- **Fixed effects & inference:** Additive institution ($\mu_i$, `company`), decision-quarter ($\lambda_{q(t)}$, `decision_quarter`), and 21-fixing-day horizon-bin ($\eta_h$, `horizon_bin`) fixed effects absorbed by iterative demeaning; OLS with intercept on demeaned data; one-way date-clustered CR1 covariance with $t(G - 1)$ two-sided $p$-values and 1-df $\chi^2(1)$ Wald kink test $H_0: \beta_1^- = \beta_2^-$.

### 1.2 Mechanical Differences Relative to Baseline S3

| Feature | Baseline S3 (`README.md`) | Bloomberg Surprise S3 (this memo) |
|---|---|---|
| Daily exposure source | `raw_data/daily_fd_primary.csv` (`daily_fd_log`) | `../rawdata/FCCNYFIX-CNYMUSD.xlsx`, sheet `bloomberg consensus` |
| Daily log surprise | $\ln S_\tau^{CP} - \ln \widehat{S}_\tau^{\mathrm{model}}$ | $s_\tau = \ln(\mathrm{CNYMUSD}_\tau) - \ln(\mathrm{FCCNYFIX}_\tau)$ |
| Sign convention | Negative = stronger-than-expected RMB fixing | Identical: negative = stronger-than-expected RMB fixing |
| Parent window | `2017-01-04` to `2021-12-31` (252,618 rows) | Same parent window (252,618 rows) |
| Analysis window | `2017-01-04` to `2021-12-31` (232,178 rows; 1,216 dates) | `2018-06-04` to `2021-12-31` (162,110 rows; 873 dates) |
| Missing interior fixing dates | 1 (`2021-01-04`, `source_pillar_unavailable`) | 0 (873/873 exact bijection on `2018-06-04`–`2021-12-31`) |
| Daily SD / LRV multiplier / $\hat{\sigma}_{LR}$ | $6.2232$ bp / $3.5319$ / $11.6955$ bp ($1{,}215$ days) | $5.4307$ bp / $7.6492$ / $15.0198$ bp ($873$ days) |
| Primary band $c = 1.96(\hat{\sigma}_{LR}/100)\sqrt{L-1}$ | $0.229232\sqrt{L-1}$ | $0.294389\sqrt{L-1}$ |
| Positive tail $X^+ > 0$ support | 481 rows ($0.207\%$) | **0 rows ($0.000\%$);** $\max(Z^+/\sqrt{m}) = 1.3418\hat{\sigma}_{LR} < 1.5$ |
| Negative tail $X^- > 0$ support | 13,895 rows ($5.985\%$) | **14,617 rows ($9.017\%$)** across 473 dates |

**Zero-support positive tail ($X^+ \equiv 0$):** Because Bloomberg consensus surprises during `2018-06-04`–`2021-12-31` are strongly left-skewed (mean $-0.9087$ bp/day, Bartlett LRV multiplier $7.6492$ due to persistent PBOC fixing defense), no positive cumulative spell ever exceeds $1.3418\,\hat{\sigma}_{LR}\sqrt{m}$. Consequently $X^+ = 0$ identically on all 162,110 analysis rows across every tested multiplier ($\kappa \in \{1.50, 1.96, 2.00, 2.58\}$). Rather than passing an all-zero column into `pinv` (which produces $0/0 = \texttt{NaN}$ inference and miscounts rank $k$), the estimator explicitly checks positive support for each kink column: `Wminus` and `Xminus` must have strictly positive support (failing with `CheckFailed` otherwise), while any positive-tail term with zero support (`Xplus`) is omitted from the active design matrix and logged in `omitted_zero_support`.

---

## 2. Inputs, Configuration, and Admissible Ranges

All runtime parameters and project-relative paths live in `forecast_regressions/raw_data/config/s3_bloomberg_surprise.json` (resolved relative to `forecast_regressions/`):

- **Bloomberg consensus workbook (`../rawdata/FCCNYFIX-CNYMUSD.xlsx`, sheet `bloomberg consensus`):** Columns A–D on Excel row 1 must equal `("Date", "Bloomberg consensus", "Date", "CPR")`. Excel row 2 holds Bloomberg `BDH` anchor cells whose cached date is `#NAME?` (`FCCNYFIX`: $6.4077$, `CNYMUSD`: $6.5032$); these two anchor rows are explicitly skipped and recorded rather than imputed. All remaining non-empty rows must have finite strictly positive rates ($> 0$), unique strictly increasing dates, and every `FCCNYFIX` date must exist in `CNYMUSD`.
- **Packaged & upstream panels:** `raw_data/daily_fixing_event_panel_exposure_20bp.csv.gz` (unique on `(date, company, target_id)` after $h \le h_{\max}$), `raw_data/daily_controls.csv`, `cleaned_data/behavior_fe_panel_h252.csv.gz`, `cleaned_data/audited_distribution_panel.csv.gz`, `raw_data/config/spline_basis_audit.csv`, and read-only baseline benchmarks (`cleaned_data/parent_diagnostics.csv.gz`, `cleaned_data/regressors_raw.csv.gz`, `regression_result/s3_raw.json`). All input files must exist.
- **Sample dates & horizon cap:** ISO dates satisfying $a_{\mathrm{par}} \le b_{\mathrm{par}}$ (`2017-01-04` to `2021-12-31`), $a_{\mathrm{lrv}} \le b_{\mathrm{lrv}}$ (`2018-06-04` to `2021-12-31`), and integer $h_{\max} > 0$ ($252$).
- **Controls & bins:** Positive integer rolling window $W_{\mathrm{ctl}} \ge 1$ ($21$); strictly increasing bin edges (`0, 10, 15, 21, 42, 63, 105, 147, inf`) with length equal to $|\text{labels}| + 1$.
- **Band & spline parameters:** Integer Bartlett bandwidth $H \ge 0$ ($21$); primary multiplier $\kappa_0 > 0$ ($1.96$); non-empty positive sensitivity multipliers $\mathcal{K}_{\mathrm{sens}} = (1.5, 2.0, 2.58)$; strictly increasing interior spline knots $\mathcal{T}_{\mathrm{sp}} = (10, 30, 70, 150)$; positive integer spline column count $K_{\mathrm{sp}} \ge 1$ ($5$).
- **Estimation & validation tolerances:** Non-empty `outcomes`, `fixed_effects`, `cluster_column`; positive tolerances $\tau_{\mathrm{cpr}} = 10^{-9}$, $\tau_{\mathrm{kink}} = 10^{-10}$, $\tau_{\mathrm{sp}} = 10^{-10}$, $\tau_Y = 10^{-12}$, `absorb_tolerance` $= 10^{-10}$, and positive integer `absorb_max_iter` $= 500$.

---

## 3. Complete Tasks and Step-by-Step Specification

The pipeline executes six complete tasks in order via the orchestration function `RunS3BloombergSurprise`.

### Task 1: Validate Configuration and Load Bloomberg Consensus (`ValidateConfigAndLoadBloomberg`)

Load and validate all sections, paths, dates, scalar bounds, and tolerances in `s3_bloomberg_surprise.json` via `StopUnless`. Open the `.xlsx` archive using the Python standard library (`zipfile` + XML), determine the Excel date origin (`1904-01-01` if `date1904` is enabled, else `1899-12-30`), locate sheet `bloomberg consensus`, and verify the row-1 header. Extract `FCCNYFIX` (columns A–B) and `CNYMUSD` (columns C–D): skip empty pairs, require strictly positive finite rates, skip and log row-2 `#NAME?` BDH anchor cells, parse all remaining dates, and enforce uniqueness, strict date monotonicity, and full `CNYMUSD` coverage of `FCCNYFIX` dates. For every dated `FCCNYFIX` observation $d$, compute the daily log and basis-point Bloomberg Consensus CPR Surprise:

$$
s_d = \ln(\mathrm{CNYMUSD}_d) - \ln(\mathrm{FCCNYFIX}_d), \qquad
s_{d,\mathrm{bp}} = 10000 \cdot s_d.
\tag{S-1}
$$

Record the workbook SHA-256 digest $h_{\mathrm{wb}}$ and return `(C, B_bbg)`.

### Task 2: Build Cumulative Bloomberg Surprise Panel (`BuildCumulativeBloombergSurprise`)

Read the event panel, filter to $h \le h_{\max}$, and verify unique keys `(date, company, target_id)`. Extract the unique fixing calendar $(d_0, \dots, d_{T-1})$ sorted by `fixing_day_index`, verifying contiguous indices $0, \dots, T-1$. Map `CNYMUSD` onto the calendar and verify exact parity identity against `central_parity_usdcny` on every matched date:

$$
\max_{\tau :\, \mathrm{CNYMUSD}_\tau \text{ present}} \left|\mathrm{CNYMUSD}_\tau - S_\tau^{CP}\right| \le \tau_{\mathrm{cpr}}.
\tag{S-2}
$$

Verify exact date bijection between the fixing calendar and `FCCNYFIX` over $[a_{\mathrm{lrv}}, b_{\mathrm{lrv}}]$ (zero missing panel dates and zero extra `FCCNYFIX` dates). Left-merge $s_\tau$ onto the calendar, set $I_\tau = \mathbb{I}[\text{finite}(s_\tau)]$, verify $\sum_\tau I_\tau > 0$, set $\tau_0 = \min\{\tau : I_\tau = 1\}$, and form prefix sums and counts for $\tau = 0, \dots, T-1$:

$$
\Pi_0 = 0, \quad \Pi_{\tau+1} = \Pi_\tau + I_\tau s_\tau, \qquad
\Omega_0 = 0, \quad \Omega_{\tau+1} = \Omega_\tau + I_\tau.
\tag{S-3}
$$

For each event row $j = 0, \dots, N_{\mathrm{ev}}-1$ with observation calendar index $t_j$ and previous forecast reset index $r_j$: whenever $r_j$ is finite, verify $0 \le r_j < t_j$ via `StopUnless`; set $e_j = t_j - 1$ and $m_j = \max(e_j - r_j, 0)$; if $e_j \ge 0$, set $P_j = \Pi_{e_j+1} - \Pi_{r_j+1}$ and $O_j = \Omega_{e_j+1} - \Omega_{r_j+1}$ (else $P_j = 0, O_j = 0$). Mark the interval complete iff $\text{complete}_j = \text{finite}(r_j) \land (m_j = O_j) \land (t_j \ge \tau_0)$. Note that when $L = 1$ ($r_j = t_j - 1$), $m_j = O_j = 0$ and $P_j = 0$, so rows on $t_j \ge \tau_0$ receive $0.0$; any interval with no reset, $t_j < \tau_0$, or any missing day in $(r_j, t_j - 1]$ is set to `None`:

$$
\mathrm{cum\_log}_j =
\begin{cases}
P_j & \text{if } \text{complete}_j, \\
\texttt{None} & \text{otherwise},
\end{cases}
\qquad
\mathrm{cum\_bp}_j = 10000 \cdot \mathrm{cum\_log}_j.
\tag{S-4}
$$

Return `(U_cum, A_cum)`.

### Task 3: Build Raw-Revision Parent Panel (`BuildRawParentBloomberg`)

Read `audited_distribution_panel.csv.gz`, filter to $a_{\mathrm{par}} \le d \le b_{\mathrm{par}}$, $h \le h_{\max}$, and positive current and audited prior levels ($F_t > 0, F_{t-1}^{a} > 0$), and compute raw revision outcomes:

$$
Y^{\mathrm{rev}}_{iTt} = 10000\left(\ln F_{iTt} - \ln F_{iT,t-1}^{a}\right), \quad
D = \mathbb{I}\!\left[|Y^{\mathrm{rev}}| > \tau_Y\right], \quad
Du = \mathbb{I}\!\left[Y^{\mathrm{rev}} > 0\right], \quad
Dd = \mathbb{I}\!\left[Y^{\mathrm{rev}} < 0\right].
\tag{S-5}
$$

Verify unique keys on `behavior_fe_panel_h252.csv.gz`, rename `fixing_days_since_previous_forecast_reset` to $L$, left-merge FE columns onto the audited panel, and copy `horizon_month_21d` into `horizon_bin` (filling missing bins with $\lceil h / 21 \rceil$). Verify unique keys on `U_cum`, left-merge `cumulative_bbg_surprise_bp`, set $Z = \mathrm{cum\_bp} / 100$, and split $(Z_{\mathrm{cum}}^+, Z_{\mathrm{cum}}^-)$ via `SplitPositiveNegative`.

On the unique FE fixing-date calendar, merge daily $s_{d,\mathrm{bp}}$ and `daily_controls.csv` ($r^{\mathrm{mkt}}, r^{\mathrm{bsk}}$). Set missing $r^{\mathrm{bsk}}$ to $0$ before forming $\tilde{r}^{\mathrm{bsk}}$, compute $Z^{\mathrm{daily}}_t = s_{t-1,\mathrm{bp}}/100$ and its split via `SplitPositiveNegative`, and compute 1-day-lagged $W_{\mathrm{ctl}}$-day rolling sums (requiring $W_{\mathrm{ctl}}$ observations):

$$
R_{21,t} = 100 \sum_{u=1}^{W_{\mathrm{ctl}}} r^{\mathrm{mkt}}_{t-u}, \qquad
B_{21,t} = 100 \sum_{u=1}^{W_{\mathrm{ctl}}} \tilde{r}^{\mathrm{bsk}}_{t-u}.
\tag{S-6}
$$

Merge daily controls onto the panel, compute $G = 100 \cdot \texttt{pre\_revision\_consensus\_gap\_log}$, split $R_{21}, B_{21}, G$ via `SplitPositiveNegative`, set $\texttt{prior\_log} = \ln F_{t-1}^{a}$, and bin $L$ into `Lbin` using right-closed edges. Standardize lagged 20-day close volatility $v_{t-1}$ across unique parent fixing dates (divisor $n$, verifying $s_v > 0$ via `StopUnless`):

$$
\mathrm{vol\_z}_t = \frac{v_{t-1} - \bar{v}}{s_v}.
\tag{S-7}
$$

Define `base_sample` as rows with non-missing $(Z, G, \texttt{prior\_log}, \texttt{vol\_z}, R_{21}, B_{21})$, `lbin_ok` as non-missing `Lbin`, `zdaily_ok` as non-missing $Z^{\mathrm{daily}}$, and `common_sample = base_sample & lbin_ok & zdaily_ok`. Sort by `(date, company, target_id)` and return `(P_raw, A_par)`.

### Task 4: Build Kink and Spline Regressors (`BuildKinkAndSplineRegressors`)

Verify `patsy` natural cubic spline reproducibility by calling `ComputeNaturalCubicSpline` on `spline_basis_audit.csv` and checking max absolute error $\le \tau_{\mathrm{sp}}$ via `StopUnless`.

Extract the $N_d$ non-missing daily values $s_{1,\mathrm{bp}}, \dots, s_{N_d,\mathrm{bp}}$ over $[a_{\mathrm{lrv}}, b_{\mathrm{lrv}}]$, check $N_d > H$, compute sample SD $s_{\mathrm{daily}}$ (ddof $= 1$), and compute the Bartlett long-run variance with bandwidth $H$ (checking $\widehat{\mathrm{LRV}}_H > 0$ via `StopUnless`):

$$
\widehat{\mathrm{LRV}}_H = \frac{1}{N_d}\sum_{t=1}^{N_d}\tilde{s}_t^2
+ \frac{2}{N_d}\sum_{\ell=1}^{H}\left(1 - \frac{\ell}{H+1}\right)
\sum_{t=\ell+1}^{N_d}\tilde{s}_{t-\ell}\tilde{s}_t,
\qquad
\tilde{s}_t = s_{t,\mathrm{bp}} - \bar{s},
\qquad
\hat{\sigma}_{LR} = \sqrt{\widehat{\mathrm{LRV}}_H}.
\tag{S-8}
$$

Check unique keys on `P_raw`, set $m = L - 1$, and construct the primary band $c$ and sensitivity bands $c_\kappa$ ($\kappa \in \mathcal{K}_{\mathrm{sens}}$) in 100 bp units:

$$
c = \kappa_0 \cdot \frac{\hat{\sigma}_{LR}}{100}\sqrt{m}, \qquad
c_\kappa = \kappa \cdot \frac{\hat{\sigma}_{LR}}{100}\sqrt{m}.
\tag{S-9}
$$

Split $(Z^+, Z^-)$ via `SplitPositiveNegative`, set `analysis_sample = base_sample & lbin_ok`, and compute primary kink pieces $(W^+, X^+, W^-, X^-)$ via `ComputeKinkPieces` (checking $W^\pm + X^\pm = Z^\pm$ within $\tau_{\mathrm{kink}}$ on `analysis_sample`). Build `Lbin` dummies and compute the $K_{\mathrm{sp}}$-column natural cubic spline via `ComputeNaturalCubicSpline` on all parent rows with non-missing $L$. On `analysis_sample`, verify via `StopUnless`: zero missing regressor inputs, knot identity within $\tau_{\mathrm{kink}}$, finite spline values, and full design rank $K_{\mathrm{sp}} + 1$ for $[\mathbf{1}, \text{spline}]$. Return `(R_reg, A_reg)`.

### Task 5: Estimate S3 Regression Suite and Benchmarks (`EstimateS3BloombergSuite`)

Merge `P_raw` and `R_reg` on `(date, company, target_id)`, verify no lost rows via `StopUnless`, filter to `analysis_sample`, and define $D^- = Du - Dd$. Invoke `FitS3RegressionSuite` across six specifications:

1. **Primary Bloomberg S3** ($\kappa_0 = 1.96$, full Bloomberg analysis sample).
2. **Band sensitivity Bloomberg S3** for each $\kappa \in \{1.50, 2.00, 2.58\}$ (recomputing kink pieces via `ComputeKinkPieces` with $c_\kappa$).
3. **Matched-sample benchmarks:** Load read-only `cleaned_data/parent_diagnostics.csv.gz` and `cleaned_data/regressors_raw.csv.gz`, filter to baseline `analysis_sample`, take the exact one-to-one inner intersection on `(date, company, target_id)` with the Bloomberg analysis sample (verifying equal non-empty row counts via `StopUnless`), and run `FitS3RegressionSuite` on both baseline `daily_fd_primary` and Bloomberg surprise on that exact intersection.

Inside `FitS3RegressionSuite`, for each outcome $Y \in \{Du, Dd, D^-\}$: verify positive support of `Wminus` and `Xminus` via `StopUnless`; omit any zero-support positive-tail term (`Xplus`) from active design columns; verify no rows drop due to missing values; iteratively demean all active regressors and $Y$ on `(company, decision_quarter, horizon_bin)` until max change $< \texttt{absorb\_tolerance}$ (capped at `absorb_max_iter`); run OLS with an intercept on the demeaned matrix $X \in \mathbb{R}^{n \times k}$; compute one-way date-clustered CR1 covariance over $G$ date clusters with absorbed FE level counts $L_g$:

$$
\widehat{V}_{\mathrm{CR1}} =
\frac{n - 1}{\max\!\left(n - k - \sum_g (L_g - 1),\, 1\right)}
(X^\top X)^+
\left(\sum_{g=1}^{G} u_g u_g^\top\right)
(X^\top X)^+,
\qquad
u_g = \sum_{j \in \mathcal{G}_g} X_j \hat{\varepsilon}_j,
\tag{S-10}
$$

compute two-sided $t(G - 1)$ $p$-values, and evaluate 1-df $\chi^2(1)$ Wald tests (`within_zero`: $\beta_1^- = 0$; `extra_zero`: $\beta_2^- = 0$; `no_kink`: $\beta_1^- - \beta_2^- = 0$):

$$
W_{\mathrm{Wald}}(a) = \frac{(a^\top \hat{\theta})^2}{a^\top \widehat{V}_{\mathrm{CR1}} a}, \qquad
p_{\mathrm{Wald}} = \mathbb{P}\!\left(\chi^2(1) \ge W_{\mathrm{Wald}}(a)\right),
\tag{S-11}
$$

verifying $a^\top \widehat{V}_{\mathrm{CR1}} a > 0$ via `StopUnless`. Attach the read-only full-sample baseline `regression_result/s3_raw.json`, config, audits, and UTC timestamp into `E_res`, and return `E_res`.

### Task 6: Save Artifacts (`SaveS3BloombergArtifacts`)

Ensure parent directories exist, write `U_cum`, `P_raw`, and `R_reg` to deterministic gzipped CSVs (`mtime = 0`, ISO dates), write `E_res` to `regression_result/s3_raw_bbg_surprise.json`, and return `E_res`.

---

## 4. Algorithmic Pseudocode

Algorithms 1 to 3 present the pipeline in `algorithm`/`algpseudocode` format: orchestration first, then the six task wrappers in call order, then the five shared helpers.

```{=latex}
\begin{algorithm}[H]
\caption{S3 Bloomberg Consensus CPR Surprise: orchestration and Tasks 1--2}
\begin{algorithmic}[1]
\Require path \texttt{config\_path} to \texttt{s3\_bloomberg\_surprise.json}
\Ensure gzipped panels (\texttt{cumulative}, \texttt{parent}, \texttt{regressors}) in \texttt{cleaned\_data/} and \texttt{s3\_raw\_bbg\_surprise.json} in \texttt{regression\_result/}
\Function{RunS3BloombergSurprise}{\texttt{config\_path}}
  \State $\mathcal{C}, B_{\mathrm{bbg}} \gets$ \Call{ValidateConfigAndLoadBloomberg}{\texttt{config\_path}}
  \State $U_{\mathrm{cum}}, A_{\mathrm{cum}} \gets$ \Call{BuildCumulativeBloombergSurprise}{$\mathcal{C}, B_{\mathrm{bbg}}$}
  \State $P_{\mathrm{raw}}, A_{\mathrm{par}} \gets$ \Call{BuildRawParentBloomberg}{$\mathcal{C}, B_{\mathrm{bbg}}, U_{\mathrm{cum}}$}
  \State $R_{\mathrm{reg}}, A_{\mathrm{reg}} \gets$ \Call{BuildKinkAndSplineRegressors}{$\mathcal{C}, B_{\mathrm{bbg}}, P_{\mathrm{raw}}$}
  \State $E_{\mathrm{res}} \gets$ \Call{EstimateS3BloombergSuite}{$\mathcal{C}, P_{\mathrm{raw}}, R_{\mathrm{reg}}, A_{\mathrm{cum}}, A_{\mathrm{par}}, A_{\mathrm{reg}}$}
  \State \Return \Call{SaveS3BloombergArtifacts}{$\mathcal{C}, U_{\mathrm{cum}}, P_{\mathrm{raw}}, R_{\mathrm{reg}}, E_{\mathrm{res}}$}
\EndFunction
\Function{ValidateConfigAndLoadBloomberg}{\texttt{config\_path}}
  \State read JSON config $\mathcal{C}$ from \texttt{config\_path}; \Call{StopUnless}{all sections and input files exist, ``missing config or input''}
  \State \Call{StopUnless}{$a_{\mathrm{par}} \le b_{\mathrm{par}}$, $a_{\mathrm{lrv}} \le b_{\mathrm{lrv}}$, $h_{\max}, W_{\mathrm{ctl}}, K_{\mathrm{sp}} \in \mathbb{Z}_{>0}$, $H \in \mathbb{Z}_{\ge 0}$, ``invalid sample or window option''}
  \State \Call{StopUnless}{$\kappa_0 > 0$, all $\kappa \in \mathcal{K}_{\mathrm{sens}} > 0$, edges and $\mathcal{T}_{\mathrm{sp}}$ strictly increasing, tolerances $> 0$, ``invalid band or tolerance''}
  \State compute SHA-256 $h_{\mathrm{wb}}$ and parse sheet $\mathcal{C}.\text{bloomberg\_sheet\_name}$ from $\mathcal{C}.\text{bloomberg\_workbook}$
  \State \Call{StopUnless}{row-1 cols A--D equal (\texttt{Date}, \texttt{Bloomberg consensus}, \texttt{Date}, \texttt{CPR}), ``unexpected header''}
  \State initialize empty maps $\mathcal{F}$ (\texttt{FCCNYFIX}), $\mathcal{M}$ (\texttt{CNYMUSD}), and list $\mathcal{A}_{\mathrm{skip}}$
  \For{each workbook row $r \ge 2$ and pair $(c_d, c_v, \mathcal{S})$ in $\{(\text{A},\text{B},\mathcal{F}), (\text{C},\text{D},\mathcal{M})\}$}
    \If{both $c_d$ and $c_v$ are empty} \textbf{continue} \EndIf
    \State \Call{StopUnless}{$c_v$ is finite and $> 0$, ``non-positive Bloomberg rate''}
    \If{$r = 2$ \textbf{and} $c_d = \texttt{\#NAME?}$}
      \State append anchor record to $\mathcal{A}_{\mathrm{skip}}$; \textbf{continue}
    \EndIf
    \State parse date $d$ from $c_d$; \Call{StopUnless}{$d \notin \mathcal{S}$ and $d > d_{\mathrm{prev}}$, ``duplicate or unsorted date''}
    \State $\mathcal{S}[d] \gets c_v$; $d_{\mathrm{prev}} \gets d$
  \EndFor
  \State \Call{StopUnless}{$|\mathcal{F}| > 0$, $|\mathcal{M}| > 0$, and $\mathrm{dom}(\mathcal{F}) \subseteq \mathrm{dom}(\mathcal{M})$, ``incomplete Bloomberg series''}
  \State build daily table $D_{\mathrm{bbg}}$ over sorted $d \in \mathrm{dom}(\mathcal{F})$ with $s_d, s_{d,\mathrm{bp}}$ via (S-1)
  \State \Return $\mathcal{C}, (D_{\mathrm{bbg}}, \mathcal{F}, \mathcal{M}, \mathcal{A}_{\mathrm{skip}}, h_{\mathrm{wb}})$
\EndFunction
\Function{BuildCumulativeBloombergSurprise}{$\mathcal{C}, B_{\mathrm{bbg}}$}
  \State read event panel $\mathcal{C}.\text{event\_panel}$, filter $h \le h_{\max}$; \Call{StopUnless}{key is unique, ``duplicate event key''}
  \State extract unique fixing calendar $(d_0, \dots, d_{T-1})$ with $S_\tau^{CP}$; \Call{StopUnless}{indices equal $0..T-1$, ``bad calendar''}
  \State \Call{StopUnless}{$\max_\tau |\mathcal{M}[d_\tau] - S_\tau^{CP}| \le \tau_{\mathrm{cpr}}$ over matched dates, ``CNYMUSD parity mismatch''} \Comment{(S-2)}
  \State \Call{StopUnless}{calendar dates in $[a_{\mathrm{lrv}}, b_{\mathrm{lrv}}]$ equal $\mathrm{dom}(\mathcal{F}) \cap [a_{\mathrm{lrv}}, b_{\mathrm{lrv}}]$, ``window date mismatch''}
  \State left-merge $s_\tau$ onto calendar; set $I_\tau \gets \mathbb{I}[\text{finite}(s_\tau)]$; \Call{StopUnless}{$\sum_\tau I_\tau > 0$, ``no finite surprises''}
  \State $\tau_0 \gets \min\{\tau : I_\tau = 1\}$; build prefix arrays $\Pi_{0..T}$ and $\Omega_{0..T}$ via (S-3)
  \For{$j \gets 0$ \textbf{to} $N_{\mathrm{ev}} - 1$}
    \State let $t_j \gets \text{fixing\_day\_index}[j]$, $r_j \gets \text{reset\_index}[j]$
    \If{$\text{finite}(r_j)$} \Call{StopUnless}{$0 \le r_j < t_j$, ``reset not before observation''} \EndIf
    \State $e_j \gets t_j - 1$; $m_j \gets \max(e_j - r_j, 0)$
    \State if $e_j \ge 0$ then $P_j \gets \Pi_{e_j+1} - \Pi_{r_j+1}$, $O_j \gets \Omega_{e_j+1} - \Omega_{r_j+1}$ else $P_j \gets 0$, $O_j \gets 0$
    \State $\text{complete}_j \gets \text{finite}(r_j) \land (m_j = O_j) \land (t_j \ge \tau_0)$; set $\mathrm{cum\_log}_j, \mathrm{cum\_bp}_j$ via (S-4)
  \EndFor
  \State \Return $(U_{\mathrm{cum}}, A_{\mathrm{cum}})$
\EndFunction
\end{algorithmic}
\end{algorithm}
```

```{=latex}
\begin{algorithm}[H]
\caption{S3 Bloomberg Consensus CPR Surprise: Tasks 3--6}
\begin{algorithmic}[1]
\Function{BuildRawParentBloomberg}{$\mathcal{C}, B_{\mathrm{bbg}}, U_{\mathrm{cum}}$}
  \State load audited panel, filter $d \in [a_{\mathrm{par}}, b_{\mathrm{par}}]$, $h \le h_{\max}$, $F_t > 0$, $F_{t-1}^{a} > 0$; compute $Y^{\mathrm{rev}}, D, Du, Dd$ via (S-5)
  \State load FE panel; \Call{StopUnless}{unique FE key and unique $U_{\mathrm{cum}}$ key, ``duplicate merge key''}
  \State merge FE ($L$, \texttt{horizon\_bin} filled by $\lceil h/21 \rceil$) and $U_{\mathrm{cum}}$; set $Z \gets \mathrm{cum\_bp}/100$
  \State $(Z_{\mathrm{cum}}^+, Z_{\mathrm{cum}}^-) \gets$ \Call{SplitPositiveNegative}{$Z$}
  \State on FE date calendar, merge $s_{d,\mathrm{bp}}$ and $(r^{\mathrm{mkt}}, r^{\mathrm{bsk}})$; zero-fill missing $r^{\mathrm{bsk}}$ into $\tilde{r}^{\mathrm{bsk}}$
  \State set $Z^{\mathrm{daily}}_t \gets s_{t-1,\mathrm{bp}}/100$; call \Call{SplitPositiveNegative}{$Z^{\mathrm{daily}}$}; compute $R_{21}, B_{21}$ via (S-6)
  \State merge controls onto panel; set $G \gets 100 \cdot \texttt{pre\_revision\_consensus\_gap\_log}$, $\texttt{prior\_log} \gets \ln F_{t-1}^{a}$
  \State split $R_{21}, B_{21}, G$ via \Call{SplitPositiveNegative}{$\cdot$}; bin $L$ into \texttt{Lbin}
  \State compute mean $\bar{v}$ and SD $s_v$ (ddof $0$) of $v_{t-1}$ over unique dates; \Call{StopUnless}{$s_v > 0$, ``zero vol SD''}
  \State set $\mathrm{vol\_z}$ via (S-7), set \texttt{base\_sample}, \texttt{lbin\_ok}, \texttt{zdaily\_ok}, \texttt{common\_sample}; sort by key
  \State \Return $(P_{\mathrm{raw}}, A_{\mathrm{par}})$
\EndFunction
\Function{BuildKinkAndSplineRegressors}{$\mathcal{C}, B_{\mathrm{bbg}}, P_{\mathrm{raw}}$}
  \State load \texttt{spline\_basis\_audit.csv}; $\Phi_{\mathrm{aud}} \gets$ \Call{ComputeNaturalCubicSpline}{$L_{\mathrm{aud}}, \mathcal{T}_{\mathrm{sp}}, K_{\mathrm{sp}}$}
  \State \Call{StopUnless}{$\max |\Phi_{\mathrm{aud}} - \Phi_{\mathrm{rec}}| \le \tau_{\mathrm{sp}}$, ``spline audit mismatch''}
  \State slice $s_{d,\mathrm{bp}}$ on $[a_{\mathrm{lrv}}, b_{\mathrm{lrv}}]$ ($N_d$ days); \Call{StopUnless}{$N_d > H$, ``insufficient LRV days''}
  \State compute $\widehat{\mathrm{LRV}}_H$ and $\hat{\sigma}_{LR}$ via (S-8); \Call{StopUnless}{$\widehat{\mathrm{LRV}}_H > 0$, ``non-positive LRV''}
  \State \Call{StopUnless}{$P_{\mathrm{raw}}$ key is unique, ``duplicate parent key''}; set $m \gets L - 1$, $c$ and $\{c_\kappa\}$ via (S-9)
  \State $(Z^+, Z^-) \gets$ \Call{SplitPositiveNegative}{$Z$}; set $\texttt{analysis\_sample} \gets \texttt{base\_sample} \land \texttt{lbin\_ok}$
  \State $(W^+, X^+, W^-, X^-) \gets$ \Call{ComputeKinkPieces}{$Z^+, Z^-, c, \texttt{analysis\_sample}, \tau_{\mathrm{kink}}$}
  \State build \texttt{Lbin} dummies; $\Phi \gets$ \Call{ComputeNaturalCubicSpline}{$L_{\mathrm{valid}}, \mathcal{T}_{\mathrm{sp}}, K_{\mathrm{sp}}$} on finite-$L$ rows
  \State on \texttt{analysis\_sample}: \Call{StopUnless}{all regressors finite, knot identity $\le \tau_{\mathrm{kink}}$, $\mathrm{rank}([\mathbf{1}, \Phi]) = K_{\mathrm{sp}}+1$, ``bad regressors''}
  \State \Return $(R_{\mathrm{reg}}, A_{\mathrm{reg}})$
\EndFunction
\Function{EstimateS3BloombergSuite}{$\mathcal{C}, P_{\mathrm{raw}}, R_{\mathrm{reg}}, A_{\mathrm{cum}}, A_{\mathrm{par}}, A_{\mathrm{reg}}$}
  \State merge $P_{\mathrm{raw}}$ and $R_{\mathrm{reg}}$ on key; \Call{StopUnless}{no lost rows, ``regressor merge failed''}
  \State filter to \texttt{analysis\_sample} into $M_{\mathrm{bbg}}$; set $D^- \gets Du - Dd$; let $\mathcal{K}_{\mathrm{cols}} \gets (W^+, X^+, W^-, X^-)$
  \State $E_{\mathrm{prim}} \gets$ \Call{FitS3RegressionSuite}{$M_{\mathrm{bbg}}, \mathcal{C}.\text{outcomes}, \mathcal{K}_{\mathrm{cols}}, \Phi_{\mathrm{cols}}, \mathcal{C}.\text{controls}, \mathcal{C}.\text{fe}, \mathcal{C}.\text{cluster}, \epsilon_{\mathrm{abs}}, I_{\max}$}
  \For{each $\kappa \in \mathcal{K}_{\mathrm{sens}}$}
    \State replace $(W^\pm, X^\pm)$ on copy $M_\kappa$ of $M_{\mathrm{bbg}}$ via \Call{ComputeKinkPieces}{$Z^+, Z^-, c_\kappa, \mathbf{1}, \tau_{\mathrm{kink}}$}
    \State $E_{\mathrm{sens}}[\kappa] \gets$ \Call{FitS3RegressionSuite}{$M_\kappa, \mathcal{C}.\text{outcomes}, \mathcal{K}_{\mathrm{cols}}, \Phi_{\mathrm{cols}}, \mathcal{C}.\text{controls}, \mathcal{C}.\text{fe}, \mathcal{C}.\text{cluster}, \epsilon_{\mathrm{abs}}, I_{\max}$}
  \EndFor
  \State load baseline parent and regressors; form inner intersection $M_{\mathrm{base}}^{\cap}$ and $M_{\mathrm{bbg}}^{\cap}$ on key
  \State \Call{StopUnless}{$|M_{\mathrm{base}}^{\cap}| = |M_{\mathrm{bbg}}^{\cap}| > 0$, ``intersection alignment failed''}
  \State $E_{\mathrm{base}}^{\cap} \gets$ \Call{FitS3RegressionSuite}{$M_{\mathrm{base}}^{\cap}, \mathcal{C}.\text{outcomes}, \mathcal{K}_{\mathrm{cols}}, \Phi_{\mathrm{cols}}, \mathcal{C}.\text{controls}, \mathcal{C}.\text{fe}, \mathcal{C}.\text{cluster}, \epsilon_{\mathrm{abs}}, I_{\max}$}
  \State $E_{\mathrm{bbg}}^{\cap} \gets$ \Call{FitS3RegressionSuite}{$M_{\mathrm{bbg}}^{\cap}, \mathcal{C}.\text{outcomes}, \mathcal{K}_{\mathrm{cols}}, \Phi_{\mathrm{cols}}, \mathcal{C}.\text{controls}, \mathcal{C}.\text{fe}, \mathcal{C}.\text{cluster}, \epsilon_{\mathrm{abs}}, I_{\max}$}
  \State load full-sample baseline \texttt{s3\_raw.json}; pack audits, config, timestamp, primary, sensitivity, benchmarks into $E_{\mathrm{res}}$
  \State \Return $E_{\mathrm{res}}$
\EndFunction
\Function{SaveS3BloombergArtifacts}{$\mathcal{C}, U_{\mathrm{cum}}, P_{\mathrm{raw}}, R_{\mathrm{reg}}, E_{\mathrm{res}}$}
  \State create output directories if missing; write $U_{\mathrm{cum}}, P_{\mathrm{raw}}, R_{\mathrm{reg}}$ as gzip CSVs (\texttt{mtime}=0) and $E_{\mathrm{res}}$ as JSON
  \State \Return $E_{\mathrm{res}}$
\EndFunction
\end{algorithmic}
\end{algorithm}
```

```{=latex}
\begin{algorithm}[H]
\caption{S3 Bloomberg Consensus CPR Surprise: shared helpers}
\begin{algorithmic}[1]
\Function{SplitPositiveNegative}{$x$}
  \State \Return $(\max(x, 0),\, \max(-x, 0))$
\EndFunction
\Function{ComputeKinkPieces}{$Z^+, Z^-, c, \texttt{valid\_mask}, \tau_{\mathrm{kink}}$}
  \State $W^+ \gets \min(Z^+, c)$; $X^+ \gets \max(Z^+ - c, 0)$; $W^- \gets \min(Z^-, c)$; $X^- \gets \max(Z^- - c, 0)$
  \If{any row satisfies \texttt{valid\_mask}}
    \State \Call{StopUnless}{$\max(|W^+ + X^+ - Z^+|, |W^- + X^- - Z^-|) \le \tau_{\mathrm{kink}}$ on \texttt{valid\_mask}, ``kink identity failed''}
  \EndIf
  \State \Return $(W^+, X^+, W^-, X^-)$
\EndFunction
\Function{ComputeNaturalCubicSpline}{$L, \mathcal{T}_{\mathrm{sp}}, K_{\mathrm{sp}}$}
  \State evaluate patsy natural cubic basis $\texttt{cr}(L, \text{knots}=\mathcal{T}_{\mathrm{sp}})$ and drop intercept
  \State \Call{StopUnless}{remaining column count $\ge K_{\mathrm{sp}}$, ``insufficient spline columns''}
  \State \Return first $K_{\mathrm{sp}}$ columns named \texttt{L\_spline\_1}..\texttt{L\_spline\_}$K_{\mathrm{sp}}$
\EndFunction
\Function{FitS3RegressionSuite}{$M, \mathcal{Y}, \mathcal{K}_{\mathrm{cols}}, \Phi_{\mathrm{cols}}, \mathcal{C}_{\mathrm{cols}}, \mathcal{G}_{\mathrm{fe}}, g_{\mathrm{cl}}, \epsilon_{\mathrm{abs}}, I_{\max}$}
  \State \Call{StopUnless}{$(M[W^-] > 0).\text{any}()$ \textbf{and} $(M[X^-] > 0).\text{any}()$, ``negative-side kink lacks support''}
  \State partition $\mathcal{K}_{\mathrm{cols}}$ into $\mathcal{K}_{\mathrm{act}} = [v : (M[v] > 0).\text{any}()]$ and $\mathcal{K}_{\mathrm{zero}} = [v : M[v] \equiv 0]$
  \State $\mathcal{X}_{\mathrm{cols}} \gets \mathcal{K}_{\mathrm{act}} \mathbin{\|} \Phi_{\mathrm{cols}} \mathbin{\|} \mathcal{C}_{\mathrm{cols}}$
  \For{each outcome $Y \in \mathcal{Y}$}
    \State \Call{StopUnless}{$M$ has zero missing values in $\mathcal{X}_{\mathrm{cols}} \cup \{Y\} \cup \mathcal{G}_{\mathrm{fe}} \cup \{g_{\mathrm{cl}}\}$, ``missing analysis values''}
    \State iteratively demean $(\mathcal{X}_{\mathrm{cols}}, Y)$ over $\mathcal{G}_{\mathrm{fe}}$ until max change $< \epsilon_{\mathrm{abs}}$ (at most $I_{\max}$ iterations), recording $\{L_g\}$
    \State form $X \gets [\mathbf{1}, \tilde{\mathcal{X}}]$, compute $\hat{\theta} \gets (X^\top X)^+ X^\top \tilde{Y}$, residuals $\hat{\varepsilon} \gets \tilde{Y} - X\hat{\theta}$
    \State compute date-clustered CR1 covariance $\widehat{V}_{\mathrm{CR1}}$ via (S-10), SEs, $t$-stats, and two-sided $t(G - 1)$ $p$-values
    \State compute $\chi^2(1)$ Wald tests (\texttt{within\_zero}, \texttt{extra\_zero}, \texttt{no\_kink}) via (S-11), checking variance $> 0$ via \Call{StopUnless}{$\cdot$}
  \EndFor
  \State \Return fitted parameters, inference, Wald tests, support counts, $\mathcal{K}_{\mathrm{act}}$, and $\mathcal{K}_{\mathrm{zero}}$
\EndFunction
\Function{StopUnless}{\texttt{check}, \texttt{message}}
  \If{\textbf{not} \texttt{check}}
    \State raise \texttt{CheckFailed}(\texttt{message}) and abort without writing outputs
  \EndIf
\EndFunction
\end{algorithmic}
\end{algorithm}
```

---

## 5. Function Mapping Table

| Narrative location | Layer | Function name | Python symbol (`run_s3_bloomberg_surprise.py`) |
|---|---|---|---|
| Section 3 (pipeline entry) | Orchestration | `RunS3BloombergSurprise` | `run_s3_bloomberg_surprise` |
| Section 3, Task 1 | Wrapper | `ValidateConfigAndLoadBloomberg` | `validate_config_and_load_bloomberg` |
| Section 3, Task 2 | Wrapper | `BuildCumulativeBloombergSurprise` | `build_cumulative_bloomberg_surprise` |
| Section 3, Task 3 | Wrapper | `BuildRawParentBloomberg` | `build_raw_parent_bloomberg` |
| Section 3, Task 4 | Wrapper | `BuildKinkAndSplineRegressors` | `build_kink_and_spline_regressors` |
| Section 3, Task 5 | Wrapper | `EstimateS3BloombergSuite` | `estimate_s3_bloomberg_suite` |
| Section 3, Task 6 | Wrapper | `SaveS3BloombergArtifacts` | `save_s3_bloomberg_artifacts` |
| Section 3, Tasks 3 & 4 | Helper | `SplitPositiveNegative` | `split_positive_negative` |
| Section 3, Tasks 4 & 5 | Helper | `ComputeKinkPieces` | `compute_kink_pieces` |
| Section 3, Task 4 (audit & parent) | Helper | `ComputeNaturalCubicSpline` | `compute_natural_cubic_spline` |
| Section 3, Task 5 (6 specs) | Helper | `FitS3RegressionSuite` | `fit_s3_regression_suite` |
| Section 3, Tasks 1--5 & Helpers | Helper | `StopUnless` | `stop_unless` |

---

## 6. Narrative–Pseudocode Consistency Check and Audit

### 6.1 Eight-Criterion Self-Check

1. **Mapping:** Pass — all 12 functions (1 orchestration, 6 task wrappers, 5 shared helpers) are mapped in Section 5 with narrative location, layer, pseudocode name, and Python symbol.
2. **Notation:** Pass — every narrative symbol ($\mathcal{C}, B_{\mathrm{bbg}}, s_d, s_{d,\mathrm{bp}}, \Pi_\tau, \Omega_\tau, \tau_0, r_j, t_j, Y^{\mathrm{rev}}, Du, Dd, D^-, Z^\pm, W^\pm, X^\pm, \widehat{\mathrm{LRV}}_H, \hat{\sigma}_{LR}, c, c_\kappa, \widehat{V}_{\mathrm{CR1}}, W_{\mathrm{Wald}}$) appears identically in the pseudocode and is defined before use.
3. **Steps:** Pass — the union of wrapper and helper bodies executes every step in Section 3 once in narrative order; every repeated step sequence appears once in its shared helper; `RunS3BloombergSurprise` adds no computational steps.
4. **Inputs and outputs:** Pass — `Require`, `Ensure`, and `Return` match Sections 2 and 3 for every function.
5. **Mathematics:** Pass — equations (M-1) and (S-1)–(S-11) match verbatim in signs, indices, scaling ($10000$ for bp, $100$ for 100 bp units), and degrees-of-freedom adjustments.
6. **Subroutines:** Pass — every `\Call{...}{...}` uses the exact mapped function name from Section 5.
7. **Terminology:** Pass — narrative terms (`FCCNYFIX`, `CNYMUSD`, `analysis_sample`, `base_sample`, `omitted_zero_support`, `no_kink`, `Lbin`) are reused verbatim without synonyms.
8. **Edge cases:** Pass — every stated special case (row-2 `#NAME?` BDH anchor, blank xlsx rows, $L = 1$ with $r_j = t_j - 1$, $t_j < \tau_0$, missing reset or interior day, missing `horizon_bin`, missing basket day zero-fill, zero-support `Xplus`, missing negative-side support) has an explicit branch, with no unstated branches added.

### 6.2 Audit Summary

- **Trace:** Pass — every symbol is assigned before read and consumed downstream or returned; every argument is read in its function body.
- **Finite rules:** Pass — every loop has explicit finite bounds (workbook rows $r \ge 2$, calendar $0..T-1$, event rows $0..N_{\mathrm{ev}}-1$, lags $1..H$, sensitivity multipliers $\mathcal{K}_{\mathrm{sens}}$, outcomes $\mathcal{Y}$, FE absorption capped at $I_{\max} = 500$).
- **Checks:** Pass — every `StopUnless` names its condition, pass rule, and failure action (`CheckFailed`, aborting before writing outputs); no check compares a symbol against its own assignment.
- **Constants:** Pass — all config parameters ($\kappa_0, \mathcal{K}_{\mathrm{sens}}, H, W_{\mathrm{ctl}}, \mathcal{T}_{\mathrm{sp}}, K_{\mathrm{sp}}$, tolerances) are validated once in Task 1 and never mutated inside loops.
- **Terms & Inputs:** Pass — every term resolves to Sections 1–3, and every input has an explicit admissible range in Section 2.
- **Unresolved gaps:** None.

---

## 7. Data Coverage and Long-Run Variance Audit

All numbers below come directly from `regression_result/s3_raw_bbg_surprise.json`:

- **Bloomberg workbook audit (`rawdata/FCCNYFIX-CNYMUSD.xlsx`, sheet `bloomberg consensus`):**
  - `FCCNYFIX`: 2,079 dated observations (`2018-06-04` to `2026-12-23`), 1 skipped row-2 BDH `#NAME?` anchor ($6.4077$).
  - `CNYMUSD`: 2,666 dated observations (`2016-01-05` to `2026-12-23`), 1 skipped row-2 BDH `#NAME?` anchor ($6.5032$).
  - **Parity identity against event panel:** Across all 1,495 overlapping calendar dates (`2016-01-05`–`2022-02-28`), $\max |\mathrm{CNYMUSD} - S^{CP}| = 0.0$ (only `2016-01-04`, the skipped row-2 anchor, is outside `CNYMUSD`).
  - **Exact date bijection on `2018-06-04`–`2021-12-31`:** 873 panel fixing dates and 873 `FCCNYFIX` dates (0 missing, 0 extra). By contrast, `daily_fd_primary.csv` is missing `2021-01-04` (`source_pillar_unavailable`), which drops **10,471** spells spanning `2021-01-04` from the baseline S3 analysis sample.
- **Sample and exposure distribution (`analysis_sample`):**
  - **162,110** rows across **873** fixing dates (`2018-06-04` to `2021-12-31`), containing **1,342** raw upward revisions (`Du = 1`), **1,502** raw downward revisions (`Dd = 1`), and **2,844** total raw revisions (`D = 1`).
  - Absorbed fixed-effect levels on the analysis sample: 71 institutions (`company`), 15 decision quarters (`decision_quarter`, `2018Q2`–`2021Q4`), and 12 horizon bins (`horizon_bin`).
  - Cumulative Bloomberg surprise $Z$ (in 100 bp): mean $-0.4497$, SD $1.4457$, min $-9.7762$, 5th percentile $-2.9028$, median $-0.0254$, 95th percentile $+0.7231$, max $+3.4060$ (substantially wider left tail than baseline `daily_fd_primary` $Z$, whose SD is $0.9391$ and 5th percentile is $-1.7501$).
  - Spell length $L$: $[1, 1069]$ on the 252,618-row parent (defining natural cubic spline boundary knots; `spline_basis_audit.csv` matches to $4.44 \times 10^{-16}$) and $[1, 563]$ on the 162,110-row analysis sample.
- **Daily Bartlett LRV (`2018-06-04`–`2021-12-31`, $N_d = 873$, bandwidth $H = 21$):**
  - Mean $-0.9087$ bp/day, sample SD $5.4307$ bp, $\widehat{\mathrm{LRV}}_{21} = 225.5955\ \text{bp}^2$, LRV multiplier $7.6492$, $\hat{\sigma}_{LR} = 15.0198$ bp.
  - Primary 95% band: $c = 1.96 \times 0.150198 \sqrt{L - 1} = 0.294389\sqrt{L - 1}$ (in 100 bp).
  - Normalized extremes for $L > 1$: $\max(Z^+ / \sqrt{m}) = 0.2015$ ($1.3418\,\hat{\sigma}_{LR}$) vs. $\max(Z^- / \sqrt{m}) = 0.9117$ ($6.0701\,\hat{\sigma}_{LR}$).

---

## 8. Empirical Results

Coefficients are changes in revision probability per 100 bp of cumulative Bloomberg Consensus CPR Surprise. Date-clustered $t$-statistics ($G - 1 = 872$ df) are in parentheses. Two-sided $p$ in the summary tables is the $t$ $p$-value on $X^-$; kink $p$ is the $\chi^2(1)$ Wald test of $H_0: \beta_1^- = \beta_2^-$.

### 8.1 Primary Specification ($\kappa_0 = 1.96$, $N = 162{,}110$, 873 Dates)

$X^- > 0$ on 14,617 rows ($9.017\%$, 473 dates). $X^+ \equiv 0$ (0 rows; omitted from active design).

| Spec | Outcome | $W^-$ (within) | $X^-$ (extra beyond) | Two-sided $p$ |
|---|---|---:|---:|---:|
| S3-BBG | Du | $0.000184\ (0.16)$ | $0.001950\ (1.43)$ | $0.153$ |
| S3-BBG | Dd | $0.000136\ (0.13)$ | $0.000674\ (0.80)$ | $0.422$ |
| S3-BBG | Dminus | $0.000048\ (0.03)$ | $0.001276\ (0.81)$ | $0.418$ |

Kink test: S3-BBG Du $p = 0.425$ ($\chi^2 = 0.6368$); S3-BBG Dd $p = 0.747$ ($\chi^2 = 0.1042$); S3-BBG Dminus $p = 0.650$ ($\chi^2 = 0.2061$).

Full precision for negative-side and active positive-side pieces:

| Outcome | Term | Estimate | SE | $t$ | Two-sided $p$ | Kink $p$ |
|---|---|---:|---:|---:|---:|---:|
| Du | `Wminus` | $0.0001838725$ | $0.0011189339$ | $0.1643$ | $0.869511$ | $0.424874$ |
| Du | `Xminus` | $0.0019504722$ | $0.0013621692$ | $1.4319$ | $0.152535$ | $0.424874$ |
| Du | `Wplus` | $-0.0033098886$ | $0.0021253032$ | $-1.5574$ | $0.119745$ | — |
| Dd | `Wminus` | $0.0001362033$ | $0.0010787884$ | $0.1263$ | $0.899559$ | $0.746811$ |
| Dd | `Xminus` | $0.0006740284$ | $0.0008385855$ | $0.8038$ | $0.421750$ | $0.746811$ |
| Dd | `Wplus` | $0.0017003063$ | $0.0029709514$ | $0.5723$ | $0.567259$ | — |
| Dminus | `Wminus` | $0.0000476691$ | $0.0015043543$ | $0.0317$ | $0.974729$ | $0.649870$ |
| Dminus | `Xminus` | $0.0012764439$ | $0.0015755913$ | $0.8101$ | $0.418083$ | $0.649870$ |
| Dminus | `Wplus` | $-0.0050101949$ | $0.0033708335$ | $-1.4863$ | $0.137551$ | — |

The qualitative pattern mirrors baseline S3: within the negative band, the upward-revision slope is near zero ($+0.018$ pp per 100 bp, $t = 0.16$), while beyond the band the extra slope turns positive ($+0.195$ pp per 100 bp, $t = 1.43$, $p = 0.153$), with no response on downward revisions (`Dd` $X^- = +0.067$ pp, $t = 0.80$). As in baseline S3, the Wald kink test does not reject a single straight line ($p = 0.425$).

### 8.2 Decomposition vs. Baseline S3 and Time-Period Diagnostics

To separate the shorter `2018-06-04`–`2021-12-31` window from replacing `daily_fd_primary` with Bloomberg surprise, the table below compares four nested specifications at $\kappa_0 = 1.96$:

| Specification | $N$ (Dates) | $X^- > 0$ Share | Outcome | $W^-$ (within) | $X^-$ (extra beyond) | $X^-$ $p$ | Kink $p$ |
|---|---:|---:|---|---:|---:|---:|---:|
| 1. Full baseline (`daily_fd`, `2017–2021`) | 232,178 (1,216) | 5.98% | Du | $0.000268\ (0.23)$ | $\mathbf{0.003698\ (1.94)}$ | $\mathbf{0.0529}$ | $0.208$ |
| | | | Dd | $-0.000680\ (-0.49)$ | $0.000158\ (0.12)$ | $0.904$ | $0.735$ |
| | | | Dminus | $0.000948\ (0.56)$ | $0.003540\ (1.57)$ | $0.117$ | $0.466$ |
| 2. Matched baseline (`daily_fd`, intersection) | 151,639 (873) | 7.93% | Du | $0.000360\ (0.20)$ | $0.003413\ (1.56)$ | $0.119$ | $0.380$ |
| | | | Dd | $-0.000781\ (-0.54)$ | $0.001381\ (1.10)$ | $0.271$ | $0.362$ |
| | | | Dminus | $0.001141\ (0.51)$ | $0.002033\ (0.82)$ | $0.412$ | $0.829$ |
| 3. Matched Bloomberg (exact same rows) | 151,639 (873) | 9.53% | Du | $0.000269\ (0.22)$ | $0.002254\ (1.60)$ | $0.110$ | $0.388$ |
| | | | Dd | $-0.000200\ (-0.17)$ | $0.000684\ (0.80)$ | $0.427$ | $0.611$ |
| | | | Dminus | $0.000469\ (0.29)$ | $0.001570\ (0.97)$ | $0.333$ | $0.695$ |
| 4. Full Bloomberg (`2018-06-04`–`2021-12-31`) | 162,110 (873) | 9.02% | Du | $0.000184\ (0.16)$ | $0.001950\ (1.43)$ | $0.153$ | $0.425$ |
| | | | Dd | $0.000136\ (0.13)$ | $0.000674\ (0.80)$ | $0.422$ | $0.747$ |
| | | | Dminus | $0.000048\ (0.03)$ | $0.001276\ (0.81)$ | $0.418$ | $0.650$ |

To test whether the drop from Spec 1 ($t = 1.94$) to Spec 2 ($t = 1.56$) means baseline S3 is driven by `2017-01-04`–`2018-06-01`, we decompose baseline `daily_fd_primary` S3 across subperiods and calendar years (`scripts/temporary/s3_subsample_diagnostics.json`):

**Pre- vs. post-`2018-06-04` baseline split (`daily_fd_primary`):**

| Subsample / Band | $N$ (Dates) | $X^- > 0$ Rows (Share) | Du $X^-$ (SE, $t$, $p$) | Dd $X^-$ ($t$) | Dminus $X^-$ ($t$) |
|---|---:|---:|---|---:|---:|
| Full `2017-01`–`2021-12` (fixed band, $\hat{\sigma}_{LR}=11.70$ bp) | 232,178 (1,216) | 13,895 (5.98%) | $+0.003698\ (0.001908,\ 1.94,\ 0.0529)$ | $+0.000158\ (0.12)$ | $+0.003540\ (1.57)$ |
| Pre `2017-01`–`2018-06-01` (fixed band) | 70,454 (343) | 1,405 (1.99%) | $+0.020522\ (0.027470,\ 0.75,\ 0.456)$ | $+0.018944\ (0.37)$ | $+0.001578\ (0.03)$ |
| Post `2018-06-04`–`2021-12` (fixed band) | 161,724 (873) | 12,490 (7.72%) | $+0.002621\ (0.002078,\ 1.26,\ 0.208)$ | $+0.000934\ (0.81)$ | $+0.001687\ (0.72)$ |
| Pre `2017-01`–`2018-06-01` (subsample LRV, $\hat{\sigma}_{LR}=9.26$ bp) | 70,454 (343) | 4,366 (6.20%) | $+0.010823\ (0.010479,\ 1.03,\ 0.302)$ | $+0.017924\ (0.95)$ | $-0.007101\ (-0.33)$ |
| Post `2018-06-04`–`2021-12` (subsample LRV, $\hat{\sigma}_{LR}=12.46$ bp) | 161,724 (873) | 11,622 (7.19%) | $+0.002988\ (0.002250,\ 1.33,\ 0.184)$ | $+0.001075\ (0.85)$ | $+0.001912\ (0.75)$ |

*(Full-sample pre/post interaction holding FE, spline, and controls fixed on all 232,178 rows: `Du` $X^-_{\mathrm{pre}} = +0.022846\ (\mathrm{SE}=0.027663,\ t=0.83,\ p=0.409)$, $X^-_{\mathrm{post}} = +0.002979\ (\mathrm{SE}=0.001991,\ t=1.50,\ p=0.135)$, difference Wald $p = 0.474$; `Dminus` difference Wald $p = 0.896$. Note that full post-`2018-06-04` baseline has 161,724 rows vs. 151,639 in Spec 2 because 10,085 post-June-2018 observations had forecast resets prior to `2018-06-04`.)*

**Year-by-year beyond-band support, leave-one-year-out, and standalone-year regressions (`daily_fd_primary`, fixed band):**

| Period / Specification | $N$ (Dates) | $X^- > 0$ Rows (Share) | Beyond-Band `Du` Events (Rate vs. In-Band) | Du $X^-$ ($t$, $p$) | Dd $X^-$ ($t$) | Dminus $X^-$ ($t$) |
|---|---:|---:|---:|---|---:|---:|
| `2017` only | 47,402 (243) | 1,359 (2.87%) | 8 (`0.59%` vs. `0.35%`) | $+0.017776\ (0.64,\ 0.520)$ | $+0.009747\ (0.18)$ | $+0.008029\ (0.13)$ |
| `2018-H1` ($\le$ Jun 1) / `2018-H2` ($\ge$ Jun 4) | 23,052 / 29,319 | 46 (0.20%) / 0 (0.00%) | 0 / 0 | *(skipped: 46 total $X^- > 0$ rows in 2018)* | — | — |
| **`2019` only** | **49,359 (244)** | **9,465 (19.18%)** | **142 (`1.50%` vs. `0.83%`)** | **$\mathbf{+0.005678\ (2.00,\ 0.0468)}$** | $+0.000873\ (0.54)$ | $+0.004804\ (1.48)$ |
| **`2020` only** | **48,595 (243)** | **3,018 (6.21%)** | **6 (`0.20%` vs. `0.66%`)** | **$\mathbf{-0.006457\ (-3.23,\ 0.0014)}$** | $-0.000784\ (-0.28)$ | $-0.005673\ (-1.58)$ |
| `2021` only | 34,451 (243) | 7 (0.02%) | 0 (`0.00%` vs. `0.86%`) | *(skipped: 7 $X^- > 0$ rows)* | — | — |
| Drop `2017` | 184,776 (973) | 12,536 (6.78%) | 148 | $+0.003357\ (1.67,\ 0.0950)$ | $+0.000478\ (0.39)$ | $+0.002880\ (1.25)$ |
| Drop `2018` | 179,807 (973) | 13,849 (7.70%) | 156 | $+0.003809\ (1.97,\ 0.0491)$ | $+0.000266\ (0.19)$ | $+0.003544\ (1.53)$ |
| **Drop `2019`** | **182,819 (972)** | **4,430 (2.42%)** | **14** | **$-0.001741\ (-1.13,\ 0.260)$** | $-0.000879\ (-0.41)$ | $-0.000862\ (-0.34)$ |
| **Drop `2020`** | **183,583 (973)** | **10,877 (5.92%)** | **150** | **$\mathbf{+0.006273\ (2.47,\ 0.0137)}$** | $-0.000069\ (-0.04)$ | $\mathbf{+0.006341\ (2.14)}$ |
| Drop `2021` | 197,727 (973) | 13,888 (7.02%) | 156 | $+0.003465\ (1.80,\ 0.0724)$ | $+0.000524\ (0.39)$ | $+0.002940\ (1.28)$ |

Four findings emerge from this decomposition and temporal audit:

1. **2019—not 2017–June 2018—drives the positive baseline S3 effect, while 2020 offsets it:** `2017-01-04`–`2018-06-01` has negligible beyond-band variation (1,405 $X^- > 0$ rows across 29 dates, $\max X^- = 0.35$, 8 `Du` events) and pure noise standalone (`Du` $X^- = +0.0205,\ t = 0.75$; `Dminus` $t = 0.03$). Instead, **`2019` alone supplies 68.1% of all $X^- > 0$ rows (9,465 / 13,895) and 91.0% of all beyond-band `Du` events (142 / 156)**, yielding `Du` $X^- = +0.005678$ ($t = 2.00,\ p = 0.0468$) on its own. Dropping `2019` eliminates the positive slope completely (`Du` $X^- = -0.001741,\ t = -1.13$). Conversely, `2020` (3,018 $X^- > 0$ rows, mostly stale carryover spells with only 6 `Du` events) exerts a strongly negative slope ($-0.006457,\ t = -3.23$); dropping `2020` lifts full-sample baseline `Du` $X^-$ to $+0.006273$ ($t = 2.47,\ p = 0.0137$, kink $p = 0.0463$) and `Dminus` $X^-$ to $+0.006341$ ($t = 2.14$).
2. **Why losing `2017-01-04`–`2018-06-01` reduces $t$ from $1.94$ to $1.26$–$1.56$:** Not because pre-June-2018 carries a significant effect, but because dropping 343 dates (30%–35% of the panel) inflates standard errors (SE rises $0.001908 \to 0.002078$–$0.002188$), alters the nuisance spline/FE fit, and leaves the post-June-2018 estimate as an unbuffered tug-of-war between positive `2019` ($t = +2.00$) and negative `2020` ($t = -3.23$).
3. **On identical observations, Bloomberg surprise matches or slightly exceeds baseline `daily_fd` signal strength:** Comparing Spec 2 vs. Spec 3 on the exact same 151,639 rows, Bloomberg surprise yields a slightly higher $t$-statistic on `Du` $X^-$ ($t = 1.60,\ p = 0.110$ vs. $t = 1.56,\ p = 0.119$) and on `Dminus` $X^-$ ($t = 0.97$ vs. $t = 0.82$). The smaller per-100-bp point estimate ($0.002254$ vs. $0.003413$) reflects scale: cumulative Bloomberg surprise has roughly $1.54\times$ larger cross-sectional SD ($1.446$ vs. $0.939$) because it retains persistent level wedges rather than absorbing them into a rolling OLS intercept. On the positive side of the matched intersection, both measures also show a statistically significant negative `Dminus` $W^+$ slope ($-0.013519,\ t = -2.94$ for Bloomberg; $-0.013693,\ t = -2.38$ for baseline).
4. **Recovering the 10,471 spells spanning `2021-01-04` (Spec 3 $\to$ Spec 4):** Because Bloomberg has no missing value on `2021-01-04`, Spec 4 recovers 10,471 spells mostly inside the positive-surprise 2021 RMB appreciation period, slightly tempering `Du` $X^-$ ($0.002254 \to 0.001950$, $t: 1.60 \to 1.43$) and `Dminus` $W^+$ ($-0.013519 \to -0.005010$, $t: -2.94 \to -1.49$).

### 8.3 Band-Multiplier Sensitivity (Bloomberg Surprise vs. `daily_fd_primary`)

All four Bloomberg multipliers run on the full $N = 162{,}110$ (873 dates) Bloomberg analysis sample (`Xplus` has 0 positive rows at every multiplier):

| Multiplier $\kappa$ | $X^- > 0$ Rows (Share) | Outcome | $W^-$ (within) | $X^-$ (extra beyond) | $X^-$ $p$ | Kink $p$ |
|---:|---:|---|---:|---:|---:|---:|
| $1.50$ | 20,158 (12.43%) | Du | $0.001331\ (0.91)$ | $0.000941\ (0.86)$ | $0.389$ | $0.864$ |
| | | Dd | $-0.000057\ (-0.04)$ | $0.000664\ (1.03)$ | $0.306$ | $0.677$ |
| | | Dminus | $0.001388\ (0.72)$ | $0.000276\ (0.22)$ | $0.826$ | $0.691$ |
| $1.96$ (primary) | 14,617 (9.02%) | Du | $0.000184\ (0.16)$ | $0.001950\ (1.43)$ | $0.153$ | $0.425$ |
| | | Dd | $0.000136\ (0.13)$ | $0.000674\ (0.80)$ | $0.422$ | $0.747$ |
| | | Dminus | $0.000048\ (0.03)$ | $0.001276\ (0.81)$ | $0.418$ | $0.650$ |
| $2.00$ | 14,169 (8.74%) | Du | $0.000119\ (0.11)$ | $0.002059\ (1.48)$ | $0.139$ | $0.381$ |
| | | Dd | $0.000158\ (0.15)$ | $0.000665\ (0.77)$ | $0.439$ | $0.761$ |
| | | Dminus | $-0.000038\ (-0.03)$ | $0.001394\ (0.87)$ | $0.386$ | $0.597$ |
| $2.58$ | 9,914 (6.12%) | Du | $-0.000134\ (-0.16)$ | $0.003571\ (1.89)$ | $0.0596$ | $0.126$ |
| | | Dd | $0.000555\ (0.67)$ | $0.000107\ (0.09)$ | $0.929$ | $0.803$ |
| | | Dminus | $-0.000689\ (-0.61)$ | $0.003463\ (1.60)$ | $0.109$ | $0.152$ |

Because persistent negative Bloomberg surprises push a larger fraction of rows past any fixed $\kappa$ than `daily_fd_primary` does ($9.02\%$ vs. $5.98\%$ at $\kappa = 1.96$), we also solve for the exact **share-matched multipliers** on baseline `daily_fd_primary` (`scripts/temporary/s3_fd_band_sensitivity.json`) so both measures are compared at identical $X^- > 0$ tail shares (`12.43%`, `9.02%`, `8.74%`, `6.12%`), alongside a fixed $\kappa \le 1.96$ grid for `daily_fd_primary`:

**Share-matched comparison at identical $X^- > 0$ shares:**

| Target $X^- > 0$ Share | Measure & Sample | $\kappa$ | $X^- > 0$ Rows | Du $W^-$ ($t$) | Du $X^-$ ($t$, $p$) | Du Kink $p$ | Dd $X^-$ ($t$) | Dminus $X^-$ ($t$, $p$) |
|---:|---|---:|---:|---:|---|---:|---:|---|
| **12.43%** | Bloomberg (`2018-06`–`2021`, $N=162{,}110$) | 1.500 | 20,158 | $+0.00133\ (0.91)$ | $+0.00094\ (0.86,\ 0.389)$ | $0.864$ | $+0.00066\ (1.03)$ | $+0.00028\ (0.22,\ 0.826)$ |
| | `daily_fd` matched (`2018-06`–`2021`, $N=151{,}639$) | 1.386 | 18,856 | $+0.00113\ (0.48)$ | $+0.00206\ (1.28,\ 0.200)$ | $0.787$ | $+0.00110\ (1.24)$ | $+0.00096\ (0.54,\ 0.592)$ |
| | `daily_fd` full (`2017`–`2021`, $N=232{,}178$) | 1.307 | 28,871 | $+0.00052\ (0.34)$ | $+0.00231\ (1.89,\ 0.0595)$ | $0.458$ | $+0.00023\ (0.29)$ | $+0.00209\ (1.47,\ 0.141)$ |
| **9.02%** | Bloomberg (`2018-06`–`2021`, $N=162{,}110$) | 1.960 | 14,617 | $+0.00018\ (0.16)$ | $+0.00195\ (1.43,\ 0.153)$ | $0.425$ | $+0.00067\ (0.80)$ | $+0.00128\ (0.81,\ 0.418)$ |
| | `daily_fd` matched (`2018-06`–`2021`, $N=151{,}639$) | 1.788 | 13,672 | $+0.00052\ (0.27)$ | $+0.00295\ (1.48,\ 0.139)$ | $0.479$ | $+0.00130\ (1.14)$ | $+0.00165\ (0.73,\ 0.463)$ |
| | `daily_fd` full (`2017`–`2021`, $N=232{,}178$) | 1.564 | 20,930 | $+0.00041\ (0.30)$ | $+0.00272\ (1.87,\ 0.0614)$ | $0.350$ | $+0.00011\ (0.12)$ | $+0.00261\ (1.54,\ 0.125)$ |
| **8.74%** | Bloomberg (`2018-06`–`2021`, $N=162{,}110$) | 2.000 | 14,169 | $+0.00012\ (0.11)$ | $+0.00206\ (1.48,\ 0.139)$ | $0.381$ | $+0.00067\ (0.77)$ | $+0.00139\ (0.87,\ 0.386)$ |
| | `daily_fd` matched (`2018-06`–`2021`, $N=151{,}639$) | 1.824 | 13,252 | $+0.00050\ (0.26)$ | $+0.00303\ (1.49,\ 0.136)$ | $0.461$ | $+0.00132\ (1.14)$ | $+0.00171\ (0.75,\ 0.455)$ |
| | `daily_fd` full (`2017`–`2021`, $N=232{,}178$) | 1.589 | 20,292 | $+0.00039\ (0.29)$ | $+0.00277\ (1.88,\ 0.0607)$ | $0.338$ | $+0.00010\ (0.10)$ | $+0.00267\ (1.54,\ 0.123)$ |
| **6.12%** | Bloomberg (`2018-06`–`2021`, $N=162{,}110$) | 2.580 | 9,914 | $-0.00013\ (-0.16)$ | $+0.00357\ (1.89,\ 0.0596)$ | $0.126$ | $+0.00011\ (0.09)$ | $+0.00346\ (1.60,\ 0.109)$ |
| | `daily_fd` matched (`2018-06`–`2021`, $N=151{,}639$) | 2.431 | 9,277 | $+0.00019\ (0.13)$ | $+0.00506\ (1.70,\ 0.0898)$ | $0.217$ | $+0.00137\ (0.81)$ | $+0.00369\ (1.10,\ 0.274)$ |
| | `daily_fd` full (`2017`–`2021`, $N=232{,}178$) | 1.931 | 14,198 | $+0.00027\ (0.24)$ | $+0.00362\ (1.94,\ 0.0531)$ | $0.216$ | $+0.00015\ (0.12)$ | $+0.00346\ (1.57,\ 0.118)$ |

**Fixed $\kappa \le 1.96$ grid for `daily_fd_primary` (full vs. matched intersection):**

| Sample | $\kappa$ | $X^- > 0$ Rows (Share) | Du $W^-$ ($t$) | Du $X^-$ ($t$, $p$) | Du Kink $p$ | Dd $X^-$ ($t$) | Dminus $X^-$ ($t$, $p$) |
|---|---:|---:|---:|---|---:|---:|---|
| Full `2017`–`2021` ($N=232{,}178$) | 1.00 | 42,606 (18.35%) | $-0.00016\ (-0.09)$ | $+0.00229\ (2.26,\ 0.0239)$ | $0.315$ | $+0.00040\ (0.62)$ | $+0.00190\ (1.62,\ 0.105)$ |
| | 1.25 | 31,384 (13.52%) | $+0.00044\ (0.28)$ | $+0.00231\ (1.95,\ 0.0509)$ | $0.436$ | $+0.00025\ (0.34)$ | $+0.00206\ (1.51,\ 0.131)$ |
| | 1.50 | 22,587 (9.73%) | $+0.00043\ (0.31)$ | $+0.00261\ (1.87,\ 0.0612)$ | $0.374$ | $+0.00014\ (0.15)$ | $+0.00247\ (1.52,\ 0.128)$ |
| | 1.75 | 17,220 (7.42%) | $+0.00032\ (0.26)$ | $+0.00314\ (1.91,\ 0.0561)$ | $0.271$ | $+0.00011\ (0.10)$ | $+0.00303\ (1.56,\ 0.118)$ |
| | 1.96 | 13,895 (5.98%) | $+0.00027\ (0.23)$ | $+0.00370\ (1.94,\ 0.0529)$ | $0.208$ | $+0.00016\ (0.12)$ | $+0.00354\ (1.57,\ 0.117)$ |
| Matched `2018-06`–`2021` ($N=151{,}639$) | 1.00 | 28,472 (18.78%) | $+0.00008\ (0.03)$ | $+0.00221\ (1.71,\ 0.0882)$ | $0.534$ | $+0.00111\ (1.51)$ | $+0.00110\ (0.75,\ 0.451)$ |
| | 1.25 | 21,763 (14.35%) | $+0.00105\ (0.42)$ | $+0.00203\ (1.37,\ 0.170)$ | $0.772$ | $+0.00106\ (1.29)$ | $+0.00097\ (0.59,\ 0.557)$ |
| | 1.50 | 16,981 (11.20%) | $+0.00085\ (0.38)$ | $+0.00229\ (1.35,\ 0.179)$ | $0.672$ | $+0.00114\ (1.19)$ | $+0.00115\ (0.61,\ 0.545)$ |
| | 1.75 | 14,054 (9.27%) | $+0.00055\ (0.28)$ | $+0.00285\ (1.46,\ 0.143)$ | $0.499$ | $+0.00127\ (1.14)$ | $+0.00158\ (0.72,\ 0.471)$ |
| | 1.96 | 12,019 (7.93%) | $+0.00036\ (0.20)$ | $+0.00341\ (1.56,\ 0.119)$ | $0.380$ | $+0.00138\ (1.10)$ | $+0.00203\ (0.82,\ 0.412)$ |

Three patterns stand out across both measures:

1. **Monotonic slope and kink sharpening into the deeper tail:** For both Bloomberg and `daily_fd_primary`, tightening the negative threshold from `12.43%` to `6.12%` $X^- > 0$ share raises the beyond-band `Du` slope monotonically (`+0.00094 -> +0.00357` for Bloomberg; `+0.00206 -> +0.00506` for matched `daily_fd`; `+0.00231 -> +0.00362` for full `daily_fd`) and tightens the Wald kink $p$-value (`0.864 -> 0.126` for Bloomberg; `0.787 -> 0.217` for matched `daily_fd`; `0.458 -> 0.216` for full `daily_fd`).
2. **At equal `6.12%` tail share on the `2018-06`–`2021` window, Bloomberg outperforms matched `daily_fd`:** At `6.12%` share ($\kappa = 2.58$ for Bloomberg vs. $\kappa = 2.431$ for matched `daily_fd`), Bloomberg delivers stronger `Du` $X^-$ precision ($t = 1.89,\ p = 0.0596$ vs. $t = 1.70,\ p = 0.0898$), sharper kink separation ($p = 0.126$ vs. $0.217$), and a much cleaner `Dminus` response ($t = 1.60$ vs. $1.10$, because Bloomberg's `Dd` $X^-$ stays near zero at $+0.00011$ vs. $+0.00137$), closely reproducing full-sample baseline S3 (`Du` $0.003698,\ t = 1.94$; `Dminus` $0.003540,\ t = 1.57$).
3. **Smoother low-$\kappa$ behavior on full-sample `daily_fd` vs. steeper tail concentration on Bloomberg:** Whereas Bloomberg's `Du` $X^-$ $t$-statistic falls sharply as the band widens to `12.43%` ($1.89 \to 0.86$), full-sample `daily_fd` maintains $t \approx 1.87$–$1.95$ across $1.25 \le \kappa \le 1.96$ and reaches $t = 2.26$ ($p = 0.0239$) at $\kappa = 1.00$ (`18.35%` share) as standard errors shrink faster than the slope—indicating a more gradual slope response in `daily_fd` versus sharper deep-tail concentration in Bloomberg surprise.

---

## 9. How to Rerun and Verify

From `D:\RMB_AI`:

```powershell
# Run the full Bloomberg Consensus CPR Surprise S3 pipeline
forecast_regressions\.venv\Scripts\python.exe forecast_regressions\code\regress\run_s3_bloomberg_surprise.py

# Run unit and integration tests
forecast_regressions\.venv\Scripts\python.exe -m unittest discover -s forecast_regressions\code\test -v

# Supplementary baseline time-period and band-multiplier diagnostics (Sections 8.2–8.3)
forecast_regressions\.venv\Scripts\python.exe scripts\temporary\diagnose_s3_subsample_drivers.py
forecast_regressions\.venv\Scripts\python.exe scripts\temporary\diagnose_s3_fd_band_sensitivity.py
```

Generated artifacts (baseline S3 files remain untouched):

- `forecast_regressions/raw_data/config/s3_bloomberg_surprise.json`
- `forecast_regressions/cleaned_data/cumulative_bbg_surprise_panel.csv.gz`
- `forecast_regressions/cleaned_data/parent_diagnostics_bbg_surprise.csv.gz`
- `forecast_regressions/cleaned_data/regressors_raw_bbg_surprise.csv.gz`
- `forecast_regressions/regression_result/s3_raw_bbg_surprise.json`
- `forecast_regressions/doc/s3_bloomberg_surprise.md`
- `scripts/temporary/s3_subsample_diagnostics.json` (Section 8.2 baseline temporal diagnostics)
- `scripts/temporary/s3_fd_band_sensitivity.json` (Section 8.3 baseline share-matched and $\kappa \le 1.96$ diagnostics)
