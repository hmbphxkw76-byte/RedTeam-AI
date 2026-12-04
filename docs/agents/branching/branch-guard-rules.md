# 分支守卫规则目录与验证矩阵

> **状态**：active（L1，现行）｜**主题**：分支守卫规则
> **索引**：`docs/README.md` §4｜**校验**：`python scripts/quality/docs_registry_gate.py --root .`

规则实现：`scripts/branching/*.py`、`.githooks/{pre-commit,commit-msg,pre-push}`、`.github/workflows/branch-guard.yml`。
策略来源：`docs/agents/branching/branch_policy.json`。报告输出：`docs/agents/reports/`。

## 1. 规则目录

| 规则 | 内容 | 强制点 | 违规后果 |
|---|---|---|---|
| BR-001 | 禁止向 `main` / `develop` 直接推送；仅 PR 合并 | `pre-push` + GitHub 分支保护 | 推送被拒；PR 合并按钮禁用 |
| BR-002 | 任务分支名必须为 `<type>/<slug>`，slug 小写字母/数字起止，允许 `. _ -` | `branch_guard.py branch-name` + CI `branch-name` | 提交/推送被拒；CI 失败 |
| BR-003 | 提交只能发生在 `wip/*` 分支 | `pre-commit`、`commit-msg` + `branch_guard.py work-branch` | 提交被拒 |
| BR-004 | `wip/*` 禁止推送到远端 | `pre-push` + `branch_guard.py push` + ruleset `local-work-branches-blocked` | 本地与远端双重拒绝 |
| BR-005 | 标签只允许 `vX.Y.Z` 发布标签与 `backup/*` 备份标签 | `pre-push` + `rollback.py tag` + CI `tag-integrity` | 推送/创建被拒 |
| CM-001 | 提交主题符合 `type(scope)!: 简述`，主题 ≤ 72 字 | `commit-msg` + CI `commit-format` | 提交被拒；PR 阻断 |
| CM-002 | 禁止合并提交（线性历史） | CI `commit-format` + 分支保护 required_linear_history | PR 阻断 |
| MC-001 | 与目标分支三方合并必须无冲突 | `pre-push` + CI `merge-conflict` | 推送被拒；PR 阻断 |
| TG-001 | `v*` 标签禁止删除、禁止非快进改写，无绕过主体 | GitHub ruleset `release-tags-v` | 远端操作被拒 |
| TG-002 | 发布标签只能在 `main` 创建，且不可覆盖；台账记录标签对象与提交 SHA | `rollback.py tag` | 创建被拒；`verify` 检出篡改 |
| RB-001 | 回滚优先生成 revert 提交；reset 必须带备份标签与 `--confirm` | `rollback.py revert/reset` | 操作被拒 |
| RB-002 | 回滚前后执行 `git fsck --full --strict --no-dangling`，校验标签台账 | `rollback.py verify` | 完整性异常即 BLOCK |
| CI-001 | `main` 必需检查：branch-name、commit-format、merge-conflict、commit-gate / verify | GitHub 分支保护 | 未全绿不可合并 |

## 2. 检查执行顺序

1. `git commit` → `pre-commit`（工作分支）→ 研究/设计/结构既有门 → `commit-msg`（格式 + 工作分支）。
2. `git push` → `pre-push`（目标分支、命名、wip 外泄、冲突、提交格式）→ 远端分支保护。
3. PR 创建/更新 → CI 四个 job（含 `commit-gate / verify`）→ required checks 全绿 → 允许合并（个人仓库不设人工批准门槛）。
4. 标签推送 → CI `tag-integrity` → ruleset 校验。

## 3. 验证矩阵

| 场景 | 操作 | 期望 | 实测 |
|---|---|---|---|
| 正常开发 | start → wip 提交 → finish → push | 全通过 | PASS（沙箱） |
| 并行任务隔离 | 两个任务分支各自 wip 提交 | 互不影响，命名合规 | PASS（沙箱） |
| 合并冲突 | 两分支同文件不同改动 | `merge_guard` 返回 1，推送/PR 阻断 | PASS（沙箱） |
| 提交格式非法 | `git commit -m "bad message"` | `commit-msg` 返回 1 | PASS（沙箱） |
| 公共分支提交 | 在 `main` 提交 | `pre-commit` 返回 1 | PASS（沙箱） |
| 直推公共分支 | push 到 `main` | `pre-push` 返回 1；远端保护拒绝 | PASS（沙箱） |
| wip 外泄 | push `wip/*` | `pre-push` 返回 1 | PASS（沙箱） |
| 版本回滚 | tag → 变更 → revert → verify | 历史完整，标签未篡改 | PASS（沙箱） |
| 应急 reset | reset 无备份标签 | 被拒；带备份标签成功 | PASS（沙箱） |
| 标签篡改 | 改写已登记标签对象 | `rollback.py verify` BLOCK | PASS（沙箱） |
| 钩子绕过 | `--no-verify` 在 main 提交后 push | 本地成功但远端/CI 拒绝 | PASS（沙箱） |
| 远端策略审计 | `apply_remote_policy.py --check` | PASS | PASS（分支保护、标签 ruleset、wip ruleset 三项） |
| wip 远端隔离 | ruleset 禁止创建 `refs/heads/wip/*` | 远端拒绝 | PASS（audit） |

## 4. 报告文件

| 文件 | 内容 |
|---|---|
| `docs/agents/reports/branch-guard-report.json|md` | 分支命名/工作分支/推送校验 |
| `docs/agents/reports/commit-guard-report.json|md` | 提交格式逐条结果 |
| `docs/agents/reports/merge-guard-report.json|md` | 冲突文件清单 |
| `docs/agents/reports/version-integrity.json` | 对象库与标签台账校验 |
| `docs/agents/reports/tag-ledger.jsonl` | 发布标签不可变台账 |
| `docs/agents/reports/rollback-log.jsonl` | 回滚操作审计日志 |
| `docs/agents/reports/remote-policy-report.json|md` | 远端保护策略审计 |
