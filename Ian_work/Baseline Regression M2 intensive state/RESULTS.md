# Results: Baseline Regression M2 intensive state

Date: 2026-12-02. Sample: **D=1, 4,398 revisions** (Du=1,681; Dd=2,717; 762 dates), 2017-01-12 to 2021-12-28.

- Main state: `rt_state2` (quarterly vol 2-state, current-quarter-to-date, full-sample top-30% cutoff). Days with fewer than 10 prior returns in the quarter have a missing state and are dropped from the ladder. Observed state: high=1,440; low=2,190; missing=768 (122 dates). Ladder n=3,630, 640 dates.
- HMM quarterly is measurement robustness only; not in the main table.
- Two roles. `I0_intensive_m2` keeps Lbin and `vol_z` and only checks replication of Signed Revision `main`. The state ladder (`I0_state_baseline`, I1, I2, and the Du/Dd split) drops `vol_z` and replaces Lbin with the five-column natural cubic in `L` (knots 10, 30, 70, 150). The other controls, FE, and date-clustered CR1 are unchanged. The five state measurements in `state_robustness.csv` use that same control set and the same spline, on the earlier sample that still filled a missing early-quarter state from the previous quarter (n = 4,398). They have not been re-estimated on the 3,630-row ladder. The L-band kink is not estimated.
- The five spline coefficients are duration controls. They are not reported as a duration effect, and the knots were not retuned.
- Main estimates are conditional on D=1; no selection correction.
- Earlier ladders: `output/with_vol_z_archive/` controls `vol_z` and uses Lbin (2026-11-23). `output/lbin_ladder_archive/` drops `vol_z` and still uses Lbin (earlier on 2026-12-02).

## 0. I0 validation

`I0_intensive_m2` reproduces the saved intensive M2 `main` coefficients exactly: **max|diff| = 0.0** across 18 terms, PASS (n=4,398). Signed Z+ is −49.08 (t −2.02) and Z− is +18.88 (t 2.20). This regression is the replication check. It is not the baseline the state coefficients are compared with.

The spline state baseline is estimated on the 3,630 rows with an observed state. Signed Z+ is −50.70 (t −2.06) and Z− is +18.67 (t 1.63). Absolute Z+ is −0.15 (t −0.01) and Z− is +20.89 (t 1.86).

## 1. I1: state main effect

I1 adds `state_high` to the spline state baseline. Both exclude `vol_z`.

| Outcome | state_high | SE | t | p |
|---|---:|---:|---:|---:|
| Signed size Y (bp) | **−43.61** | 17.30 | −2.52 | 0.012 |
| Absolute size \|Y\| (bp) | **+55.23** | 17.06 | 3.24 | 0.001 |

**Read:** on the dates where the quarter-to-date state is observed, both the signed level and the absolute level leave zero. High-state signed revisions are more negative. Absolute revisions are larger. These are conditional on D=1 and on at least 10 prior returns in the quarter.

## 2. I2: state × FD (main)

| Outcome | state | state×Z+ | state×Z− |
|---|---:|---:|---:|
| Y | −42.05 (t −2.26) | 61.69 (t 1.14) | −14.62 (t −0.77) |
| \|Y\| | 55.48 (t 2.87) | −53.80 (t −0.91) | 8.93 (t 0.47) |

**No evidence that the FD slope is state-dependent.** The interactions are small and insignificant. The absolute level term stays close to the I1 estimate.

## 3. Direction composition (I2 by Du/Dd)

| Direction | state_high | state×Z+ | state×Z− | n |
|---|---:|---:|---:|---:|
| Du | 37.75 (t 1.11) | −56.28 (t −0.40) | −31.90 (t −1.08) | 1,335 |
| Dd | **−66.43 (t −3.44)** | 87.78 (t 1.46) | −5.71 (t −0.31) | 2,295 |

Descriptive split, not the main test. In the downward subsample the signed state coefficient is negative; in the upward subsample it is not distinguishable from zero. The interactions are insignificant in both. No equality test of the two state coefficients was run.

## 4. Overall interpretation

1. **The pre-specified test is the I2 slope.** There is no support for a state-dependent response to cumulative FD.
2. **Signed level, on the observed-state sample, is −43.61 (t −2.52, p 0.012).** Two earlier ladders without `vol_z` still filled the first 10 days, and both are insignificant. The Lbin ladder is −18.75 (t −1.20, p 0.230), in `output/lbin_ladder_archive/`. The spline row on that same filled sample is −18.81 (t −1.19, p 0.235), in `state_robustness.csv`. These are two saved estimates: −18.81 is the spline coefficient before the fill was stopped, and −18.75 is the Lbin coefficient on the filled sample. The −39.33 figure is the archived ladder that also controlled `vol_z`.
3. **Absolute level is positive.** I1 `state_high` on \|Y\| is +55.23 (t 3.24).
4. The Dd split is descriptive. It does not replace the pooled signed test.
5. D=1 conditional estimates; selection is not modelled. On the filled sample, replacing Lbin with the spline moves the signed state coefficient from −18.75 to −18.81, and both stay insignificant. The current −43.61 is the spline on the sample that leaves the early-quarter state missing. No Lbin estimate was saved for that 3,630-row sample.

