# Consensus Alignment build

The analysis view uses the active FE panel and the signed pre-decision gap

```text
g = 100 * (forecast_log_lag1 - loo_consensus_log_mean_lag1)
```

The FE panel starts on 2016-01-04. The builder reads the immutable institution
forecast CSVs under `input/original/bloomberg/invidiual_comapnies/` and creates a
canonical event table in memory at the grain `company × target_id ×
change_date`. It uses the latest forecast event before the first panel date to
recover the initial lagged forecast and the cross-institution leave-one-out
mean for the 239 sample-entry pairs with pre-existing forecasts.

The 669 first-report pairs remain structurally undefined because the institution
has no earlier forecast for that target. They remain in the all-row analysis
view with an explicit reason and are excluded from the complete-gap risk set.

The primary sample is 2016Q1–2021Q4, with 21-fixing-day horizon bins, calendar
quarter time FE, institution FE, and no target FE. Volatility states use the
observation-date lagged 20-day close volatility and date-level q25/q75 cutoffs.

Run from the active project root:

```bash
python3 "Replica of Issac‘s 2.5——Prediction influenced by volatility/Consensus Alignment/code/build_consensus_alignment.py"
```

The builder writes an all-row panel, a complete-gap risk set, recovery audit,
quarterly and horizon/state coefficient tables, covariance matrices, figures,
metadata, and a source manifest. It does not modify the FE input panel or raw
forecast files.
