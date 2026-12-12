# Revision Frequency

This folder builds the active-project revision-frequency figures from the FE
analysis view. It does not import legacy data or legacy result files.

The outcome is `revision_event`, a numerical forecast revision indicator. The
risk set supplies the denominator. First reports are not revisions in the source
panel, and same-value events remain non-revisions.

The primary sample is `2016Q1–2021Q4`, with `horizon_month_21d` as the main
horizon. The volatility state is calculated from observation-date lagged
20-day volatility within this sample: bottom 25% is Low, middle 50% is Mid,
and top 25% is High.

Models:

- Quarterly figure: a linear probability model with institution, horizon and
  observation-quarter fixed effects. The plotted curve is the fitted intercept
  plus the quarter effect, holding the reference institution and horizon fixed.
- Horizon figure: a linear probability model with institution, observation
  quarter and horizon-state fixed effects. The plotted curves are the fitted
  intercept plus each horizon-state effect, holding the reference institution
  and quarter fixed.

The estimation is treatment-coded WLS on institution × horizon × quarter cell
means, weighted by the underlying row counts. This equals row-level OLS for
these dummy specifications. Predictions are not clipped or recentered. They
are descriptive conditional levels, not population-average probabilities or
causal effects.

Rows with missing lagged volatility are retained in the quarterly outcome model
but excluded from the horizon-state model, because a state cannot be assigned.
Horizon 1 is retained and marked as sparse in the metadata.

Historical builder command from the active project root (do not rerun until the relocation issue below is repaired):

```bash
python3 "Replica of Issac‘s 2.5——Prediction influenced by volatility/Revision Frequency/code/build_revision_frequency.py"
```

## Revision definition (2026-10-05)

The active output uses the Step 1 corrected definition in `Baseline Regression/Two-Part Process Validation/Step 1 Zero Nonzero Revision Distribution/output/audited_distribution_panel.csv.gz`. First reports are excluded from the denominator; exact same-value updates are non-revisions; panel-entry priors are recovered from the immutable forecast history. The builder records the corrected sample and event counts in `revision_frequency_metadata.json`.

## Current execution limitation (2026-10-17)

The source audit now resides at the Baseline Regression/ path above, but this builder and its config still use the former project-root Two-Part location. Saved figures and metadata remain evidence of their original run. Correcting this README does not repair the code/config or revalidate the model. See project KNOWN_ISSUES.md before any rebuild.
