# CI/CD 全面验证与审计报告

> **历史基线，已被 `docs/agents/reports/ci-cd-governance-assessment-20261203.md` 取代。** 本文件保留原始证据，不作为当前治理口径；其中 8 workflow / 4 检查 / 2 检查目标等描述均已过时。

- 审计日期：2026-12-03
- 审计对象：`.github/workflows/*.yml` 共 8 个流水线，`docs/agents/branching/branch_policy.json`，远端分支保护与 ruleset
- 项目背景：单人开发、轻量维护、快速迭代；当前无实际部署目标（无 publish/deploy/docker/registry 步骤）
- 结论：**功能正确但明显过度工程化**。8 个 workflow 中存在大面积重复校验、一个具备写权限的自动推送 job、若干健壮性缺陷。建议收敛为 2 个必需检查 + 1 个按需可移植性检查。

## 1. 现状盘点

| workflow | 触发 | jobs | 是否必需检查 | 主要动作 |
|---|---|---|---|---|
| branch-guard | PR + push 全分支 + tag | branch-name / commit-format / merge-conflict / tag-integrity | 前三项是 | 分支命名、提交格式、冲突、标签 |
| commit-gate | PR + push 全分支 | verify | 是 | 分层门禁 L0–L6，**含 research/structure/spec/portability/path/design 全部 legacy 门** |
| design-alignment | PR/push 路径过滤 + release | align | 否 | design 对齐校验、报告上传 |
| portability | PR + push 全触发 + release | 三 OS 矩阵 | 否 | 环境无关性、路径、研究链、双平台启动器 |
| research-gate | PR/push 路径过滤 | gate | 否 | path 检查 + research gate |
| research-to-design-sync | PR/push 路径过滤 | classify / enhancement-sync / architecture-suspend | 否 | 分类、自动写 design 并 push、审批挂起 |
| spec-pipeline-gate | PR/push 路径过滤 + release + manual | align | 否 | 源文档/冻结副本/台账对齐 |
| structure-gate | PR + push 全分支 | structure | 是 | 变更路径命名与层级 |

远端保护（本报告为 2026-12-03 审计基线，此后策略已调整）：`main` 当时要求 1 批准、会话解决、线性历史、管理员同样受限、5 个必需检查；另有 `release-tags-v` 与 `local-work-branches-blocked` 两个 ruleset。当前策略为 0 人工批准、保留 4 项必需检查与上述其余保护，详见 `docs/agents/branching/branch_policy.json`。

运行数据（最近 12 次 / 工作流）：commit-gate、design-alignment、research-gate、spec-pipeline-gate、structure-gate 均 12/12 成功；branch-guard 10/12；portability 8/12（历史失败为 Windows CRLF 与编码问题，已修复）。最近 50 次运行平均时长均低于 0.5 分钟。**效率瓶颈不在单次耗时，而在重复执行次数**。

## 2. 问题清单

### P0-1 `commit-gate` 与其他 6 个 workflow 大面积重复

`commit_gate.py` 的 L6 已条件触发 `LEGACY-PATHS`、`LEGACY-STRUCTURE`、`LEGACY-RESEARCH`、`LEGACY-DESIGN-ALIGN`、`LEGACY-DESIGN-GUARD`、`LEGACY-SPEC-PIPELINE`，且 L3 运行单元测试。一次 PR 同时触发 8 个 workflow，同一套检查执行 2–3 遍。

影响：runner 消耗约 3–4 倍；失败原因分散在多个 check，排障成本高；required checks 与可选 check 名不一致时容易误判。

建议：保留 `commit-gate` 作为唯一“总门”；其余 governance workflow 改为仅 `workflow_dispatch` 按需生成报告，或删除。

### P0-2 `research-to-design-sync` 具备写权限且直接 push

`enhancement-sync` 使用 `contents: write`、`issues: write`、`pull-requests: write`，并把自动提交直接 `git push origin HEAD:<branch>`。提交信息 `[skip research-gate]` 对 GitHub Actions **不生效**，会再次触发全部 push 门，可能形成循环；同时绕过本地 wip 分支与审批流程，与项目既有治理模型冲突。

建议：删除自动 push job。架构变更的审批已有本地 `design_guard.py` 单一入口；CI 只做分类与通知，不写仓库。

