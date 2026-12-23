# Issue Memo: Serial Autocorrelation in CPR Deviation and Close-Rate Alignment Discrepancy

**Date:** 2026-12-23  
**Status:** Diagnosed (root cause identified and verified)  
**Related Artifacts:**  
- `docs/cpr-deviation-replication.md`  
- `docs/pillar-construction-replication.md`  
- `code/output/cpr_deviation/cpr_deviation.xlsx`  
- `code/output/cpr_deviation/autocorrelation_summary.json`  
- `cleaned_data/pillar_construction/new_pillar1724.xlsx`  
- `rawdata/pillar_construction/BFIXRawData/close_rate_2010_2023.xlsx`  
- `\Dropbox\RMB\RMB_intervention_JingboReplication\stata_code\data_construction.do`  
- `\Dropbox\RMB\RMB_intervention_JingboReplication\intermediate_files\cpr_deviation\deviation_30_update2021.dta`  
- `\Dropbox\RMB\RMB_intervention_JingboReplication\intermediate_files\cpr_deviation\deviation_res.dta`  
- `\Dropbox\RMB\RMB_intervention_JingboReplication\original_data\economic_variables\ex_rate2021.dta`  
- `\Dropbox\RMB\RMB_intervention_JingboReplication\original_data\economic_variables\day_night_component.dta`

---

## 1. Executive Summary

When computing strictly within-regime autocorrelations on the reproduced PBOC Central Parity Rate (CPR) deviation series (`code/output/cpr_deviation/cpr_deviation.xlsx`, $N = 1{,}260$ non-missing observations across 9 subperiods from `2017-04-06` to `2023-06-28`), first-order serial correlation is unexpectedly high:

- **`regime_2`** (5 segments, $M_1 = 576$ lag-1 pairs): $\hat{\rho}(1) = +0.415$ ($p < 10^{-22}$)
- **`regime_3`** (4 segments, $M_1 = 675$ lag-1 pairs): $\hat{\rho}(1) = +0.331$ ($p < 10^{-17}$)
- **All 9 segments pooled (strictly within-segment pairs, $M_1 = 1{,}251$):** $\hat{\rho}(1) = +0.344$ ($p < 10^{-33}$)

By contrast, an earlier construction of the CPR deviation in `\Dropbox\RMB\RMB_intervention_JingboReplication\intermediate_files\cpr_deviation\deviation_30_update2021.dta` exhibits near-zero or slightly negative lag-1 autocorrelation ($\hat{\rho}(1) = -0.151$ in `regime_2`, $+0.064$ in `regime_3`, $-0.006$ pooled within-subperiod).

Three controlled diagnostics establish the root cause with precision:

