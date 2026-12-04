# Historical strict-FD construction specification

> 文档核对：2026-10-17。This describes the earlier gap-preserving strict estimator and its two-version follow-up, not current primary ownership. Current construction is described in [primary_fd_specification.md](primary_fd_specification.md). Earlier `data/`, `output/strict_*`, `output/in_sample_filled/`, `output/zfd_distribution/` and `archive/` artifacts now live beneath `../appendix/retired_versions/`. Commands below record historical execution; do not run retired estimator/distribution main entry points to recreate active versions.

## Purpose

This preset constructs the strict cumulative fixing-deviation measure between
two forecast adjustments by the same institution. The measure is the sum of
daily market-residual fixing deviations between the previous forecast reset and
the day before the next reset.

The data and timing rules follow the received construction used by the authors
of `reference/20250513CPR_RA_Memo.pdf`. The received CPR workbook is copied
into `input/new_pillar1724.xlsx` as an immutable input. It is a processed
pillar workbook, not the complete upstream intraday basket archive. The cleaned
forecast-event panel is retained as an immutable input because rebuilding
institution-level forecast vintages is a separate upstream task.

## Definition

For predictor date `t`, the daily fixing-change regression uses the memo's
regime-specific equation:

```text
log(CP[t+1] / CP[t]) = a_t
  + b1_t log(Close[t] / CP[t])
  + b2_t log(NT[t+1] / CP[t])
  + b3_t log(DT[t] / CP[t]) + error[t+1].
```

R1 uses `Close` and `Sbar`; R2 uses `Close` and `NT`; R3 uses `Close`, `NT`,
and `DT`. The fixed memo regime dates are used as a transparent specification.
After every regime change, the script waits for 30 usable transitions within
the new **continuous time segment** before producing a residual. Recurring labels
are separate segments: the later R2 cannot borrow training observations from an
earlier R2. `regime_segment_id` is the one-based position in the configured date
rules and identifies the continuous segment; `regime` identifies its equation.
The existing rule-date basis remains `next_fixing_date`. R1 has no 30-observation training
window in the received 2017-start workbook, so no R1 residual is produced.

`CP` is the PBOC central parity. `Close` is the close-rate observation.
`DT` is the memo's daytime constructed rate and `NT` is its overnight
constructed rate. Each estimate uses the previous 30 usable transitions. The
residual is attached to the actual next fixing date from the canonical fixing
calendar; it is not attached by shifting the next workbook row.

For a forecast revision on date `t`, let `r` be the previous revision's fixing
day index. The strict cumulative measure is

```text
Z_strict(t) = sum of residual[tau] for r < tau <= t-1,
```

provided every residual in that interval is observed. If any residual is
missing, `Z_strict(t)` is missing. Missing residuals are never replaced by
zero. Empty intervals after a valid residual series has started are valid zeros.

The packaged revision sample keeps `h <= 252`, `revision_event == 1`, and
`interval_complete == 1`. Current counts are saved in
`output/strict_sample_diagnostics.json`. This denominator uses the bundled
panel's event definition and is distinct from the downstream corrected revision
definition and baseline complete-case sample.

## Data layers

- `input/new_pillar1724.xlsx`: received CPR/DT/NT/close source workbook.
- `input/daily_fixing_event_panel_exposure_20bp.csv.gz`: cleaned institution
  forecast-event panel and canonical fixing calendar.
- `data/market_residual_fixing_deviation_regime_selected_30d.csv`: rebuilt
  regime-selected daily residuals, rolling coefficients, fit diagnostics, and
  date-alignment fields.
- `data/market_residual_fixing_deviation_regime_selected_30d_diagnostics.json`:
  source, alignment, regime, and warm-up counts.
- `data/regime_segment_training_audit.csv`: one row per continuous segment,
  including its usable transitions, warm-up, residual count, and first residual.
- `output/strict_revision_sample_h252.csv.gz`: analysis-ready strict revision
  sample.
- `output/strict_cumulative_fixing_deviation_panel_h252.csv.gz`: packaged
  panel-level cumulative series.

## Missing data and date alignment

The memo reports observations at 08:30 and 17:30 Tokyo time, and documents
manual Bloomberg checks and limited latest-available fills where exact-time
observations were unavailable. We use the memo's received source construction;
we do not silently invent new fills in this preset.

- **DT missing:** the transition is not strict unless the memo-defined source
  construction supplies a verified value.
- **NT missing:** the transition is not strict unless the next actual morning
  observation is available under the memo's timing rule.
- **Close missing:** no forward-fill is applied. The close is retained only
  with the source timestamp/definition used in the received construction.
- **Date mismatch:** the canonical fixing calendar determines `t+1`. A source
  row is not relabelled merely because it is the next row in the workbook. If
  the workbook's next row and the canonical next fixing disagree, the entire
  transition is excluded because the received NT cannot be assigned to the
  canonical target without the missing intraday source.
- **Residual warm-up after a regime switch:** this is a model-estimation gap,
  not a raw-data gap. Every continuous segment restarts independently. The first
  30 usable transitions remain missing in this strict out-of-sample version;
  the separate in-sample filled version is now implemented. An unusable source
  row does not count toward the 30 usable training observations.

