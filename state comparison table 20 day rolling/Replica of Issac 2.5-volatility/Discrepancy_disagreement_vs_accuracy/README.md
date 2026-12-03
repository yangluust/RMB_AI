# Why forecast disagreement differs from forecast accuracy

Two English figures are ready for presentation. Figure 1 compares the current quarterly curves. Figure 2 shows how forecasts can cluster together while their center misses the realization.

## Figure 1: quarterly comparison

![Quarterly comparison](quarterly_disagreement_vs_accuracy.png)

The blue line is Forecast Disagreement. The orange line is Forecast Accuracy measured by root mean squared error (RMSE). Higher RMSE means lower accuracy. Both use log basis points: one log basis point is 0.0001 in natural-log exchange-rate units.

In 2017Q2, adjusted disagreement is 242 log bp, while adjusted RMSE is 662 log bp. This motivates the question: how can institutions disagree relatively little while forecast errors remain large?

These are the existing main results. Disagreement retains quarter and horizon fixed effects (FE). Accuracy retains institution, quarter and horizon FE. Each retains its own main sample and forecast timing; this figure is a comparison of quarterly patterns, not a same-sample accounting decomposition.

## Figure 2: three real target dates

![Three target cases](three_target_cases.png)

All forecasts were observed on 2017-06-20. Each horizontal group has a different target. All available institutions are shown, using a shared vertical USD/CNY axis. USD/CNY is RMB per USD; a larger value means a weaker RMB.

| Target | Actual fixing date | Institutions | Forecast center | Realized fixing | Common share of squared error |
|---|---|---:|---:|---:|---:|
| 2017-09-30 | 2017-09-29 | 64 | 6.9184 | 6.6369 | 82.5% |
| 2017-12-31 | 2017-12-29 | 69 | 6.9532 | 6.5342 | 85.4% |
| 2018-03-31 | 2018-03-30 | 59 | 6.9921 | 6.2881 | 94.5% |

The forecast center is the geometric mean of institution forecasts, matching the project's use of log forecasts. The common share is the squared error of the mean log forecast divided by mean squared institution error. It is calculated separately for each raw case.

### Suggested presentation sequence

1. Point to the blue dots and side intervals. They show how far institutions are from each other. The intervals cover the middle 80% of forecasts; they are not confidence intervals.
2. Introduce the red lines. They show what actually happened at each target fixing date.
3. Point to the orange brackets. The forecast center can remain far from the realization even when many forecasts are close together.

**Suggested wording:** "Disagreement describes the spread of forecasts across institutions. Forecast accuracy also depends on where the forecast distribution sits relative to the realized exchange rate. Institutions can make similar forecasts and still share a large forecast error."

## Interpretation and scope

The three targets share one observation day but have different remaining horizons and institution availability. These are purposive illustrations of the 2017 episode, not evidence that every institution was wrong or an estimate of how frequently this happens. The raw-case accounting shares do not decompose the FE-adjusted quarterly lines. Target fixings are inherited active-project benchmarks; their original publication vintages were not reconstructed here.

## Files and rebuild

- Primary PNGs: quarterly_disagreement_vs_accuracy.png and three_target_cases.png.
- Matching vector PDFs: output/pdf/.
- Saved plotting tables, canonical results, actual-data codebook and execution records: output/.
- Detailed definitions: docs/specification.md. Current handoff: docs/handoff.md.

From this folder, using the existing recorded runtime:

```bash
/usr/local/bin/python3.13 code/build_presentation.py --config config/presentation.json
/usr/local/bin/python3.13 code/verify_presentation.py
```

Rebuilding resets visual inspection to pending. Inspect the two freshly rendered figures before marking it passed. Existing main inputs, estimates and figures are protected by checksums. The runtime is recorded; it is not a resolved dependency lock.
