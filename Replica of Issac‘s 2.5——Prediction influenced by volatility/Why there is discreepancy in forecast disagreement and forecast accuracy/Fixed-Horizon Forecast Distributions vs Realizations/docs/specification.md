# Fixed-horizon forecast distributions vs realizations

Scope: a descriptive plot at an exact remaining horizon, using all eligible target dates. It does not replace the parent figures or re-estimate adjusted Disagreement/Accuracy curves.

## Timing, sample and units

Use current forecasts from the active behavior panel, with risk_set_observed true and horizon_fixing_days exactly equal to the configured value. A horizon is target_fixing_day_index minus observation fixing_day_index; the last forecast-change date does not define the observation date. Every target has exactly one observation date. Keep all available institution forecasts, including unchanged and extreme values; do not require a same-day revision, inherited forecast or volatility. Use finite forecast levels and verify the log transformation against the source. Each institution contributes one forecast per target.

The realization is the unique active-panel central_parity_usdcny on the source-mapped target_fixing_date. Preserve the nominal target_id separately: a weekend target can map to an earlier fixing day. Targets with no covered snapshot or realization are excluded, without importing outside-panel benchmarks. USD/CNY means RMB per USD; a larger value means a weaker RMB. Source benchmarks are inherited processed-panel realizations, not newly reconstructed real-time vintages.

## Graphical definitions

Box bottom/center/top are the 25th/50th/75th percentiles of raw forecast levels using linear interpolation. The box therefore contains the middle 50% of forecasts. Whiskers reach the most extreme observations within 1.5 times the interquartile range of the box edges. Every observation, including outliers beyond whiskers, appears as a faint dot. Reuse the parent's pure horizontal_swarm helper for deterministic horizontal stacking; horizontal offsets have no economic meaning. The dark blue box line is the median, not the geometric-mean center of the earlier parent figure. A red short horizontal segment is the realized fixing; it is not a confidence interval or a bar drawn from zero.

Targets are chronological across rows. Both rows share a vertical scale spanning every forecast and realization; no trimming, winsorization or axis breaks. Labels give nominal target date and institution count. Plot English text consistently with the parent presentation. The figure illustrates the possibility of shared errors; it is not a formal test of disagreement-accuracy correlation or a causal mechanism.

## Authoritative generated outputs

- output/forecast_observations.csv: one institution/date/target; primary key date/company/target_id. target_id is a foreign key to target_summary.
- output/target_summary.csv: one eligible target; primary key target_id. Includes observation and actual fixing dates, box statistics, level error, and fraction of forecasts above the realization.
- output/codebook.csv: definitions, units, types, N, missing/unique counts and numeric summaries generated from these actual tables.
- output/results.json: canonical counts and selected figure identity. README.md and docs/handoff.md read this saved record and target_summary.
- output/run_metadata.json: effective settings, input/code/config identities, observed runtime and output hashes. output/independent_validation.json records a separate saved-output verification. output/visual_review.json is reset to pending on rebuild.
- Module-root fixed_horizon_forecasts_vs_realizations.png is the primary image; output/pdf/fixed_horizon_forecasts_vs_realizations.pdf is a vector export. output/preview.png is a smaller identical-layout preview.

## Rebuild and checks

Use the existing Python 3.13 environment. Run code/build_figure.py --config config/figure.json, then code/verify_figure.py. No environment installation or upstream estimation is part of this build. The independent verifier reconstructs selected observations from the canonical fact snapshot, joins the source fixing calendar, recomputes quantiles and whiskers, reconciles prior support, and checks source/output protection hashes. After rendering the PDF and inspecting the fresh PNG/PDF preview, record visual review using the verifier's --visual-review-notes argument.

The active project has no root Git repository or resolved environment lock. Runtime/package versions and code hashes are recorded; this is a reproducible downstream plotting recipe in the observed environment, not a claim of locked-environment upstream replication. Preserve prior support records and all existing parent numerical assets.
