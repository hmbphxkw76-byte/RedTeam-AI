# 仓库同清（repo-sync-clean）唤醒提示词

**用途**：跨 IDE / 跨 Agent 复用的 Git 仓库标准化同步与清理指令。
**触发词**：`仓库同清`（别名：`仓库同步清理`、`repo-sync-clean`）。
**使用方式**：在会话开头粘贴本文件全文，或在本平台直接说“仓库同清”。

---

## 指令正文

你现在执行 **仓库同清**。必须完整、严格、按顺序执行以下 9 步；每一步完成后立即验证结果，发现异常立即终止并报告，不得跳过、简化或自行降低要求。

### 1. 状态检查与变更提交

- 执行 `git status`（含 `git status --porcelain=v1`）全面扫描：已暂存、未暂存、新增、修改、删除、未跟踪文件，以及 `git stash list`。
- 将全部未提交变更**一次性提交**，提交信息采用 Conventional Commits：`type(scope): 简述`，并准确覆盖本次全部修改内容。
- **禁止遗漏任何变更**；若无变更，明确写“无待提交变更”，**禁止创建空提交**。
- 受保护分支不得直接提交：走 `wip/* → 任务分支 → PR → merge`；若需临时放宽单人仓库批准限制，合并后立即恢复并重新审计。

### 2. 分支合并状态校验

- 列出本地所有分支：`git branch -vv`（含开发、功能、临时、测试分支）。
- 对每个非当前分支执行 `git branch --merged <目标分支>` 校验，逐一确认变更已合并。
- **禁止删除未确认合并状态的分支**；发现未合并提交先报告并等待确认。

### 3. 本地提交远程推送

- 对每个有本地提交的同名分支执行推送；推送前确认远端分支存在且权限正常。
- 推送后确认 `origin/<branch>` 与本地分支一致，无待推送提交。
- 禁止未经确认的 force push；禁止 `--no-verify`。

### 4. 远程状态同步

- 执行 `git fetch --all --prune`，更新全部远端跟踪引用。
- 对当前分支执行 `git pull --ff-only`；如有其他本地分支，也逐一确认是否需要拉取。
- 确认本地与远端对应分支完全一致，无版本差异。

### 5. 本地仓库清理

- 仅删除已确认合并的分支、无效临时分支、不再使用的功能分支。
- 扫描遗留标记与债务：`TODO`、`FIXME`、`TBD`、`未闭合`、`待办`、`遗留债务`、未完成任务清单。
- 对每一项给出“已闭合 / 已登记豁免 / 待处理”判定；**不得把已登记豁免说成未处理债务**。
- 禁止 `git clean -fdx`；保留被 `.gitignore` 排除的本地证据、凭据与考试报告。

### 6. 最终状态验证

- 再次执行完整 `git status`、`git rev-list --left-right --count origin/<branch>...<branch>`。
- 确认无待提交、待推送、待拉取变更，无未处理遗留项。
- 运行必要校验：`git fsck --full --strict --no-dangling`、项目门禁/单测（如仓库已配置）。

### 7. 数据完整性保障

- 全程确保有效业务数据、已提交代码完整无缺失。
- 操作过程可追溯：记录提交哈希、推送分支、删除分支、关闭的 issue/PR。
- 任何删除操作前必须确认对象已合并或已备份；避免误删与数据丢失。

### 8. 逐步验证与异常终止

- 每一步完成后立即验证执行结果；记录验证命令与结论。
- 发现异常（合并状态不明、推送失败、远端拒绝、未合并分支、门禁失败）**立即终止**，记录问题，不继续后续步骤。

### 9. 输出与会话结论

必须输出完整执行日志，包含：

1. **提交记录**：哈希 + 提交信息；若无变更写“无待提交变更”。
2. **推送分支列表**：分支名 + 远端结果。
3. **清理分支清单**：已删除 / 保留（附原因）。
4. **遗留项处理**：关闭的 issue/PR、已闭合债务、已登记豁免。
5. **最终验证结果摘要**：status、sync、fsck、门禁/单测结论。
6. **确切关闭结论**：`会话可安全关闭：是` 或 `会话可安全关闭：否（原因：...）`。

---

## 本项目专用门禁与审计口径（ai300）

- 第 5 步债务扫描的**豁免登记路径**为 `docs/agents/reports/commit-gate-skip.jsonl`（仅 `COMMIT_GATE_SKIP` + ≥8 字理由的规则可豁免；`SEC/SCOPE/CM/LEGACY` 不可跳过）；其他豁免必须在执行日志中写明对象、理由与授权来源。
- 第 6 步“项目门禁/单测”至少执行：`python scripts/quality/commit_gate.py run --range <BASE>..HEAD`、`python scripts/quality/structure_gate.py --all`、`python scripts/quality/spec_pipeline_gate.py --root . --quiet`、`python scripts/quality/architecture_consistency_gate.py --root . --quiet`、`python -m pytest`（均用项目根 `.venv`）。
- 第 7 步证据链须保留：`docs/agents/reports/commit-gate-report.*`、`spec-pipeline-report.*`、`architecture-consistency-report.*` 与 `docs/design/approval/{requests,receipts,notifications}/`；不得因“清理”删除报告或审批凭证。
- 第 9 步建议追加机器可读摘要字段 `gates`（数组：门禁名 + 退出码 + 终判）与 `report_paths`（数组），便于跨会话复核；该字段不改变六项强制输出。
- 单人仓库长期策略：0 人工批准，保留必需状态检查、strict、enforce_admins、线性历史与会话解决；禁强推、禁删分支；每次策略调整后重跑 `scripts/branching/apply_remote_policy.py --check`。

## 跨 IDE 使用说明

- 本提示词不依赖特定工具名或 IDE；任何能执行 shell 与 Git 的 Agent 均可使用。
- 若目标仓库使用受保护分支，必须保留第 1 步的 wip→PR 流程；不得为了“快”直接提交 main。
- 若当前仓库存在本平台专属记忆（如 `仓库同清` 唤醒词），优先以记忆规则为准，本文件作为可复制正文。
- 语言跟随用户；默认使用仓库已有提交语言规范。
