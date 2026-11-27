# Results: Baseline Regression M2 intensive state

Date: 2026-11-23. Sample: **D=1, 4,398 revisions** (Du=1,681; Dd=2,717; 762 dates), 2017-01-12 to 2021-12-28.

- Main state: `rt_state2` (quarterly vol 2-state, current-quarter-to-date, full-sample top-30% cutoff). High=1,624 revisions; low=2,774.
- HMM quarterly is measurement robustness only; not in the main table.
- Inference: date-clustered CR1; FE/controls as intensive M2.
- Main estimates are conditional on D=1; no selection correction.

## 0. I0 validation

I0 reproduces the saved intensive M2 `main` coefficients exactly: **max|diff| = 0.0**, PASS (n=4,398).

## 1. I1: state main effect

| Outcome | state_high | SE | t | p |
|---|---:|---:|---:|---:|
| Signed size Y (bp) | **−39.33** | 17.38 | −2.26 | 0.024 |
| Absolute size |Y| (bp) | **+28.92** | 15.12 | 1.91 | 0.056 |

**Read:** high-vol revisions are **larger in absolute magnitude** but **more negative on average**. This is a direction-composition result, not a simple “bigger revisions” story.

## 2. I2: state × FD (main)

| Outcome | state | state×Z+ | state×Z− |
|---|---:|---:|---:|
| Y | −45.21 (t −2.32) | 32.95 (t 0.60) | 7.01 (t 0.44) |
| |Y| | 29.83 (t 1.61) | −41.06 (t −0.65) | 2.59 (t 0.17) |

**No evidence that the FD slope is state-dependent.** The state main effect survives, but the interactions are small and insignificant.

## 3. Direction composition (I2 by Du/Dd)

| Direction | state_high | state×Z+ | state×Z− | n |
|---|---:|---:|---:|---:|
| Du | −9.46 (t −0.32) | −47.54 (t −0.40) | −11.14 (t −0.42) | 1,681 |
| Dd | **−57.69 (t −3.36)** | 75.29 (t 1.15) | 18.66 (t 1.28) | 2,717 |

**The state main effect is concentrated in Dd**: high-vol downward revisions are much more negative; Du shows no state effect. This explains why signed size falls while absolute size rises.

## 4. I3: negative-side kink extension

Positive-side X+ has only **4 revisions**, so I3 is negative-side only.

| Term | Estimate | t | p |
|---|---:|---:|---:|
| Wminus | 30.75 | 2.11 | 0.035 |
| Xminus | 21.27 | 0.39 | 0.697 |
| state×Wminus | 27.61 | 1.25 | 0.210 |
| state×Xminus | −34.57 | −0.58 | 0.564 |

No evidence of state-dependent kink; the within-band term is significant but the extension is fragile and not the main result. Positive side is not estimable.

## 5. Overall interpretation

1. **State affects the level/composition of intensive size**, not the response to cumulative FD:
   - high-vol → signed size more negative, mainly via Dd;
   - high-vol → absolute size larger (marginal).
2. **I2 state×FD is null**: no support for “state changes the FD slope” in this sample.
3. This is a **state main effect / direction-composition** result; it should not be written as “state-dependent FD response.”
4. D=1 conditional estimates; selection is not modelled. State comparison did not provide robust evidence that state shifts the extensive margin, so selection is a robustness concern, not a proven first stage.

## 6. Files

- `output/results/I0_intensive_m2/`
- `output/results/I1_state_main/`
- `output/results/I2_state_interactions/`
- `output/results/I3_kink_extension/`
- `output/results/coefficients_all.csv`
- `output/results/state_interactions.csv`
- `output/results/direction_composition.csv`
- `output/results/i0_validation.json`

## 7. State measurement robustness

| State | I1 state main (Y) | I1 state main (|Y|) | I2 state×Z+ (Y) | I2 state×Z− (Y) |
|---|---:|---:|---:|---:|
| main `rt_state2` | −39.33 (t −2.26) | +28.92 (t 1.91) | 32.95 (t 0.60) | 7.01 (t 0.44) |
| expanding `exp_state2` | −27.86 (t −1.36) | +33.10 (t 2.03) | 21.61 (t 0.39) | 6.47 (t 0.40) |
| lag `lag_state2` | not identified (quarter FE) | not identified | 65.22 (t 1.00) | 22.98 (t 1.16) |
| HMM `hmm_q_top30` | not identified (quarter FE) | not identified | 19.37 (t 0.38) | −6.96 (t −0.41) |
| lag-20 `lag20_state2` | not identified (quarter FE) | not identified | 49.73 (t 1.08) | −17.65 (t −0.98) |

- HMM is measurement robustness only; never in the main table.
- Quarter-level states (lag/HMM/lag-20) are absorbed by `decision_quarter` FE; only their interactions with Z are identified. Their state main effects cannot be compared under the main FE.
- **I2 interactions are null across all state measurements.** The one exception is lag-20 `|Y|` state×Z+ (−97.15, t −2.08), isolated among many tests; not a coherent pattern.
- The main result is therefore **state main/level + direction composition**, not state-dependent FD slope.
