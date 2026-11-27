# HMM on daily fixing deviation (FD): policy-stress state comparison

Date: 2026-11-22
Purpose: move the earlier **HMM on daily FD** work into the state-comparison framework and test the same five forecast-behaviour outcomes used for the quarterly-vol, lag-20-vol and market-HMM states.

## 1. Where the prior work came from

The earlier FD-HMM analysis was done in the legacy workspace:

- `/Users/ianwang/Desktop/lumpy forecast in CNY:USD/ci_analysis/09_level_deviation.py`
- `/Users/ianwang/Desktop/lumpy forecast in CNY:USD/ci_analysis/10_level_figure.py`
- `/Users/ianwang/Desktop/lumpy forecast in CNY:USD/ci_analysis/level_deviation_method.md`
- `/Users/ianwang/Desktop/lumpy forecast in CNY:USD/ci_analysis/output/level_hmm.json`
- `/Users/ianwang/Desktop/lumpy forecast in CNY:USD/ci_analysis/output/hmm_raw_k2_switch_mean_var_p.csv`
- `/Users/ianwang/Desktop/lumpy forecast in CNY:USD/ci_analysis/output/hmm_raw_k3_switch_mean_var_p.csv`
- `/Users/ianwang/Desktop/lumpy forecast in CNY:USD/ci_analysis/output/fig_level_deviation.png`

These files are copied to [`prior_work/`](prior_work/) for provenance. The new build refits the same 2-state HMM on daily FD and reproduces the prior smoothed stress probability (correlation **1.000**), then runs the five outcomes.

## 2. Model and diagnostics

Model: 2-state HMM on daily FD, 2017-01-04–2021-12-31, AR(1) common coefficient, state-specific mean + variance (`switching_ar=False`).

| Item | Value |
|---|---|
| log-likelihood | −3631.46 |
| BIC | **7312.64** |
| AIC | 7276.93 |
| calm regime | mean **+0.369 bp/day**, sd **2.89** |
| stress regime | mean **−2.832 bp/day**, sd **9.13** |
| expected duration | calm **16.2 天**, stress **8.3 天** |
| AR(1) | 0.240 |
| filtered stress probability mean | 0.330 |
| 3-state BIC (prior work) | 7250.44 |

Stress = high-variance / low-mean FD regime. Prior work found: 3-state model has lower BIC (7250 vs 7313), and a **mean-only / constant-variance** model is not supported (BIC 3777 vs AR(1) 3762 on standardized FD), so the level deviation is tied to the volatility regime. Main state here is **lagged filtered P(stress)>0.5** (real-time); top-30% and smoothed are robustness.

## 3. Five-fact table: FD-HMM variants (2017–2021)

| Outcome | Variant | high | low | high−low (SE) | N |
|---|---|---:|---:|---:|---:|
| Revision Frequency (%) | lagged filtered p>0.5 (main) | 1.92 | 1.85 | +0.08 (0.15) | 251,954 |
| Revision Frequency (%) | lagged filtered top30% | 1.92 | 1.85 | +0.07 (0.14) | 251,954 |
| Revision Frequency (%) | smoothed p>0.5 | 1.92 | 1.84 | +0.08 (0.14) | 252,184 |
| Revision Size (bp) | lagged filtered p>0.5 (main) | 229.8 | 203.2 | **+26.6 (13.6)** | 4,709 |
| Revision Size (bp) | lagged filtered top30% | 230.1 | 203.0 | +27.1 (13.5) | 4,709 |
| Revision Size (bp) | smoothed p>0.5 | 226.1 | 204.1 | +21.9 (12.6) | 4,717 |
| Forecast Accuracy (RMSE bp) | lagged filtered p>0.5 (main) | 524.5 | 528.6 | −4.1 (8.2) | 235,312 |
| Forecast Accuracy (RMSE bp) | lagged filtered top30% | 526.1 | 527.8 | −1.8 (8.2) | 235,312 |
| Forecast Accuracy (RMSE bp) | smoothed p>0.5 | 526.3 | 527.9 | −1.6 (8.0) | 235,542 |
| Forecast Disagreement (bp) | lagged filtered p>0.5 (main) | 311.7 | 282.9 | **+28.7 (3.2)** | 4,627 |
| Forecast Disagreement (bp) | lagged filtered top30% | 311.2 | 282.9 | +28.3 (3.2) | 4,627 |
| Forecast Disagreement (bp) | smoothed p>0.5 | 314.1 | 280.7 | +33.4 (3.0) | 4,631 |
| Consensus Alignment (slope) | lagged filtered p>0.5 (main) | 0.0015 | 0.0018 | −0.0003 (0.0003) | 251,954 |
| Consensus Alignment (slope) | lagged filtered top30% | 0.0015 | 0.0018 | −0.0003 (0.0003) | 251,954 |
| Consensus Alignment (slope) | smoothed p>0.5 | 0.0013 | 0.0019 | **−0.0006 (0.0002)** | 252,184 |

