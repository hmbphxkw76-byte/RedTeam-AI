#!/bin/sh
# 一键同步并校验 research → design 对齐（POSIX / Git Bash）。
# 用法：sh scripts/alignment/run_design_alignment.sh [--strict]
set -eu

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
ROOT=$(CDPATH= cd -- "$SCRIPT_DIR/../.." && pwd)

cd "$ROOT"
python .workbuddy/skills/research/scripts/alignment/design_alignment.py run --root "$ROOT" "$@"
