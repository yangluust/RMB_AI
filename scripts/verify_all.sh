#!/usr/bin/env bash
# Verification suite for the CNY/USD fixing-forecast snapshot.
#
# Tier A (this script) checks structural identity and numerical equivalence.
# It is meant to pass on a fresh clone and again after a rebuild.
#
# Tier B (byte identity of generated artefacts) is NOT run here: the snapshot
# ships no artefacts, and regenerated gzip bytes differ even with mtime=0
# because the gzip header records the output filename. See docs/environment.md.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PY="${PYTHON:-python3}"
PRESET="$ROOT/(preset)Cumulative Fixing Deviation between two adjustments"
cd "$ROOT"

printf '\n== contract checks (snapshot mode)\n'
"$PY" tests/run_contract_checks.py

if [ -d "$PRESET/Cumulative FD Variants/output/net" ]; then
  printf '\n== numerical verification of the FD chain\n'
  "$PY" "$PRESET/code/verify_primary_fd.py" --config "$PRESET/config/primary_fd.json" >/dev/null
  printf 'verify_primary_fd: passed\n'
else
  printf '\n== numerical verification skipped: run scripts/rebuild_all.sh fd first\n'
fi

if "$PY" -c "import pytest" >/dev/null 2>&1; then
  printf '\n== module tests\n'
  "$PY" -m pytest tests -q
else
  printf '\n== pytest absent; skipping tests/\n'
fi

if [ -f "$ROOT/docs/golden_values.csv" ]; then
  printf '\n== golden values\n'
  "$PY" "$ROOT/scripts/check_golden_values.py"
else
  printf '\n== docs/golden_values.csv absent; skipping golden check\n'
fi

printf '\nverification finished\n'
