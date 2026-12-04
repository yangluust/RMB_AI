# Quarterly FX volatility state comparison (first version)

Date: 2026-11-22
Purpose: paper-style state comparison using **quarterly FX volatility** instead of the paper's annual inflation volatility.
Main descriptive timing: **real-time** (current-quarter-to-date volatility at the observation date); **lag** (previous quarter's full-quarter label) is the robustness version.
Main state: **2-state, top 30% of quarters = high**; 3-state q25/q75 is the robustness version.

## 1. Data and state definition

- Input panel: `state comparison table 20 day rolling/.../Consensus Alignment/output/consensus_alignment_panel_h252.csv.gz`
  (307,758 rows, 2016Q1–2021Q4, 24 quarters, 1,461 observation dates, 5,868 revisions).
- Daily FX returns: `px_close_1d_log_change` from the FE analysis panel.
- Quarterly volatility: within-quarter standard deviation of daily log returns × 10,000 (bp). 24 quarters, 2022Q1 excluded to match the forecast panel.
- **2-state**: top 30% of quarters by full-quarter volatility. With 24 quarters, `round(0.30 × 24) = 7` high quarters.
- **3-state** (robustness): bottom 25% = low, top 25% = high, middle 50% = mid.
- **Real-time state**: at observation date t, std of daily returns from the start of the current calendar quarter through t−1. Require at least 10 daily returns; otherwise use the previous quarter's label. Cutoffs are full-sample (see limitations).
- **Lag state**: state of the previous calendar quarter (full-quarter volatility). 2016Q1 is undefined and excluded from lag rows.
- Thresholds: 2-state cutoff = **27.63 bp**; 3-state q25/q75 = **19.91 / 28.16 bp**.
- **Lag-20 benchmark (added)**: quarter-mean of `px_close_1d_volatility_20d_lag1_fixing_day`, top 30% of 24 quarters = 7 high, cutoff **28.22 bp**. Quarter-vol and lag-20 high states overlap **6/7** quarters; quarter-level correlation **0.94**.

State timeline: `output/fig_qvol_state.png`.

## 2. State quarters

Full table: `output/state_quarters.csv`.

| Quarter | Vol (bp) | 2-state | 3-state |
|---|---:|---|---|
| 2016Q1 | 27.63 | high | mid |
| 2018Q1 | 29.75 | high | high |
| 2018Q3 | 33.47 | high | high |
| 2018Q4 | 31.82 | high | high |
| 2019Q3 | 30.37 | high | high |
| 2020Q1 | 36.47 | high | high |
| 2020Q4 | 31.11 | high | high |
| 2021Q1 | 27.03 | low | mid |

(其余 17 个季度为 2-state low；完整的 24 个季度见 CSV。)

## 3. Comparison table

Full precision: `output/comparison_table_long.csv`; markdown: `comparison_table.md`.

| Outcome | Timing | 2-state high | 2-state low | high−low (SE) | N | 3-state low | 3-state mid | 3-state high | N |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Revision Frequency (%) | real_time | 1.90 | 1.90 | 0.00 (0.12) | 304,670 | 1.88 | 1.93 | 1.89 | 304,670 |
| Revision Frequency (%) | lag | 1.71 | 1.97 | −0.26 (0.12) | 293,707 | 2.12 | 1.91 | 1.67 | 293,707 |
| Revision Size (bp) | real_time | 251.9 | 175.5 | **+76.3 (11.5)** | 5,785 | 165.3 | 184.0 | 258.4 | 5,785 |
| Revision Size (bp) | lag | 188.6 | 207.9 | −19.3 (10.6) | 5,572 | 183.1 | 212.7 | 200.1 | 5,572 |
| Forecast Accuracy (RMSE bp) | real_time | 472.9 | 519.5 | −46.6 (6.7) | 288,135 | 499.4 | 531.2 | 475.8 | 288,135 |
| Forecast Accuracy (RMSE bp) | lag | 476.8 | 521.2 | −44.4 (7.6) | 277,157 | 544.1 | 501.0 | 492.2 | 277,157 |
| Forecast Disagreement (bp) | real_time | 323.5 | 267.6 | **+55.9 (2.4)** | 5,530 | 257.2 | 278.4 | 326.0 | 5,530 |
| Forecast Disagreement (bp) | lag | 309.4 | 276.8 | **+32.7 (2.7)** | 5,349 | 256.2 | 284.6 | 316.1 | 5,349 |
| Consensus Alignment (slope) | real_time | 0.0015 | 0.0019 | −0.0004 (0.0002) | 304,670 | 0.0020 | 0.0018 | 0.0014 | 304,670 |
| Consensus Alignment (slope) | lag | 0.0016 | 0.0018 | −0.0001 (0.0002) | 293,707 | 0.0022 | 0.0016 | 0.0015 | 293,707 |

Definitions: Frequency = revision probability; Size = mean absolute revision (bp); Accuracy = RMSE of forecast vs target fixing (bp); Disagreement = mean cross-sectional SD within date×target (bp); Consensus = slope of downward revision on the signed consensus gap `g_100bp` (cluster-robust by date; high−low interaction).

### Lag-20 volatility 2-state (quarter-level benchmark)

| Outcome | high | low | high−low (SE) | N |
|---|---:|---:|---:|---:|
| Revision Frequency (%) | 1.93 | 1.90 | +0.03 (0.13) | 307,089 |
| Revision Size (bp) | 265.7 | 176.7 | **+88.9 (12.6)** | 5,868 |
| Forecast Accuracy (RMSE bp) | 498.0 | 503.9 | −5.9 (6.2) | 290,561 |
| Forecast Disagreement (bp) | 320.2 | 272.9 | **+47.3 (2.9)** | 5,570 |
| Consensus Alignment (slope) | 0.0012 | 0.0020 | **−0.0008 (0.0002)** | 307,089 |

## 4. Key findings (honest first pass)

1. **Revision Size: real-time high-vol size is larger** (+76 bp, p < 1e-9), consistent with paper Fact II ("larger revisions in volatile times"). But the lag version flips sign (−19 bp), so the result is timing-sensitive.
2. **Forecast Disagreement: high-vol disagreement is higher** (+56 bp real-time, +33 bp lag), consistent with paper Fact V; the 3-state version is monotonic (low 257 < mid 278 < high 326).
3. **Consensus Alignment: high-vol slope is lower** (real-time −0.00043, p≈0.06; lag −0.00013, p≈0.60), direction consistent with paper Fact III ("less alignment with consensus in volatile times") but only marginal in real-time, not significant in lag; the 3-state real-time slope is monotonic (low 0.0020 > mid 0.0018 > high 0.0014).
4. **Revision Frequency does NOT replicate the paper's Fact I.** Real-time high/low are identical (1.90% vs 1.90%); lag high-vol has *lower* frequency (1.71% vs 1.97%, p≈0.03), and the 3-state lag pattern is monotonic decreasing (2.12 → 1.91 → 1.67). This is the opposite of "more frequent revisions in volatile times."
5. **Forecast Accuracy does NOT replicate Fact IV in the aggregate.** High-vol RMSE is *lower* (472.9 vs 519.5 in real-time), opposite to "lower precision in volatile times." Horizon diagnostics show this is a composition result: high-vol is *worse* at short horizons (h=1–3) and *better* at long horizons (h=4–12); see `output/horizon_diagnostics.csv`. This may reflect the managed fixing: short-horizon forecast errors rise with market volatility, while long-horizon errors are dominated by level/trend and are smaller in high-vol periods.
6. **2-state vs 3-state**: the 2-state version is cleaner and more powerful (paper-style). The 3-state version shows monotonic patterns for Size, Disagreement, and Consensus (real-time), and a monotonic *opposite* pattern for Frequency (lag). Accuracy is non-monotonic. Use 2-state as main; 3-state as robustness.

### 4.1 Comparison with lag-20 volatility 2-state

The quarter-vol and lag-20 states are **not very different**: high-quarter overlap is 6/7 and quarter-level correlation is 0.94. Outcome patterns are broadly similar:

- **Revision Size**: both positive and significant (quarter-vol real-time +76 bp; lag-20 +89 bp). Paper Fact II direction is supported by both.
- **Forecast Disagreement**: both positive (quarter-vol +56 bp; lag-20 +47 bp). Paper Fact V is supported by both.
- **Consensus Alignment**: both negative (quarter-vol real-time −0.00043, p≈0.06; lag-20 −0.00083, p<0.001). The lag-20 benchmark actually gives the stronger Fact III result.
- **Revision Frequency**: both null (quarter-vol real-time 0.00 pp; lag-20 +0.03 pp, ns). Paper Fact I is not supported by either.
- **Forecast Accuracy**: quarter-vol shows a larger negative aggregate difference (−46.6 bp); lag-20 is essentially zero (−5.9 bp). Neither supports paper Fact IV; the quarter-vol aggregate is driven by the long-horizon composition (see horizon diagnostics).

So the failure of Facts I and IV is **not** caused by using quarterly rather than 20-day volatility. It appears to be an FX/fixing-specific difference from the inflation mechanism. The lag-20 2-state is a useful benchmark; the quarterly state adds a bit more variation in Disagreement/Accuracy but does not overturn the basic pattern.

## 5. Limitations / caveats

- Real-time state uses current-quarter-to-date volatility but **full-sample thresholds**; true real-time should use expanding/rolling cutoffs. This is a robustness item.
- State is measured at the **observation date**, not the **target quarter**. The paper's state is the target year's volatility; a target-quarter alignment is a later robustness extension.
- Lag state for 2016Q1 is undefined; lag rows exclude it. The lag sample is 293,707 vs 304,670 real-time.
- Quarterly volatility from `PX_CLOSE_1D` inherits the project's quote-clock limitations.
- Accuracy uses target fixing dates with available realized fixing; targets whose fixing date is outside the daily fixing map are dropped (N=288,135 for real-time).
- Frequency/Size exclude first reports; Size conditions on `revision_event=1`; Disagreement requires ≥2 institutions.
- All results are **descriptive associations**, not causal; state is not randomly assigned.
- The paper's state is 2-state by theory; 3-state is descriptive. The 3-state middle group mixes "normal" quarters and should not be interpreted as a structural regime.

## 6. Next steps

1. Add the original **lag-20 volatility 2-state** as a comparison column (user will provide).
2. Target-quarter state alignment (state = volatility of the target quarter, real-time/realized-to-date).
3. Expanding/rolling thresholds for a genuinely real-time version.
4. Add horizon-level 2-state figures for Frequency/Accuracy to show where the paper facts do/don't replicate.
5. Add 2-state HMM on quarterly volatility as a robustness state.
6. Bootstrap/date-cluster CIs for RMSE differences and Frequency; current SEs are cluster-robust for means/slopes, RMSE SE is delta-method approximate.

## 7. Files

- `code/build_qvol_comparison.py` — main build.
- `code/make_qvol_figure.py` — state timeline.
- `output/state_quarters.csv` — quarter-level volatility and states.
- `output/state_daily.csv` — date-level real-time/lag states.
- `output/comparison_table_long.csv` — long comparison table.
- `output/horizon_diagnostics.csv` — horizon-level Frequency/Accuracy diagnostics.
- `output/fig_qvol_state.png` — quarterly state timeline.
- `comparison_table.md` — compact table.
- `output/metadata.json` — sample counts and cutoffs.
