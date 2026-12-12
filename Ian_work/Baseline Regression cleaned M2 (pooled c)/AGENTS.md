# Cleaned M2 (pooled c): module instructions

- Read the project `AGENTS.md`, `README.md` and `REGRESSION_SPECIFICATION.md`
  first.
- This module is **additive**. Do not overwrite the raw M2 results in
  `Baseline Regression extensive margin/` or `Baseline Regression intensive
  margin/`.
- `c` is fixed at **0.4221**; this module does not re-estimate c. If c changes,
  create a new config or a new module, do not edit historical outputs.
- Inputs:
  - `input/report_availability.csv.gz` and
    `input/daily_availability.csv.gz` are frozen copies from the legacy
    rolling-c conversion; do not edit them.
  - `Baseline Regression extensive margin/output/parent_diagnostics.csv.gz`
    is the M2 parent; rebuild it in that module, not here.
- Build order:
  `python3.13 code/build_cleaned_parent.py` then
  `python3.13 code/run_models.py`.
- Outputs are deterministic: gzip uses `mtime=0`; do not hand-edit
  `output/cleaned_m2_parent.csv.gz`.
- All extensive models include controls
  (`G+/G-, prior, R+/R-, B+/B-, V`) per `REGRESSION_SPECIFICATION.md`.
- Intensive:
  - raw models use `D/Du/Dd` and raw prior;
  - cleaned models use `Y_clean`, `cleaned_prior_log`, and
    `Du_clean/Dd_clean` for directional groups;
  - cleaned exactly-zero revisions stay in overall/signed/absolute but are
    excluded from cleaned directional groups. There are zero such revisions
    here.
- Inference: date-clustered CR1, \(t(G-1)\). No causal or structural claim.
- Commands:
  ```sh
  /usr/local/bin/python3.13 code/build_cleaned_parent.py
  /usr/local/bin/python3.13 code/run_models.py
  ```
- Key diagnostics: `output/coverage.json`, `output/results.json`,
  `output/summary.csv`, `output/RESULTS.md`.
