# Consensus Alignment

This folder contains the active signed-gap Consensus Alignment construction.
It uses the current FE analysis view and recovers the 239 sample-entry lagged
forecasts and lagged leave-one-out consensus values from the immutable raw
forecast histories. First reports remain explicitly marked as structurally
missing and are excluded from the complete-gap regression risk set.

The main specification uses the 2016Q1–2021Q4 sample, `horizon_month_21d`,
institution and calendar-quarter FE, and no `target_id` FE. The gap is measured
as 100 times the difference between the lagged institution forecast log and the
lagged leave-one-out consensus log mean. Results are descriptive associations.

Run:

```bash
python3 "Replica of Issac‘s 2.5——Prediction influenced by volatility/Consensus Alignment/code/build_consensus_alignment.py"
```
