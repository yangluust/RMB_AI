# Trend20: parallel replication specification

Authorized 2026-10-15. The current user asks for independent FD20 and Trend20 states in their two pre-created directories, while retaining all original volatility figures. This specification implements that instruction; no FD model refit, data migration, or original result overwrite occurs.

## State and timing

Formula: `sum(log(P[t-j])-log(P[t-j-1]), j=1..20) = log(P[t-1])-log(P[t-21])`. Observation t is a Chinese fixing-calendar day. Exactly 20 daily components end on the preceding fixing-calendar day. The earliest market price endpoint is t-21, not t-20. The existing market series retains its published PX_CLOSE_1D labels and unresolved quote-clock limitations. Units: natural-log units and signed log basis points (10,000 per log unit). USD/CNY is RMB per USD. Positive Trend20 means net RMB depreciation; positive FD20 means positive net actual-minus-fitted fixing residual, not an identified policy shock.

FD20 reads the sole daily primary selected by preset config/daily_fd_version_selection.json. Its interpolated entry is an alias of the same primary, and its checksum must match. The earlier Short Segment FD Filling/output/daily_selection.json is retired under preset appendix/retired_versions/. The requested version includes in-sample warm-up filling, all 28 initial R1 short-segment residuals, and CPR-level interpolation. It is not the old output/in_sample_filled daily series and is not the forecast-reset cumulative FD panel. All required components are summed with their signs. Preserve latest information dates, counts of interpolated/short-fill/warm-up days, and retrospective flags. Do not discard retrospective values: the user specifically chose this version. Do not describe these states as fully real-time.

Calendar gaps remain rows. A missing component makes the complete 20-day state unavailable; no partial sums, zero filling, rolling over only nonmissing observations, or carrying state forward. Calendar/index/date joins are validated. The daily rolling layer spans the entire input calendar before any outcome/sample restriction.

## State assignment and samples

Follow original unique-date q25/q75 grouping: low <= q25, high > q75, otherwise mid. Values are signed; low/high are neither absolute strength nor automatically negative/positive. Frequency and Size thresholds use the full corrected valid-prior risk set; Size conditions on numerical revision only after state assignment. Accuracy thresholds use available-target/forecast dates. Consensus thresholds use its recovered parent-panel dates, prior to its signed-gap complete-case condition. Disagreement thresholds use inherited-forecast dates before cell construction. These inherited populations are documented rather than silently harmonized.

Both quarterly and horizon/state models require available state, making their indicator/outcome coverage coherent. This explicit adaptation changes original quarterly samples: Frequency/Size originally retain missing-volatility dates in their quarterly outcomes. FD begins later and can exclude whole quarters. Reference institution and minimum horizon follow the original module; reference time becomes the earliest observed retained quarter. Source eligibility bounds remain 2016Q1-2021Q4 and <=252 fixing-day horizons (Accuracy inherits its available-target rule). No sample is selected based on significance.

## Outcomes and inherited estimators

1. Frequency: corrected Step 1 valid-prior denominator; first reports excluded, exact same-value updates are nonrevisions, recovered sample-entry priors retained. Import original Frequency fit_fe_levels. Row-equivalent cell-count WLS with institution, horizon, observation-quarter / horizon-state categories. Display intercept plus shown category, nuisance categories fixed at reference; no clipping.
2. Size: restrict corrected risk set to revision_event=1. Outcome abs(revision_bp_step1). Import original Size fit_fe_levels with inherited cell-count WLS and reference-level normalization. No negative adjusted-value truncation.
3. Accuracy: preserve original forecast_log (current/reported-or-carried forecast) and target-fixing map from the active FE panel. Do not change its inherited revision flag because the flag is only a descriptive field here. Cell MSE then raw RMSE; original summarize_rmse and adjust_rmse compute row-count WLS and pooled observation-weighted nuisance standardization. No second square root or clipping.
4. Disagreement: raw sample SD (N-1) of inherited log forecasts within date x target, times10,000. At least two institutions required. Import original fe_standardization.standardize: equal cell weights, quarter + horizon FE for time; quarter + horizon-state for states, evaluated at pooled equal-cell nuisance distributions. No institution/target FE.
5. Consensus: read the existing recovered Consensus Alignment parent panel, preserving g_100bp, upward/downward revision indicators, and nonrevisions. g_100bp =100*(inherited log forecast - lagged leave-one-out mean log forecast). Separate quarterly LPMs have institution/horizon FE and one gap slope. The new generalized quarterly helper retains the original formula and fixing-date-clustered CR1 t(G-1) inference, allowing fewer than24 quarters. Import original fit_horizon_state for pooled institution/quarter/horizon-state FE and 36 cell-specific gap slopes. The legacy volatility_state_tminus1 name is only an explicit in-memory estimator interface adapter; new exported display columns use state.

