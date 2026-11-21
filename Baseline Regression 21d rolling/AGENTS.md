# Baseline Regression 21d rolling: module instructions

- Read the project AGENTS.md and `REGRESSION_SPECIFICATION.md` first.
- Main exposure: fixed 21-fixing-day rolling FD (no spell-length L).
- Outcomes: probability `D`, `Du`, `Dd`; `Du-Dd` is a derived directional summary.
  Size: signed revision bp; absolute size bp, overall/up/down.
- Controls: prior log forecast, split consensus gap `G+`,`G-`, signed market
  `R+`,`R-`, signed basket `B+`,`B-`, lagged volatility level.
- Basket missing days follow the old-project rule: missing daily basket log
  change contributes zero before accumulation; count and flag them.
  FD and market windows must be complete.
- FE: institution + observation quarter + horizon; no target FE in main.
- Inference: date-clustered CR1, `t(G-1)`; two-way date x institution as
  robustness.
- Sample: 2017-01-04 to 2021-12-31, `h <= 252`; 2016 is not covered.
  The 21-day rolling window drops the first incomplete dates.
  Complete sample: 243,241 rows / 1,174 dates; first complete 2017-02-09.
- Run `python3.13 code/build_parent.py --config config/parent.json`, inspect
  `output/coverage.json`, then `code/run_models.py`.
- Do not edit the parent CSV by hand; rebuild with code. Do not change the
  upstream FD/FE/audited inputs in this module.
