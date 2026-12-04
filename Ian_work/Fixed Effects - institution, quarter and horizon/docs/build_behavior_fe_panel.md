# Behavior panel fixed effects

This build creates the analysis view used for the forecast-behavior regressions.
It preserves the immutable event panel and adds fixed-effect labels downstream.

## Specification

The time fixed effect is the calendar quarter of the current observation date
`date`. It is stored as `decision_quarter`. The target date and the previous
forecast-reset date are not used to construct this field.

The main horizon fixed effect keeps the existing 21-fixing-day bins:

```text
horizon_month_21d = ceil(horizon_fixing_days / 21)
```

The robustness version uses five fixing days per bin:

```text
horizon_week_5d = ceil(horizon_fixing_days / 5)
```

The institution fixed effect is the source `company` field. This build does not
construct a `target_id` fixed effect.

The analysis sample keeps risk-set rows with `horizon_fixing_days <= 252` and
`risk_set_observed == True`. Both revision and non-revision rows remain, so the
panel can support a revision-probability outcome.

## Reproduction

From this directory, run:

```bash
python3 code/build_behavior_fe_panel.py
```

The script constructs time FE first, then institution and horizon FE. It writes:

- `output/behavior_fe_panel_h252.csv.gz`: analysis panel;
- `output/behavior_fe_level_support_h252.csv`: level and interaction support;
- `output/behavior_fe_diagnostics_h252.json`: effective specification, hashes,
  counts, and validation status.

The resulting regression FE can be represented as:

```text
company + decision_quarter + horizon_month_21d
```

For the horizon robustness comparison, replace only
`horizon_month_21d` with `horizon_week_5d`; keep `decision_quarter` unchanged.