## 4. Four-state comparison on the common 2017–2021 sample

Daily FD starts in 2017, so all states are compared on 2017–2021 (not 2016–2021). Values are high−low differences with SE.

| Outcome | Quarterly vol | Lag-20 vol | HMM market vol (daily) | HMM market vol (quarterly) | FD-HMM (main) |
|---|---:|---:|---:|---:|---:|
| Revision Frequency | 0.04 (0.13) | 0.09 (0.13) | 0.23 (0.15) | −0.06 (0.13) | 0.08 (0.15) |
| Revision Size | **79.4 (12.4)** | **84.3 (13.0)** | **56.8 (13.0)** | **67.9 (12.9)** | 26.6 (13.6) |
| Forecast Accuracy | **−75.5 (6.9)** | **−46.0 (6.7)** | −12.3 (7.3) | **−33.7 (7.4)** | −4.1 (8.2) |
| Forecast Disagreement | **55.7 (2.6)** | **44.2 (3.0)** | **14.9 (3.1)** | **44.5 (2.8)** | **28.7 (3.2)** |
| Consensus Alignment | **−0.0006 (0.0002)** | **−0.0009 (0.0002)** | 0.0000 (0.0003) | **−0.0009 (0.0002)** | −0.0003 (0.0003) |

## 5. Key findings

1. **FD-HMM is not a market-volatility state.** It is a policy-deviation/ stress state; its effects are **weaker** than the volatility states:
   - Size +26.6 bp (marginal, t≈1.96) vs +57–84 bp for volatility states;
   - Disagreement +28.7 bp (significant) but smaller than quarterly/lag-20;
   - Consensus −0.0003 (ns; smoothed −0.0006) vs −0.0006 to −0.0009 for volatility states;
   - Frequency +0.08 pp (ns); Accuracy −4.1 bp (ns).
2. **FD-HMM adds little beyond the volatility states** for the five facts. Its high-stress regime is positively associated with Size and Disagreement, but it does not produce a distinct stronger pattern; the policy-deviation state and the market-volatility state are correlated (both pick up stress periods).
3. **The earlier conclusion still holds**: the FD-HMM stress state is real (BIC 7313 vs AR(1) 7791; stress mean −2.83 bp/day, duration 8.3 days; episodes align with 2017-05, 2018-06, 2019-08, 2020-02), but it is a **policy-deviation state**, not a clean exogenous volatility state. Using it in forecast regressions risks mechanical relation with revisions.
4. **Fact I/IV non-replication persists across all four states** (on the common sample): Frequency differences are near zero; Accuracy high-vol differences are negative or near zero, not the paper's "worse accuracy in volatile times."

## 6. Limitations

- Common sample is 2017–2021 because daily FD starts in 2017; not directly comparable to the 2016–2021 tables.
- FD-HMM parameters estimated on the full sample; filtered probabilities are real-time given parameters, but rolling/expanding estimation is a later robustness.
- Gaussian emission; fat tails and residual volatility clustering not fully modelled.
- FD-HMM state is a **policy-deviation state**, not a market volatility state; the five outcomes are descriptive and may be mechanically related to FD.
- Smoothed probabilities use future information; only descriptive.
- No causal interpretation.

## 7. Files

- `prior_work/` — transferred earlier FD-HMM code, memo, diagnostics, figures.
- `code/build_fdhmm_comparison.py` — refit FD-HMM + five outcomes + four-state table.
- `code/make_fdhmm_figure.py` — daily FD, stress shading, filtered/smoothed probability.
- `output/fd_hmm_diagnostics.json` — HMM parameters/BIC/durations.
- `output/fd_hmm_state_daily.csv` — daily filtered/smoothed stress probability and states.
- `output/comparison_table_fdhmm_long.csv` — long table (FD-HMM variants + common-sample four-state).
- `output/fig_fdhmm_state.png` — figure.
- `comparison_table_fdhmm.md` — compact tables.

## 8. Next steps

1. Rolling/expanding FD-HMM estimation for a genuinely real-time state.
2. Add the 3-state FD-HMM as robustness (prior BIC prefers 3 states; the third regime is a crisis state with mean −5.4).
3. Use FD-HMM state in the revision regression with controls and bootstrap; test whether it adds beyond volatility states.
4. Decide the **estimand**: policy-stress state vs market-volatility state. They should not be pooled; keep separate columns in the state comparison.
