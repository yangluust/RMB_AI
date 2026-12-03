# Handoff: intensive state drops `vol_z`

Date: 2026-12-02.

Status (2026-12-03): the −18.75 (t −1.20) below is the Lbin ladder without `vol_z`, still filling early-quarter days. It is insignificant, and it is archived in `output/lbin_ladder_archive/`. The current signed state coefficient is −43.61 (t −2.52), on the spline ladder that leaves those days missing. See `handoff_2026-12-02_intensive_state_min_qtd.md` and `RESULTS.md`.

## Decision

`vol_z` stays a control everywhere the regression does not already classify high and low volatility. It comes out of the intensive-state comparison only.

Kept as they were: extensive margin M1–M4, L-spline C-kink, Signed Revision (including the `Z×V` interaction), Absolute Revision Size, cleaned M2 (pooled c), and the 21-day module.

## What the state module does now

`Baseline Regression M2 intensive state/config/specs.json` has two control lists.

- `replication_controls` is the old list, including `vol_z`. `I0_intensive_m2` uses it and must match Signed Revision `main` before anything else is written. Tolerance remains 1e-8.
- `controls` stops at `Bminus`. `I0_state_baseline`, I1, I2, I3, the Du/Dd split, and `code/run_state_robustness.py` share this list. I1 adds only `state_high` to `I0_state_baseline`.

The sample file was not rebuilt. `vol_z` is still a column. The 2026-11-23 results are in `output/with_vol_z_archive/` with `manifest.json`.

## Check on 2026-12-02

Command, from the module directory, with `/usr/local/bin/python3.13`:

```sh
code/run_models.py
code/run_state_robustness.py
```

- I0: max absolute difference 0 across 18 terms, n = 4,398, dates = 762.
- I1 signed `state_high` = −18.75 (t −1.20). Absolute `state_high` = +31.61 (t 2.35).
- I2 signed interactions: state×Z+ 32.81 (t 0.60), state×Z− 6.71 (t 0.42).
- Ladder result files record `"role": "state_ladder"` and a control list without `vol_z`. The replication file records `"role": "replication"`.
- Run identity: `output/results/run_record.json` and `state_robustness_record.json`.

## Writeup

- Module `REGRESSION_SPECIFICATION.md`, `RESULTS.md`, and `README.md` match this split.
- `EXPLAINER_2026-11-26_C-kink_and_intensive-state.md` has a status line. Its intensive-state numbers are the archived specification.
- Gelbach was built for the with-`vol_z` sign flip (+59.56 versus −39.33). It is retired in place. `gelbach/GELBACH_MEMO.md` says so at the top. The script was not rerun.
- `intensive_state_logic_flow.md` and its PDF, in the legacy project, use the new ladder. Section 2 still reports the saved intensive-margin coefficients.

## Still open

Date × company clustering is named in the specification and has not been estimated. The sample has `Y_winsor`; the reported regressions use raw `Y`. The Du and Dd state coefficients were not tested against each other. There is no `verify_models.py`.
