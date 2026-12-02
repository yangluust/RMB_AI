# Baseline Regression M2 intensive state

Status: specification updated 2026-12-02. The state ladder is I0–I2. It excludes `vol_z` and uses the natural cubic spline in `L` in place of Lbin. The L-band kink is not part of this module. See `RESULTS.md`. Two earlier ladders are archived: `output/with_vol_z_archive/` still controls `vol_z` and uses Lbin; `output/lbin_ladder_archive/` drops `vol_z` and still uses Lbin. Those archives include the retired kink extension.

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
- **State-ladder controls** stop before `vol_z`. Used by `I0_state_baseline`, I1, I2, the Du/Dd split, and `code/run_state_robustness.py`. The saved `output/results/spline/state_robustness.csv` uses these controls and the spline, and it still fills a missing early-quarter state from the previous quarter (n = 4,398). It was not re-estimated after those days were left missing.

`vol_z` is the lagged 20-day volatility, standardized on unique sample dates. The state is itself a high/low classification of realized volatility. Holding `vol_z` fixed absorbs the contrast the ladder is estimating, so the ladder does not control it. The column remains in the sample file. Extensive margin, C-kink, Signed Revision, Absolute Revision Size, cleaned M2, and the 21-day module are unchanged and still control `vol_z`.

### Duration

Two duration controls, matching the two roles above.

- **Replication** uses the eight right-closed Lbin dummies, reference bin 1–10. Only `I0_intensive_m2` uses them.
- **State ladder** uses the five natural-cubic columns `L_spline_1`…`L_spline_5`. Internal knots are 10, 30, 70 and 150, the same knots as `Baseline Regression M2 L-spline C-kink (Extensive)/config/knots.json`. The columns are merged from that module's `output/regressors/parent_with_regressors.csv.gz` on `date × company × target_id`. The basis is not rebuilt on the intensive sample, because the boundary knots depend on the range of `L` in the parent. All 4,398 rows match. The five coefficients are duration controls, not a duration result, and the knots are not retuned.

## 2. State definitions

### Main: quarterly volatility 2-state, current-quarter-to-date (`rt_state2`)

From `state comparison table quaterly volatility/output/state_daily.csv`:

- qtd realised FX volatility through t−1;
- if fewer than 10 prior daily returns in the quarter, the day is not labelled high or low and the state is missing. Those rows stay in the replication sample and are dropped from the state ladder. The previous quarter's label is not used to fill them (`MIN_QTD = 10`). The rule avoids labelling the start of the quarter with later days, and it leaves those days for the institution to judge the current quarter's state;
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

Exposure \(Z^+, Z^-\), Lbin dummies, replication controls, including `vol_z`.

\[
Y=\alpha+\beta_+Z^+ + \beta_-Z^- + \sum_b\delta_b1\{L\in b\}+\gamma'X_{\text{rep}}+FE+\varepsilon.
\]

Must reproduce the saved intensive M2 `main` coefficients exactly (validation gate, tolerance 1e-8) before the ladder is written. This regression is a check. State coefficients are not compared with it, because it still contains `vol_z`.

### State baseline

Same exposure, state-ladder controls, spline in \(L\). \(f(L)\) is the five-column natural cubic named above.

\[
Y=\alpha+\beta_+Z^+ + \beta_-Z^- + f(L)+\gamma'X+FE+\varepsilon.
\]

I1 adds only `state_high` to this regression. I2 adds the interactions to I1. The three share \(X\).

### I1 — state main effect

\[
Y=\alpha+\beta_+Z^+ + \beta_-Z^- + \theta S + f(L)+\gamma'X+FE+\varepsilon.
\]

Tests whether high-vol states have a different revision size, conditional on the ladder controls.

### I2 — state-dependent response (main)

\[
Y=\alpha+\beta_+Z^+ + \beta_-Z^- + \theta S
+ \lambda_+ S Z^+ + \lambda_- S Z^-
+ f(L)+\gamma'X+FE+\varepsilon.
\]

Primary coefficients: \(\lambda_+,\lambda_-\). The main hypothesis is two-sided: state changes the response to cumulative FD. Do not select the sign after seeing results.

## 4. Outcomes

- **Primary:** signed revision size `Y` (bp), D=1.
- **Secondary:** absolute size `|Y|`.
- **Direction composition:** I2 estimated separately for Du=1 and Dd=1 as descriptive; report N. Do not treat split samples as the main test.
- **Absolute size by sign:** I0, I1 and I2 of `|Y|` on Du=1 (1,681; `|Y|=Y`) and Dd=1 (2,717; `|Y|=-Y`). Same spline ladder and controls.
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
- The state ladder, including its no-state baseline, excludes `vol_z` and uses the prebuilt L spline. I0 keeps Lbin and `vol_z` and is not the comparison baseline.
- The L-band kink is not estimated here.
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
  output/lbin_ladder_archive/
  output/results/
    run_record.json
    replication_lbin/
      I0_intensive_m2/
      coefficients.csv
      i0_validation.json
    spline/
      I0_state_baseline/
      I1_state_main/
      I2_state_interactions/
      coefficients_all.csv
      state_interactions.csv
      direction_composition.csv
      state_robustness.csv
      state_robustness_record.json
```
