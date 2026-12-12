# Baseline Regression M2 intensive state

State-dependent intensive-margin module. Main state: quarterly volatility 2-state, current-quarter-to-date (`rt_state2`). HMM quarterly is measurement robustness only and never enters the main table.

The state ladder does not control `vol_z`. `I0_intensive_m2` still does, and only as a replication of Signed Revision `main`. See `REGRESSION_SPECIFICATION.md`.

## Run

```bash
cd "Baseline Regression M2 intensive state"
/usr/local/bin/python3.13 code/build_state_sample.py
/usr/local/bin/python3.13 code/run_models.py
/usr/local/bin/python3.13 code/run_state_robustness.py
```

`run_models.py` stops before writing the ladder if I0 does not match Signed Revision `main` within 1e-8. The sample does not need to be rebuilt for the control change: `vol_z` stays in the sample file and is omitted from the ladder.

## Findings

Re-estimated 2026-12-02. I0 replicates intensive M2 exactly. On the ladder, I1 signed `state_high` is −18.75 (t −1.20); absolute `state_high` is +31.61 (t 2.35). I2 slope interactions are insignificant. See `RESULTS.md`. The previous ladder, which controlled `vol_z`, is in `output/with_vol_z_archive/`.

## Outputs

- `output/intensive_state_sample.csv.gz` — merged sample with state, L, kink variables. The `vol_z` column is retained.
- `output/results/I0_intensive_m2/` — intensive M2 replication, including `vol_z`.
- `output/results/I0_state_baseline/` — no-state regression on the ladder controls.
- `output/results/I1_state_main/` — state main effect.
- `output/results/I2_state_interactions/` — state × FD (main).
- `output/results/I3_kink_extension/` — negative-side kink × state extension.
- `output/results/run_record.json` — controls, sample hash, I0 validation.
- `output/results/state_robustness.csv` — five state measurements on the ladder controls.
- `RESULTS.md` — findings.
