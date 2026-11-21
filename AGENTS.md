# CNY/USD Nov 2026 research project: instructions

Scope: a clean restart of the baseline regression on the cleaned CNY/USD
fixing-forecast data. Migrated on 2026-11-16 from the legacy project
`../lumpy forecast in CNY:USD`, which remains untouched as the rollback
snapshot. **No baseline regression has been estimated in this project yet**;
`output/baseline_regression/` is empty.

Apply the `econ-research-workflow` skill to any task involving data, analysis
code, estimates, tests, codebooks, or result-dependent papers, figures, reports
or slides. Read this `AGENTS.md`, the relevant handoff/specification and the
skill reference before acting. The user's current instructions and the
project-specific rules below take precedence. The full skill-activation prompt
provided by the user is preserved in `docs/agent_instructions.md`.

## Complex-problem escalation: external LLM red-team

Use this only for genuinely high-complexity conceptual/design problems, not for
routine computation, data checks, or questions already answered by the project
files.

**Trigger (at least two must hold):**

1. Three or more nested estimands or levels of aggregation are being mixed
   (e.g. aggregate vs conditional, within vs composition, flow vs stock).
2. An identity, denominator or sample-selection ambiguity could change the sign
   or magnitude of the result and cannot be resolved from the project files.
3. Two or more pre-specified specifications give conflicting conclusions after
   local diagnostics, and the conflict is conceptual rather than a coding bug.
4. A high-stakes publication, advisor, credit or framing decision makes a
   design error costly.
5. Two internal iterations have failed to resolve the same conceptual issue.

**When triggered:** stop implementation, tell the user explicitly that this is
a good point for an external red-team, and prepare a self-contained prompt with
the exact definitions, sample, numbers, what has been tried, the specific
questions, and a minimal file pack. Use **any frontier external model** the
user approves (Gemini Carbon, ChatGPT, Claude, etc.); do not assume one vendor.

**After the external response:** treat it as a referee report, not an oracle.
Replicate or falsify its key claims on the project data before adopting them;
record accepted corrections in the relevant handoff. Confirm with the user
before uploading non-public data. External models must not make the final
advisor/credit decision.

## Directory roles

| Path | Role | Authority |
|---|---|---|
| `input/original/` | raw forecast histories mirrored from yangluust/RMB_AI; per-file sha256 in `input/SOURCE_MANIFEST.csv` | immutable source |
| `input/received/cpr_memo/` | received basket workbook | immutable source |
| `cleaned/` | canonical forecast fact, dimensions, codebook, builder | canonical cleaned layer |
| `(preset)Cumulative Fixing Deviation between two adjustments/` | daily FD primary, cumulative FD panels, construction code/config | generated data pipeline |
| `Fixed Effects: institution, quarter and horizon/` | `behavior_fe_panel_h252.csv.gz` analysis view + code/config | generated analysis view |
| `Two-Part Process Validation/Step 1 Zero Nonzero Revision Distribution/` | audited revision panel + revision-definition code | generated, frozen for regression |
| `report/code/` | shared `state_replication.py`, verifier, chartbook, identity helper | shared implementation |
| `reference/` | papers, `RMB_slides.pdf`, `rawdata for RMB_slices/` | read-only reference |
| `Replica of Issac‘s 2.5——...` (3 folders) | frozen behavior/state replication modules | frozen analysis code/config/docs |
| `output/` | new analysis outputs | generated, not yet populated |
| `docs/` | current instructions, lineage, migration manifest, rebuild order, legacy notes | documentation |

The old folder names for the FD preset, FE panel and Step 1 are kept
deliberately: the Replica configs and their recorded input hashes resolve
against those relative paths. `Step 1` is at the project root because the
Replicas expect that location; the legacy project had moved it under
`Baseline Regression/`.

## Data lineage and definitions

1. `input/original/bloomberg/invidiual_comapnies/*.csv` + `input/received/cpr_memo/new_pillar1724.xlsx`
   → FD construction in the preset folder.
2. Preset output: `output/daily_fd_primary.csv` (one row per fixing date; daily
   FD residual) and `Cumulative FD Variants/output/net/cumulative_fd_panel.csv.gz`
   (one row per institution-target-date interval; signed net cumulative FD in bp,
   interval `reset < fixing date <= previous observation fixing date`).
3. FE analysis view: `Fixed Effects: institution, quarter and horizon/output/behavior_fe_panel_h252.csv.gz`
   (one row per company × target × fixing day; forecast levels, prior forecast,
   horizon, market return, lagged volatility, FE fields; `h <= 252`).
