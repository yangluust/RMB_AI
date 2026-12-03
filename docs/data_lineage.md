# Data lineage

This project keeps the Lecture 2 separations: immutable `input/`, canonical
`cleaned/`, generated data pipelines, and analysis `output/`. Legacy folder
names for the FD/FE/audit pipelines are preserved because the Replica configs
and recorded hashes resolve against them.

## Stage table

| # | Stage | Input | Script / config | Output | Grain | Key | Unit / timing |
|---|---|---|---|---|---|---|---|
| 1 | Raw forecasts | Bloomberg histories | — (received) | `input/original/bloomberg/invidiual_comapnies/*.csv` | company × target period × change date | (company, period, change_date) | CNY per USD; `file` is the snapshot date |
| 2 | Raw basket | received workbook | — | `input/received/cpr_memo/new_pillar1724.xlsx` | fixing date | date | CNY per USD; received, not reconstructed |
| 3 | Canonical forecast fact | FE analysis view (stage 5) | `cleaned/code/build_canonical_cleaned_layer.py` | `cleaned/data/forecast_observation_fact_h252.csv.gz` | date × company × target_id | (date, company, target_id) | forecast event, target date, revision flags, horizon, risk set; FKs to three dimensions |
| 4 | Daily FD | stages 1–2 | `(preset).../code/` (see its README/AGENTS) | `(preset).../output/daily_fd_primary.csv` | fixing date | fixing_date | daily FD residual in log bp; origin/interpolation/information-date flags |
| 5 | Cumulative net FD | stage 4 | `(preset).../Cumulative FD Variants/code/` | `.../output/net/cumulative_fd_panel.csv.gz` | company × target × observation fixing date (interval) | (date, company, target_id) | signed sum over `reset < fixing date <= previous observation fixing date`; bp; completeness flags |
| 6 | FE analysis view | stages 1, 4, 5 | `Fixed Effects - institution, quarter and horizon/code/` | `.../output/behavior_fe_panel_h252.csv.gz` | company × target × fixing day | (date, company, target_id) | forecast level, prior level, horizon, market return, lagged volatility, FE fields; `h <= 252` |
| 7 | Audited revisions | stage 6 + raw histories | `Two-Part .../Step 1/code/` | `.../output/audited_distribution_panel.csv.gz` | company × target × fixing day | (date, company, target_id) | audited numerical revision flags, prior forecasts, event history; SHA-256 `4f8018fe…` |
| 8 | New baseline (to build) | stages 5–7 | TBD | `output/baseline_regression/` | TBD | TBD | document grain/keys/sample/units before estimation |

## Definitions that must not drift

- **Quotation:** USD/CNY is RMB per USD; higher = weaker RMB. Upward revision =
  higher USD/CNY forecast = expected weaker RMB.
- **FD:** observed log fixing minus model-implied log fixing; positive = fixing
  above the model (RMB weaker than the model).
- **Cumulative FD:** signed sum over the forecast-reset interval, then split into
  nonnegative positive/negative parts; do not divide by duration in the legacy
  baseline.
- **Revision:** `10000 * (log F_t - log F_{t-1})` in basis points; `D`, `Du`,
  `Dd` are audited numerical-change indicators.
- **Horizon:** `h <= 252` canonical fixing days in this project's analysis view.
- **Volatility:** `px_close_1d_volatility_20d_lag1_fixing_day`, a 20-fixing-day
  window lagged one fixing day.

## Generated but frozen for the new baseline

The FD daily/cumulative panels, the FE analysis view and the audited revision
panel are generated, not primitive facts. They are kept fixed for the new
baseline so that the estimation sample is reproducible. Rebuild them only
through their own code/config and after explicit authorization; do not edit the
CSV/GZ files by hand.

## The Replica derived input

The two state Replicas read

`Replica of Issac‘s 2.5——Prediction influenced by volatility/Consensus Alignment/output/consensus_alignment_panel_h252.csv.gz`

(26 MB, SHA-256 `e61099ec…`). This is a **generated derived input**, not a
canonical table. It was retained because the state Replicas cannot build
without it. To get a fully code-only tree, delete it and run the volatility
Consensus Alignment build first (see `rebuild_order.md`).

## Known lineage gaps

1. Step 1's config points to `Baseline Regression/config/baseline_common.json`,
   which is not part of the new tree. Only `docs/legacy/baseline_common.json`
   is available. Rebuilding the audited panel needs a path decision; the panel
   itself is frozen and present.
2. The Replicas' saved metadata refer to legacy execution paths and hashes.
   Their outputs were removed; a rebuild writes new metadata.
3. `report/code/artifact_identity.py` keeps legacy path aliases; review before
   using historical identity checks.
