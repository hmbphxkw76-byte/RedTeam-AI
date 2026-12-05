# 三层分支隔离管理规范

> **状态**：active（L1，现行）｜**主题**：分支隔离
> **索引**：`docs/README.md` §4｜**校验**：`python scripts/quality/docs_registry_gate.py --root .`

适用仓库：`hmbphxkw76-byte/RedTeam-AI`（独立项目，主分支 `main`）。
策略单一事实来源：`docs/agents/branching/branch_policy.json`。
本文档定义各层分支的使用规则、合并触发条件、异常恢复步骤与验证方式；所有规则均由本地钩子、CI 与 GitHub 远端策略三处强制执行。

## 1. 模型总览

| 层级 | 对象 | 隔离手段 | 强制点 |
|---|---|---|---|
| 第一层 | 长期分支 `main`（及 `develop`，如启用） | 远端分支保护：仅 PR 合并、必需检查、禁止直推/强推/删除；版本标签 ruleset 禁止删除与改写 | GitHub 分支保护 + ruleset + `apply_remote_policy.py --check` |
| 第二层 | 任务分支 `feature/*`、`bugfix/*`、`hotfix/*`、`release/*`、`docs/*`、`chore/*`、`refactor/*`、`test/*` | 一任务一分支，命名强校验，禁止公共分支作为工作分支 | `branch_guard.py`（提交/推送）+ `branch-guard / branch-name` |
| 第三层 | 本地临时工作分支 `wip/*` | 所有代码修改仅在 `wip/` 提交；任务分支只接收 wip 的快进合并；wip 禁止推送 | `pre-commit` / `commit-msg` / `pre-push` + `flow.py` |

权威边界：本地钩子提升效率，但可被 `git commit --no-verify` 绕过；**远端分支保护与 CI required checks 不可绕过**，任何绕过本地钩子的提交都无法进入 `main`，并会被 CI 拦截。

## 2. 一次性安装

```bash
git config core.hooksPath .githooks
python scripts/branching/apply_remote_policy.py --root . --apply
python scripts/branching/apply_remote_policy.py --root . --check
```

远端策略内容：

- `main`：要求 PR，长期 0 人工批准；启用 strict（合并前分支必须最新）；必需检查为 `branch-guard / branch-name`、`branch-guard / commit-format`、`branch-guard / merge-conflict`、`commit-gate / verify`、`directory-structure / verify`；启用线性历史与会话解决；禁止强推、删除分支；管理员同样受限。
- 仓库：禁用普通 merge commit，保留 squash / rebase，合并后自动删除源分支。
- 版本标签：`refs/tags/v*` 受 ruleset `release-tags-v` 保护，禁止删除与非快进改写，无绕过主体。
- 本地分支：`refs/heads/wip/*` 受 ruleset `local-work-branches-blocked` 保护，远端禁止创建/删除/强推，无绕过主体；即使本地使用 `--no-verify` 也无法把 wip 分支推到远端。

## 3. 日常开发流程

1. 创建任务与本地工作分支（从 `main` 或指定基线）：

   ```bash
   python scripts/branching/flow.py --root . start feature/parallel-task
   python scripts/branching/flow.py --root . status
   ```

   `start` 创建 `feature/parallel-task` 与 `wip/parallel-task`，并自动切换到 wip。
2. 在 `wip/parallel-task` 上修改并提交；提交信息必须符合 Conventional Commits：

   ```bash
   git add <paths>
   git commit -m "feat(branching): add protected merge policy"
   ```

   允许类型：`feat fix docs style refactor perf test build ci chore revert`；格式 `type(scope)!: 简述`（scope 可省略），主题不超过 72 字，不以句点结尾。`fixup!` / `squash!` 允许用于自动压缩，最终合并提交仍需合规。
3. 任务分支被他人或 CI 更新时，先同步再继续：

   ```bash
   python scripts/branching/flow.py --root . sync
   ```

4. 完成时做冲突预检与格式校验，并快进回任务分支：

   ```bash
   python scripts/branching/flow.py --root . finish
   ```

5. 推送任务分支并创建 PR（目标必须是 `main` 或 `develop`）：

   ```bash
   git push -u origin feature/parallel-task
   gh pr create --base main --fill
   ```

   推送钩子会校验目标分支、wip 外泄、分支命名、新增提交格式与冲突；CI 在 PR 上重复全部检查。
6. PR 保持 0 人工批准且 5 项必需检查全绿后合并（推荐 squash）；合并由自动化门禁判定。合并后源分支自动删除。

## 4. 合并触发条件

| 条件 | 要求 | 检查方 |
|---|---|---|
| 来源分支 | 必须为 `feature/`、`bugfix/`、`hotfix/`、`release/`、`docs/`、`chore/`、`refactor/`、`test/` 之一 | CI `branch-name` |
| 目标分支 | `main` 或 `develop` | CI `branch-name` + 远端保护 |
| 工作区分支 | 提交必须发生在 `wip/*`，不允许公共分支或任务分支直接提交 | `pre-commit`、`commit-msg` |
| 提交格式 | 区间内全部提交合规，无合并提交 | `commit-msg`、`pre-push`、CI `commit-format` |
| 冲突状态 | 与目标分支三方合并无冲突 | `pre-push`、CI `merge-conflict` |
| 审核 | 长期 0 人工批准，自动化门禁 + 会话解决，变更后重新审计远端保护 | GitHub 分支保护 |
| 历史形态 | 线性历史；禁用普通 merge commit | 分支保护 + 仓库设置 |
| 标签 | 仅 `main` 上、工作区干净、标签不存在时创建 `vX.Y.Z` | `rollback.py tag` + ruleset |

