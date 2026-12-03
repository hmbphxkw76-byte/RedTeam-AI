#!/bin/sh
# 研究治理自动化脚本：本地直接运行，无需推送或手动指定参数。
# 用法：sh .workbuddy/skills/research/scripts/research/run_research_gate.sh
# 退出码：0=通过；1=拦截；2=环境错误。

set -u
SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
REPO_ROOT=$(CDPATH= cd -- "$SCRIPT_DIR/../../../../.." && pwd)
cd "$REPO_ROOT" || exit 2

GATE="$SCRIPT_DIR/research_gate.py"
REPORT_DIR="$REPO_ROOT/docs/research/reports"
mkdir -p "$REPORT_DIR"

echo "[research-gate] 仓库根目录：$REPO_ROOT"
echo "[research-gate] 一键全量：环境无关性 → 路径约束 → G1-G5..."

python "$SCRIPT_DIR/../quality/check_portability.py" --root "$REPO_ROOT" --json "$REPORT_DIR/portability-check.json" --quiet
if [ "$?" -ne 0 ]; then
  echo "[research-gate] 拦截：环境绑定配置；报告 $REPORT_DIR/portability-check.json"
  exit 1
fi

python "$SCRIPT_DIR/../quality/check_paths.py" --root "$REPO_ROOT" --json "$REPORT_DIR/path-check.json" --quiet
if [ "$?" -ne 0 ]; then
  echo "[research-gate] 拦截：外部路径引用；报告 $REPORT_DIR/path-check.json"
  exit 1
fi

python "$GATE" \
  --root docs/research \
  --json "$REPORT_DIR/gate-report.json" \
  --report "$REPORT_DIR/gate-report.md"
status=$?

echo ""
echo "[research-gate] 报告：$REPORT_DIR/gate-report.md"
if [ "$status" -eq 0 ]; then
  echo "[research-gate] 结论：准予进入架构设计环节"
else
  echo "[research-gate] 结论：禁止进入下游环节；请查看报告中的“结论依据”与“问题定位”"
fi
exit "$status"
