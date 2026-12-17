# 同清（repo-sync-clean）唤醒提示词

**用途**：跨 IDE / 跨 Agent 复用的 Git 仓库标准化同步与清理指令。
**触发词**：`同清`（别名：`仓库同清`、`仓库同步清理`、`repo-sync-clean`）。
**使用方式**：在会话开头粘贴本文件全文，或在本平台直接说“同清”。

---

## 指令正文

你现在执行 **同清**。必须完整、严格、按顺序执行以下 9 步；每一步完成后立即验证结果，发现异常立即终止并报告，不得跳过、简化或自行降低要求。

### 0. 前置断言（仓库健康检查，2026-12-17 必解 U-1 落地）

- 执行 `git rev-parse --is-bare-repository`：输出必须为 `false`；输出 `true` 或命令失败即判定仓库处于 bare 状态（`.git/config` `core.bare=true`，GV-2/U-1 跨会话配置污染），**立即终止**并报告，修复方式：`git config --local core.bare false` 后重跑。
- 执行 `git rev-parse --is-inside-work-tree`：输出必须为 `true`，否则同样终止。
- 本断言为只读检查，不修改任何状态；通过后进入第 1 步。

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

## 本项目专用门禁与审计口径（RedTeam-AI）

- 第 5 步债务扫描的**豁免登记路径**为 `docs/agents/reports/commit-gate-skip.jsonl`（仅 `COMMIT_GATE_SKIP` + ≥8 字理由的规则可豁免；`SEC/SCOPE/CM/LEGACY` 不可跳过）；其他豁免必须在执行日志中写明对象、理由与授权来源。
- 第 6 步“项目门禁/单测”至少执行：`python scripts/quality/commit_gate.py run --range <BASE>..HEAD`、`python scripts/quality/structure_gate.py --all`、`python scripts/quality/spec_pipeline_gate.py --root . --quiet`、`python scripts/quality/architecture_consistency_gate.py --root . --quiet`、`python -m pytest`（均用项目根 `.venv`）。
- 第 7 步证据链须保留：`.reports/commit-gate-report.*`、`spec-pipeline-report.*`、`architecture-consistency-report.*` 与 `docs/design/approval/{requests,receipts,notifications}/`；不得因“清理”删除报告或审批凭证。
- 第 9 步建议追加机器可读摘要字段 `gates`（数组：门禁名 + 退出码 + 终判）与 `report_paths`（数组），便于跨会话复核；该字段不改变六项强制输出。
- 单人仓库长期策略：0 人工批准，保留必需状态检查、strict、enforce_admins、线性历史与会话解决；禁强推、禁删分支；每次策略调整后重跑 `scripts/branching/apply_remote_policy.py --check`。

## 自动化执行细则（2026-12-04 全流程实测验证版）

以下细则是 9 步骨架在本仓库的**实证操作规程**：命中唤醒词后按下述机械序列执行，无需重新推导。每条都来自当次会话验证，含已踩过的坑位。

### A. Step 1 变更分类处置（提交 vs 还原）

- **提交**（append-only 台账与证据）：`docs/agents/reports/commit-gate-skip.jsonl`、`docs/agents/reports/spec-pipeline-audit.jsonl`、`docs/design/approval/approval.jsonl` 及其他 `.jsonl` 审计日志。
- **还原**（可再生产物，ADR-005）：`docs/design/alignment/reports/*`、`docs/research/reports/portability-check.json`、`.reports/*`——执行 `git checkout -- <路径>`，禁止随批提交。
- 提交必须在 wip 分支；CM-FORMAT 主题上限 **72 字**（超限即被拦，先缩短再提交）。

### B. Step 2/5 squash 合并分支的删除规程

- 本仓库 PR 走 squash 合并，`git branch -d` 必报 "not fully merged"——这是预期，不是异常。
- 删除前**逐条核验树级等价性**并记录证据：
  - `git diff <main-SHA> <branch-SHA>` 输出为空 → 完全等价；
  - diff 只含删除行（0 插入）→ 该分支是 main 真子集，无独有内容。
- 核验通过后按 2026-12-03 删除策略执行 `git branch -D <branch>`，并在执行日志记录等价性证据。
- 远端分支随 squash 合并自动删除（delete_branch_on_merge）；本地失效跟踪引用用 `git fetch --all --prune` 清理。

### C. Step 3 落账通道：一切增量走 PR

- 会话级增量中的**台账追加**不得直接提交 main；统一走 `flow.py start <task> → wip 提交 → finish → push → gh pr create → gh pr merge <n> --squash --auto`。工作区记忆日志（`.workbuddy/memory/`）已被 `.gitignore` 忽略，本地 append-only、不入库。
- 自动合并挂起后用 `gh pr checks <n> --watch --interval 30` 监控；全部必需检查通过即自动合并。
- **网络坑位**：git push 间歇失败根因是 HTTP/2 连接重置；固定使用 `git -c http.version=HTTP/1.1 push`（gh api 直连通常正常）。