### P0-3 CI 创建的审批请求无法在本地直接审批

`architecture-suspend` 在 CI 临时工作区执行 `design_guard.py submit`，请求文件只通过 artifact 上传；本地审批系统按 `docs/design/approval/requests/<id>.json` 查找，无法直接使用该请求。

建议：CI 只发通知，不创建请求；审批请求统一由本地 `submit` 生成。

### P1-1 所有 job 缺少 `timeout-minutes`

异常脚本挂起会占满 6 小时默认额度。建议统一 `timeout-minutes: 10`（portability 15）。

### P1-2 PR 提交区间依赖 `HEAD^2`

`branch-guard.yml`、`commit-gate.yml` 使用 `CHECK_HEAD: HEAD^2`，隐含 checkout 总是生成双亲合并提交。fork PR 或不同 checkout 行为下可能失效。建议改用 `github.event.pull_request.head.sha`，push 事件用 `github.sha`。

### P1-3 `research-to-design-sync` 的 PR 触发无实际作用

PR 事件只跑 `classify`，两个下游 job 都有 `github.event_name == 'push'` 条件，产生无意义的 check run（`classify`）。建议移除 `pull_request` 触发。

### P1-4 `portability` 硬编码单个运行包

`verify_research.py --bundle docs/research/runs/20261202-224700-offsec-ai300` 写死目录名，运行包重命名即失败；且该步骤与 `commit-gate` / `research-gate` 重复。建议改为 discovery 遍历，或直接从 portability job 删除，只保留静态检查与启动器验证。

### P1-5 release 触发无发布流程

三个 workflow 监听 `release: published`，但仓库没有任何构建/发布步骤。属于“为未来预留”的复杂度。建议等真正有发布目标时新增单一 `release.yml`，当前移除。

### P2-1 路径过滤冗余

`design-alignment.yml` 同时写 `docs/design/**` 与 `docs/design/alignment/**`；后者被前者包含。可删。

### P2-2 成功运行也上传 artifact

8 个 workflow 普遍 `if: always()` 上传报告。建议改为 `if: failure()`（或保留 `workflow_dispatch` 时上传），减少存储与噪音。

### P2-3 缺少统一手动入口

只有 `spec-pipeline-gate` 支持 `workflow_dispatch`。个人开发者排查时希望能手动重跑任意门。建议目标 workflow 均加 `workflow_dispatch`。

### P2-4 无独立单元测试 job

单元测试仅在 `commit-gate` L3 条件触发（触及代码路径时）。建议目标 `ci` workflow 显式无条件运行 `python -m unittest discover -s tests`，成本 <1 秒。

### P2-5 action 未固定 SHA

`actions/checkout@v4` 等使用大版本标签。对个人仓库可接受；若需供应链 hardening 再固定 SHA，当前不列为必改。

## 3. 符合规范与值得保留的部分

- 7/8 workflow 使用 `permissions: contents: read` 最小权限；唯一写权限来自 P0-2。
- 全部配置 `concurrency` 与 `cancel-in-progress`，避免重复运行堆积。
- 需要历史的 job 使用 `fetch-depth: 0`。
- 远端保护启用 strict、线性历史、会话解决、dismiss stale reviews，策略文件与远端一致。
- Python 统一 3.13；报告以 artifact 留存；job 名与 required checks 已对齐。
- 无明文密钥、无外部硬编码路径。

## 4. 与“个人开发者轻量迭代”的适配性评估

当前：8 workflow、约 20 个 job、5 个必需检查、每次 PR 触发 8 个独立 workflow。属于团队级治理配置，对个人项目维护成本高：任一门禁行为调整要同步改 workflow、commit_gate 配置、branch_policy 与远端保护四处。

目标：**2 个 PR 必需检查 + 1 个按需矩阵**。

```text
PR / push
├── ci / branch     分支名 + 提交格式 + 冲突预检
└── ci / gate       commit_gate（含单测、结构、研究、规范、路径、设计门）+ 报告
按需（workflow_dispatch / 每周）
└── portability     三 OS 矩阵，仅静态检查与启动器
```

