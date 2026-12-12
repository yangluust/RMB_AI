# S3 regression: specification, variables, and results

This file documents the two S3 regressions replicated in this folder. They are the main-text table and the consensus-weight appendix in `Ian_work/Baseline Regression M2 L-spline C-kink (Extensive)/Baseline Regression M2 C-kink Band Diagnostics/C-kink_band_diagnostics_EN.md` (lines 220–231 and 341–352).

One observation is an institution × forecast target × fixing date. The outcome is a revision probability. Fixed effects are absorbed, and standard errors are clustered by fixing date.

Full-precision estimates are in `regression_result/s3_raw.json` and `regression_result/s3_cleaned.json`. The comparison with the saved project JSON is `regression_result/comparison.json` (`PASS`: coefficients within $1\times10^{-8}$, $t$ statistics and kink-test $p$-values within $1\times10^{-6}$).

## 1. The equation

For each outcome $Y$,

$$
\begin{aligned}
Y_{iTt} = {} & \alpha
+ \beta_1^+ W_{iTt}^+ + \beta_1^- W_{iTt}^-
+ \beta_2^+ X_{iTt}^+ + \beta_2^- X_{iTt}^- \\
& + f(L_{iTt}) + \gamma' C_{iTt}
+ \mu_i + \lambda_{q(t)} + \eta_h + \varepsilon_{iTt}.
\end{aligned}
$$

$W^\pm=\min(Z^\pm,c)$ is the within-band piece and $X^\pm=\max(Z^\pm-c,0)$ is the extra slope beyond the band. $f(L)$ is a natural cubic spline in spell length. $C$ is the control vector. $\mu_i$, $\lambda_{q(t)}$, and $\eta_h$ are institution, decision-quarter, and horizon-bin fixed effects.

The two regressions use the same band, the same spline, the same fixed effects, and the same clustering. They differ in the outcome and in one control.

| | Main text | Appendix |
|---|---|---|
| Code sample | `load_raw()` in `code/regress/run_s3.py` | `load_cleaned()` in the same file |
| Parent | `cleaned_data/parent_diagnostics.csv.gz` | `cleaned_data/cleaned_m2_parent.csv.gz` |
| Regressors | `cleaned_data/regressors_raw.csv.gz` | `cleaned_data/regressors_cleaned.csv.gz` |
| Outcomes | `Du`, `Dd`, `Dminus` | `Du_clean`, `Dd_clean`, `Dminus_clean` |
| Lagged-level control | `prior_log` | `cleaned_prior_log` |
| Analysis rows / dates | 232,178 / 1,216 | 231,446 / 1,216 |
| Window | 2017-01-04 to 2021-12-31 | same dates; 732 main-text rows have no cleaned prior and drop out |

`Dminus` is built in `run_s3.py` as $D^-=Du-Dd$. `Dminus_clean` is $D^{-\mathrm{clean}}=Du_{\mathrm{clean}}-Dd_{\mathrm{clean}}$.

The design columns, in order, are the intercept, `Wplus`, `Xplus`, `Wminus`, `Xminus`, `L_spline_1` through `L_spline_5`, then the eight controls. The intercept is on data that have already had the fixed effects removed, so its coefficient is numerically zero.

## 2. Estimator

`code/regress/bridge.py` supplies `absorb` and `ols_cluster`. `fit()` in `code/regress/run_s3.py` calls them.

1. Drop a row if any regressor or the outcome is missing. On the analysis samples below, no row is dropped for that reason.
2. Iteratively demean the regressors and the outcome on `company`, `decision_quarter`, and `horizon_bin` until the largest change is below $1\times10^{-10}$.
3. OLS with an intercept on the demeaned data.
4. Cluster-robust CR1 covariance by `date`. The finite-sample factor is $(n-1)/(n-k-\sum_g(L_g-1))$, where $L_g$ is the number of levels of each absorbed factor. $t$ statistics use $G-1$ degrees of freedom, $G=1{,}216$. The two-sided $p$-value in the tables is this $t$ $p$-value.
5. The kink test is a one-restriction Wald test, $H_0:\beta_1^-=\beta_2^-$, using a $\chi^2(1)$ $p$-value. That is `no_kink` in the result JSON. It is not the $t$ $p$-value on $X^-$.

