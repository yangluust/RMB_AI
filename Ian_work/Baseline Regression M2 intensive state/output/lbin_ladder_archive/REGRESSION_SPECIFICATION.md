# Baseline Regression M2 intensive state

Status: specification updated 2026-12-02. The state ladder excludes `vol_z` and has been re-estimated. See `RESULTS.md`. The 2026-11-23 results, which included `vol_z` in every model, are archived at `output/with_vol_z_archive/`.

Origin: `Baseline Regression M2 intensive margin` (Signed Revision; D=1, 4,398 revisions).
Purpose: test whether the **intensive-margin response to cumulative FD** is state-dependent in market volatility.

## 1. Sample

- Source sample: `Baseline Regression M2 intensive margin/output/signed_revision_sample.csv.gz`.
- D=1: **4,398 revisions** (Du=1,681; Dd=2,717), 2017-01-04 to 2021-12-31.
- Key: `date × company × target_id`; FE: company, decision_quarter, horizon_bin.
- `L`, `Zcum` and Lbin are merged from the M2 parent (`Baseline Regression extensive margin/output/parent_diagnostics.csv.gz`) by the same key; the sample is not changed.
- Inference: date-clustered CR1, t(G−1). Two-way date × company is named as robustness and has not been estimated.

### Controls

Two lists. Both keep `Gplus`, `Gminus`, `prior_log`, `Rplus`, `Rminus`, `Bplus`, `Bminus`.

- **Replication controls** add `vol_z`. Used only by `I0_intensive_m2`, so that regression can match Signed Revision `main`.
- **State-ladder controls** stop before `vol_z`. Used by `I0_state_baseline`, I1, I2, I3, the Du/Dd split, and `code/run_state_robustness.py`.

`vol_z` is the lagged 20-day volatility, standardized on unique sample dates. The state is itself a high/low classification of realized volatility. Holding `vol_z` fixed absorbs the contrast the ladder is estimating, so the ladder does not control it. The column remains in the sample file. Extensive margin, C-kink, Signed Revision, Absolute Revision Size, cleaned M2, and the 21-day module are unchanged and still control `vol_z`.

## 2. State definitions

### Main: quarterly volatility 2-state, current-quarter-to-date (`rt_state2`)

From `state comparison table quaterly volatility/output/state_daily.csv`:

- qtd realised FX volatility through t−1;
- if fewer than 10 daily returns in the quarter, use the previous quarter's state (`MIN_QTD = 10` in `state comparison table quaterly volatility/code/build_qvol_comparison.py`);
- high = qtd vol above the full-sample top-30% cutoff (27.63 bp);
- low otherwise.

**Limitation:** the cutoff is full-sample; the main specification is therefore not fully real-time. Robustness below addresses this.

### Robustness states

- `lag_state2`: previous calendar quarter's full-quarter state (predetermined).
- `exp_state2`: expanding-cutoff state, using only prior quarters' full realised vol (minimum 8 prior quarters); qtd vol > prior top-30% cutoff = high; fallback to lag state when qtd is missing.
- `hmm_q_top30`: HMM market-vol state aggregated to quarters (top 30% of quarters). **Measurement robustness only; not in the main table.**
- `state2_lag20`: lag-20 volatility 2-state, quarter-level (measurement robustness).

HMM is never the main state and does not enter the primary specification.

## 3. Models

Conditional on D=1. FE and clustering are shared. Controls are the list named above, not one list for every model.

### I0 — intensive M2 replication

Exposure \(Z^+, Z^-\), replication controls, including `vol_z`.

\[
Y=\alpha+\beta_+Z^+ + \beta_-Z^- + \sum_b\delta_b1\{L\in b\}+\gamma'X_{\text{rep}}+FE+\varepsilon.
\]

Must reproduce the saved intensive M2 `main` coefficients exactly (validation gate, tolerance 1e-8) before the ladder is written. This regression is a check. State coefficients are not compared with it, because it still contains `vol_z`.

### State baseline

Same exposure, state-ladder controls.

\[
Y=\alpha+\beta_+Z^+ + \beta_-Z^- + \sum_b\delta_b1\{L\in b\}+\gamma'X+FE+\varepsilon.
\]

I1 adds only `state_high` to this regression. I2 adds the interactions to I1. The three share \(X\).

### I1 — state main effect

\[
Y=\alpha+\beta_+Z^+ + \beta_-Z^- + \theta S + \sum_b\delta_b1\{L\in b\}+\gamma'X+FE+\varepsilon.
\]

Tests whether high-vol states have a different revision size, conditional on the ladder controls.

### I2 — state-dependent response (main)

\[
Y=\alpha+\beta_+Z^+ + \beta_-Z^- + \theta S
+ \lambda_+ S Z^+ + \lambda_- S Z^-
+ \sum_b\delta_b1\{L\in b\}+\gamma'X+FE+\varepsilon.
\]

Primary coefficients: \(\lambda_+,\lambda_-\). The main hypothesis is two-sided: state changes the response to cumulative FD. Do not select the sign after seeing results.

### I3 — kink extension (negative side only)

Rebuild \(W^\pm=\min(Z^\pm,c)\), \(X^\pm=\max(Z^\pm-c,0)\), \(c=1.96\hat\sigma_{LR}\sqrt{L-1}/100\), and estimate the negative-side terms only. Positive-side \(X^+\) has 4 revisions and is not estimable.

\[
Y=\alpha+\beta_W W^-+\beta_X X^-
+ \theta S+\lambda_W S W^-+\lambda_X S X^-
+ \sum_b\delta_b1\{L\in b\}+\gamma'X+FE+\varepsilon.
\]

This is an extension, not the main specification.

## 4. Outcomes

- **Primary:** signed revision size `Y` (bp), D=1.
- **Secondary:** absolute size `|Y|`.
- **Direction composition:** I2 estimated separately for Du=1 and Dd=1 as descriptive; report N. Do not treat split samples as the main test.
- Winsorisation: p1/p99 as robustness; main uses raw `Y`. Winsorisation has not been re-estimated on the ladder.

## 5. Selection and interpretation

- Main estimates are **conditional on D=1**; they are not unconditional effects.
- State comparison does **not** provide robust evidence that state shifts the extensive margin; report the extensive state effect as context, not as a proven first stage.
- Two-part/IPW is a robustness check, not the main identification; Heckman is not required unless claiming unconditional/causal effects.
- All estimates are conditional associations; no causal language.

## 6. Pre-specified decisions

- Main state: `rt_state2`; HMM only robustness.
- Main model: I2, signed size, linear FD.
- Main coefficients: \(\lambda_+,\lambda_-\); two-sided.
- I0 must pass exact replication (tolerance 1e-8) before the state ladder is written.
- The state ladder, including its no-state baseline, excludes `vol_z`. I0 keeps `vol_z` and is not the comparison baseline.
- I3 is an extension; do not promote it to main if it is more significant.
- Report all outcomes/states; no selection on p-values.

## 7. Layout

```text
Baseline Regression M2 intensive state/
  REGRESSION_SPECIFICATION.md
  README.md
  RESULTS.md
  config/specs.json
  code/build_state_sample.py
  code/run_models.py
  code/run_state_robustness.py
  output/intensive_state_sample.csv.gz
  output/with_vol_z_archive/
  output/results/
    I0_intensive_m2/
    I0_state_baseline/
    I1_state_main/
    I2_state_interactions/
    I3_kink_extension/
    run_record.json
    state_robustness.csv
```
