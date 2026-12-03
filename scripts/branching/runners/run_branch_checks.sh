#!/bin/sh
# 一键执行全部本地分支守卫检查（POSIX）。
set -u
ROOT=$(cd "$(dirname "$0")/../../.." && pwd)
cd "$ROOT" || exit 2

status=0
run() {
  echo "== $1 =="
  shift
  "$@" || status=1
}

run "branch naming audit" python scripts/branching/branch_guard.py --root . audit
if git show-ref --verify --quiet refs/remotes/origin/main; then
  run "commit format" python scripts/branching/commit_guard.py --root . range --base origin/main --head HEAD
  run "merge conflict" python scripts/branching/merge_guard.py --root . check --ours HEAD --theirs origin/main --name main
else
  echo "== origin/main 不存在，跳过区间检查 =="
fi
run "version integrity" python scripts/branching/rollback.py --root . verify

echo "== 终判：$([ "$status" -eq 0 ] && echo PASS || echo BLOCK) =="
exit "$status"
