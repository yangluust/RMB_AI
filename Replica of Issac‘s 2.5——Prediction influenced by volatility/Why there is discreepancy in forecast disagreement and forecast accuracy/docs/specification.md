# English presentation figures: specification

## Authority and scope

This module implements the user's request for two figures and English Markdown in the existing folder. It consumes saved active-project results. It does not estimate or replace the main Disagreement or Accuracy models, change their samples, or reconstruct original source vintages.

## Figure 1: quarterly comparison

Join the current main quarterly Disagreement and Accuracy tables one-to-one on observation quarter, covering 2016Q1-2021Q4. Plot forecast_disagreement_fe_bp and rmse_fe_bp on one shared vertical axis measured in log basis points. One log basis point is 10,000 times a difference in log exchange rates. RMSE means root mean squared error; larger RMSE means less accurate forecasts.

Disagreement retains its quarter and horizon fixed effects (FE), equal date-target-cell weights and inherited-forecast basis. Accuracy retains its institution, quarter and horizon FE, existing weighting, current-forecast basis and realization coverage. The figure compares their existing quarterly patterns; it does not assert identical samples or controls. Preserve the source estimates exactly. Mark 2017Q2 as the illustrative quarter and omit the volatility curve.

## Figure 2: three observed forecast distributions

Configuration explicitly selects observation date 2017-06-20 and targets 2017-09-30, 2017-12-31 and 2018-03-31. These are the three nearest available targets with at least 40 institutions on the earlier selected observation day. That day came from the earlier December-target example nearest the median raw disagreement in 2017Q2. This is a purposive illustration of the 2017 episode; selection is not an estimate of its prevalence.

One horizontal group represents one target. Plot all available institution forecasts vertically in USD/CNY, meaning RMB per USD. Larger USD/CNY means a weaker RMB. The vertical scale is shared across all groups. Deterministic horizontal stacking prevents overlap; it is not an economic variable. No observations or outliers are dropped. Institution availability can differ across targets.

Each blue dot is exp(forecast_log), using the current forecast in the existing common-sample diagnostic. The forecast center is exp(mean(forecast_log)), a geometric mean consistent with the project's log-scale error measure. The blue side interval is the empirical 10th-90th percentile of forecast levels, not a confidence interval. The red segment is the target realization. The orange bracket spans the center-to-realization distance in exchange-rate levels; it is not the total RMSE.

The nominal target can fall on a weekend. Preserve and report the actual target fixing date from the source observation table rather than relabeling it as the nominal target date. The realized fixing levels are inherited active-project benchmarks, not independently reconstructed real-time vintages.

## Single-cell accounting check

Within one observation-date/target cell, let n be the institution count, l_i the log forecast of institution i, y the log realized target fixing, and c the average of l_i. First define each error as y-l_i. Its decomposition is (y-c)+(c-l_i). Square this expression and average over institutions. The cross term vanishes because the average of c-l_i is zero. Thus the mean squared error (MSE) equals the population forecast variance plus the squared error of the mean log forecast.

Multiply squared log quantities by 100,000,000 to express them in squared log basis points. Raw Disagreement uses the sample variance denominator n-1, so its squared value must be multiplied by (n-1)/n before comparison with the population variance component. Compute RMSE by taking the square root of MSE once. These raw-cell identities are validation of the case examples, not an accounting decomposition of FE-standardized curves.

## Generated tables and keys

- output/quarterly_comparison.csv: one observation quarter; primary key quarter. Both plotted values are copied from current main estimates.
- output/case_summary.csv: one selected date-target cell; primary key case_id, candidate key date/target_id. Includes actual fixing date, institution count, log-bp measures, level measures and raw-cell accounting components.
- output/case_forecasts.csv: one institution/date/target observation; primary key date/company/target_id. case_id is a foreign key to the summary table. Source fields are retained, and forecast_level_usdcny is a generated analysis variable.
- output/codebook.csv: generated field descriptions, types, missing/unique counts and numeric summaries from these actual tables.
- output/results.json: canonical result record used by English README and handoff generation.
- output/run_metadata.json and output/validation.json: actual execution identities, environment, checks and visual-review state.

## Validation and build order

Check source hashes against the source inventories and diagnostic report metadata; read current data; validate keys, exact quarter matches and target realizations; derive the three presentation views; generate both figures; generate English Markdown from saved results; independently verify the saved tables; render both PDFs and inspect the fresh images. Keep all pre-existing scientific assets byte-identical against output/audit/protection_before.json.

The existing runtime is used without installing dependencies. Record its actual package versions and source hashes. An observed environment is not a resolved environment lock. The active project lacks a root Git checkout; do not describe this export as a locked-environment, end-to-end reconstruction.