`code/report/write_s3_tables.py` writes `regression_result/s3_tables.md` from those objects.

## 3. Where each variable is built

The scripts run in this order. `code/run_all.py` calls them in the same order.

| Step | Script | Writes |
|---|---|---|
| 1 | `code/clean/01_build_fe_panel.py` | `cleaned_data/behavior_fe_panel_h252.csv.gz` |
| 2 | `code/clean/02_build_audited_panel.py` | `cleaned_data/audited_distribution_panel.csv.gz` |
| 3 | `code/clean/03_build_cumulative_fd.py` | `cleaned_data/cumulative_fd_panel.csv.gz` |
| 4 | `code/clean/04_build_m2_parent.py` | `cleaned_data/parent_diagnostics.csv.gz` |
| 5 | `code/clean/05_build_cleaned_parent.py` | `cleaned_data/cleaned_m2_parent.csv.gz` |
| 6 | `code/clean/06_build_regressors.py` | `cleaned_data/regressors_raw.csv.gz`, `cleaned_data/regressors_cleaned.csv.gz` |
| 7 | `code/regress/run_s3.py` | `regression_result/s3_raw.json`, `regression_result/s3_cleaned.json` |
| 8 | `code/report/write_s3_tables.py` | `regression_result/s3_tables.md` |

Inputs that are not rebuilt sit in `raw_data/`: the event panel, `daily_fd_primary.csv`, `daily_controls.csv`, the two availability tables, and 114 Bloomberg forecast files.

### 3.1 Outcomes

**Raw revision.** `04_build_m2_parent.py` reads `forecast_level` and `forecast_level_prior_audited` from the audited panel.

$$
Y_{iTt}=10000\left(\log F_{iTt}-\log F_{iT,t-1}^{\mathrm{audited}}\right).
$$

$$
Du = 1\{Y>0\}, \qquad Dd = 1\{Y<0\}, \qquad D = 1\{|Y|>10^{-12}\}.
$$

A row enters only if both forecast levels are positive and the fixing date is in 2017-01-04 through 2021-12-31, with horizon at most 252 fixing days.

**Audited prior.** `02_build_audited_panel.py`. For a row that already has `forecast_level_lag1`, that lag is the prior. On the first sample date, 2016-01-04, a row with no lag and a preexisting forecast takes the last Bloomberg forecast for that institution and target before that date. `load_canonical_events()` in the same file builds those events from `raw_data/bloomberg` (114 files). First reports stay ineligible. The recorded audit counts are 314,633 input rows, 239 recovered warmup priors, 11 revisions restored at entry, and 313,960 rows with a valid prior.

**Cleaned revision.** `05_build_cleaned_parent.py`, with $c=0.4221$.

$$
b=\frac{f-cF}{1-c}.
$$

$f$ is `raw_report_level` and $F$ is `reference_consensus`, both from `raw_data/report_availability.csv.gz`. If $F$ is missing, $b$ is missing. `raw_data/daily_availability.csv.gz` maps each institution-target-fixing-day to the held `report_id`. The cleaned prior is the previous fixing day's cleaned level inside the institution-target spell. Then

$$
Y^{\mathrm{clean}}=10000\left(\log b_t-\log b_{t-1}\right),
$$

$$
\mathrm{cleaned\_prior\_log}=\log b_{t-1}, \qquad
Du_{\mathrm{clean}}=1\{Y^{\mathrm{clean}}>0\}, \qquad
Dd_{\mathrm{clean}}=1\{Y^{\mathrm{clean}}<0},
$$

defined only when both cleaned levels exist (`cleaned_available`). A raw up that becomes a cleaned down has $Dd_{\mathrm{clean}}=1$ and stays in the sample. Inaction rows that remain in the cleaned sample have a zero cleaned revision. On the analysis sample: 1,746 cleaned up, 2,640 cleaned down, 260 direction changes (95 up to down, 165 down to up). These coefficients are probabilities and are not rescaled by $1-c$.