## 5. 冲突处理

- 本地 wip 与任务分支冲突：`flow.py sync` 先做 `merge-tree` 预检，检测到冲突时不执行 rebase；按 Git 常规解决冲突后 `git rebase --continue`，再 `finish`。
- 任务分支与 `main` 冲突：CI `merge-conflict` 会阻断 PR；从 `main` 更新任务分支（`git fetch origin main && git rebase origin/main`），同步 wip 后重新推送。
- 推送时远端分支已被他人更新：`pre-push` 用远端实际 SHA 做冲突预检；先拉取重放再推送，不允许强推覆盖。

## 6. 版本锁定与回溯

```bash
python scripts/branching/rollback.py --root . tag --version v1.2.3 --message "Release 1.2.3"
python scripts/branching/rollback.py --root . list
python scripts/branching/rollback.py --root . plan --to v1.2.2
python scripts/branching/rollback.py --root . verify
```

- 发布标签只能在 `main` 创建，创建后写入 `docs/agents/reports/tag-ledger.jsonl`（含标签对象与提交 SHA）；重复创建被拒绝，ruleset 禁止删除与改写。
- **首选回滚**：从 `hotfix/rollback-<id>` 任务分支执行 `rollback.py revert --to <ref>`，生成一条 `revert:` 提交，原历史完整保留，再走 PR 合入 `main`。
- **应急回滚**：`rollback.py reset --to <ref> --backup-tag backup/<name> --confirm` 仅用于本地历史改写；强制先建备份标签并记录审计日志，禁止用于已发布的远端历史。
- `verify` 执行 `git fsck --full --strict --no-dangling` 并逐项比对标签台账，检出篡改即 BLOCK。

## 7. 异常场景与恢复

| 场景 | 现象 | 恢复步骤 |
|---|---|---|
| 已在 `main` 直接修改/提交 | `pre-commit` 或 `commit-msg` 拦截 | 执行 `flow.py adopt feature/<slug>`：保留未提交改动迁移到 wip；若已提交，先 `git reset --soft HEAD~1` 回到未提交状态再 adopt，随后按日常流程走 PR |
| `finish` 报冲突 | 任务分支与 wip 分叉 | 执行 `sync`，解决冲突后重新 `finish` |
| PR 缺少 required check | 合并按钮不可用 | 查看 Actions 对应 job 日志，修复后推送新提交；不得修改分支保护配置来绕过 |
| 误删本地 wip | 分支消失 | `abort --force` 会先建 `backup/` 标签；从备份标签 `git checkout -b wip/<slug> backup/<tag>` 恢复 |
| 标签被误删（管理员操作） | ruleset 应拦截；若策略被临时停用 | 从 `tag-ledger.jsonl` 取回提交 SHA，重新创建同名标签并立即 `--check` 恢复 ruleset |
| 使用 `--no-verify` 绕过钩子 | 本地提交成功 | 远端仍拒绝直推 `main`；PR 中 CI `commit-format` 与 `branch-name` 会拦截；按异常 1 重建合规分支 |
| CI 未触发 | required check 永远挂起 | 检查 `.github/workflows/branch-guard.yml` 是否被改动；恢复后重跑 workflow，禁止删除 required checks |

## 8. 验证记录与复跑

验证脚本：`scripts/branching/runners/run_branch_checks.sh`（POSIX）与 `.bat`（Windows）。

```bash
sh scripts/branching/runners/run_branch_checks.sh
python scripts/branching/apply_remote_policy.py --root . --check
```

验证覆盖：正常开发、并行任务隔离、合并冲突、异常回滚、直推 `main`、非法分支名、非法提交信息、wip 推送、标签篡改、`--no-verify` 绕过。沙箱实测 48 项全通过（0 失败），远端策略审计三项全通过。逐项结果记录在 `docs/agents/branching/branch-guard-rules.md` 与 `docs/agents/reports/`。

注意：本地钩子无法阻止使用者显式使用 `git commit --no-verify`（Git 自身设计），因此该场景验收标准是「本地可提交、远端与 CI 必然拒绝」，而不是本地拦截。

## 9. 禁止事项

1. 禁止在 `main` / `develop` 直接 `git commit`、`git push`、`git reset --hard`。
2. 禁止推送 `wip/*` 到任何远端。
3. 禁止修改 `branch_policy.json` 以降低阈值而不走审批；策略变更同样通过 PR 审核。
4. 禁止删除或强推 `v*` 版本标签；禁止覆盖已有标签。
5. 禁止通过关闭 CI 检查、修改分支保护或 `--no-verify` 形成规则绕过。
