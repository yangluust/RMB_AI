# Results: Baseline Regression M2 intensive state

Date: 2026-12-02. Sample: **D=1, 4,398 revisions** (Du=1,681; Dd=2,717; 762 dates), 2017-01-12 to 2021-12-28.

- Main state: `rt_state2` (quarterly vol 2-state, current-quarter-to-date, full-sample top-30% cutoff). High=1,624 revisions; low=2,774.
- HMM quarterly is measurement robustness only; not in the main table.
- Two control lists. `I0_intensive_m2` keeps `vol_z` and only checks replication of Signed Revision `main`. The state ladder (`I0_state_baseline`, I1, I2, I3, the Du/Dd split, and the five state measurements) drops `vol_z`. The other controls, FE, and date-clustered CR1 are unchanged.
- Main estimates are conditional on D=1; no selection correction.
- The with-`vol_z` ladder estimated on 2026-11-23 is in `output/with_vol_z_archive/`.

## 0. I0 validation

`I0_intensive_m2` reproduces the saved intensive M2 `main` coefficients exactly: **max|diff| = 0.0** across 18 terms, PASS (n=4,398). Signed Z+ is −49.08 (t −2.02) and Z− is +18.88 (t 2.20). This regression is the replication check. It is not the baseline the state coefficients are compared with.

The state baseline, same exposure and the ladder controls, has signed Z+ −53.21 (t −2.18) and Z− +19.78 (t 2.31). Absolute Z+ is +3.32 (t 0.14) and Z− is +12.41 (t 1.51).

## 1. I1: state main effect

I1 adds `state_high` to the state baseline. Both exclude `vol_z`.

| Outcome | state_high | SE | t | p |
|---|---:|---:|---:|---:|
| Signed size Y (bp) | **−18.75** | 15.61 | −1.20 | 0.230 |
| Absolute size \|Y\| (bp) | **+31.61** | 13.46 | 2.35 | 0.019 |

**Read:** the signed level difference is not distinguishable from zero. Absolute revisions are larger in the high state. The raw high-minus-low mean of signed Y remains +59.56. The conditional signed coefficient is a different contrast, and it is not a significant result.

## 2. I2: state × FD (main)

| Outcome | state | state×Z+ | state×Z− |
|---|---:|---:|---:|
| Y | −24.44 (t −1.37) | 32.81 (t 0.60) | 6.71 (t 0.42) |
| \|Y\| | 32.56 (t 1.91) | −41.08 (t −0.65) | 2.55 (t 0.17) |

**No evidence that the FD slope is state-dependent.** The interactions are small and insignificant. The absolute level term stays close to the I1 estimate.

## 3. Direction composition (I2 by Du/Dd)

| Direction | state_high | state×Z+ | state×Z− | n |
|---|---:|---:|---:|---:|
| Du | 18.08 (t 0.71) | −50.03 (t −0.41) | −11.98 (t −0.45) | 1,681 |
| Dd | **−49.32 (t −3.10)** | 74.99 (t 1.15) | 19.59 (t 1.34) | 2,717 |

Descriptive split, not the main test. In the downward subsample the signed state coefficient is negative; in the upward subsample it is not distinguishable from zero. The interactions are insignificant in both. No equality test of the two state coefficients was run.

## 4. I3: negative-side kink extension

Positive-side X+ has only **4 revisions**, so I3 is negative-side only. Signed Y:

| Term | Estimate | t | p |
|---|---:|---:|---:|
| Wminus | 32.07 | 2.18 | 0.030 |
| Xminus | 19.00 | 0.35 | 0.727 |
| state×Wminus | 31.73 | 1.44 | 0.151 |
| state×Xminus | −40.89 | −0.68 | 0.497 |

No evidence of a state-dependent kink on signed Y. The within-band term is significant. The extension is not the main result.

On absolute size, state×Wminus is +54.39 (t 2.44, p 0.015) and state×Xminus is −94.94 (t −1.73, p 0.084). These are extension coefficients, reported here so the absolute equation is not omitted.

## 5. Overall interpretation

1. **The pre-specified test is the I2 slope.** There is no support for a state-dependent response to cumulative FD.
2. **Signed level is not a result.** I1 `state_high` on Y is −18.75 (t −1.20). The earlier −39.33 came from the ladder that still controlled `vol_z`; that specification is archived.
3. **Absolute level is positive.** I1 `state_high` on \|Y\| is +31.61 (t 2.35). The expanding-cutoff state gives the same sign.
4. The Dd split is descriptive. It does not replace the pooled signed test.
5. D=1 conditional estimates; selection is not modelled.

## 6. Files

- `output/results/I0_intensive_m2/` — replication, controls include `vol_z`
- `output/results/I0_state_baseline/` — state-ladder baseline, no `vol_z`
- `output/results/I1_state_main/`
- `output/results/I2_state_interactions/`
- `output/results/I3_kink_extension/`
- `output/results/coefficients_all.csv`
- `output/results/state_interactions.csv`
- `output/results/direction_composition.csv`
- `output/results/i0_validation.json`
- `output/results/run_record.json`
- `output/results/state_robustness.csv`
- `output/results/state_robustness_record.json`
- `output/with_vol_z_archive/` — 2026-11-23 results, before this control change

## 7. State measurement robustness

Same ladder controls. Quarter-level states are absorbed by `decision_quarter` FE, so only their interactions with Z are identified.

| State | I1 state main (Y) | I1 state main (\|Y\|) | I2 state×Z+ (Y) | I2 state×Z− (Y) |
|---|---:|---:|---:|---:|
| main `rt_state2` | −18.75 (t −1.20) | +31.61 (t 2.35) | 32.81 (t 0.60) | 6.71 (t 0.42) |
| expanding `exp_state2` | −8.89 (t −0.48) | +35.59 (t 2.41) | 25.22 (t 0.45) | 6.33 (t 0.39) |
| lag `lag_state2` | not identified (quarter FE) | not identified | 42.84 (t 0.66) | 22.96 (t 1.17) |
| HMM `hmm_q_top30` | not identified (quarter FE) | not identified | 17.92 (t 0.35) | −4.72 (t −0.28) |
| lag-20 `state2_lag20` | not identified (quarter FE) | not identified | 33.16 (t 0.74) | −18.86 (t −1.06) |

- HMM is measurement robustness only; never in the main table.
- Signed slope interactions are insignificant for all five measurements.
- Absolute level is positive for both within-quarter states (main t 2.35, expanding t 2.41).
- Of the 28 rows in `state_robustness.csv`, three have p < 0.05: the two absolute level coefficients above, and lag-20 \|Y\| state×Z+ (−104.95, t −2.25, p 0.024). The lag-20 slope is one cell among the interaction tests, not a coherent pattern.
