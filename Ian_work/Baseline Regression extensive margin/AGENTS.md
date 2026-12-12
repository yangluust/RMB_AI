# Extensive margin: duration vs accumulation diagnostics — module instructions

This module owns the M2 extensive margin (M1–M4). The `Baseline Regression 21d rolling/` module is a separate exposure experiment and is not part of this module.

- Read the project AGENTS.md and `REGRESSION_SPECIFICATION.md` first.
- Shared parent and estimator live at this module root; the four model folders
  own only their specification and results.
- Baseline sample standard: 2017-01-04 to 2021-12-31, h<=252, valid prior,
  cumulative Z, controls; 232,178 rows / 1,216 dates. M1 uses it; M2/M4 add
  Lbin (available for all base rows); M3 adds daily Z (232,165 / 1,214).
  Report per-model N; the four-model intersection is a robustness sample.
- Lbin: 8 right-closed bins, `1-10` reference, dummies not absorbed FE.
  Edges: (0,10],(10,15],(15,21],(21,42],(42,63],(63,105],(105,147],(147,inf).
- Outcomes: `Du`, `Dd`, `Du-Dd`; `D` descriptive only. Probability/LPM only.
- Controls: `G+`,`G-`, prior log, `R+`,`R-`, `B+`,`B-`, volatility level.
  Basket missing daily changes follow the old-project zero-contribution rule.
- FE: institution + observation quarter + horizon. Inference: date-clustered
  CR1, t(G-1); two-way robustness.
- Commands:
  `python3.13 code/build_panel.py --config config/diagnostics.json`
  `python3.13 code/run_model.py --model M1` (after the parent is built).
- Do not edit `output/parent_diagnostics.csv.gz` by hand; rebuild with code.
- Fixed 2026-11-20: `code/run_model.py` now appends `CONTROLS` to every
  model and asserts they are present. Pre-fix no-controls outputs are archived
  at `output/no_controls_archive/`; do not use them as current results.
