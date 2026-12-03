# HMM market-return volatility state comparison

Date: 2026-11-22
Purpose: Route 3 — use a 2-state HMM on daily FX returns to estimate a **market-volatility regime**, then run the same five forecast-behaviour outcomes used in the quarterly-volatility comparison.

Main specification: **order 0** (`MarkovRegression`, state-specific mean + variance, constant transition).
Robustness: **order 1 with a common AR coefficient** (`MarkovAutoregression`, `switching_ar=False`).
Main state: high-variance regime; **lagged filtered probability > 0.5** (real-time).
Robustness states: top-30% filtered probability, smoothed probability, order-1 model, and a **quarterly-aggregated** HMM state (top 30% of quarters by average filtered high-vol probability).

## 1. Model diagnostics

| | order 0 (main) | order 1 (robustness) |
|---|---:|---:|
| log-likelihood | 96.63 | 100.12 |
| BIC | **−149.39** | −149.08 |
| AIC | −181.25 | −186.25 |
| high-state sd | **0.370%** | 0.375% |
| low-state sd | **0.146%** | 0.146% |
| high-state mean | −0.0072% | −0.0083% |
| low-state mean | +0.0011% | +0.0018% |
| expected duration (high) | **5.08 days** | 4.69 days |
| expected duration (low) | 9.50 days | 9.16 days |
| AR(1) coefficient | — | −0.073 |

- **BIC prefers order 0**; the common AR coefficient is small. Daily returns have weak autocorrelation but strong squared/absolute-return clustering, so the variance-switching model is the right object.
- High-vol state: sd 0.370% vs 0.146% (variance ratio ≈ 6.4); mean slightly negative. State is persistent but short (≈5 days), so it captures **volatility spikes**, not quarter-long regimes.
- Filtered high-vol probability mean = 0.346; `p>0.5` labels 390/1,495 days high (26%); top-30% threshold labels 449 days (30%).

### Quarterly aggregation

Quarter average of filtered high-vol probability; top 30% of 24 quarters = 7 high quarters:

**2018Q1, 2018Q2, 2018Q3, 2018Q4, 2020Q1, 2020Q4, 2021Q1**

Correlation between quarter-average HMM probability and full-quarter realised FX volatility = **0.919**. Overlap with the quarterly-vol high set is 5/7 quarters (quarterly-vol high also includes 2016Q1 and 2019Q3; HMM adds 2018Q2 and 2021Q1).

## 2. Comparison table

Full precision: `output/comparison_table_hmm_long.csv`.

| Outcome | Variant | high | low | high−low (SE) | N |
|---|---|---:|---:|---:|---:|
| Revision Frequency (%) | order0 filtered p>0.5 (main) | 2.10 | 1.84 | **+0.26 (0.14)** | 306,850 |
| Revision Frequency (%) | order0 filtered top30% | 2.09 | 1.83 | +0.26 (0.13) | 306,850 |
| Revision Frequency (%) | order0 smoothed p>0.5 | 2.17 | 1.80 | +0.37 (0.14) | 307,089 |
| Revision Frequency (%) | order1 filtered p>0.5 | 2.10 | 1.84 | +0.26 (0.15) | 306,611 |
| Revision Frequency (%) | **order0 quarterly top30%** | 1.84 | 1.94 | −0.11 (0.12) | 307,089 |
| Revision Size (bp) | order0 filtered p>0.5 (main) | 241.3 | 186.4 | **+54.8 (11.6)** | 5,868 |
| Revision Size (bp) | order0 filtered top30% | 237.2 | 185.0 | +52.3 (11.0) | 5,868 |
| Revision Size (bp) | order0 smoothed p>0.5 | 242.3 | 181.8 | +60.5 (10.9) | 5,868 |
| Revision Size (bp) | order1 filtered p>0.5 | 236.8 | 188.6 | +48.2 (11.8) | 5,853 |
| Revision Size (bp) | **order0 quarterly top30%** | 256.5 | 182.1 | **+74.4 (12.4)** | 5,868 |
| Forecast Accuracy (RMSE bp) | order0 filtered p>0.5 (main) | 506.5 | 500.5 | +6.0 (7.1) | 290,322 |
| Forecast Accuracy (RMSE bp) | order0 filtered top30% | 503.7 | 501.5 | +2.2 (7.0) | 290,322 |
| Forecast Accuracy (RMSE bp) | order0 smoothed p>0.5 | 510.1 | 498.4 | +11.7 (6.9) | 290,561 |
| Forecast Accuracy (RMSE bp) | order1 filtered p>0.5 | 506.7 | 500.6 | +6.1 (7.2) | 290,082 |
| Forecast Accuracy (RMSE bp) | **order0 quarterly top30%** | 505.9 | 500.4 | +5.5 (7.2) | 290,561 |
| Forecast Disagreement (bp) | order0 filtered p>0.5 (main) | 299.3 | 282.1 | **+17.2 (2.8)** | 5,566 |
| Forecast Disagreement (bp) | order0 filtered top30% | 298.3 | 281.6 | +16.7 (2.7) | 5,566 |
| Forecast Disagreement (bp) | order0 smoothed p>0.5 | 300.2 | 280.9 | +19.3 (2.7) | 5,570 |
| Forecast Disagreement (bp) | order1 filtered p>0.5 | 297.9 | 282.8 | +15.0 (2.9) | 5,562 |
| Forecast Disagreement (bp) | **order0 quarterly top30%** | 320.7 | 273.0 | **+47.6 (2.6)** | 5,570 |
| Consensus Alignment (slope) | order0 filtered p>0.5 (main) | 0.0019 | 0.0016 | +0.0003 (0.0003) | 306,850 |
| Consensus Alignment (slope) | order0 filtered top30% | 0.0018 | 0.0016 | +0.0002 (0.0003) | 306,850 |
| Consensus Alignment (slope) | order0 smoothed p>0.5 | 0.0016 | 0.0018 | −0.0002 (0.0003) | 307,089 |
| Consensus Alignment (slope) | order1 filtered p>0.5 | 0.0019 | 0.0016 | +0.0002 (0.0003) | 306,611 |
| Consensus Alignment (slope) | **order0 quarterly top30%** | 0.0012 | 0.0020 | **−0.0008 (0.0002)** | 307,089 |

