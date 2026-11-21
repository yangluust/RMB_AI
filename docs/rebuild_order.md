# Replica rebuild order and commands

The three Replica folders were migrated as code/config/docs. Their `output/`
directories were excluded, with one exception: the volatility Consensus
Alignment panel is retained as a derived input (see below). **This tree is not
one-click**: the state Replicas are one build command each, but the volatility
Replica is several submodule builds with a dependency order.

All commands are run from the indicated module directory with the recorded
Python 3.13 runtime. Most builds default to their own `config/*.json`; the
verifier and chartbook require an explicit `--config`.

## Dependency graph

```text
input/ + FE panel + audited revision panel
        │
        ├─ Consensus Alignment (volatility) ──► consensus_alignment_panel_h252.csv.gz
        │                                         │
        │                                         └─► FD20 / Trend20 state Replicas
        ├─ Revision Frequency
        ├─ Revision Size
        ├─ Forecast Accuracy ──┐
        ├─ Forecast Disagreement ──► Why discrepancy pages
        └─ Accuracy Volatility Diagnostics
```

- The state Replicas (`net FD change`, `market return`) require the volatility
  Consensus Alignment panel.
- The “Why discrepancy” figures require the Forecast Disagreement and Forecast
  Accuracy outputs.
- The Consensus Alignment module requires the FE panel, the audited revision
  panel and `input/original/bloomberg/invidiual_comapnies/`.

## Volatility Replica

Run from `Replica of Issac‘s 2.5——Prediction influenced by volatility/`:

```sh
# 1. Consensus Alignment (also produces the state Replicas' derived input)
cd "Consensus Alignment"
/usr/local/bin/python3.13 code/build_consensus_alignment.py

# 2. Revision Frequency
cd "../Revision Frequency"
/usr/local/bin/python3.13 code/build_revision_frequency.py

# 3. Revision Size
cd "../Revision Size"
/usr/local/bin/python3.13 code/build_revision_size.py

# 4. Forecast Accuracy
cd "../Forecast Accuracy"
/usr/local/bin/python3.13 code/build_forecast_accuracy.py

# 5. Forecast Disagreement + validation
cd "../Forecast Disagreement"
/usr/local/bin/python3.13 code/build_forecast_disagreement.py
/usr/local/bin/python3.13 code/validate_forecast_disagreement.py

# 6. Accuracy Volatility Diagnostics
cd "Accuracy Volatility Diagnostics"
/usr/local/bin/python3.13 code/run_diagnostics.py
/usr/local/bin/python3.13 code/verify_diagnostics.py
/usr/local/bin/python3.13 code/build_report.py

# 7. Why discrepancy pages + Fixed-Horizon child
cd "../../Why there is discreepancy in forecast disagreement and forecast accuracy"
/usr/local/bin/python3.13 code/build_presentation.py
/usr/local/bin/python3.13 code/verify_presentation.py
cd "Fixed-Horizon Forecast Distributions vs Realizations"
/usr/local/bin/python3.13 code/build_figure.py
/usr/local/bin/python3.13 code/verify_figure.py
```

## State Replicas

Run from the project root:

```sh
# FD20
cd "Replica of Issac‘s 2.5——Prediction influenced by net FD change "
/usr/local/bin/python3.13 code/build_state_replication.py
cd "../"
/usr/local/bin/python3.13 report/code/verify_state_replication.py \
  --config "Replica of Issac‘s 2.5——Prediction influenced by net FD change /config/state_replication.json"

# Trend20
cd "Replica of Issac‘s 2.5——Prediction influenced by market return"
/usr/local/bin/python3.13 code/build_state_replication.py
cd "../"
/usr/local/bin/python3.13 report/code/verify_state_replication.py \
  --config "Replica of Issac‘s 2.5——Prediction influenced by market return/config/state_replication.json"
```

The chartbook is assembled by
`report/code/state_chartbook.py --config <module>/config/state_replication.json`
after a verified build. The chartbook needs `pypdf` and `reportlab`; both are
installed.

## The retained derived input

`Replica ... volatility/Consensus Alignment/output/consensus_alignment_panel_h252.csv.gz`
(26 MB) is kept because the state Replicas read it. If a fully code-only tree
is required, delete it and run the Consensus Alignment build first; the state
Replicas will then rebuild from code.

## Test evidence (new project, 2026-11-16)

| Test | Command | Result |
|---|---|---|
| Revision Size | `code/build_revision_size.py` | exit 0, 5.3 s, all validation flags true |
| FD20 state Replica | `code/build_state_replication.py` | exit 0, 43.9 s, `completed: true` |

Both test outputs were deleted after the test. The verifier and chartbook
steps were **not** rerun, so the current evidence is a build test, not a full
end-to-end reproduction.
