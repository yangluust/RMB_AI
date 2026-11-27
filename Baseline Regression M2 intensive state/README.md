# Baseline Regression M2 intensive state

State-dependent intensive-margin module. Main state: quarterly volatility 2-state, current-quarter-to-date (`rt_state2`). HMM quarterly is measurement robustness only and never enters the main table.

## Run

```bash
cd "Baseline Regression M2 intensive state"
/usr/local/bin/python3.13 code/build_state_sample.py
/usr/local/bin/python3.13 code/run_models.py
```

## Findings

I0 replicates intensive M2 exactly. I1: high-vol state → signed size more negative (−39.3 bp, t −2.26) but absolute size larger (+28.9 bp, t 1.91), driven by Dd. I2: **no state×FD interaction**; state affects level/composition, not the FD slope. See `RESULTS.md`.

## Outputs

- `output/intensive_state_sample.csv.gz` — merged sample with state, L, kink variables.
- `output/results/I0_intensive_m2/` — exact intensive M2 replication.
- `output/results/I1_state_main/` — state main effect.
- `output/results/I2_state_interactions/` — state × FD (main).
- `output/results/I3_kink_extension/` — negative-side kink × state extension.
- `RESULTS.md` — findings: state affects level/composition, not FD slope.
- `output/results/coefficients_all.csv`, `kink_tests.csv` (I3), `RESULTS.md`.
