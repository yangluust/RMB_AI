# Revision Size

This folder builds the active-project revision-size figures from the FE analysis
view. It does not import legacy data or legacy result files.

The outcome is the absolute size of a numerical revision:

`abs(revision_log_panel) * 10,000`

Only rows with `revision_event = 1` enter the outcome sample. A positive and a
negative forecast change with the same absolute size therefore receive the same
revision-size value.

The primary sample is `2016Q1–2021Q4`, with `horizon_month_21d` as the main
horizon. Volatility states are calculated once from unique observation dates in
the full risk set, using observation-date lagged 20-day volatility and the
confirmed q25/q75 cutoffs. They are then attached to revision rows; the
cutoffs are not recalculated on the revision-only sample.

Models:

- Quarterly figure: absolute revision size on institution, horizon and
  observation-quarter fixed effects. The plotted curve is the fitted intercept
  plus the quarter effect, holding the reference institution and horizon fixed.
- Horizon figure: absolute revision size on institution, observation quarter
  and horizon-state fixed effects. The plotted curves are the fitted intercept
  plus each horizon-state effect, holding the reference institution and quarter
  fixed.

The estimation is treatment-coded WLS on institution × horizon × quarter cell
means, weighted by the underlying revision-event row counts. This equals
revision-event-level OLS for these dummy specifications. Predictions are not
recentered or clipped. They are descriptive conditional levels, not
population-average effects or causal estimates.

Historical builder command from the active project root (do not rerun until the relocation issue below is repaired):

```bash
python3 "Replica of Issac‘s 2.5——Prediction influenced by volatility/Revision Size/code/build_revision_size.py"
```

## Revision definition (2026-10-05)

The active output uses the Step 1 corrected definition in `Baseline Regression/Two-Part Process Validation/Step 1 Zero Nonzero Revision Distribution/output/audited_distribution_panel.csv.gz`. First reports are excluded and exact same-value updates are non-revisions. The 11 panel-entry numerical revisions recovered from immutable history are included in the size outcome. The builder records the corrected sample and event counts in `revision_size_metadata.json`.

## Current execution limitation (2026-10-17)

The source audit now resides at the Baseline Regression/ path above, but this builder and its config still use the former project-root Two-Part location. Saved figures and metadata remain evidence of their original run. Correcting this README does not repair the code/config or revalidate the model. See project KNOWN_ISSUES.md before any rebuild.
