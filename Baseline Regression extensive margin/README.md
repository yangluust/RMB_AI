# Baseline Regression extensive margin

M2 extensive margin (revision probability), probability/LPM only. The four
models share one parent and estimator:

- **M1** — cumulative Z, no duration control.
- **M2** — cumulative Z + Lbin dummies.
- **M3** — daily Z + Lbin dummies.
- **M4** — Lbin dummies only.

Sample: 2017-01-04 to 2021-12-31, `h <= 252`, valid prior, cumulative Z and
controls; 232,178 rows / 1,216 dates, 4,398 revisions. Outcomes are `Du`, `Dd`
and `Du - Dd`; `D` is descriptive only. Date-clustered CR1, `t(G-1)`.

This module is the extensive-margin counterpart of
`Baseline Regression M2 intensive margin/` (conditional size models). The
`Baseline Regression 21d rolling/` module is a separate exposure experiment and
is not part of this module.

## Layout

```text
Baseline Regression extensive margin/
  README.md
  AGENTS.md
  REGRESSION_SPECIFICATION.md
  config/diagnostics.json
  code/build_panel.py
  code/run_model.py
  output/parent_diagnostics.csv.gz
  output/coverage.json
  output/codebook.json
  output/r2_comparison.csv
  M1 Cumulative Z/
  M2 Cumulative Z plus L/
  M3 Daily Z plus L/
  M4 L only/
```

Each `M*/output/` contains `results.json` and `coefficients.csv`.

## Run

From this folder:

```sh
/usr/local/bin/python3.13 code/build_panel.py --config config/diagnostics.json
/usr/local/bin/python3.13 code/run_model.py --model M2
```

`--model` accepts `M1`, `M2`, `M3`, `M4`. Do not edit
`output/parent_diagnostics.csv.gz` by hand; rebuild with code. Gzip outputs use
`mtime=0` for deterministic hashes.

## Reading

- `REGRESSION_SPECIFICATION.md` — sample, variables, four-model ladder.
- `AGENTS.md` — module rules and commands.
- `output/r2_comparison.csv` — R² comparison across M1–M4.
- `M*/output/results.json` — coefficients, SE, t, p for each outcome.
