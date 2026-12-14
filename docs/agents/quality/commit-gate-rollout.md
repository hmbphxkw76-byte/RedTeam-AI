# 提交门禁落地与团队推广手册

> **状态**：active（L1，现行）｜**主题**：提交门禁安装与推广
> **索引**：`docs/README.md` §4｜**校验**：`python scripts/quality/docs_registry_gate.py --root .`

目标：所有质量卡点左移到 `git commit`，问题在提交时即被拦截并给出修复指引；推送后才发现问题的场景由 pre-push 与 CI 兜底，但不再作为主要防线。

## 1. 一次性本地安装

```bash
git config core.hooksPath .githooks
python scripts/quality/commit_gate.py --root . run --stage pre-commit
python -m pytest
```

第一条命令启用仓库内钩子；第二条可在任意提交前自检；第三条验证门禁自身规则函数。若 `CM-HOOKS` 报 `core.hooksPath` 未设置，重新执行第一条即可。

## 2. 日常提交路径

```bash
python scripts/branching/flow.py --root . start feature/example
# 修改代码
git add <paths>
git commit -m "feat(quality): add staged gate"
python scripts/branching/flow.py --root . finish
git push -u origin feature/example
```

提交时依次执行 L0–L6；任一 blocking 规则失败即终止，终端给出「规则 ID + 文件:行 + 修复建议」。修复后重新 `git add` 并提交。

## 3. 从 `--no-verify` 迁移

历史流程中依赖 `--no-verify` 的根因是钩子缺少可控的例外通道。新流程提供三层替代：

1. 精确跳过：仅对白名单规则使用 `COMMIT_GATE_SKIP` + `COMMIT_GATE_SKIP_REASON`，自动审计。
2. 标记例外：安全扫描行内或文件头使用 `@commit-gate-allow`，豁免同样可审计。
3. 条件关闭：在配置中按文件类型/分支设置 `enabled` 或调整阈值，经 PR 审核后全局生效。

不得再使用 `--no-verify` 作为常规手段：即使本地提交成功，pre-push 与 CI `commit-gate / verify` 会重跑全部规则，提交仍无法进入 `main`。

## 4. CI 与分支保护

- 工作流：`.github/workflows/commit-gate.yml`，job `verify` 对 PR 提交区间执行完整门禁并上传报告。
- 远端必需检查：`commit-gate / verify` 已加入 `docs/agents/branching/branch_policy.json` 的 `required_checks`，由 `apply_remote_policy.py --apply` 写入 GitHub 分支保护。
- 复核命令：`python scripts/branching/apply_remote_policy.py --root . --check`。

## 5. 新增规则或调整阈值

1. 修改 `docs/agents/quality/commit_gate_policy.json`；
2. 若为可编码规则，在 `scripts/quality/commit_gate.py` 增加纯函数与分支，并在 `tests/gates/commit/test_commit_gate.py` 补单测；
3. 本地运行 `python -m pytest` 与沙箱验证；
4. 通过特性分支 PR 合并，CI 全绿后生效。

规则变更不得删除不可跳过前缀，不得移除 `CM-*`、`SEC-*`、`SCOPE-*` 类规则，否则视为降低质量基线。

## 6. 排障速查

| 现象 | 原因 | 处理 |
|---|---|---|
| `CM-HOOKS` FAIL | 未设置 hooksPath 或钩子文件缺失 | 执行 `git config core.hooksPath .githooks` |
| `CM-WORK-BRANCH` FAIL | 在公共分支/任务分支直接提交 | 用 `flow.py start` 创建 wip 分支后迁移改动 |
| `PY-ANNOTATIONS` FAIL | 新增函数注解覆盖率不足 | 补参数与返回值注解，或走带理由的跳过 |
| `UNIT-TESTS` FAIL | 测试套件失败 | 修复用例；门禁本身测例在 `tests/gates/commit/test_commit_gate.py` |
| `SEC-SECRETS` FAIL | 命中明文密钥模式 | 删除密钥；确属示例加 `@commit-gate-allow` |
| `LEGACY-*` FAIL | 命中既有研究/结构/审批门 | 按 `fix_hints` 修复，或查看对应报告文件 |
| 提交被拦截但报告未更新 | 钩子调用被中断 | 手动运行 `commit_gate.py run --stage pre-commit` |

## 7. 验收口径

- 本地：正常提交全绿；各类负例均在 commit 阶段被拦截并输出修复指引。
- 推送前：`--no-verify` 提交的变更在 pre-push 被拦截。
- 远端：CI `commit-gate / verify` 为必需检查，未通过无法合并。
- 审计：跳过记录可从 `commit-gate-skip.jsonl` 完整追溯。