Quarter blue lines are equal-weight unique-date indicator means, including the full valid-prior risk set for Size, as in the source construction. Correlation is Pearson correlation across displayed quarters and is descriptive. Consensus quarterly plots display only the signed-gap coefficient, zero reference and 95% confidence interval, matching the original volatility presentation. They have no indicator overlay, secondary axis or correlation annotation. Stored descriptive correlations remain historical diagnostics, not displayed figure contents. Frequency/Size/Accuracy/Disagreement retain descriptive point estimates without invented confidence bands; Consensus preserves its existing pointwise95% intervals.

## Files, keys, and provenance

- output/state_daily.csv: one observation fixing date; key=date; includes daily components, 20-day endpoints, missingness and FD provenance.
- each outcome/output/sample.csv.gz: key=date/company/target_id, complete actual model sample.
- each outcome/output/state_dates.csv: date-level threshold population, distinct from conditional Size/Consensus rows.
- Forecast Disagreement/output/forecast_disagreement_cells_h252.csv: key=date/target_id.
- quarter display tables: key=quarter; horizon display tables: key=horizon_month_21d/state. Coefficients: term within a model. Covariances: row term/column term.
- each module/output/support.csv: quarter/horizon/state complete grid including zero-support cells, with row and unique-date counts.
- output/results.json: canonical module diagnostics, actual parameters, input/code/config hashes, runtime and limitations. output/codebook.csv is generated from actual exported data. All new derived layers remain analysis outputs.
- output/independent_validation.json: independently recomputed state sums and input links, QR references for fitted levels, raw-SD/RMSE identities, consensus coefficients/covariance/interval checks and original-file protection.
- individual figures: PNG/PDF from saved display CSVs. output/pdf/state_chartbook.pdf and output/index.html consume those canonical figures/results; assembly does not estimate.

## Execution and limitations

Build with code/build_state_replication.py, independently verify with code/verify_state_replication.py, then assemble using report/code/state_chartbook.py with bundled PDF dependencies. The analysis uses the existing Python3.13 runtime and records exact versions; no new global installation. No uv lock or root Git exists; hashes and effective configuration do not constitute a locked-environment reproduction. No random computation, so no artificial seed.

The original pre-existing asset protection list was captured before construction. The root project contract check already failed before this task because the preset manifest points to a former AGENTS.md hash. Its exact failure is retained under the FD module's output/audit/preexisting_contract_check.json. Do not rewrite old inventory/protection baselines to conceal this. These new state outputs have independent manifests and checks.

Two metrics describe different constructs and have different coverage; comparisons to original volatility figures are descriptive and may reflect sample composition. Sparse one-month horizons and zero quarter/horizon/state cells are disclosed; complete displays rely on the inherited additive FE models. The whole28-observation in-sample FD segment has approximately zero net sum mechanically from its intercept; partial20-day sums need not be zero.

## Current execution-location limitation (2026-10-17)

The saved state results remain available. The shared builder, verifier and module config still reference the former project-root Two-Part directory for the corrected-revision audit or helper code. That module now lives inside Baseline Regression/. These paths require code/config maintenance before a new execution; this documentation update changes neither the recipes nor prior results. See project KNOWN_ISSUES.md.