4. Canonical cleaned layer: `cleaned/data/forecast_observation_fact_h252.csv.gz`
   (one row per date × company × target_id; foreign keys to institution, target
   and horizon dimensions; built by `cleaned/code/build_canonical_cleaned_layer.py`).
5. Audited revisions: `Two-Part Process Validation/Step 1 Zero Nonzero Revision Distribution/output/audited_distribution_panel.csv.gz`
   (one row per company × target × fixing day; audited numerical revision flags
   and prior forecasts; SHA-256 `4f8018fe…`).
6. **New baseline (to be rebuilt):** construct the analysis parent from the FE
   panel, the cumulative net-FD panel and the audited revision panel; document
   grain, keys, sample filters, units and FE before estimation. The legacy
   project's 232,178-row parent is a historical result, not a current input.

### Provenance and the reproduction boundary

- `input/original/bloomberg/` — 116 files mirrored from
  <https://github.com/yangluust/RMB_AI> at commit `a11d4e82` (2026-10-27),
  downloaded 2026-11-16. `input/SOURCE_MANIFEST_download.json` records the
  upstream `git_blob_sha1` per file; `input/SOURCE_MANIFEST.csv` records a
  sha256 per file in layout order.
- `input/received/cpr_memo/new_pillar1724.xlsx` — received; origin, date and
  licence were never recorded. Do not redistribute without confirmation.
- `(preset)Cumulative Fixing Deviation between two adjustments/input/daily_fixing_event_panel_exposure_20bp.csv.gz`
  (37 MB, sha256 `0b6208fb…`) — declared `immutable_input` by the preset's own
  `SOURCE_MANIFEST.csv`, and **no code in this tree or in either legacy tree
  produces it**. The reproducible chain starts here. Never claim replication
  from the raw CSVs alone.

Quotation direction: USD/CNY is RMB per USD; higher = weaker RMB. Revision
outcome: log change in the forecast level, in basis points
(`10000 * (log F_t - log F_{t-1})`).

## Protected and immutable material

- `input/` is immutable; never edit, overwrite or zero-fill raw sources.
- `cleaned/data/` is canonical; rebuild it with `cleaned/code/`, do not edit
  tables in place.
- Preset FD outputs, the FE panel and the Step 1 audited panel are generated
  data; rerun only through their code/config and after user authorization.
- `reference/` is read-only.
- The three Replica folders keep code/config/docs only; their `output/` was
  intentionally excluded. The single exception is the 26 MB
  `Replica ... volatility/Consensus Alignment/output/consensus_alignment_panel_h252.csv.gz`,
  retained as a **generated derived input** required by the two state
  Replicas. Its metadata file is retained beside it.
- Legacy instructions and configs are in `docs/legacy/` for provenance only.

## Commands

Replica rebuild commands, dependency order and test evidence are in
`docs/rebuild_order.md`. The two state Replicas are one build command each;
the volatility Replica is several submodule builds, not one command.

The new baseline regression has **no entry point yet**. Do not invent one in
this file; add it only after implementation and verification.

Environment: `/usr/local/bin/python3.13` (3.13), dependencies recorded in
`pyproject.toml`; Quarto is installed at `/usr/local/bin/quarto`; `uv` is not
installed; there is no Git repository and no resolved uv lock. Do not install
packages or migrate the environment without user approval.

## Current status and gaps

- Migration: data/code/config/docs copied; key input hashes verified against the
  legacy project; Replica outputs excluded except the consensus derived input.
- Reproducibility test: `Revision Size` rebuilt in 5.3 s (validation passed);
  the FD20 state replication rebuilt in 43.9 s (`completed: true`). Both test
  outputs were deleted afterwards to keep the tree code-only. The verifier and
  chartbook steps were not rerun.
- `Two-Part .../config/step1.json` still points to
  `Baseline Regression/config/baseline_common.json`; only a legacy copy exists
  at `docs/legacy/baseline_common.json`. Rebuilding the audited panel is
  therefore pending a path decision; the panel itself is frozen and present.
- `report/code/artifact_identity.py` retains legacy path aliases; check it before
  relying on historical identity verification.
- The earlier advisor A−T replication is kept at top level as `A-T replication/`
  (sibling of the 21-day module), as part of the thinking chain. It is not part
  of the baseline because it is mechanically ±(Du-Dd) and fragile to FE.
- No baseline sample, specification, estimation command or result exists yet.
- Environment: install `requirements-data.txt` for the data pipeline and
  `requirements-analysis.txt` for estimation. `pyproject.toml` pairs two
  different observed runtimes and must not be used to install a tree; see
  `docs/environment.md`.

## Maintenance

Update this file only for durable paths, definitions, ownership, commands or
rules. Record material research-status changes in a handoff under `docs/`.
Do not write routine numerical findings here.
