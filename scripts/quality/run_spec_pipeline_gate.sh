#!/bin/sh
# 一键校验 spec-implementation-pipeline 对齐（POSIX / Git Bash）。
# 用法：sh scripts/quality/run_spec_pipeline_gate.sh [--quiet]
set -eu

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
ROOT=$(CDPATH= cd -- "$SCRIPT_DIR/../.." && pwd)

cd "$ROOT"
python scripts/quality/spec_pipeline_gate.py --root "$ROOT" --with-repo-gates "$@"