保留 `commit-gate` 作为唯一事实源；branch_policy.required_checks 改为 `ci / branch`、`ci / gate`。不再要求 `structure` 单独 check（它已由 `ci / gate` 覆盖）。

## 5. 可直接落地的调整方案

### 阶段 A：无行为变化的健壮性修复（建议先做）

1. 所有 job 增加 `timeout-minutes: 10`；portability 矩阵 `15`。
2. `branch-guard.yml` / `commit-gate.yml`：`CHECK_HEAD` 改为 `github.event.pull_request.head.sha || github.sha`，移除 `HEAD^2` 假设。
3. `research-to-design-sync.yml`：删除 `pull_request` 触发；`enhancement-sync` job 整个删除；`architecture-suspend` 改为只发 issue 通知，不调用 `submit`。
4. 权限收敛：`research-to-design-sync` 顶层 `contents: read`，只保留通知 job 的 `issues: write`，去掉 `pull-requests: write`。
5. `design-alignment.yml` 删除被包含的 `docs/design/alignment/**` 路径项。
6. 所有 `upload-artifact` 改为 `if: failure()`，或仅在 `workflow_dispatch` 时上传。
7. `portability.yml` 删除硬编码 bundle 的 `verify_research.py` 步骤，保留 `research_gate.py` 与启动器验证。

### 阶段 B：收敛为单一 CI（需同步更新远端保护）

1. 新建 `.github/workflows/ci.yml`：
   - `on`: `pull_request: types [opened,synchronize,reopened,ready_for_review]`、`push: branches ['**']`、`workflow_dispatch`
   - `permissions: contents: read`
   - `concurrency`: `ci-${{ github.ref }}`，`cancel-in-progress: true`
   - job `branch`：运行 `branch_guard.py branch-name`、`commit_guard.py range`、`merge_guard.py check`
   - job `gate`：运行 `commit_gate.py run --range ...`，并显式运行 `python -m unittest discover -s tests`
2. 将 research-gate / structure-gate / design-alignment / spec-pipeline-gate 改为只保留 `workflow_dispatch`（文件名加 `.manual.yml` 亦可），避免 PR/push 重复触发。
3. `portability.yml`：移除 `push` / `pull_request` / `release`，只留 `workflow_dispatch` 与 `schedule`（每周一）。
4. `branch_policy.json` 的 `required_checks` 改为：
   - `ci / branch`
   - `ci / gate`
5. 运行 `python scripts/branching/apply_remote_policy.py --root . --apply`，并用 `--check` 复核。
6. 观察 1–2 个 PR 全绿后，删除旧 workflow 文件。

### 阶段 C：发布流程（当前不需要，仅在未来有发布目标时启用）

新增单一 `release.yml`：tag push → 校验 tag → 运行 `ci / gate` → 构建产物 → 创建 GitHub Release。**当前仓库没有部署目标，不要提前引入。**

## 6. 迁移与回滚

- 阶段 A 可独立提交，不影响 required checks。
- 阶段 B 采用“先新增 `ci.yml`、观察全绿、再更新 required checks、最后删除旧 workflow”的顺序；任何一步失败都能回退到旧 required checks。
- 回滚命令：`git revert <commit>` 后重新执行 `apply_remote_policy.py --apply`。
- 单人仓库的批准限制：已改为长期 0 人工批准，合并完全由必需状态检查把关；策略变更后执行 `apply_remote_policy.py --check` 重新审计。

## 7. 验收标准

- 每个 PR 只触发 2 个必需检查，且无重复 research/structure/spec 执行。
- 所有 job 有超时；无 PR 触发的空 job；无 CI 自动写仓库。
- `commit_gate.py` 仍是唯一门禁事实源；`branch_policy.json` 与远端保护一致。
- 单测在每个 PR 都运行；报告仅在失败或手动触发时上传。
- 最近 3 个 PR 全绿，远端仅 `main`，本地与远端 `0 0` 同步。

## 8. 审计命令备查

```bash
gh api repos/hmbphxkw76-byte/ai300/actions/workflows --jq '.workflows[]|{name,state,path}'
gh api repos/hmbphxkw76-byte/ai300/branches/main/protection
gh run list --workflow commit-gate --limit 12 --json conclusion,event
python scripts/branching/apply_remote_policy.py --root . --check
```
