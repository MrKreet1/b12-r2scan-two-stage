#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ORCA_BIN="${ORCA_BIN:-/opt/orca/orca}"
WORKERS="${WORKERS:-2}"

echo "Using ORCA_BIN=$ORCA_BIN"
echo "Using WORKERS=$WORKERS"
echo "Stable mode stage2: nprocs=1 per job"

run_one() {
  local jobdir="$1"
  local out="$jobdir/output.out"
  if grep -q "ORCA TERMINATED NORMALLY" "$out" 2>/dev/null; then
    echo "Skipping $(basename "$jobdir"): already finished"
    return 0
  fi
  echo "=== Running $(basename "$jobdir") ==="
  (
    cd "$jobdir"
    "$ORCA_BIN" input.inp > output.out 2>&1
  )
}
export -f run_one

find "$ROOT_DIR/jobs" -mindepth 1 -maxdepth 1 -type d -name 'validate-*' | sort \
  | xargs -I{} -P "$WORKERS" bash -lc 'run_one "$@"' _ {}

python3 "$ROOT_DIR/scripts/summarize_stage2.py"
