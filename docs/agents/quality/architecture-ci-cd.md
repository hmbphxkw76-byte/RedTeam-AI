# 架构治理 CI/CD 流水线配置说明

> **状态**：active（L1，现行）｜**主题**：CI/CD 现状说明
> **索引**：`docs/README.md` §4｜**校验**：`python scripts/quality/docs_registry_gate.py --root .`

## 1. 工作流清单（实际配置）

| 工作流 | 触发 | 主要作业 | 权限 | 必需检查 |
|---|---|---|---|---|
| `commit-gate.yml` | PR 四类事件、全分支 push | `verify`（L0–L6 门禁） | `contents: read` | 是：`commit-gate / verify` |
| `branch-guard.yml` | PR、全分支 push、`v*` 标签 | `branch-name`、`commit-format`、`merge-conflict`、`tag-integrity` | `contents: read` | 前三项是 |
| `architecture-governance.yml` | `docs/design/**` 等路径 push/PR；每周定时；手动 | `consistency`、`alert` | `contents: read`；`alert` 额外 `issues: write` | 否（判定由 `commit-gate` 承担） |
| `research-to-design-sync.yml` | `docs/research/**` push | `classify`、`notify`（创建 Issue） | `contents: read`、`issues: write` | 否 |
| `design-alignment.yml` | 仅手动 | `align`（对齐报告） | `contents: read` | 否 |
| `spec-pipeline-gate.yml` | 仅手动 | 对齐门 + 单测 | `contents: read` | 否 |
| `structure-gate.yml` | 仅手动 | 结构门 | `contents: read` | 否 |
| `research-gate.yml` | 仅手动 | 路径门 + 研究门 | `contents: read` | 否 |
| `portability.yml` | 平台敏感路径 PR/push、每周、手动 | 三 OS 矩阵 | `contents: read` | 否 |

手动工作流的检查并未消失：`commit-gate` 的 L6 以相同的路径条件在本地提交与 CI 中调用同样的脚本，详见 `docs/agents/quality/governance-nondegradation-flow.md`。

## 2. 架构治理工作流配置要点

文件：`.github/workflows/architecture-governance.yml`

1. 路径触发覆盖 `docs/design/**`、治理规则文档、`docs/agents/quality/architecture*`、一致性门禁脚本、该工作流自身与 `.github/CODEOWNERS`。
2. 定时触发为每周一次；时区以 GitHub Actions 的 UTC 语义为准，报告中记录实际 ISO 时间。
3. `consistency` 作业依次执行：架构一致性门（带 `--alerts`）、`design_alignment.py verify`、写入 Job Summary、上传报告产物。
4. `alert` 作业仅在定时或手动运行失败时执行：按标题查找开放的 `architecture-drift` Issue，存在则评论去重，不存在则新建。
5. 工作流不写仓库、不推送、不创建审批请求；审批仍由本地 `design_guard` 单一入口完成。

## 3. 门禁串联关系

```text
wip/* 本地编辑
  └─ git commit → pre-commit → commit-gate（L0–L6，含 LEGACY-ARCH-CONSISTENCY）
       └─ git push → pre-push → 分支/合并/提交区间门禁
            └─ PR/push → CI 必需检查：branch-name / commit-format / merge-conflict / commit-gate / verify
                 └─ docs/design/** 变更 → architecture-governance 路径触发（报告 + 通知）
                      └─ 每周定时 → 全量重跑 → 失败建 Issue → 认领整改 → 关闭
```

`commit-gate` 是唯一在 PR 上阻断的路线；`architecture-governance` 负责定时视角与告警，两者共用同一份契约注册表和同一份报告目录，避免规则分叉。

## 4. 本地复现命令

```bash
# 架构一致性门（只写报告）
python scripts/quality/architecture_consistency_gate.py --root .

# 带告警台账追加（整改时使用）
python scripts/quality/architecture_consistency_gate.py --root . --alerts docs/agents/reports/architecture-drift-alerts.jsonl

# 同链路其他门
python .workbuddy/skills/research/scripts/alignment/design_alignment.py verify --root .
python scripts/quality/spec_pipeline_gate.py --root . --quiet
python scripts/quality/commit_gate.py run --range origin/main..HEAD
python -m pytest
```

## 5. 通知与同步

- 通知对象登记在 `docs/design/alignment/owners.json`；告警 Issue 使用 `architecture-drift` 标签。
- 研究变更通知由 `research-to-design-sync.yml` 创建 Issue，只分类不写设计文档。
- 架构偏差告警由 `architecture-governance.yml` 的 `alert` 作业创建；同标题 Issue 只追加评论。
- 所有通知均不包含明文凭据；证据通过 Actions 产物下载。

## 6. 配置变更流程

1. 修改触发路径、作业或必需检查前，先按 `docs/agents/quality/governance-nondegradation-flow.md` 验证覆盖集合不缩小。
2. 增删必需检查必须同步更新 `docs/agents/branching/branch_policy.json`、远端分支保护配置与本文件。
3. 修改契约或规则必须同步更新 `docs/agents/quality/architecture-validation-standards.md` 与负向测试。
4. 提交时 `LEGACY-ARCH-CONSISTENCY` 会校验 `INV-CI-001` 与 `INV-CI-002`，确保配置与规则不漂移。

## 7. 已知边界

- 产品运行时实现位于独立参考仓库，本流水线只校验设计契约在本治理仓库的落地，不替代产品代码的测试与发布流程。
- 定时任务的时区由 GitHub Actions 决定，报告中的时间戳使用 UTC+8，仅用于审计排序。
- Fork PR 的 `GITHUB_TOKEN` 通常为只读；告警作业限定在定时/手动运行，避免依赖受限权限。
- 手动工作流不直接阻塞合并；阻断能力由提交门禁的 L6 与远端保护提供。
- 每周 `policy_audit` 只读审计远端保护并开 issue 告警，不自动 `--apply`；远端策略变更须单独授权并重新审计。
