# 架构治理 CI/CD 流水线配置说明

> **状态**：active（L1，现行）｜**主题**：CI/CD 现状说明
> **索引**：`docs/README.md` §4｜**校验**：`python scripts/quality/docs_registry_gate.py --root .`

## 1. 工作流清单（实际配置）

| 工作流 | 触发 | 主要作业 | 权限 | 必需检查 |
|---|---|---|---|---|
| `commit-gate.yml` | PR 四类事件、全分支 push | `verify`（L0–L6 门禁） | `contents: read` | 是：`commit-gate / verify` |
| `branch-guard.yml` | PR、全分支 push、`v*` 标签 | `branch-name`、`commit-format`、`merge-conflict`、`tag-integrity` | `contents: read` | 前三项是 |
| `architecture-governance.yml` | `docs/design/**` 等路径 push/PR；每周定时；手动 | `consistency`、`alert`、`directory_health`、`policy_audit`（+`policy_alert`）、`coverage_baseline`（report-only）、`supply_chain_audit`（warn-only） | 顶层 `contents: read`、`issues: write`；`alert`/`policy_alert` 额外 `issues: write` | 否（判定由 `commit-gate` 承担） |
| `research-to-design-sync.yml` | `docs/research/**` push | `classify`、`notify`（创建 Issue） | `contents: read`、`issues: write` | 否 |
| `governance-reports.yml` | 仅手动（`report` 参数：all / spec-pipeline / design-alignment / research-gate） | 三个参数化报告作业（spec 对齐门+单测 / design_alignment verify / research gate），命令与原三个独立 workflow 1:1 | `contents: read` | 否 |
| `structure-gate.yml` | PR 四类事件、全分支 push、手动 | `verify`（结构门禁） | `contents: read` | 是：`directory-structure / verify` |
| `portability.yml` | 平台敏感路径 PR/push、每周、手动 | 三 OS 矩阵 + `alert`（schedule/manual 失败建 Issue） | 顶层 `contents: read`；`alert` 额外 `issues: write` | 否 |
| `skill-alignment-gate.yml` | `skills/**` 等技能路径 PR/push、手动 | `verify`（技能架构对齐 + 契约测试） | `contents: read` | 否（阻断由路径触发的作业失败与 `commit-gate` 的 `LEGACY-SKILL-ALIGNMENT` 承担） |
| `document-retirement-scan.yml` | 每月 1 日定时、手动 | `scan`（只读扫描 + 候选 Issue） | 顶层 `contents: read`、`issues: write`；`scan` 作业 `contents: read` | 否（处置判定由 `commit-gate` 的 `LEGACY-DOC-RETIREMENT` 承担） |
| `release.yml` | `v*` 标签 push、手动 | `notes`（发布说明生成）、`smoke`（锁版全量 pytest）、`publish`（draft Release，人工终审后手动 publish） | 顶层 `contents: read`；`publish` 作业 `contents: write` | 否（标签完整性由 `branch-guard / tag-integrity` 承担） |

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
            └─ PR/push → CI 必需检查：branch-name / commit-format / merge-conflict / commit-gate / verify / directory-structure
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

## 8. 依赖锁定与供应链升级路线（R-03）

1. **锁定方式**：`requirements.txt` 是范围口径的唯一权威；`config/requirements.constraints`
   在范围内选点（`==` 精确实测版本），CI 安装统一使用
   `python -m pip install -r requirements.txt -c config/requirements.constraints`
   （`commit-gate.yml` 与 `skill-alignment-gate.yml` 已接入）。约束版本必须落在范围区间内；
   升级顺序：先改 `requirements.txt` 范围（PR 审核），再同步选点，最后跑三 OS portability 矩阵。
2. **pip-audit 升级为阻断的触发条件**（登记于 `architecture-governance.yml` supply_chain_audit 注释，
   升级时删除该作业中的 `exit 0` 并按退出码失败）：
   - 连续 2 个周期（定时运行；当前每周与每月双 cron 均触发本作业）退出码 0 且无漏洞输出，之后再稳定 1 个月；
   - 或出现 HIGH+ 漏洞且 7 天内无可用修复版本，人工评估后改为阻断并对无法修复项作可审计豁免。
   升级属治理增强，须按 `governance-nondegradation-flow.md` 补承接登记。
3. **本边界**：约束文件只覆盖 CI 目标解释器（Python 3.13）实测安装的包；3.11 以下的条件依赖
   （exceptiongroup/tomli）未实测，不 pin，仍由范围约束兜底。

## 9. 测试覆盖率门槛二阶段定义（R-04）

覆盖率治理按以下路径从观测走向门槛（承接 `architecture-governance.yml` coverage_baseline 作业的
「H-03 第一步：仅采集」）：

1. **第二阶段（基线定阈）**：取 `.reports/coverage-baseline.jsonl` 最近 4 个采集周期的均值
   `C̄`，初始阈值 `fail_under = floor(C̄) − 3`（3 个百分点缓冲，避免首期误伤）。
   阈值随首个启用批次以 `--cov-fail-under`（或 pytest-cov 配置）接入 PR 侧测试，
   并在 `commit_gate_policy.json` 的 `UNIT-TESTS` 说明中登记数值出处。
2. **第三阶段（季度上调）**：每季度复核一次基线趋势，阈值只升不降（治理不降级）；
   上调依据是季度内基线均值的上升量，下调仅允许在结构性代码迁移（删除被测模块）时
   经 PR 说明后进行。
3. **启用前置条件**：连续 4 个周期基线采集成功且方差可解释（无采集故障造成的跳变）；
   未满足前维持 report-only，不属降级。
4. **数值出处要求**：任何 `fail_under` 数值必须能从 `coverage-baseline.jsonl` 重算得出，
   禁止凭经验设定。
