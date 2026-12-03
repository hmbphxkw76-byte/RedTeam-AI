#!/bin/sh
# One-click skill architecture alignment gate (POSIX / Git Bash).
# Usage: sh scripts/quality/skill-alignment/run_skill_alignment_gate.sh [--quiet]
set -eu

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
ROOT=$(CDPATH= cd -- "$SCRIPT_DIR/../../.." && pwd)

cd "$ROOT"
python scripts/quality/skill-alignment/skill_alignment_gate.py --root "$ROOT" "$@"
