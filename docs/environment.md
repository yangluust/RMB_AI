# Environment, determinism and verification evidence

## Four documented runtimes

This project was migrated from a legacy tree in which more than one Python
environment was used. All four are recorded somewhere in the repository; only
two of them describe work that actually produced a shipped artefact.

| ID | Where it is recorded | Python | numpy | pandas | scipy | statsmodels | matplotlib | openpyxl |
|---|---|---|---|---|---|---|---|---|
| **A** | `runtime_manifest.json` (captured 2026-10-03, "observed-runtime-snapshot") | 3.13.5 | 2.1.3 | 2.2.3 | — | — | 3.10.0 | 3.1.5 |
| **B** | `Replica .../config/requirements-observed.txt` (both state Replicas); cross-checked in the c-module audit §2.4 | 3.13.12 | 2.5.3 | 3.0.6 | 1.18.1 | 0.15.0 | 3.11.2 | — |
| **C** | `pyproject.toml` | ≥3.13,<3.14 | 2.1.3 | 2.2.3 | 1.18.1 | 0.15.0 | 3.11.2 | 3.1.5 |
| **D** | this snapshot's rebuild test, 2026-11-21 | 3.13.5 | 2.1.3 | 2.2.3 | 1.15.3 | 0.14.4 | 3.10.0 | 3.1.5 |

**C matches no observed run.** It pairs A's numpy/pandas with B's
scipy/statsmodels/matplotlib. `pyproject.toml` is declared package metadata; it
is not the environment that produced the shipped results and should not be used
to install a working tree.

## What to install

| Task | File |
|---|---|
| Preset daily-FD primary, cumulative panels, FE panel, cleaned layer, Step 1 audit | `requirements-data.txt` (= A) |
| The three Replica modules, the baseline regressions, the report code | `requirements-analysis.txt` (= B) |

Environment D was used for the rebuild test below. It agrees with A on
numpy/pandas/matplotlib and differs on scipy/statsmodels, neither of which the
data pipeline imports.

## Determinism: what byte-level reproduction can and cannot do

Measured with pandas 2.2.3 / numpy 2.1.3 on 2026-11-21:

| Write | Byte-stable? |
|---|---|
| `df.to_csv("a.csv")` twice | yes |
| `df.to_csv("a.csv.gz", compression="gzip")` twice, 1 s apart | **no** — the gzip header MTIME field changes |
| `... compression={'method':'gzip','mtime':0}` twice, **same** filename | yes |
| `... mtime=0`, **different** filename | **no** — the gzip header FNAME field records the output filename |

So `mtime=0` makes an artefact reproducible only for a fixed output path.
Only **7 of the 99** `to_csv`/`to_parquet` calls in this tree pin `mtime=0`
(9 files mention it). Everything else embeds the write time.

Consequence: byte-level equality (`Tier B`) is available for a handful of files
and never across a path rename. The repository therefore verifies numerical
equivalence (`Tier A`) and keeps byte hashes as a *record of the historical
release*, checked by `tests/run_contract_checks.py --strict` only against a
fully materialised tree.

## Rebuild evidence in this snapshot (2026-11-21)

Run in a scratch copy at `/tmp/rebuild-test` with environment D.

| Stage | Command | Result |
|---|---|---|
| `fd` | `build_primary_fd.py` + patched `verify_primary_fd.py` | exit 0, 65 s, three cumulative panels regenerated |
| `fe` | `build_behavior_fe_panel.py` | exit 0, 41 s |
| `cleaned` | `build_canonical_cleaned_layer.py` | exit 0 |
| `step1` | `analyze_step1.py --skip-render` | exit 0, 41 s |
| `consensus`, `volatility`, `state`, `baseline` | — | **not exercised**; commands follow `docs/rebuild_order.md` |

### Numerical equivalence against the frozen originals

Rebuilt artefacts compared with the copies in the untouched migration source:

| Artefact | Rows | Columns | Max abs difference |
|---|---:|---:|---|
| FE panel `behavior_fe_panel_h252` | 314,633 = 314,633 | 97 = 97 | — |
| `forecast_observation_fact_h252` | 314,633 = 314,633 | 44 = 44 | — |
| `audited_distribution_panel` | 314,633 = 314,633 | 31 = 31 | `revision_bp_audited`: **0.0** over 313,960 non-null values |
| `net/cumulative_fd_panel` | 314,633 = 314,633 | 26 = 26 | `cumulative_fd_bp`: **0.0** |

That is exact double-precision equality, not agreement within a tolerance.

## Known environment gaps

1. `pyproject.toml` (C) is internally inconsistent; see the table above.
2. `reportlab` and `pypdf` are not installed in D. They are only needed by the
   optional chartbook and PDF rendering paths.
3. `pdfplumber` is recorded in `runtime_manifest.json` but is not a dependency of
   any script in this snapshot.
4. No resolved hash lock exists for either runtime; both requirement files are
   direct-dependency pins only.

## Symlinked checkouts

Several legacy builders compute `Path(__file__).relative_to(ROOT)` without
resolving symlinks, so a checkout under a symlinked path (macOS `/tmp` is one)
raises `ValueError` *after* the artefacts have been written. The verified chain
is fixed; see `docs/patches.csv`, scope `portability-patch`.

Remaining sites, all inside stages that were not exercised in this snapshot:

- `Replica .../Consensus Alignment/code/build_consensus_alignment.py:479`
- `Replica .../Revision Frequency/code/build_revision_frequency.py:291`
- `Replica .../Revision Size/code/build_revision_size.py:240` and `:256`
- `Replica .../Forecast Accuracy/code/build_forecast_accuracy.py:241` and `:261`
- `report/code/state_replication.py:509`

If you clone under a symlinked path, either run those modules from a real path
or apply the same one-line `.resolve()` normalisation.
