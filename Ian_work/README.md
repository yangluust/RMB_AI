# CNY/USD fixing-forecast research project (Nov 2026)

Clean restart of the baseline regression on the CNY/USD fixing-forecast data.
Migrated on 2026-11-16 from `../lumpy forecast in CNY:USD`; the legacy project
is untouched and serves as the rollback snapshot.

**Status:** data, code and reference material migrated and hash-checked; the
three behavior/state Replica modules are present as code/config/docs (their
outputs were removed); the earlier advisor A−T replication is archived at
`A-T replication/` (top-level, sibling of the 21-day module) and is not part of the baseline; the new
baseline regression is estimated for the M2 extensive margin, the M2
intensive margin, the M2 intensive state module, the L-spline C-kink,
and the same kink menu on cleaned directions at c=0.4221.

## Where to start

1. `AGENTS.md` — project rules, directory roles, data definitions, protected
   files, environment and current gaps.
2. `docs/data_lineage.md` — how raw inputs become the FD, FE and audited
   revision panels, with grains, keys and units.
3. `docs/rebuild_order.md` — exact Replica rebuild commands and dependency
   order (the tree is not one-click).
4. `docs/migration_manifest.csv` — verified source→destination hashes.
5. `docs/legacy/` — old instructions and `baseline_common.json` for provenance.

## Layout

```text
input/                    raw sources (immutable)
cleaned/                  canonical forecast fact, dimensions, codebook, builder
(preset).../              daily FD primary + cumulative FD panels + construction code
Fixed Effects.../         behavior FE analysis panel h252 + code
Two-Part .../Step 1.../   audited revision panel + revision-definition code
report/code/              shared state replication / chartbook code
reference/                papers, RMB_slides, rawdata mirror
Replica ... (3 folders)   frozen behavior/state replication modules, code/config/docs
output/baseline_regression/   empty: new work starts here
Baseline Regression extensive margin/   M2 extensive margin (M1-M4), probability only
Baseline Regression M2 intensive margin/   M2 intensive margin, size only
Baseline Regression M2 intensive state/    M2 intensive state: I0–I2 spline ladder and notes
Baseline Regression M2 L-spline C-kink (Extensive)/  M2 extension: spline L + kink C (extensive)
Baseline Regression M2 L-spline C-kink (Extensive+Pooled C)/  same kink menu on cleaned directions, c=0.4221
Baseline Regression 21d rolling/        21-day exposure experiment (separate from M2)
Baseline Regression cleaned M2 (pooled c)/  M2 cleaned with c=0.4221 (extensive + intensive)
docs/                     current and legacy documentation
```

## Migration facts

- Copied with `rsync`; old project not modified.
- Key inputs verified byte-for-byte (SHA-256) against the legacy project.
- Replica `output/` excluded; the only retained generated artifact is the 26 MB
  `Replica ... volatility/Consensus Alignment/output/consensus_alignment_panel_h252.csv.gz`,
  a **derived input** required by the two state Replicas.
- Reproducibility smoke tests passed on the new tree:
  - `Revision Size` build: 5.3 s, all validation flags true.
  - FD20 state replication build: 43.9 s, `completed: true`.
  Both test outputs were deleted afterwards.
- Not migrated: old baseline/horizon/cumulative/consensus-c/cleaned-forecast
  regression modules, `archive/`, `tmp/`, old `output/` presentations, old
  `docs/`, and the 77 MB meeting audio/photo in `input/received/meetings/`.
- Folder names for the FD preset, FE panel and Step 1 are preserved so the
  Replica configs and recorded input hashes resolve.

## Environment

`/usr/local/bin/python3.13`; dependencies in `pyproject.toml`; Quarto at
`/usr/local/bin/quarto`; `uv` is not installed; no Git repository or resolved
uv lock. See `AGENTS.md`.

## Skill

`econ-research-workflow` is registered in the DSH user skill root
(`~/.dsh/skills/econ-research-workflow` → `~/.codex/skills/econ-research-workflow`).
