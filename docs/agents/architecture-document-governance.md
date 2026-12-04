# 架构设计文档全生命周期治理规则

> **状态**：active（L1，现行）｜**主题**：设计文档治理
> **索引**：`docs/README.md` §4｜**校验**：`python scripts/quality/docs_registry_gate.py --root .`

## 1. 目的与适用范围

本规则是架构设计文档（Architecture Design Document，ADD）治理的流程入口，定义 SSOT、版本控制、权限、审批、一致性校验、审计与异常闭环。适用范围为 `docs/design/**`、引用这些文档的策略文件、校验脚本与 CI 工作流。

治理不新增第二套审批或门禁系统：审批复用 `design_guard`，提交与 PR 判定复用 `commit-gate`，规范落地复用 spec-pipeline，研究到设计对齐复用 `design_alignment`。新增的只有一层可机读契约（`docs/agents/quality/architecture_contracts.json`）与一个一致性门禁（`scripts/quality/architecture_consistency_gate.py`）。

## 2. SSOT 与工件分层

| 层级 | 路径 | 角色 | 人工可写 | 一致性保证 |
|---|---|---|---|---|
| L1 架构 SSOT | `docs/design/skill-layer.md` | 架构设计的唯一规范正文 | 是，须审批凭证 | 研究对齐矩阵、托管区块哈希 |
| L1 规范 SSOT | `mvp-generation-prompt-template.md`（仓库根，2026-12-04 F1 迁根） | MVP 生成规范的唯一正文 | 是，须独立 spec-change | 冻结副本 SHA-256 + 逐字节比对 |
| L1 执行编排 | `mvp-generation-prompt-template.md`（仓库根）+ G0–G9 流程 | 执行编排，按引用导入规范条款 | 是，须独立 spec-change | 禁止复制规范正文，冻结副本对账 |
| L1 冻结副本 | `docs/design/verbatim/` | 只读输入，禁止编辑 | 否 | `spec_pipeline_gate.py` 的 `SRC-HASH` / `FROZEN-HASH` / `BYTE-EQUAL` |
| L2 派生证据 | `docs/design/alignment/reports/`、`docs/agents/reports/` | 生成报告与告警台账 | 否（由脚本生成） | 时间戳、指纹、退出码可复核 |
| L3 审批状态 | `docs/design/approval/` | 请求、凭证、通知、追加日志 | 仅经 `design_guard` | 文件哈希与凭证绑定 |
| 外部参考 | 独立参考实现仓库 | 实现参考，不是 SSOT | 不适用 | 不参与本仓库哈希门 |

强制规则：

1. 规范性内容只在一处维护；其他文档只能引用，不得复制或改写规范正文。
2. 派生报告不得手工编辑；发现报告与事实不符时修正生成脚本或输入，再重新生成。
3. 设计文档 §16.1 的产品目标目录属于外部产品实现，在契约中登记为 `phase=external`，只记录不阻断；不得据此在本仓库复制第二套产品规范。
4. 任何阶段都不得绕过冻结副本：源条款变更必须先走独立 spec-change，再在 G1 重新冻结并更新台账哈希。

## 3. 版本控制规范

1. 分支模型：`wip/*`（本地工作分支）→ `feature|docs|chore|.../<slug>`（任务分支）→ PR → `main`。禁止直接向 `main` 提交；`wip/*` 禁止推送到远端。
2. 提交格式：Conventional Commits，主题不超过 72 字符；禁止 merge commit，远端要求线性历史、会话解决与自动化必需检查全绿。个人仓库长期不设人工批准门槛，其余保护对管理员同样生效。
3. 标签：仅 `vMAJOR.MINOR.PATCH`，且标签所指提交必须在 `main` 历史中；标签改写与删除由 ruleset 阻断。
4. 换行与编码：仓库使用 LF（`core.autocrlf=false`、`core.eol=lf`），避免 CRLF 转换破坏逐字证据哈希。
5. 变更分类：研究或需求变更先经 `classify_research_change.py` 判定为 `NO_CHANGE`、`ENHANCEMENT` 或 `ARCHITECTURE_CHANGE`；分类结果写入 `docs/design/alignment/reports/change-classification.json`。
6. 哈希基线：冻结副本、研究来源、对齐 registry 均有 SHA-256 基线；任何漂移以阻断处理，重基准必须写入审计日志且不改证据正文。
7. 提交与推送前必须本地跑通 `commit-gate`；CI 的 `commit-gate / verify` 是必需检查，构成远端兜底。

## 4. 权限管理规则

| 角色 | 读取 | 草稿编辑 | 提交审批请求 | 批准/驳回 | 合并 | CI 写仓库 |
|---|---|---|---|---|---|---|
| 开发者（Developer） | 全部受控文档 | 仅 `wip/*` | 是 | 否 | 否 | 否 |
| 架构负责人（Architecture owner） | 全部 | 同开发者 | 是 | 是 | 否 | 否 |
| 维护者（Maintainer） | 全部 | 同开发者 | 是 | 是 | 是 | 否 |
| CI 执行体 | 全部 | 否 | 否 | 否 | 否 | 否 |
| 外部协作者 | 非受限文档 | 否 | 否 | 否 | 否 | 否 |

实施要点：

- 文件级所有权由 `.github/CODEOWNERS` 定义；`docs/design/**`、治理契约、一致性门禁与治理工作流变更必须经架构负责人评审。
- 最小权限：工作流默认 `contents: read`；只有告警作业获得 `issues: write`，且不得写仓库、不得自动推送、不得自动创建审批请求。
- 单人仓库中审批主体为项目开发者本人，但审批动作仍必须通过 `design_guard approve` 产生凭证；直接编辑工作区属于草稿，提交时由 `enforce` 拦截。
- 权限调整（新增审批人、扩大 CI 权限、修改 CODEOWNERS）属于架构变更，须经本规则第 5 节流程批准。

