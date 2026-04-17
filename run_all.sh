#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CAMPAIGN_DIR="$ROOT_DIR/B12_ORCA_campaign_v1"
PYTHON_BIN="${PYTHON_BIN:-python3}"
WORKERS="${WORKERS:-2}"

if [[ ! -d "$CAMPAIGN_DIR" ]]; then
  "$PYTHON_BIN" "$ROOT_DIR/make_b12_campaign.py"
fi

: "${ORCA_BIN:?Set ORCA_BIN=/path/to/orca before running run_all.sh}"

pushd "$CAMPAIGN_DIR/stage1" > /dev/null
ORCA_BIN="$ORCA_BIN" WORKERS="$WORKERS" bash scripts/run_stage1_parallel_safe.sh | tee stage1_run.log
popd > /dev/null

pushd "$CAMPAIGN_DIR" > /dev/null
"$PYTHON_BIN" stage2/scripts/generate_stage2_from_stage1.py
popd > /dev/null

pushd "$CAMPAIGN_DIR/stage2" > /dev/null
ORCA_BIN="$ORCA_BIN" WORKERS="$WORKERS" bash scripts/run_stage2_parallel_safe.sh | tee stage2_run.log
popd > /dev/null

"$PYTHON_BIN" "$ROOT_DIR/report_generation.py"
