# Baseline Regression M2 intensive state

State-dependent intensive-margin module. Main state: quarterly volatility 2-state, quarter-to-date through the previous day (`rt_state2`). HMM quarterly is measurement robustness only and never enters the main table.

The module has two regressions roles. `I0_intensive_m2` keeps Lbin and `vol_z` and only replicates Signed Revision `main`. The state ladder drops `vol_z` and uses the prebuilt natural cubic spline in `L`. The L-band is not in this module. See `REGRESSION_SPECIFICATION.md`.

## Run

```bash
cd "Baseline Regression M2 intensive state"
/usr/local/bin/python3.13 code/build_state_sample.py
/usr/local/bin/python3.13 code/run_models.py
/usr/local/bin/python3.13 code/run_state_robustness.py
```

`run_state_robustness.py` would overwrite `output/results/spline/state_robustness.csv`. The file now on disk is the filled-sample run (main I1 on Y is −18.81, n = 4,398). `run_models.py` stops before writing the ladder if I0 does not match Signed Revision `main` within 1e-8. The sample does not need to be rebuilt for the duration change: the spline columns are merged at estimation time from `Baseline Regression M2 L-spline C-kink (Extensive)/output/regressors/parent_with_regressors.csv.gz`. They are not refit on the intensive sample.

## Findings

Re-estimated 2026-12-02. I0 replicates intensive M2 exactly on all 4,398 revisions. Days with fewer than 10 prior returns in the quarter have a missing state and are dropped from the spline ladder (3,630 revisions, 640 dates). On that ladder, I1 signed `state_high` is −43.61 (t −2.52); absolute `state_high` is +55.23 (t 3.24). I2 slope interactions are insignificant. See `RESULTS.md`. The Lbin ladder without `vol_z`, still filling early-quarter days, is −18.75 (t −1.20) in `output/lbin_ladder_archive/`. The spline measurement file on that same filled sample is −18.81 (t −1.19) in `output/results/spline/state_robustness.csv`; that file has not been re-run after the fill was stopped. The earlier ladder that also controlled `vol_z` is −39.33 (t −2.26) in `output/with_vol_z_archive/`.

## Outputs

- `output/intensive_state_sample.csv.gz` — merged sample with state and L. The `vol_z` column is retained. Spline columns are merged at estimation, not stored here. The L-band kink is not in this sample.
- `output/results/replication_lbin/` — intensive M2 replication, Lbin and `vol_z`.
- `output/results/spline/` — state ladder and Du/Dd split on the 3,630-row observed-state sample. `state_robustness.csv` in this folder is the earlier five-measurement file (filled sample, n = 4,398).
- `output/results/run_record.json` — controls, spline source hash, sample hash, I0 validation.
- `RESULTS.md` — findings.
- `intensive_state_logic_flow.md` — Chinese note source, title *volatility-state dependent intensive margin*.
- `intensive_state_logic_flow.pdf` — built note, 7 pages.
- `intensive_state_logic_flow_EN.md` — English companion, same order and numbers.