### 3.2 Cumulative deviation and the kink

**Daily fixing deviation.** Taken as given from `raw_data/daily_fd_primary.csv`. `daily_fd_log` is actual log fixing minus model-implied log fixing.

$$
\mathrm{daily\_fd\_bp}=10000\times\mathrm{daily\_fd\_log}.
$$

**Net cumulative deviation.** `03_build_cumulative_fd.py`. On the horizon-$\le 252$ calendar, with $r$ the previous forecast reset's fixing-day index (`previous_forecast_reset_fixing_day_index` on the event panel) and $t$ the observation index,

$$
\text{cumulative\_fd\_log}=\sum_{r<\tau\le t-1}\text{daily\_fd\_log}_\tau.
$$

The sum is missing if there is no reset, or if any day in the interval has a missing daily residual.

$$
\mathrm{cumulative\_fd\_bp}=10000\times\mathrm{cumulative\_fd\_log}.
$$ The file has 314,633 rows and 238,869 non-missing cumulative values. This is the interval sum used by the project's verifier. The old helper `make_panel` is not in the tree, so `build_primary_fd.py` is not run.

**$Z$ in 100 bp.** `04_build_m2_parent.py`.

$$
Z=\text{cumulative\_fd\_bp}/100,\qquad Z^+=\max(Z,0),\qquad Z^-=\max(-Z,0).
$$

The stored names are `Zcum`, `Zcumplus`, and `Zcumminus`. `06_build_regressors.py` rebuilds `Zplus` and `Zminus` from `Zcum` with the same split. On the analysis sample, $W^++X^+=Z^+$ and $W^-+X^-=Z^-$.

**Bandwidth.** `06_build_regressors.py` and `raw_data/config/knots.json`. Let $m=L-1$ and $\hat\sigma_{LR}=11.69550765678913$ bp.

$$
c=1.96\cdot\frac{\hat\sigma_{LR}}{100}\cdot\sqrt{m}=0.229232\sqrt{m}
$$

in the same 100 bp units as $Z$. At $L=1$, $m=0$ and $c=0$, so $W=X=0$.

$\hat\sigma_{LR}$ is the square root of a Bartlett long-run variance of `daily_fd_bp` from 2017-01-04 through 2021-12-31 (1,215 days, bandwidth 21). The same script checks the daily standard deviation 6.223228933058918 bp and the long-run-variance multiplier 3.5318853716326366. The cleaned regression uses this same band. It is not recomputed from cleaned forecasts.

$$
W^+=\min(Z^+,c),\quad X^+=\max(Z^+-c,0),
$$

and the same formulas with $Z^-$ give `Wminus` and `Xminus`. On the raw analysis sample, $X^+>0$ on 481 rows and $X^->0$ on 5.98463248025222% of rows (13,895 rows). On the cleaned analysis sample, $X^+>0$ on 470 rows.

### 3.3 Spell length and the spline

**$L$.** `04_build_m2_parent.py` renames `fixing_days_since_previous_forecast_reset` from the fixed-effects panel to `L`. That column is already on the event panel; step 1 keeps it.

**$L$ bins.** The same script, `pd.cut` with right-closed edges $0,10,15,21,42,63,105,147,\infty$ and labels `1-10`, `11-15`, `16-21`, `22-42`, `43-63`, `64-105`, `106-147`, `148+`. `lbin_ok` is true when `Lbin` is non-missing. S3 does not put the bin dummies in the equation. `06_build_regressors.py` still writes `Lbin_*` for the reference bin `1-10` and the other seven labels.

**Spline.** `06_build_regressors.py` calls patsy `cr(L, knots=[10, 30, 70, 150])`, drops the intercept, and keeps the first five remaining columns as `L_spline_1` through `L_spline_5`. The basis is computed on every parent row with non-missing $L$, so the boundary knots are the sample minimum and maximum of $L$, which are $1$ and $827$ on the analysis sample. The interior knots are fixed at $10$, $30$, $70$, and $150$. A separate check evaluates the same call on the $L$ grid in `raw_data/config/spline_basis_audit.csv`; with patsy 1.0.1 the audit matches to $1\times10^{-15}$. In the regression the spline is the baseline hazard in $L$. It is not interacted with $Z$.