## 5. 更新审批流程

状态机：`submit → pending → approve → approved → execute/finalize → completed`；`reject` 或超时进入 `rejected`/`expired`，零写入、无凭证。

标准步骤：

1. 在 `wip/*` 分支形成变更计划 JSON，说明原因、目标文件与操作（`append_block`/`replace_file`/`delete_file`/`move_file`）。
2. 执行 `python .workbuddy/skills/research/scripts/approval/design_guard.py --root . submit --plan <plan.json> --source manual`。
3. 命中架构关键词或执行结构性操作时自动挂起；通知落在 `docs/design/approval/notifications/`。
4. 架构负责人用 `status`、`approve` 或 `reject` 作出结论；默认超时 86400 秒，超时作废。
5. 只有 `approve` 后才可执行：`design_guard.py --root . execute <请求ID>`；被拒或无凭证的执行会被拦截并记入追加日志。
6. 若变更影响规范源文档，按 `docs/agents/spec-implementation-pipeline.md` 走 G0–G9，并同步 `spec_pipeline_policy.json` 中的冻结副本与哈希。
7. 提交时 `pre-commit` 运行 `design_guard enforce` 与 `commit-gate`；CI 由 `LEGACY-DESIGN-GUARD` 与 `LEGACY-DESIGN-ALIGN` 复核。

禁止事项：无凭证提交设计变更、直接编辑冻结副本或托管区块、在 CI 中自动替人审批、用 `--no-verify` 绕过本地钩子后不做远端复核。

## 6. 一致性保证、定期审计与告警闭环

### 6.1 三层一致性

| 层次 | 校验内容 | 执行者 | 失败后果 |
|---|---|---|---|
| 研究 → 设计 | 研究主张在设计 §20 追溯矩阵中的语义覆盖 | `design_alignment.py verify` | `LEGACY-DESIGN-ALIGN` 阻断提交/PR |
| 源 → 冻结副本 | 哈希、逐字节一致、条款 ID、台账、阶段 | `spec_pipeline_gate.py` | `LEGACY-SPEC-PIPELINE` 阻断 |
| 设计 → 仓库落地 | 契约工件存在、标记齐备、跨文件不变量、实践归因覆盖 | `architecture_consistency_gate.py` | `LEGACY-ARCH-CONSISTENCY` 阻断；定时任务告警 |

契约注册表逐项声明设计条款与实现工件的映射；`phase=landed` 参与阻断，`phase=planned|external` 必须给出理由且只登记。这样既能自动校验已落地部分，也不会把尚未实施或外部实现误报为偏差。

### 6.2 触发矩阵

| 事件 | 触发机制 | 判定/产出 | 证据 |
|---|---|---|---|
| 本地提交 | `.githooks/pre-commit` | `commit-gate` 全层 + L6 治理门 | `.reports/commit-gate-report.*` |
| PR / push | `commit-gate.yml` | 必需检查 `commit-gate / verify` | 同上运行记录 |
| `docs/design/**` 变更 | `architecture-governance.yml` 路径触发 | 一致性门 + 对齐验证 | `architecture-consistency-report.*` |
| 每周一 03:00（UTC+8 对应 cron 以工作流时区为准） | `architecture-governance.yml` 定时触发 | 全量重跑，失败创建 Issue | 告警 Issue + 报告产物 |
| 手动审计 | `workflow_dispatch` 或一键脚本 | 同上，可下载报告 | Actions 产物 |

### 6.3 告警生命周期

1. 生成：门禁失败项按 `规则|详情` 计算 SHA-256 前 12 位作为指纹，写入 `docs/agents/reports/architecture-drift-alerts.jsonl`，字段含 `id`、`ts`、`severity`、`status`、`rule`、`detail`、`owner`、`sla_days`、`fingerprint`。
2. 去重：同指纹存在未关闭告警时不重复写入；已关闭告警再次出现时重新开启，视为回归。
3. 通知：定时或手动运行失败时，工作流创建带 `architecture-drift` 标签的 Issue；同标题 Issue 已存在则追加评论，避免噪声。
4. 状态：`open → acknowledged → in_progress → closed`；关闭必须附整改提交、门禁通过记录或经批准的例外。
5. 时限：默认 3 个工作日；到期未关闭升级给架构负责人，并在下一次审计中重复告警。
6. 关闭证据：报告编号、提交 SHA、审批凭证 ID 三项至少具备两项；仅口头确认不构成闭环。

## 7. 例外与不降级

- 唯一可审计的跳过机制是 `COMMIT_GATE_SKIP` + 不少于 8 字理由，最多 2 项；`LEGACY-*`、`SEC-*`、`CM-*` 等不可跳过。
- 存量债务以 `baseline.json` 与 `commit-gate-skip.jsonl` 记录，不新增阻断；新增偏差一律阻断。
- 任何工作流精简都必须满足 `docs/agents/quality/governance-nondegradation-flow.md` 的覆盖集合不变式；被移除的检查须由更靠近源头的门禁以相同触发条件承接。

## 8. 配套文档

- 校验标准与规则目录：`docs/agents/quality/architecture-validation-standards.md`
- CI/CD 流水线配置说明：`docs/agents/quality/architecture-ci-cd.md`
- 契约注册表：`docs/agents/quality/architecture_contracts.json`
- 审批系统：`docs/design/approval/README.md`
- 研究—设计对齐：`docs/agents/research-design-alignment.md`
- 规范落地流水线：`docs/agents/spec-implementation-pipeline.md`