Each daily output also saves the first and last **realization fixing dates** in
its training window. These dates must belong to the output's segment and precede
its realization. The older `training_start_date` and `training_end_date` fields
continue to describe predictor rows, which can be one fixing day earlier.

`SOURCE_MANIFEST.csv` is the current module inventory. Archived snapshot manifests
and runtime diagnostics retain execution-time identities; they are not rewritten
to imply a later estimation run. Refresh the live inventory after authorized builds
with `python3 code/update_preset_file_inventory.py`.

## Reproduction

From this directory, run:

```bash
python3 code/run_strict_pipeline.py
```

The script rebuilds the daily residuals from the received pillar workbook,
constructs the cumulative strict measure from the forecast-reset intervals,
filters complete revision intervals, and records counts and SHA-256 hashes in
`output/strict_sample_diagnostics.json` and `SOURCE_MANIFEST.csv`.

The script does not modify files under the main project's `input/` or
`reference/` directories, and it does not use the legacy zero-filled
`FixingDeviation` series.

## Continuous-window correction and downstream status

On 2026-10-07 the recurring-label training error was corrected and the daily and
cumulative FD outputs were rebuilt. The pre-correction code, configuration,
FD outputs, diagnostics, and source manifest are preserved byte-for-byte under
`archive/pooled_regime_windows/`, with a snapshot manifest.

Run `python3 tests/test_regime_training_windows.py` and
`python3 tests/run_contract_checks.py` from the project root. The validation entry
`python3 code/validate_continuous_regime_repair.py` now checks stored strict FD
against immutable sources and writes a separate current record to
`output/current_validation/`. It checks input hashes for both distributions and
both FD versions in downstream metadata. Equal input hashes are current;
retained old files with differing hashes are explicitly historical.
The original `output/continuous_regime_repair/` record is protected history.
Its old dependency list describes the repair stage, not today's result availability.

Baseline and interaction results now have `output/with_gaps/` and
`output/in_sample_filled/` directories. Two-Part Step 2, volatility_x and Step 3
also have independent current version directories. Their output-root historical
results remain unchanged. Read the project-root handoffs
`docs/baseline_fd_version_rerun_handoff.md` and
`docs/two_part_fd_version_rerun_handoff.md`, and the current preset handoff
`docs/z_freshness_sync_handoff.md`.
External availability audits and reports not explicitly rebuilt remain historical.
Forecast Accuracy and the other five-fact reproductions do not consume this
strict cumulative FD and were not rebuilt in this update.

## Current two-version distributions

`python3 code/run_zfd_distribution_versions.py` refreshes descriptive summaries
from the two existing FD panels; it never estimates FD or regressions.
The two configurations retain the same observation-date range, risk set,
horizon restrictions, packaged revision definition, row weighting and units.
Valid zero exposures remain observations; missing exposures are excluded.
Floating-point CSV values are read with round-trip precision.

- With gaps: `config/zfd_distribution.json` selects
  `output/zfd_distribution/summary.csv` and `metadata.json`.
- Filled: `config/zfd_distribution_in_sample_filled.json` selects the separate
  `output/zfd_distribution/in_sample_filled/summary.csv` and `metadata.json`.
- Comparison and generated reading guide: `output/zfd_distribution/version_comparison.csv`
  and `results_CN.md`. These are descriptive populations, not regression samples.

The replaced root distribution and all authorized pre-update files are retained
byte-for-byte in `archive/preset_freshness_before_update/`.
The filled run's original `specification_hash` resolves to the archived
`docs/in_sample_filled_specification.md` there; its runtime diagnostics and data
remain unchanged. Its live manifest pins that execution-time specification.
The current module inventory separately covers the updated documentation.

## Separate in-sample warm-up filled version

The gap version described above remains available at its original paths.
`code/run_in_sample_filled_pipeline.py` builds the independent filled version
under `output/in_sample_filled/`, following `docs/in_sample_filled_specification.md`
and `config/in_sample_filled_pipeline.json`. The two versions share source
eligibility, regime-local estimation and cumulative-interval logic. In the filled
version each segment's initial full training window supplies its fitted residuals;
later rolling predictions remain unchanged. Short segments still remain missing.
Source missingness and calendar exclusions are not filled.

Its daily origin and information-date fields make in-sample observations explicit.
Its cumulative fields use `in_sample_filled` in their names and record the number
of filled days in each interval. It is an ex-post series. The initial R1 has only
28 usable observations and remains unfilled under the unchanged 30-row rule.

The original corrected strict files and existing regressions were checked for
byte equality and preserved. The strict execution-time source is archived at
`archive/continuous_regime_source_before_filling/`; current shared code adds the
filled option without rebuilding those saved strict files. Actual counts, hashes,
codebook and direct interval checks are in the filled output's `diagnostics.json`,
`codebook.csv` and `validation_record.json`. The root handoff is
`docs/fd_in_sample_filling_handoff.md` records the original filling stage.
Baseline and Two-Part two-version reruns are complete; use the current handoffs
listed above. This documentation refresh does not change any estimation specification.