### D. Step 3 异常处置：PR 落后 main 与 force-push 副作用

- PR 落后（`mergeState=BEHIND`）时**禁止** `gh pr update-branch`——其产生的合并提交违反线性历史 + CM-FORMAT，必挂 branch-guard/commit-format 与 commit-gate/verify。
- 正确路径：本地 `git rebase origin/main` → `git push --force-with-lease=<branch>:<完整远端SHA>`（lease 参数必须 40 位全 SHA）。
- force-push 后 push 事件的 `event.before` 指向已删除对象，依赖它的门禁（如 structure-gate `--since`）会报 `bad object` 且不生成报告——**瞬态故障**。处置：提交一个规范空提交（`git commit --allow-empty -m "chore(governance): <≤72字说明>"`）触发新事件，有效 BASE 接管检查后自动合并即恢复。

### E. flow.py 坑位

- `flow.py finish` 以**任务分支**为 diff 基线；若任务分支已被删除，finish 报 git 用法错误中止。处置：`git branch <task> <main-SHA>` 重建基线后重跑。
- `flow.py start` 要求干净工作区；有未提交变更时先 `git stash push -m "<说明>" <文件>`，start 后 `stash pop`。
- wip 分支须配置 `git config branch.<wip>.taskBranch <task>`（start 自动完成；手动重建时需补）。

### F. Step 6 远端保护复检（每次清理后必做）

```bash
gh api repos/<owner>/<repo>/branches/main/protection \
  --jq '{strict:.required_status_checks.strict, linear:.required_linear_history, \
         enforce_admins:.enforce_admins.enabled, force_push:.allow_force_pushes.enabled, \
         deletions:.allow_deletions.enabled}'
gh api repos/<owner>/<repo>/branches/main/protection/required_status_checks --jq '.checks[].context'
```

- 期望：strict/linear/enforce_admins = true，force_push/deletions = false；必需检查 5 项（branch-guard ×3、commit-gate / verify、directory-structure / verify）。任何一项偏离 → 立即终止并在执行日志标记降级。

### G. Step 9 收口标准

- 收口前最后一轮：还原门禁再生文件 → 本地 main 快进 → 删除本轮任务分支 → `git rev-parse main origin/main | sort -u | wc -l` 必须等于 1。
- 工作区记忆日志（`.workbuddy/memory/`，已被 `.gitignore` 忽略）按会话 append-only 本地留存、不入库、不随 PR 落账；PR 仅承载台账与受控文档增量。全部落账后重新执行最终验证，确保 0 待提交 / 0 待推送 / 0 待拉取 / 0 开放 PR / 0 stash，再输出「会话可安全关闭」结论。

### H. Step 2/6 并行化与 O(1) 树等价（2026-12-13 全流程实测）

- H-1 树级等价 O(1)：删除逐提交 rev-parse 循环（`git rev-list main | while read c; do git rev-parse $c^{tree}`，360+ 提交产生数千次进程 spawn，约 2 分钟）。统一用 `git diff --quiet <main-SHA> <branch-SHA>`——空输出即完全等价；diff 仅删除行（0 插入）即真子集。与 B 节删除规程口径一致，证据记执行日志。核验耗时 ≤1 秒。
- H-2 四门禁并行：`commit_gate` / `structure_gate` / `spec_pipeline_gate` / `architecture_consistency_gate` 相互独立、只读，可在单条命令内并行（PowerShell：`& $c1; & $c2; & $c3; & $c4; wait`；bash：`$c1 & $c2 & $c3 & $c4; wait`），退出码逐一收集，任一非零即 FAIL。检查项集合不变（治理不降级，覆盖集合不变式）。
- H-3 pytest 后台重叠：全量 pytest 后台运行，debt 扫描（Step 5 的 TODO/FIXME 等）、`git fetch --all --prune`（Step 4）、远端保护复检（F 节）前台并行；pytest 退出码前台收集并纳入 gates 摘要，FAIL 即终止。关键路径约 1 分钟。不可压缩下限：GitHub Actions CI 约 1.5 分钟 + commit-gate 钩子全测约 2.5 分钟（wip→任务分支两次触发的固有成本），合计约 4 分钟；优化后全跑预估约 6 分钟。
- 坑位注记：本地验证统一走 `.venv` 的 python（与门禁 `sys.executable` 同环境），全局解释器包版本差异可翻转竞态结果。

## 跨 IDE 使用说明

- 本提示词不依赖特定工具名或 IDE；任何能执行 shell 与 Git 的 Agent 均可使用。
- 若目标仓库使用受保护分支，必须保留第 1 步的 wip→PR 流程；不得为了“快”直接提交 main。
- 若当前仓库存在本平台专属记忆（如 `同清` 唤醒词），优先以记忆规则为准，本文件作为可复制正文。
- 语言跟随用户；默认使用仓库已有提交语言规范。
