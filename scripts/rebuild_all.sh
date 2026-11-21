#!/usr/bin/env bash
# Ordered rebuild of the CNY/USD fixing-forecast snapshot.
#
#   scripts/rebuild_all.sh            # every stage, in dependency order
#   scripts/rebuild_all.sh fd fe      # selected stages only
#   PYTHON=/path/to/python3.13 scripts/rebuild_all.sh
#
# Evidence status as of 2026-11-21 (the snapshot this script ships with):
#   fd        VERIFIED  65 s, exit 0, three cumulative panels regenerated
#   fe        VERIFIED  see docs/environment.md for the recorded run
#   cleaned   VERIFIED
#   step1     VERIFIED  --skip-render (Quarto not required)
#   consensus, volatility, state, baseline
#             NOT EXERCISED in this snapshot. Commands follow
#             docs/rebuild_order.md and the module READMEs; treat a first run
#             as a build test, not as a reproduction claim.
#
# Artefacts are generated, never committed. Byte-level equality with the
# shipped results is not expected: only 7 of 99 write calls pin
# compression={'method':'gzip','mtime':0}, and the gzip header still records the
# output filename. See docs/environment.md.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PY="${PYTHON:-python3}"

PRESET="$ROOT/(preset)Cumulative Fixing Deviation between two adjustments"
FE="$ROOT/Fixed Effects: institution, quarter and horizon"
STEP1="$ROOT/Two-Part Process Validation/Step 1 Zero Nonzero Revision Distribution"
VOL="$ROOT/Replica of Issac‘s 2.5——Prediction influenced by volatility"
FD_REPLICA="$ROOT/Replica of Issac‘s 2.5——Prediction influenced by net FD change "
MR_REPLICA="$ROOT/Replica of Issac‘s 2.5——Prediction influenced by market return"

run() { printf '\n== %s\n' "$*"; "$@"; }
push() { cd "$1"; }
pop() { cd "$ROOT"; }

stage_fd() {
  run "$PY" "$PRESET/code/build_primary_fd.py" --config "$PRESET/config/primary_fd.json"
  run "$PY" "$PRESET/code/verify_primary_fd.py" --config "$PRESET/config/primary_fd.json"
}

stage_fe() {
  run "$PY" "$FE/code/build_behavior_fe_panel.py"
}

stage_cleaned() {
  run "$PY" "$ROOT/cleaned/code/build_canonical_cleaned_layer.py"
}

stage_step1() {
  run "$PY" "$STEP1/analyze_step1.py" --config "$STEP1/config/step1.json" --skip-render
}

stage_consensus() {
  push "$VOL/Consensus Alignment"
  run "$PY" code/build_consensus_alignment.py
  pop
}

stage_volatility() {
  push "$VOL/Revision Frequency";         run "$PY" code/build_revision_frequency.py; pop
  push "$VOL/Revision Size";              run "$PY" code/build_revision_size.py; pop
  push "$VOL/Forecast Accuracy";          run "$PY" code/build_forecast_accuracy.py; pop
  push "$VOL/Forecast Disagreement"
  run "$PY" code/build_forecast_disagreement.py
  run "$PY" code/validate_forecast_disagreement.py
  pop
}

stage_state() {
  push "$FD_REPLICA"; run "$PY" code/build_state_replication.py; pop
  run "$PY" "$ROOT/report/code/verify_state_replication.py" --config "$FD_REPLICA/config/state_replication.json"
  push "$MR_REPLICA"; run "$PY" code/build_state_replication.py; pop
  run "$PY" "$ROOT/report/code/verify_state_replication.py" --config "$MR_REPLICA/config/state_replication.json"
}

stage_baseline() {
  local m="$ROOT/Baseline Regression 21d rolling"
  push "$m"; run "$PY" code/build_parent.py --config config/parent.json; run "$PY" code/run_models.py; pop

  m="$ROOT/Baseline Regression cleaned M2 (pooled c)"
  push "$m"
  run "$PY" code/build_cleaned_parent.py --config config/cleaned_m2.json
  run "$PY" code/run_models.py
  pop

  m="$ROOT/Baseline Regression extensive margin"
  push "$m"
  run "$PY" code/build_panel.py
  for model in M1 M2 M3 M4; do run "$PY" code/run_model.py --model "$model"; done
  pop

  m="$ROOT/Baseline Regression intensive margin/Absolute Revision Size"
  push "$m"; run "$PY" run.py; pop

  m="$ROOT/Baseline Regression intensive margin/Signed Revision"
  push "$m"; run "$PY" build_sample.py; run "$PY" run.py; pop
}

ORDER=(fd fe cleaned step1 consensus volatility state baseline)
declare -f stage_fd >/dev/null

stages=("$@")
if [ ${#stages[@]} -eq 0 ]; then stages=("${ORDER[@]}"); fi

for s in "${stages[@]}"; do
  case "$s" in
    fd|fe|cleaned|step1|consensus|volatility|state|baseline) "stage_$s" ;;
    *) printf 'unknown stage: %s\nvalid: %s\n' "$s" "${ORDER[*]}" >&2; exit 2 ;;
  esac
done

printf '\nrebuild finished: %s\n' "${stages[*]}"
