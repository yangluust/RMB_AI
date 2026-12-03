# Sole primary FD and three cumulative measures

Adopted by explicit user instruction on 2026-10-15 (Hong Kong). This supersedes earlier dual-primary/four-variant and net-intensity ownership.

## Authoritative daily input

`output/daily_fd_primary.csv` is the only daily primary. It is a byte-identical adoption of the former Short Segment FD Filling interpolated output: 1,251 fixing-calendar rows, 1,250 available residuals, 28 short-segment R1 in-sample residual fills and 18 predicted-fixing-level interpolated dates; one source gap remains. Daily FD is actual log fixing minus model-implied log fixing; daily_fd_bp = 10,000 * daily_fd_log. USD/CNY means RMB per USD. Primary key: fixing_date. Source coverage 2017-01-04 through 2022-02-28. All provenance, actual/predicted levels, anchors and information dates remain unchanged.

The active selection is config/daily_fd_version_selection.json. Its active_primary_versions array contains one entry; interpolated is a backward-compatible alias of primary for the existing FD20 consumer and is not a separate version. The former registries and all other daily versions are appendix evidence. No model was refitted, no daily value recomputed and no missing source quote recovered. In-sample fills and two-sided interpolation use retrospective information; retain this limitation.

## Cumulative interval and primary keys

All three exports use the immutable packaged institution/target panel, its original reset indices, revision indicator, maximum horizon and complete Chinese fixing calendar. An observation interval includes fixing dates strictly after the previous forecast reset through the observation's previous fixing date. The shared strict constructor is imported with write_outputs=False. Its numerical implementation is unchanged. Archived cumulative adapter functions supply the existing pure construction/provenance helpers; their historical main is never called.

Each panel row has key (date, company, target_id). All eligible revision and nonrevision rows are kept. Each panel references output/interval_ledger.csv.gz through interval_id, whose key is the observation-index/reset-index pair. These derived analysis views deliberately repeat interval metadata; they are not a new primitive cleaned fact layer. Raw inputs and cleaned facts remain unchanged.

## Exactly three active measures

1. Net: sum of signed daily FD, allowing cancellation; value_column=cumulative_fd_bp, log bp.
2. Daily Absolute: sum of absolute daily FD; value_column=cumulative_fd_bp, log bp. Absolute values are taken before summation.
3. Daily Absolute Intensity: Daily Absolute divided by interval_expected_days; value_column=cumulative_fd_intensity_bp_per_fixing_day, log bp per fixing day. It retains cumulative_fd_log/bp as its numerator for audit; these numerator fields are not the selected intensity value.

Paths: Cumulative FD Variants/output/net/cumulative_fd_panel.csv.gz; output/daily_absolute/cumulative_fd_panel.csv.gz; output/daily_absolute_intensity/cumulative_fd_panel.csv.gz. Machine-readable selection: Cumulative FD Variants/output/active_versions.json. No non-interpolated cumulative export, net intensity, or alternative duration-normalized tree is active.

Any missing required daily value makes the full cumulative FD unavailable. Never fill daily gaps with zero, divide by available days, or accept a partial interval. Undefined prior reset means cumulative FD is undefined. The inherited first-available-residual condition and empty-interval rules remain unchanged. An empty interval may have a cumulative sum of zero where the shared constructor permits it; intensity remains missing for every interval_expected_days=0. Intensity also remains missing if cumulative FD or expected length is missing, or completeness is false.

For daily FD +3 and -3 bp over two fixing days, Net=0 bp, Daily Absolute=6 bp, Intensity=3 bp per fixing day. The 28-observation short-segment residuals sum approximately to zero over their complete in-sample fit because it includes an intercept. This is a fitting identity, not absence of policy deviation; partial reset intervals differ.

## Appendices and historical consumers

appendix/retired_versions preserves the six former trees (archive, data, output, Daily FD Interpolation, Short Segment FD Filling and Cumulative FD Variants) with their original relative structure and file contents. No old alternative cumulative table remains in the active tree. appendix/relocation_registry.json maps original paths/hashes to the exact archived file, and records before-edit recipe/document snapshots. This supports frozen execution identities without relabeling old estimates as new-primary estimates. Original archive symlinks retain their mirrored relative structure.

Existing Baseline, Two-Part, availability audits and state figures are not estimated again. Live configuration paths that pointed to retired inputs now point explicitly to their exact archived sources. The common artifact_identity resolver supports frozen paths and before-edit source hashes. FD20 already used identical daily values; its recipe now selects the sole-primary registry, while its stored results retain their execution-time identities. New adoption does not retroactively change any old sample, coefficient, figure or inference record.

## Build, verify, and reproducibility

Build: python code/build_primary_fd.py --config config/primary_fd.json (paths resolve independently of caller directory). This constructs from the existing primary; it does not estimate daily models. Verify: python code/verify_primary_fd.py. Unit tests: project tests/test_primary_fd.py.

Independent verification directly sums every unique reset interval from the selected daily file, checks expected/observed/missing counts and provenance/information dates, joins each panel to the unchanged source row keys, verifies zero/missing intensity cases, and compares the three selected value series against the archived identical-interpolated constructions. Schema, primary/foreign keys and actual-data codebook are generated/verified. Builder and verifier save actual code/config/input/output identities, environment and execution records.

Use the recorded existing Python runtime; no global package installation. The workspace has no resolved environment lock or root Git repository. Deterministic construction uses no randomness. Original unmodified source bytes and analysis results are protected; maintenance is separately documented in appendix/consolidation_audit.
