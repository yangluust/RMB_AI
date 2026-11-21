# Cleaned canonical layer

This directory contains a documented **processed-source canonical snapshot**.
It does not claim that the unavailable upstream CFETS intraday basket files
have been reconstructed.

## Tables

- `data/forecast_observation_fact_h252.csv.gz`: one row per
  `observation date × company × target_id`. Its primary key is
  `(date, company, target_id)`. It contains forecast-event, target-date,
  revision-event, horizon, and risk-set fields promoted from the active FE
  panel. Source missingness is preserved; missing values are not replaced by
  zero.
- `data/institution_dimension.csv`: one row per `company`.
- `data/target_dimension.csv`: one row per `target_id`.
- `data/horizon_dimension.csv`: one row per
  `horizon_month_21d × horizon_week_5d` combination.
- `data/codebook.csv`: generated column-level grain and role documentation.
- `data/canonical_cleaned_layer_metadata.json`: source hash, keys, foreign-key
  checks, runtime, and limitations.

The fact table has foreign keys to the three dimensions. The generated builder
is `code/build_canonical_cleaned_layer.py`. It reads only the active FE panel
and writes generated files under `cleaned/data/`; it does not modify inputs.

Z/FD, volatility, consensus-gap, FE identifiers used for estimation, and
regression outcomes remain analysis-layer variables. They are intentionally not
promoted into this canonical source-fact snapshot.