### 3.4 Controls

All eight controls below, except the cleaned prior, are built in `04_build_m2_parent.py`.

| Regressor | Construction | Source columns |
|---|---|---|
| `Gplus`, `Gminus` | $G=100\times\texttt{pre\_revision\_consensus\_gap\_log}$, $G^+=\max(G,0)$, $G^-=\max(-G,0)$. | Fixed-effects panel |
| `prior_log` | $\log F^{\mathrm{audited}}_{t-1}$. Main-text regression only. | Audited panel |
| `cleaned_prior_log` | $\log b_{t-1}$. Appendix only. | `05_build_cleaned_parent.py` |
| `Rplus`, `Rminus` | $R_{21,t}=100\sum_{j=1}^{21} r^{\mathrm{mkt}}_{t-j}$, then $R^+=\max(R_{21},0)$ and $R^-=\max(-R_{21},0)$. | `raw_data/daily_controls.csv` |
| `Bplus`, `Bminus` | $B_{21,t}=100\sum_{j=1}^{21} r^{\mathrm{bsk}}_{t-j}$, with a missing basket day set to $0$ before the sum, then $B^+=\max(B_{21},0)$ and $B^-=\max(-B_{21},0)$. | `raw_data/daily_controls.csv` |
| `vol_z` | $\mathrm{vol\_z}=(v_{t-1}-\bar v)/s_v$, with $\bar v$ and $s_v$ the mean and standard deviation of lagged 20-day close volatility across unique fixing dates, divisor $n$. $\bar v=0.0024135818769849505$, $s_v=0.0008420281158091086$. | Fixed-effects panel |

The 21-day sums use a rolling window of $21$ with $21$ required observations, then a one-day lag, so date $t$ does not enter its own control. The calendar is the set of fixing dates on the fixed-effects panel. In the parent,

$$
Z^{\mathrm{daily}}_t=\mathrm{daily\_fd\_bp}_{t-1}/100.
$$

S3 does not use $Z^{\mathrm{daily}}$.

### 3.5 Fixed effects and the analysis sample

`01_build_fe_panel.py` keeps event-panel rows with horizon at most 252 fixing days and `risk_set_observed`. That file has 314,633 rows, from 2016-01-04 through 2022-02-28, and 5,983 raw revision events.

`decision_quarter` is the calendar quarter of the observation date, for example `2017Q1`.

$$
\mathrm{horizon\_month\_21d}=\left\lceil h/21\right\rceil.
$$

`04_build_m2_parent.py` copies that into `horizon_bin`, and fills a missing bin with $\lceil h/21\rceil$. The regression absorbs `company`, `decision_quarter`, and `horizon_bin`.

`base_sample` is the set of rows with non-missing `Zcum`, `G`, `prior_log`, `vol_z`, `R21`, and `B21`. `analysis_sample` for the main text is `base_sample` and `lbin_ok` (232,178 rows, 1,216 dates). For the appendix, `06_build_regressors.py` also requires `cleaned_available` (231,446 rows, 1,216 dates).

The parent before that filter has 252,618 rows. The common sample that also requires a lagged daily $Z$ has 232,165 rows. Its `Zcum` distribution matches the saved coverage file within $1\times10^{-8}$ (mean $-0.33026753$, 5th percentile $-1.75011879$, median $-0.04509820$, 95th percentile $0.43888839$).

## 4. Results

Coefficients are changes in probability per 100 bp of cumulative fixing deviation. $t$ statistics are in parentheses. The two-sided $p$ is the date-clustered $t$ $p$-value on $X^-$. The kink $p$ is the $\chi^2$ test of $W^-=X^-$.

### 4.1 Main text

Sample: 232,178 rows, 1,216 dates, 2017-01-04 to 2021-12-31.