## 3. Key findings

### 3.1 Daily HMM state

- **Size**: high-vol revisions are larger by **+54.8 bp** (SE 11.6), consistent with paper Fact II.
- **Frequency**: high-vol revision probability is **+0.26 pp** higher (SE 0.14), direction consistent with Fact I but only marginal.
- **Disagreement**: high-vol disagreement is **+17.2 bp** higher (SE 2.8), consistent with Fact V but much smaller than the quarterly/lag-20 states.
- **Accuracy**: +6.0 bp (SE 7.1), essentially zero; **not** the paper's Fact IV.
- **Consensus**: slope **higher** in high-vol (opposite the paper's Fact III) and insignificant; smoothed version gives a small negative.

### 3.2 Quarterly-aggregated HMM state

Aggregating the daily HMM probability to quarters changes the picture toward the quarterly/lag-20 benchmark:

- Size **+74.4 bp**, Disagreement **+47.6 bp**, Consensus slope **−0.0008** (significant): same directions as the paper's Facts II, V, III.
- Frequency −0.11 pp (ns), Accuracy +5.5 bp (ns): same non-replication as the quarterly/lag-20 states.

### 3.3 Why daily and quarterly HMM differ

The daily HMM high-vol regime lasts about **5 days**; its probability spikes around individual large returns, so the daily state is short and noisy. The paper's state is a **long volatility regime** (annual/quarterly). Once we aggregate the HMM probability to quarters (correlation 0.919 with quarterly realised volatility), the state behaves like the quarterly/lag-20 volatility state. **State frequency and aggregation matter more than the specific estimator.**

### 3.4 Comparison with the existing benchmarks

| Outcome | Quarterly vol (real-time) | Lag-20 vol | HMM quarterly top30% | HMM daily p>0.5 |
|---|---:|---:|---:|---:|
| Frequency | 0.00 pp | +0.03 pp | −0.11 pp | +0.26 pp |
| Size | +76.3 bp | +88.9 bp | +74.4 bp | +54.8 bp |
| Disagreement | +55.9 bp | +47.3 bp | +47.6 bp | +17.2 bp |
| Consensus | −0.00043 (p≈0.06) | −0.00083 | −0.0008 | +0.0003 (ns) |
| Accuracy | −46.6 bp | −5.9 bp | +5.5 bp | +6.0 bp |

Conclusion: the **quarterly-aggregated HMM** is close to the lag-20 benchmark (Size, Disagreement, Consensus) and does not support Facts I/IV. The **daily HMM** is a different, shorter state; it gives a marginal positive Frequency and weaker Disagreement, and fails the Consensus direction.

## 4. Is the HMM reliable here?

Yes, but with caveats:

- Order 0 is preferred by BIC; the two states are separated by a variance ratio of ≈6.4 and durations of 5 vs 9.5 days.
- The states align with known high-vol periods, but the high state is short and the filtered probability is noisy.
- Gaussian emission and full-sample parameter estimation are limitations; rolling/expanding estimation and t/GARCH emissions are next steps.
- The HMM is a **measurement device**, not a structural/causal state; the high-vol regime is market volatility, not policy.

## 5. Limitations

- HMM parameters estimated on the full sample; filtered probabilities are real-time **given parameters**, but rolling/expanding re-estimation is needed for a fully real-time state.
- Gaussian emissions; FX fat tails and residual volatility clustering are not fully modelled.
- Daily high-vol spells are short; state classification is sensitive at the 0.5 boundary.
- Smoothed probabilities use future information; only descriptive.
- Quarterly aggregation uses the full quarter's average probability (ex post); a real-time quarterly version should use lagged/realized-to-date information.
- Descriptive associations only; no causal interpretation.

## 6. Files

- `code/build_hmm_comparison.py` — HMM fit + five outcomes + table.
- `code/make_hmm_figure.py` — daily returns, high-vol shading, filtered/smoothed probability.
- `output/hmm_fit_diagnostics.json` — BIC/AIC, parameters, durations, state variances.
- `output/hmm_state_daily.csv` — daily filtered/smoothed high-vol probability and states.
- `output/hmm_quarterly_state.csv` — quarter-average HMM probability and quarterly top-30% state.
- `output/comparison_table_hmm_long.csv` — long comparison table.
- `output/fig_hmm_state.png` — figure.
- `comparison_table_hmm.md` — compact table.

## 7. Next steps

1. Rolling/expanding HMM estimation for a genuinely real-time probability.
2. t-distributed or GARCH-augmented emissions to handle fat tails/residual clustering.
3. Real-time quarterly aggregation (previous quarter or quarter-to-date average) instead of ex-post quarter mean.
4. Unified table comparing quarterly-vol, lag-20, and HMM states in one place.
5. Check whether the HMM high-vol state adds predictive content beyond the quarterly/lag-20 states in the revision regression.