## 5. Files

- `output/results/replication_lbin/I0_intensive_m2/` — replication, Lbin, controls include `vol_z`
- `output/results/replication_lbin/i0_validation.json`
- `output/results/spline/I0_state_baseline/` — state-ladder baseline, spline, no `vol_z`
- `output/results/spline/I1_state_main/`
- `output/results/spline/I2_state_interactions/`
- `output/results/spline/coefficients_all.csv`
- `output/results/spline/state_interactions.csv`
- `output/results/spline/direction_composition.csv`
- `output/results/spline/state_robustness.csv`
- `output/results/spline/state_robustness_record.json`
- `output/results/run_record.json`
- `output/lbin_ladder_archive/` — no-`vol_z` ladder before the spline replacement
- `output/with_vol_z_archive/` — 2026-11-23 results, Lbin and `vol_z` in every model

## 6. State measurement robustness

These rows were estimated before early-quarter days were set to missing, so they still use the previous-quarter fill (n = 4,398, 762 dates). They have not been re-estimated on the current ladder. The main-state I1 row here is the spline estimate on that filled sample, −18.81. The Lbin archive's corresponding row is −18.75. Quarter-level states are absorbed by `decision_quarter` FE, so only their interactions with Z are identified.

| State | I1 state main (Y) | I1 state main (\|Y\|) | I2 state×Z+ (Y) | I2 state×Z− (Y) |
|---|---:|---:|---:|---:|
| main `rt_state2` | −18.81 (t −1.19) | +30.63 (t 2.30) | 34.56 (t 0.63) | 7.28 (t 0.46) |
| expanding `exp_state2` | −8.73 (t −0.46) | +34.06 (t 2.33) | 26.70 (t 0.48) | 6.79 (t 0.42) |
| lag `lag_state2` | not identified (quarter FE) | not identified | 43.17 (t 0.68) | 22.96 (t 1.19) |
| HMM `hmm_q_top30` | not identified (quarter FE) | not identified | 20.16 (t 0.40) | −1.03 (t −0.06) |
| lag-20 `state2_lag20` | not identified (quarter FE) | not identified | 33.21 (t 0.74) | −18.07 (t −1.05) |

- HMM is measurement robustness only; never in the main table.
- Signed slope interactions are insignificant for all five measurements.
- Absolute level is positive for both within-quarter states (main t 2.30, expanding t 2.33).
- Of the 28 rows in `state_robustness.csv`, three have p < 0.05: the two absolute level coefficients above, and lag-20 \|Y\| state×Z+ (−102.59, t −2.26, p 0.024). The lag-20 slope is one cell among the interaction tests, not a coherent pattern.

## 7. Absolute size by revision sign

I0–I2 of `|Y|` on the spline ladder, split by the sign of Y. On positive revisions `|Y|=Y`, so the coefficients match a signed regression on the same rows. On negative revisions `|Y|=-Y`, so every coefficient is the signed coefficient with the sign flipped. The identity holds at max|diff| = 0. Source: `output/results/spline/absolute_direction.csv`.

Positive revisions: 1,335 rows, 345 dates.

| Model | Z+ | Z− | state | state×Z+ | state×Z− |
|---|---:|---:|---:|---:|---:|
| I0 | −130.45 (t −3.16) | +27.69 (t 1.52) |  |  |  |
| I1 | −124.24 (t −2.76) | +27.23 (t 1.49) | +16.33 (t 0.57) |  |  |
| I2 | −104.83 (t −2.13) | +46.37 (t 1.54) | +37.75 (t 1.11) | −56.28 (t −0.40) | −31.90 (t −1.08) |

Negative revisions: 2,295 rows, 476 dates. A positive coefficient is a larger downward move.

| Model | Z+ | Z− | state | state×Z+ | state×Z− |
|---|---:|---:|---:|---:|---:|
| I0 | +26.36 (t 1.07) | +0.40 (t 0.05) |  |  |  |
| I1 | +34.63 (t 1.41) | −3.61 (t −0.40) | +60.96 (t 3.50) |  |  |
| I2 | +60.56 (t 2.36) | −6.22 (t −0.58) | +66.43 (t 3.44) | −87.78 (t −1.46) | +5.71 (t 0.31) |

Within positive revisions, Z+ scales the size down and the state level does not. Within negative revisions, the I1 state level is +60.96 (t 3.50). The slope interactions stay insignificant in both groups. I2's Z and state terms are the low-state slope and the level at zero cumulative FD; they are not subtracted from I1.
