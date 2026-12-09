# 并行会话守卫规范（concurrent-session-guard）

> **状态**：active（L1，现行）｜ **主题**：并行会话守卫规范 ｜ **索引**：`docs/README.md` §4 ｜ **校验**：`python scripts/quality/docs_registry_gate.py --root .`
> **来源**：2026-12-08～09 四次并行会话实证与 A3 守卫工作产物；机器执行面：`scripts/quality/concurrent_session_guard.py`（PR #282 / e2960ab），自动触发：`.githooks/pre-commit` + `.githooks/pre-push`（PR #285），F0 第七项（PR #285）。
> **适用**：同一工作树被多个代理/IDE 会话并发使用的仓库（本仓常态）。

## 1. worktree 隔离执行规程

1. 检测并发信号：`git status` 出现非本会话的修改/暂存文件、`git reflog` 出现非本会话 commit/checkout、分支指针在两次读取间移动。
2. 立即切回原分支（`git switch <原分支>`，无内容变化零干扰），改用隔离 worktree：`git worktree add <sibling-path> -b <task-branch> main`。
3. 提交仅 `git add <本批次明确文件>`，绝不 `git add -A`；主工作树他方文件原样。
4. 收尾：`git worktree remove <path> --force` + 删除本地任务分支（已合并核验后）。

## 2. stash 认领与索引保护

1. **认领登记格式**：暂存他方/延后工作必须写明归属与恢复时机，如 `concurrent X work (not <task>) - restore after flow finish`。
2. **索引不稳定警告（2026-12-08 实证）**：并行会话可在任意时刻 push/pop stash，导致**全部索引平移**（实证：执行窗口内 stash@{0} 认领项移位至 stash@{2}）。因此：
   - **禁止基于索引的跨时刻引用与删除**——任何 drop 前必须当场 `git stash list` 重核索引映射，并优先以**内容指纹**（变更文件集+行数+描述）确认身份；
   - 对方会话在途（rebase/flow 未收口）时**整体冻结 stash 清理**，移交其 F7 同清；
   - 仅当确认无并发会话活跃时，方可按索引操作，且永不操作他人认领项。

## 3. 任务分支归属声明

1. 每个在途任务分支的归属由其 flow card 唯一界定（`.planning/flow-cards/<id>`）；跨会话清理前必须先查 flow-cards 在途清单。
2. 同步清理（同清）的分支删除白名单 = 「锚点核验零插入 + 非任何在途 flow card 的任务/工作分支」；其余一律保留登记。
3. `git diff <branch> <落地锚点>` 插入行=0 是删除前置硬核验；假阳性处理：main 后续前进会使旧分支出现"插入行"，须改对锚点（该批次 squash 提交）复测，不得凭初审下结论。

## 4. 实证记录

| 日期 | 场景 | 结果 |
|---|---|---|
| 2026-12-08 治理 T7 | AR-10 并行会话活跃中执行受控批次 | worktree 隔离，零干扰完成 PR #276 |
| 2026-12-08 FND 闭环 | 同上（AR-10 G9→F6） | worktree 隔离，PR #279 零干扰合并 |
| 2026-12-08 同清 | AR-10 G9 在途 | 守卫模式：只读审计+本会话残留清理，破坏性步骤移交其 F7 |
| 2026-12-08 第一档 A4b | AR-10 rebase 进行中（stash 9→11 索引平移） | **stash 清理即时终止**，零 drop，全量审计登记移交 |
| 2026-12-09 守卫机制落地 | hook 上下文开发检测器 | **实测捕获 GIT_* 劫持缺陷**：fixture 临时仓库被劫持到提交仓库（污染提交 3158e4f committer=guard@test，从未推送已孤儿化）；修复=run_git 剥离 GIT_DIR/GIT_WORK_TREE/GIT_INDEX_FILE/GIT_OBJECT_DIRECTORY |
| 2026-12-09 延伸批次 | B6/B7 合并（PR #285） | pre-push advisory 与 F0 第七项落地；push 路径实测自动输出 INFO+WARN |

## 5. 自动触发机制（v1.1，2026-12-09）

- **检测器**：`scripts/quality/concurrent_session_guard.py`（只读 advisory）——D1 非主 worktree INFO / D2 在途流转卡 WARN+保护资产清单（收口启发式：卡片含「结论：」行=已收口）/ D3 stash 认领指纹 WARN+索引不稳定警告；`--json` 机器可读；`--strict` 暂存与在途任务分支独有文件相交才 exit 2，默认恒 0 永不阻断。
- **自动触发**：`.githooks/pre-commit`（提交时）与 `.githooks/pre-push`（推送时，B6）advisory 行；脚本缺失静默跳过（旧检出兼容）。**检测器已注册 `scripts/tools_manifest.json`（SSOT 清单门强制）。**
- **F0 集成（B7）**：`f0-check.json` 固定清单第七项 `concurrent`——WARN 信号仅登记不阻断（PASS + evidence 记录 verdict 与计数）；检测器缺失/崩溃/超时即 BLOCK（fail-closed，与 gate_smoke 同构）。原六项判定语义不变。
- **关键实现教训（三条）**：
  1. **GIT_* 劫持**：pre-commit 上下文 git 注入 GIT_DIR 等变量，git 子进程必须剥离（否则 pytest fixture 临时仓库操作落到提交仓库——本次实测产生污染提交并当场修复）；
  2. **worktree 无 .venv**：提交时 commit-gate 的 pytest 在 CWD 解析解释器——worktree 批次涉及 scripts/tests 时，用 `PATH="<主 venv>/Scripts:$PATH" git commit` 复用主 venv（勿在 worktree 装 venv：沙箱禁 PyPI）；
  3. **force-push 后 structure-gate bad object**：按 repo-sync-clean D 细则空提交重触发（本轮两次实测生效）；push 钩子含全量 pytest，超时上限须 ≥600s。
- **边界**：advisory 不入 commit_gate_policy 集中制（避免 L6 计数连动 AGENTS change-control 重流程）；检测器永不写文件、永不阻断。