| Spec | outcome | $W^-$ (within) | $X^-$ (extra beyond) | Two-sided $p$ |
|---|---|---:|---:|---:|
| S3 | Du | $0.000268\ (0.23)$ | $\mathbf{0.003698\ (1.94)}$ | $\mathbf{0.0529}$ |
| S3 | Dd | $-0.000680\ (-0.49)$ | $0.000158\ (0.12)$ | $0.904$ |
| S3 | Dminus | $0.000948\ (0.56)$ | $0.003540\ (1.57)$ | $0.117$ |

Kink test: S3 Du $p=0.208$; S3 Dminus $p=0.466$.

Full precision for the negative side:

| Outcome | Term | Estimate | $t$ | Two-sided $p$ | Kink $p$ |
|---|---|---:|---:|---:|---:|
| Du | Wminus | $0.0002678416$ | $0.2344$ | $0.814704$ | $0.208314$ |
| Du | Xminus | $0.0036983486$ | $1.9378$ | $0.052873$ | $0.208314$ |
| Dd | Wminus | $-0.0006799095$ | $-0.4949$ | $0.620726$ | $0.735452$ |
| Dd | Xminus | $0.0001584296$ | $0.1207$ | $0.903971$ | $0.735452$ |
| Dminus | Wminus | $0.0009477511$ | $0.5583$ | $0.576710$ | $0.465666$ |
| Dminus | Xminus | $0.0035399190$ | $1.5680$ | $0.117135$ | $0.465666$ |

The within-band slope on upward revisions is about $+0.027$ percentage points per 100 bp. The extra beyond-band slope is about $+0.37$ percentage points per 100 bp. The kink test does not reject one straight line.

The same equation also contains the positive-side pieces. $X^+>0$ on 481 rows. Those coefficients are stored in `s3_raw.json` and are not the table above. For Du they are $W^+=-0.001518$ ($t=-0.71$) and $X^+=-0.001859$ ($t=-0.05$).

### 4.2 Appendix, $c=0.4221$

Sample: 231,446 rows, 1,216 dates. The band is unchanged.

| Spec | outcome | $W^-$ (within) | $X^-$ (extra beyond) | Two-sided $p$ |
|---|---|---:|---:|---:|
| S3 | Du | $0.000215\ (0.19)$ | $0.001963\ (1.15)$ | $0.252$ |
| S3 | Dd | $-0.000759\ (-0.54)$ | $0.001661\ (1.09)$ | $0.276$ |
| S3 | Dminus | $0.000974\ (0.57)$ | $0.000302\ (0.14)$ | $0.889$ |

Kink test: S3 Du $p=0.494$; S3 Dminus $p=0.847$.

| Outcome | Term | Estimate | $t$ | Two-sided $p$ | Kink $p$ |
|---|---|---:|---:|---:|---:|
| Du_clean | Wminus | $0.0002146260$ | $0.1864$ | $0.852139$ | $0.493628$ |
| Du_clean | Xminus | $0.0019631361$ | $1.1455$ | $0.252227$ | $0.493628$ |
| Dd_clean | Wminus | $-0.0007591946$ | $-0.5447$ | $0.586084$ | $0.357427$ |
| Dd_clean | Xminus | $0.0016607632$ | $1.0903$ | $0.275775$ | $0.357427$ |
| Dminus_clean | Wminus | $0.0009738206$ | $0.5737$ | $0.566262$ | $0.846554$ |
| Dminus_clean | Xminus | $0.0003023729$ | $0.1395$ | $0.889045$ | $0.846554$ |

The within-band slope on cleaned upward revisions is about $+0.021$ percentage points per 100 bp. The extra beyond-band slope is about $+0.20$ percentage points per 100 bp ($t=1.15$). The kink test again does not reject a straight line.

$X^+>0$ on 470 rows. In the same equation, cleaned Dd has $X^+=-0.120979$ ($t=-4.15$, $p=3.6\times10^{-5}$). That term is identified from those 470 rows.

## 5. How to rerun

From `D:\RMB_AI\forecast_regressions`, with `.venv` (Python 3.11.9, numpy 2.1.3, pandas 2.2.3, scipy 1.15.3, patsy 1.0.1):

```text
.venv\Scripts\python.exe code\run_all.py
```

A single stage can be run on its own, for example `code\regress\run_s3.py` after `cleaned_data` already exists.