1. **Not a rolling-window artifact:** Static in-sample OLS residuals within each subperiod (and pooled by regime) on the current dataset yield equally high or slightly *higher* lag-1 autocorrelation ($\hat{\rho}(1) = +0.376$ to $+0.387$). The persistence reflects serially correlated omitted discretionary PBOC fixing guidance (counter-cyclical factor / leaning against the wind) rather than rolling out-of-sample forecast drift.
2. **Not an intercept (`noconstant`) or unit (level vs. log) artifact:** Dropping the intercept barely alters lag-1 autocorrelation (`+0.336` vs. `+0.367` in `regime_2` on the current dataset; `-0.062` vs. `-0.063` on Jingbo's dataset).
3. **Root cause — spot `close` rate quote-timing mismatch in `ex_rate2021.dta`:** `close` in `\Dropbox\RMB\RMB_intervention_JingboReplication\original_data\economic_variables\ex_rate2021.dta` is **100% identical** (1,411/1,411 dates, $\text{MAE} = 0.000000$) to `rawdata/pillar_construction/BFIXRawData/close_rate_2010_2023.xlsx` (`USDCNY Curncy`, `PX_CLOSE_1D`, NY 17:00 = 05:00/06:00 Beijing next morning), rather than the **16:30 Beijing (17:30 Tokyo) onshore close** used in the PBOC fixing formula. Replacing *only* `close` in our current pipeline with `ex_rate2021.dta`'s `close` collapses `regime_2` $R^2$ from `0.9144` to `0.7826`, more than doubles residual SD (`4.80e-4` to `10.54e-4`, ~5× residual variance), and drags `regime_2` $\hat{\rho}(1)$ from `+0.336` down to `-0.080`. Roughly 80% of Jingbo's `regime_2` residual variance is quote-timing noise that masks the true serial persistence of PBOC fixing deviations.

---

## 2. Diagnostic 1: Rolling OOS Forecast Error vs. Static In-Sample OLS Residuals

To test whether the 30-day rolling out-of-sample window ($W = 30$) induces the observed serial correlation, static in-sample OLS regressions were estimated on the same `cleaned_data/pillar_construction/new_pillar1724.xlsx` input across three variants: (i) one OLS fit per subperiod on all complete rows (`full seg`), (ii) one OLS fit per subperiod on the exact post-warm-up sample matched to `CPR_deviation` (`post-W matched`), and (iii) one pooled OLS fit per regime (`regime_2`, `regime_3`) with autocorrelations computed strictly within each subperiod.

### Table 1. Pooled Within-Regime Autocorrelation: Rolling OOS vs. Static In-Sample OLS

| Specification | Group | $M_1$ | $\hat{\rho}(1)$ | Lag-1 $p$-value | $\hat{\rho}(2)$ | $\hat{\rho}(3)$ | $\hat{\rho}(4)$ | $\hat{\rho}(5)$ |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Rolling OOS `CPR_deviation` ($W=30$) | `regime_2` | 576 | +0.415 | $2.0\times 10^{-23}$ | +0.343 | +0.309 | +0.247 | +0.222 |
| | `regime_3` | 675 | +0.331 | $8.7\times 10^{-18}$ | +0.189 | +0.025 | +0.021 | +0.096 |
| | All (within-seg) | 1,251 | +0.344 | $5.3\times 10^{-34}$ | +0.212 | +0.063 | +0.051 | +0.113 |
| Static OLS per subperiod (full seg) | `regime_2` | 727 | +0.246 | $3.2\times 10^{-11}$ | +0.279 | +0.276 | +0.211 | +0.132 |
| | `regime_3` | 795 | +0.402 | $8.2\times 10^{-30}$ | +0.275 | +0.156 | +0.136 | +0.142 |
| | All (within-seg) | 1,522 | +0.376 | $9.3\times 10^{-49}$ | +0.276 | +0.174 | +0.148 | +0.140 |
| Static OLS per subperiod (post-$W$ matched) | `regime_2` | 576 | +0.381 | $6.0\times 10^{-20}$ | +0.311 | +0.297 | +0.245 | +0.224 |
| | `regime_3` | 675 | +0.378 | $9.0\times 10^{-23}$ | +0.303 | +0.182 | +0.160 | +0.132 |
| | All (within-seg) | 1,251 | +0.378 | $7.4\times 10^{-41}$ | +0.303 | +0.195 | +0.169 | +0.142 |
| Static OLS pooled by regime (full seg) | `regime_2` | 727 | +0.396 | $1.5\times 10^{-26}$ | +0.424 | +0.412 | +0.373 | +0.289 |
| | `regime_3` | 795 | +0.385 | $1.8\times 10^{-27}$ | +0.282 | +0.194 | +0.172 | +0.154 |
| | All (within-seg) | 1,522 | +0.387 | $2.0\times 10^{-51}$ | +0.303 | +0.225 | +0.201 | +0.173 |

### Table 2. Per-Subperiod Lag-1 Autocorrelation and Static Fit

| Seg. | Regime | $N_{\text{full}}$ | Static $R^2$ | Static SD ($\times 10^{-4}$) | Rolling OOS $\hat{\rho}(1)$ | Static Full $\hat{\rho}(1)$ | Static Post-$W$ $\hat{\rho}(1)$ | Pooled-Regime OLS $\hat{\rho}(1)$ |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | `regime_2` | 65 | 0.8224 | 6.37 | +0.336 | +0.306 | +0.170 | +0.667 |
| 2 | `regime_3` | 153 | 0.8792 | 6.58 | +0.220 | +0.206 | +0.182 | +0.188 |
| 3 | `regime_2` | 152 | 0.9702 | 4.84 | +0.291 | +0.390 | +0.404 | +0.422 |
| 4 | `regime_3` | 520 | 0.7661 | 10.13 | +0.337 | +0.450 | +0.452 | +0.338 |
| 5 | `regime_2` | 272 | 0.9893 | 2.25 | +0.179 | +0.158 | +0.205 | +0.086 |
| 6 | `regime_3` | 65 | 0.8682 | 8.43 | +0.026 | +0.215 | +0.153 | +0.239 |
| 7 | `regime_2` | 111 | 0.9547 | 7.85 | +0.562 | +0.263 | +0.535 | +0.244 |
| 8 | `regime_3` | 61 | 0.7090 | 20.67 | +0.352 | +0.384 | +0.240 | +0.374 |
| 9 | `regime_2` | 132 | 0.9692 | 5.87 | +0.285 | +0.077 | +0.249 | +0.070 |

**Pooled static regime OLS estimates (reference):**

- `regime_2` ($N = 732$, $R^2 = 0.9576$, $\text{SD} = 5.72\times 10^{-4}$): $\hat{\beta} = [-0.00011,\; 0.90530,\; 0.71881]$
- `regime_3` ($N = 799$, $R^2 = 0.6927$, $\text{SD} = 12.52\times 10^{-4}$): $\hat{\beta} = [-0.00048,\; 0.32796,\; 0.60807,\; 0.36182]$

**Econometric interpretation:** OLS only enforces orthogonality between residuals and the included contemporaneous regressors ($\sum_t z_t \hat{e}_t = 0$); it does not make residuals serially uncorrelated when lagged dependent variables or lagged residuals are omitted. Because the PBOC's discretionary fixing component (counter-cyclical factor, asymmetric leaning against depreciation stress, and partial adjustment of $S^{CP}$ toward $S^{CL}$) is itself serially persistent over days and weeks, that persistence remains inside $\hat{e}_t$. Indeed, in Segment 4 (`regime_3`, 2018–2020, $N = 520$), 30-day rolling estimation *reduces* $\hat{\rho}(1)$ from `+0.450` (static) to `+0.337` (rolling OOS) by partially absorbing slow multi-week drift.

---

## 3. Diagnostic 2: Comparison with `deviation_30_update2021.dta` (`RMB_intervention_JingboReplication`)

### 3.1 Code and Data Sources

In `\Dropbox\RMB\RMB_intervention_JingboReplication\stata_code\data_construction.do` (Section 3, lines 600–1028):

- **Rolling OOS construction (Part I, lines 615–894):** Produces `\Dropbox\RMB\RMB_intervention_JingboReplication\intermediate_files\cpr_deviation\deviation_{30,45,60}_update2021.dta`.
- **Static non-rolling construction (Part II, lines 899–1005):** Produces `\Dropbox\RMB\RMB_intervention_JingboReplication\intermediate_files\cpr_deviation\deviation_res.dta`.
- **Input datasets** in `\Dropbox\RMB\RMB_intervention_JingboReplication\original_data\economic_variables\`:
  - `ex_rate2021.dta` (`date`, `cpr`, `close`, `idi_com`; `2015-08-03` to `2021-05-28`, 1,417 rows), matching sibling `close_rate.dta`.
  - `day_night_component.dta` (`date`, `c_night`, `c_day`, `x_day`, `x_night`; `2017-02-20` to `2021-05-28`, 1,041 rows).

### 3.2 Structural Differences vs. Current Pipeline

| Dimension | Jingbo (`data_construction.do`) | Current Pipeline (`code/src/cpr_deviation/pipeline.py`) |
|---|---|---|
| Raw data inputs | `ex_rate2021.dta` + `day_night_component.dta` | `cleaned_data/pillar_construction/new_pillar1724.xlsx` (Bloomberg BFIX 08:30/17:30 + CFETS `S_CP` + `close rate (new).xlsx` `Sheet3`) |
| Row date convention | Row $t$ is realization date of $S_t^{CP}$; uses `L.cpr` ($S_{t-1}^{CP}$) in `cpr1 = log(cpr/L.cpr)`, `market1 = log(close/L.cpr)`, `basket_night1`, `basket_day1` | Row $n$ is predictor date $d_n$; computes `CPt+1/CP = ln(S_{n+1}^{CP}/S_n^{CP})`, then shifts residual forward 1 row onto realization date $d_{n+1}$ |
| Intercept | `noconstant` (rolling and static) | `include_intercept: true` |
| Sample & subperiods | 6 subperiods, `2015-12-11`–`2021-05-28` (Regimes 1–3; Sub 6 ends `2021-05-28`) | 9 subperiods, `2017-02-20`–`2023-06-28` (Regimes 2–3; Sub 5 ends `2021-12-08`) |
| Deviation scale | Level difference `deviation_30 = cpr - fore_30` (exact, $\max|\text{diff}| = 0$) | Log difference `CPR_deviation = ln(S_CP) - ln(CPR_estimate)` |
| Holiday calendar | Retains 9 Western-holiday dates (`2017-04-14`, `2017-12-25`, `2018-03-30`, etc.) | Drops dates without complete Bloomberg BFIX FX quotes |

### 3.3 Autocorrelation of `deviation_30_update2021.dta` and Exact-Overlap Comparison

In the full `.dta` file ($1{,}149$ non-null rows, `2016-01-25` to `2021-05-28`; 150 trailing unmatched merge rows are `NaN`), precomputed `L_deviation_30` matches a 1-row shift strictly within each subperiod ($\max|\text{diff}| = 0$). Converting to log scale $\ln(\texttt{cpr}/\texttt{fore\_30})$ yields virtually identical autocorrelations to level `deviation_30`:

- **Full `.dta` ($\ln(\texttt{cpr}/\texttt{fore\_30})$, strictly within-subperiod pairs):**
  - `regime_1` (Sub 1, $M_1 = 257$): $\hat{\rho}(1) = -0.054$ ($p = 0.387$)
  - `regime_2` (Subs 2, 4, 6, $M_1 = 270$): $\hat{\rho}(1) = -0.151$ ($p = 0.013$)
  - `regime_3` (Subs 3, 5, $M_1 = 616$): $\hat{\rho}(1) = +0.064$ ($p = 0.113$)
  - All 6 subperiods ($M_1 = 1{,}143$): $\hat{\rho}(1) = -0.006$ ($p = 0.851$; level `deviation_30`: $-0.001$)
- **Jingbo static non-rolling residuals (`deviation_res.dta`, Subperiods 2–6):**
  - `regime_2` ($M_1 = 360$): $\hat{\rho}(1) = -0.073$ ($p = 0.166$)
  - `regime_3` ($M_1 = 676$): $\hat{\rho}(1) = +0.171$ ($p = 9.2\times 10^{-6}$; Subperiod 5 alone: $+0.181$, $p = 3.6\times 10^{-5}$)

On the **exact overlapping sample** ($N = 877$, `2017-04-06` to `2021-05-28`), same-day alignment maximizes cross-series correlation ($+0.5005$, vs. $+0.1101$ shifted $-1$ day and $+0.1443$ shifted $+1$ day), confirming both series are realization-dated — yet they diverge sharply in both volatility and persistence:

### Table 3. Exact-Overlap Comparison (`2017-04-06`–`2021-05-28`, $N = 877$)

| DTA Sub | Regime | $N_{\text{ov}}$ | Corr(DTA, Cur) | SD DTA ($\times 10^{-4}$) | SD Cur ($\times 10^{-4}$) | DTA $\hat{\rho}(1)$ | Cur $\hat{\rho}(1)$ |
|---:|---|---:|---:|---:|---:|---:|---:|
| 2 | `regime_2` | 34 | +0.586 | 6.64 | 6.03 | $-0.320$ | +0.336 |
| 3 | `regime_3` | 122 | +0.560 | 7.37 | 7.34 | +0.165 | +0.218 |
| 4 | `regime_2` | 121 | +0.313 | 13.04 | 4.77 | $-0.132$ | +0.303 |
| 5 | `regime_3` | 489 | +0.604 | 9.58 | 7.84 | +0.057 | +0.336 |
| 6 | `regime_2` | 111 | +0.473 | 12.13 | 3.06 | $-0.179$ | +0.208 |
| **Pooled `regime_2`** | | $M_1=263$ | — | — | — | **$-0.144$** ($p=0.019$) | **+0.359** ($p=5.6\times 10^{-9}$) |
| **Pooled `regime_3`** | | $M_1=609$ | — | — | — | **+0.071** ($p=0.081$) | **+0.319** ($p=3.2\times 10^{-15}$) |
| **All overlap** | | $M_1=872$ | **+0.501** | **10.28** | **6.95** | **+0.007** ($p=0.844$) | **+0.325** ($p=9.4\times 10^{-22}$) |

---

## 4. Root Cause: Controlled Ablation and Close-Rate Provenance

### 4.1 Variable-by-Variable Alignment (`2017-02-20`–`2021-05-28`, $N = 1{,}032$)

| Variable pair (Jingbo row $t$ vs. Current) | Corr | MAE | Max $|\Delta|$ | Notes |
|---|---:|---:|---:|---|
| `cpr` (JB) vs. `S_CP` (CUR) | 1.000000 | 0.000000 | 0.000000 | Identical |
| `cpr1` (JB) vs. `cur_cpr1` (CUR) | 0.997367 | 0.000014 | 0.002621 | Identical except across the 9 Western-holiday rows |
| `close` (JB[$t$]) vs. `close` (CUR[$t-1$]) | 0.999183 | **0.006486** | **0.068700** | Lagged 1 day relative to CUR[$t$] (same-day MAE = `0.010512`), but still differs by ~65 pips |
| `market1` (JB[$t$]) vs. `CL/CP` (CUR[$t-1$]) | **0.892948** | **0.000955** | 0.010037 | Major divergence in the primary close regressor |
| `basket_night1` (JB[$t$]) vs. `NTt+1/CP` (CUR[$t-1$]) | 0.964417 | 0.000342 | 0.003068 | Closely aligned on $t-1$ (same-day corr = `0.035`) |
| `basket_day1` (JB[$t$]) vs. `DT/CP` (CUR[$t-1$]) | 0.900116 | 0.000457 | 0.004674 | Aligned on $t-1$ (same-day corr = `0.014`) |

### 4.2 Controlled Ablation (Static Per-Subperiod OLS on Exact Matched Rows, Subperiods 2–6)

| Specification | `regime_2` $R^2$ | `regime_2` SD ($\times 10^{-4}$) | `regime_2` $\hat{\rho}(1)$ | `regime_3` $R^2$ | `regime_3` SD ($\times 10^{-4}$) | `regime_3` $\hat{\rho}(1)$ |
|---|---:|---:|---:|---:|---:|---:|
| 1. JB all vars, `noconstant` | 0.7758 | 10.59 | **$-0.062$** | 0.7394 | 8.98 | **+0.180** |
| 2. JB all vars, with intercept | 0.7823 | 10.57 | $-0.063$ | 0.7933 | 8.90 | +0.208 |
| 3. CUR all vars, `noconstant` | **0.9144** | **4.80** | **+0.336** | 0.7605 | 8.45 | **+0.347** |
| 4. CUR all vars, with intercept | 0.9275 | 4.72 | +0.367 | 0.8246 | 8.30 | +0.419 |
| 5. **JB `close`** + CUR `NT`/`DT` (`noconstant`) | **0.7826** | **10.54** | **$-0.080$** | 0.7518 | 8.82 | +0.235 |
| 6. **CUR `close`** + JB `NT`/`DT` (`noconstant`) | **0.8938** | **5.81** | **+0.242** | 0.7417 | 8.88 | +0.274 |

Swapping *only* `close` from CUR to JB (Row 3 $\to$ Row 5) accounts for essentially the entire `regime_2` divergence:

- $R^2$ falls from **`0.9144` to `0.7826`**.
- Residual variance rises nearly **5×** ($\sigma_{\text{CUR}}^2 = (4.80\times 10^{-4})^2 \approx 23\times 10^{-8}$ vs. $\sigma_{\text{JB}}^2 = (10.54\times 10^{-4})^2 \approx 111\times 10^{-8}$), meaning ~80% of Jingbo's `regime_2` residual variance is extra noise introduced by `close`.
- Lag-1 autocorrelation flips from **`+0.336` to `-0.080`**.

Conversely, keeping Jingbo's exact `NT`/`DT` pillars and swapping *only* `close` to our 16:30 Beijing close (Row 1 $\to$ Row 6) raises `regime_2` $R^2$ from `0.7758` to `0.8938`, cuts SD nearly in half (`10.59e-4` $\to$ `5.81e-4`), and flips `regime_2` $\hat{\rho}(1)$ from `-0.062` to `+0.242`.

### 4.3 Exact Provenance of `ex_rate2021.dta`'s `close`

Direct comparison against `rawdata/pillar_construction/BFIXRawData/close_rate_2010_2023.xlsx` (`USDCNY Curncy`, Bloomberg `PX_CLOSE_1D`) proves an exact 1-to-1 identity:

| Comparison vs. `ex_rate2021.dta` `close` | $N$ | Exact matches ($<10^{-4}$) | MAE | Median $|\Delta|$ | Max $|\Delta|$ | Corr |
|---|---:|---:|---:|---:|---:|---:|
| **`close_rate_2010_2023.xlsx` (same date $t$, full sample)** | **1,411** | **1,411** | **0.000000** | **0.000000** | **0.000000** | **1.000000** |
| `close_rate.dta` (same date $t$, full sample) | 1,211 | 1,211 | 0.000000 | 0.000000 | 0.000000 | 1.000000 |
| `close_rate_2010_2023.xlsx` (same date $t$, 2017–2021 overlap) | 1,061 | 1,061 | 0.000000 | 0.000000 | 0.000000 | 1.000000 |
| Current 16:30 Beijing close (`new_pillar1724`, lag $t-1$) | 1,060 | 18 | 0.006473 | 0.004600 | 0.068700 | 0.999171 |

**Illustration around `2019-08-05` (when USD/CNY broke 7.0 during Beijing daytime):**

| Date $t$ | `cpr` (09:15 BJ) | `ex_rate2021` `close` | `close_rate_2010_2023` ($t$) | Current 16:30 BJ close ($t-1$) | Current 16:30 BJ close ($t$) |
|---|---:|---:|---:|---:|---:|
| `2019-08-05` | 6.9225 | 6.9405 | 6.9405 | 6.9399 | 7.0322 |
| `2019-08-06` | 6.9683 | 7.0507 | 7.0507 | 7.0322 | 7.0294 |
| `2019-08-07` | 6.9996 | 7.0254 | 7.0254 | 7.0294 | 7.0410 |
| `2019-08-08` | 7.0039 | 7.0602 | 7.0602 | 7.0410 | 7.0459 |

As documented in `docs/pillar-construction-replication.md` (Section 2), Bloomberg `PX_CLOSE_1D` on date $t$ records the **New York 17:00 close of day $t-1$ (= 05:00/06:00 Beijing of day $t$)** rather than the **16:30 Beijing onshore close** referenced in the PBOC fixing mechanism. Thus, `ex_rate2021.dta`'s `close` embeds ~12 hours of post-16:30 overnight spot movement (e.g., `7.0507` vs. `7.0322` on `2019-08-06`), overlapping with `basket_night1` and introducing ~65 pips of high-frequency quote-mismatch error that both degrades fit and produces negative MA(1) attenuation in the estimated residuals.

---

## 5. Conclusions and Implications

1. **The current pipeline (`code/output/cpr_deviation/cpr_deviation.xlsx`) uses the economically correct close rate** (16:30 Beijing / 17:30 Tokyo BFIX, `close rate (new).xlsx` `Sheet3`), achieving substantially higher explanatory power ($R^2 = 0.91\text{--}0.93$ vs. $0.78$ in `regime_2`) and half the residual standard deviation compared with `deviation_30_update2021.dta`.
2. **The positive first-order autocorrelation ($\hat{\rho}(1) \approx +0.33\text{--}+0.42$) is genuine**, not an implementation bug: removing the 65-pip NY-close timing noise from `ex_rate2021.dta` uncovers the underlying serial persistence of PBOC fixing deviations.
3. **Implication for downstream empirical regressions:** Because true `CPR_deviation` is serially correlated ($\hat{\rho}(1) \approx 0.34$ overall, $\approx 0.42$ in `regime_2`, $\approx 0.33$ in `regime_3`), downstream predictive or impulse-response regressions that treat `CPR_deviation` as an unanticipated innovation should explicitly account for its predictability (e.g., controlling for lagged `CPR_deviation` or orthogonalizing into anticipated vs. surprise components, and using HAC / Newey–West standard errors).
