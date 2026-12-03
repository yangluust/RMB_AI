# Disagreement / Accuracy / Volatility diagnostic

This is the accounting and sample-comparability diagnostic of the PRE-FE raw-dispersion figures, authorized on 2026-10-08. The active Forecast Disagreement figures have subsequently been replaced with quarter/horizon FE at user direction. This diagnostic retains raw cell SD for the exact error identity and selects the pre-FE Disagreement benchmark from the explicit active-project history snapshot. It does not select a new primary sample or import legacy data/results. Its conclusion is descriptive, not causal identification.

## Scope and inputs

Read the active FE panel and recovered Consensus Alignment panel. Recover inherited forecasts exclusively from the latter, joining on date × company × target_id. These remain protected generated inputs. The FE panel additionally contains 2022Q1 rows outside the diagnostic window; key coverage is required within the configured eligible scope, and out-of-scope unmatched keys remain explicit in the audit. Target realizations are the unique central parity rate on target_fixing_date observed in the active FE panel. Dates beyond that panel's target coverage are explicitly excluded from any accuracy comparison, not silently supplemented from another data vintage.

The configured 2016Q1–2021Q4 risk set, at most 252 fixing days horizon, and observation-date lagged 20-day market-return volatility follow the existing diagnostic scope. Both current and inherited forecasts must be observed for the primary common sample. Require at least two institutions in a date × target cell. No forecast-revision restriction is applied. No inherited first report is manufactured.

## Definitions and exact decomposition

For one date × target cell, let y denote the log target fixing multiplied by 10,000, and f_i the similarly scaled institution forecast. A positive signed error y-f_i means the forecast USD/CNY is below the realization. Define the within-cell mean forecast f_bar, number of institutions N, and squared-error average MSE.

MSE = mean_i[(y-f_i)^2]
    = mean_i[(f_i-f_bar)^2] + (y-f_bar)^2.

The cross term is zero because mean_i(f_i-f_bar)=0. The first component is the population forecast variance (denominator N). The published Disagreement series instead uses sample SD (denominator N-1): its squared value times (N-1)/N equals the decomposition's dispersion component. Do not insert the published sample variance directly without this correction.

The second component is the squared error of the within-cell average forecast in log units. It is called the common error component, not an estimate of statistical bias and not evidence that every institution's individual error is identical. It differs from the existing leave-one-out consensus used in revision analysis.

Quarterly decomposition takes equal cell means of MSE, dispersion variance and common squared error. This retains the identity. Mean cell RMSE, square root of mean cell MSE, and institution-count-weighted pooled RMSE are distinct summaries; report and name all of them. The primary matched-correlation comparison uses mean cell sample SD and mean cell RMSE, sharing rows, cells, dates and volatility.

An extra observation-count-weighted decomposition checks weighting sensitivity. Each covariance/slope decomposition uses the same quarterly volatility and equal quarter weights; component slopes sum to the MSE slope. These slopes do not identify the causal effect of volatility and are not significance tests.

## Comparison bridge

1. Re-read the unchanged accuracy quarterly series and the explicitly archived pre-FE disagreement quarterly series; reproduce their correlations. The archived Disagreement code/config/input identities must match its original metadata.
2. Reproduce original inherited-forecast disagreement using the full eligible target set; it contains unrealized targets, so do not attach accuracy or a decomposition to that full series.
3. Restrict disagreement to covered targets and the common row sample.
4. Compute both metrics on exactly the same current forecasts; repeat for inherited forecasts.
5. Report raw accuracy plus the existing institution/horizon/quarter RMSE WLS adjustment using its shared implementation and an isolated diagnostic destination. This is not a new FE analysis of disagreement.

## Sensitivity and interpretation

Report Spearman correlations, omission of each quarter, omission of each year, and within-horizon quarterly correlations without any FE. These are diagnostics, not automatic reasons to delete dates. The configured example compares 2017Q2 and 2018Q3; it is illustrative and the complete 24-quarter table remains available.

For the 2017 pattern, compare current fixing, average forecast, and realized target fixing. Realized future change and forecast-implied future change are both expressed relative to current fixing. Their difference equals the common signed forecast error. This describes which direction forecasts missed; it does not establish an information-processing or policy mechanism.

## Grain, keys and reporting

- sample_membership.csv.gz: one active FE-panel date × company × target row, unique key date/company/target_id, with source identities and eligibility flags.
- common_observations.csv.gz: one retained common date × company × target row. Contains analysis-only forecasts, realized targets, errors and future-change decompositions; not a cleaned fact layer.
- common_cells.csv: one forecast_basis × date × target cell; primary key forecast_basis/date/target_id. Foreign keys resolve to observed date-target groups.
- quarterly_diagnostics.csv: one forecast_basis × quarter; unique key.
- correlations.csv: one sample/metric/volatility definition; stores sample sizes and metric units.
- sensitivities.csv: one diagnostic scope/omitted period/metric/basis row.
- derived codebooks: actual types, missingness, unique counts and summary statistics, with documented variable definitions.

The report generator reads canonical machine results, validates their identities, and inserts numbers dynamically. Keep displayed examples distinct from stored original FE-adjusted accuracy. Preserve all input, unchanged accuracy and selected historical benchmark hashes before/after execution. The active Disagreement figure is not a protected pre-FE benchmark; its current FE output is owned by the parent module. Runtime metadata records actual environment; the existing project has no resolved environment lock and is not represented as a clean locked-environment reproduction.
