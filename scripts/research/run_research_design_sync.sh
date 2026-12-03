#!/bin/sh
# 本地复现研究变更 → design 自动同步流水线（POSIX / Git Bash）。
# 用法：
#   sh scripts/research/run_research_design_sync.sh HEAD^                    # 功能增强，自动同步
#   sh scripts/research/run_research_design_sync.sh HEAD^ --approved-by "张三"  # 架构变更，先审批
#   sh scripts/research/run_research_design_sync.sh HEAD^ --dry-run          # 演练
set -eu

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
ROOT=$(CDPATH= cd -- "$SCRIPT_DIR/../.." && pwd)
cd "$ROOT"

SINCE="${1:-HEAD^}"
if [ "$#" -gt 0 ]; then shift; fi

CLS="docs/design/alignment/reports/change-classification.json"
python .workbuddy/skills/research/scripts/alignment/classify_research_change.py \
  --since "$SINCE" --json "$CLS" \
  --markdown docs/design/alignment/reports/change-classification.md
python .workbuddy/skills/research/scripts/alignment/apply_design_sync.py \
  --classification "$CLS" --commit "$(git rev-parse --short HEAD)" "$@"
