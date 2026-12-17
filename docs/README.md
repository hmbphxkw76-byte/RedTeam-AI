# docs/ — 文档体系入口（唯一索引）

> **状态**：active（L1，现行）｜**主题**：文档体系索引
> **索引**：`docs/README.md` §4｜**校验**：`python scripts/quality/docs_registry_gate.py --root .`

本文件是 `docs/` 的**唯一入口与权威登记处**。任何"该看哪份文档""哪份说了算"的问题，答案只在这里和
[`docs/agents/quality/docs_registry.json`](agents/quality/docs_registry.json) 中。

维护规则：[`docs/agents/documentation-ssot-standards.md`](agents/documentation-ssot-standards.md)。
机器校验：`python scripts/quality/docs_registry_gate.py --root .`（已接入 `commit-gate` 的 `LEGACY-DOCS-REGISTRY`）。

---

## 1. 权威层级（L0–L4）

层级决定冲突时谁赢，与文档写在哪个目录无关。层级由 registry 的 `authority` 字段承载。

| 层级 | 含义 | 可写性 | 典型内容 |
|---|---|---|---|
| **L0** | 仓库根约定：代理入口、项目说明、术语、落地映射 | 人工，按根目录规范 | `AGENTS.md`、`README.md`、`GLOSSARY.md`、`CONTRACT_NOTES.md` |
| **L1** | 规范性正文：架构、规范、工程标准、门禁策略 | 人工；`docs/design/**` 须审批凭证 | `docs/design/*.md`、`docs/adr/**`、`docs/agents/*.md`、`docs/agents/quality/*.json` |
| **L2** | 研究输入：事实、证据与方案提案，**不是规范** | 人工；须过研究治理门与对齐门 | `docs/research/*.md` |
| **L2-P** | 流水线产物：spec、执行手册、提示词库 | 人工；由流水线阶段产出 | `docs/specs/**`、`docs/agents/prompts/**` |
| **L3** | 派生证据：脚本生成的报告、台账、审批状态 | **禁止手工编辑** | `docs/**/reports/**`、`docs/research/runs/**`、`docs/design/approval/**` |
| **L4** | 工作记录与历史：一次性任务书、已取代报告 | 人工；不再作为依据 | `docs/general/**`、`status=historical` 的文档 |

## 2. 冲突裁决顺序

按序取第一条命中，不存在"两份并列"：

1. **机器可读策略优先**：`branch_policy.json`、`commit_gate_policy.json`、`spec_pipeline_policy.json`、
   `directory_policy.json`、`architecture_contracts.json` 被执行，优先级高于任何叙述性文档。
2. **实测优先**：代码、测试、门禁实跑结果高于文档描述；不一致时改文档，不改事实。
3. **层级优先**：L1 > L2 > L2-P > L3 > L4。
4. **登记优先**：同一主题以本文件 §4 登记的 SSOT 为准；未登记的同主题文档视为无效来源，应合并或退役。
5. **冻结优先**：源文档与 `docs/design/verbatim/**` 冲突时，以哈希门（`SRC-HASH` / `BYTE-EQUAL`）为准，
   禁止在副本上就地修正。

## 3. 目录职责

| 目录 | 层 | 放什么 | 禁止放什么 |
|---|---|---|---|
| `docs/adr/` | L1 | 架构决策记录（为何这样定） | 实施细节、任务书 |
| `docs/design/` | L1 | 架构与规范的唯一正文、执行编排、冻结副本 | 历史任务书、一次性报告 |
| `docs/design/alignment/` | L1/L3 | 对齐规则（人工）+ `registry`/`baseline`/`reports`（生成） | 手工改 `reports/**` |
| `docs/design/approval/` | L3 | 审批请求、凭证、通知、追加日志 | 手工编辑状态文件 |
| `docs/specs/`（按需重建） | L2-P | 流水线 G2 产出的 7 段式 spec（2026-12-04 F2 清空；下次落地按 Part C 流程 3 登记实例后重建） | 规范正文（只能引用） |
| `docs/agents/` | L1 | 工程治理规范：分支、目录、提交、流水线、研究对齐 | 架构设计正文 |
| `docs/agents/quality/` | L1/L3 | 门禁策略 JSON、覆盖台账、校验清单 | 一次性报告已出库 `.reports/`（F2） |
| `arsenal/bus/`（代码，L2） | — | Agent 总线层：事件/委托/共享状态/路由/门 | 规范正文在 `docs/agents/`，代码路径仅索引 |
| `arsenal/agents/`（代码，L3） | — | Agent 层：31 Agent 卡片与注册表 | 覆盖矩阵 `docs/agents/agent-coverage-matrix.md` 为 SSOT |
| `arsenal/orchestrator/`（代码，L1） | — | 编排层：场景图/环检测/降级/监控 | 入口 `cli.py --scenario-spec`，监控 `monitoring.py` |
| `docs/agents/prompts/` | L2-P | 可复用提示词（主控 / 代码约束 / 同步清理等长效模板） | 规范正文 |
| `docs/agents/reports/` | L3 | 4 份 append-only 台账（报告已出库 `.reports/`，不入库） | 规范、任务书 |
| `docs/research/` | L2 | 研究成果与运行包证据 | 规范、实施指令 |
| `docs/general/` | L4 | 进行中的任务书、风险台账、验证报告、未定稿笔记 | 长期有效的规范；定稿后必须迁出并登记 |
| `docs/archive/` | L3/L4 | 已归档文档、归档登记簿（archive-registry.md）、退役审计日志（retirement-audit.jsonl） | 活跃维护的规范正文；归档域不再参与退役扫描 |

> `docs/general/` 是**入口暂存区**而非永久归宿：定稿即迁入 `design/`（走审批）或 `agents/`，
> 或标记 `historical`。同一主题在 `general/` 停留不得超过 2 个迭代。

## 4. 主题 → 唯一权威文档

| 主题 | 唯一 SSOT | 派生 / 输入 / 历史 | 说明 |
|---|---|---|---|
| 架构设计（Skill 层、四层边界、Trace、判定 DSL） | `design/skill-layer.md` | 输入：`research/*-findings.md`、`research/skill-layer-enhancement-design.md`；派生：`design/alignment/reports/**`、`skill-layer.md` §20 托管区块 | §20 是生成区块，禁止手改；研究主张经 `registry.json` 映射 |
| MVP 生成规范（D/F/M/BC/B 条款） | `mvp-generation-prompt-template.md`（仓库根，2026-12-04 F1 迁根） | 冻结：`design/verbatim/` 同名副本；台账：`agents/quality/mvp-template-coverage-ledger.md` | 条款变更须走独立 spec-change 并重冻结 |
| 全局 Agent 编排架构（P1 核心层 + P2 治理落地） | `design/verbatim/global-agent-orchestration-final-solution-closed-loop-20261215.md`（G1 冻结副本，权威源在 `.planning/`） | 流水线：`agents/spec-implementation-pipeline.md` G0–G9；台账：`agents/quality/` 五联台账 | ST-3~ST-9（核心层）、ST-10~ST-14/ST-21~ST-23（治理与验证）契约字段与验收项以冻结副本为准；tracker issue #382/#384 |
| 标准覆盖映射与治理规范（P2） | `agents/agent-coverage-matrix.md`（OWASP LLM/ASI/MCP + ATLAS 映射）、`agents/agent-delegation-governance.md`、`agents/bus-event-governance.md`、`agents/shared-state-governance.md`、`agents/orchestrator-budget-governance.md`、`agents/bus-security-audit.md` | 注册：`agents/quality/docs_registry.json`（增量 6） | 标准条目映射行变更须同提交更新本矩阵与对应 S-x 实现（防漂移） |
| 技能包 → Agent 迁移规范（P3） | `agents/skill-to-agent-migration.md`（三要素映射规则 + 3 示例 + 10 技能包台账） | 注册：`agents/quality/docs_registry.json`（增量 1）；技能包 manifest 声明式来源保留 | 新技能包按同模式扩展；台账状态列每批次完成后回填 |
| 文档 → 代码落地流水线（G0–G9） | `agents/spec-implementation-pipeline.md` | 运行手册：`agents/quality/spec-pipeline-implementation-manual.md`；提示词：`agents/prompts/spec-pipeline-master.md` 等；校验：`…-verification-checklist.md`；门禁配置：`agents/quality/spec_pipeline_policy.json` | 运行手册是同一流水线的操作视图，编号 S0–S11，不得与 G 编号并用 |
| 研究 → 设计对齐与变更分流 | `agents/research-design-alignment.md` | 规则：`design/alignment/validation-rules.md`；配置：`design/alignment/{routing_rules,policy,owners}.json`；变更分类报告：`design/alignment/reports/change-classification.*` | 原同步工作流存根已并入本文 §8（2026-12-04 F2 删除） |
| 唤醒词：必研（研究 G1–G5） | `agents/prompts/wake-words/biyan-research-pipeline.md` | 权威：`agents/prompts/wake-words/biyan-research-pipeline.md` | 全文粘贴到会话首位即可跨 IDE 使用 |
| 唤醒词：必设（设计对齐 S0–S7） | `agents/prompts/wake-words/bishe-design-pipeline.md` | 权威：`agents/prompts/wake-words/bishe-design-pipeline.md`；流程：`agents/research-design-alignment.md` | 架构变更须 design_guard 凭证 |
| 唤醒词：必落（spec-pipeline G0–G9） | `agents/prompts/wake-words/biluo-spec-pipeline.md` | 权威：`agents/prompts/wake-words/biluo-spec-pipeline.md`；权威规范：`agents/spec-implementation-pipeline.md` | 「规范落地」为别名 |
| 唤醒词：同清（仓库同步清理） | `agents/prompts/repo-sync-clean.md` | 权威：`agents/prompts/repo-sync-clean.md`；A–G 细则见该文 | 旧词「仓库同清」保留为别名，文件名不变 |
| 唤醒词：必审（提示词审计 Step 0–7） | `agents/prompts/wake-words/bishen-prompt-audit.md` | 权威：`agents/prompts/wake-words/bishen-prompt-audit.md`；规范：`agents/prompt-audit-standard.md`（§7 跨 IDE 分支） | 只出报告与建议 diff，不自动应用；2026-12-12 精简：跨 IDE 分支零机器门，台账更新项列为仓库侧待办 |
| 唤醒词：必治（治理回路） | `agents/prompts/wake-words/bizhi-governance-loop.md` | 权威：`agents/prompts/wake-words/bizhi-governance-loop.md`；偏差回路：`agents/requirement-intake.md` §4 | 门禁覆盖集合 diff 必须为空 |
| 唤醒词：必解（问题解决完整闭环） | `agents/prompts/wake-words/bixie-closed-loop.md` | 权威：`agents/prompts/wake-words/bixie-closed-loop.md`；规范：`agents/closed-loop-problem-solving.md`；校验器：`scripts/quality/closed_loop_gate.py` | 命中即执行 A→B→C→D 闭环，退出码 1 不得交付为闭环成立 |
| 问题解决闭环规则与对齐验证流程 | `agents/closed-loop-problem-solving.md` | 可复制正文：`agents/prompts/wake-words/bixie-closed-loop.md`；覆盖台账：`agents/closed-loop-coverage-ledger.md` | 正文 SHA-256 锚定；所有问题解决方案输出均须对齐 |
| 闭环对齐校验覆盖台账 | `agents/closed-loop-coverage-ledger.md` | 规范：`agents/closed-loop-problem-solving.md` §5；装置：`tests/gates/structure/test_closed_loop_gate.py` | G0–G7 阶段—条款—夹具映射；负向夹具检出率 100% |
| 全量回归测量证据命名规程 | `agents/quality/measurement-evidence-naming.md` | 来源：2026-12-17 必治 CHG-2 转正（GV-4 证据覆盖事件驱动）；配套：`prompts/repo-sync-clean.md` 第 7 步证据链 | 批次序号命名、禁止同名覆盖、失败证据先行落盘；GV-5 测量环境约束（不设 `PYTEST_DEBUG_TEMPROOT`） |
| 唤醒词：必退（文档退役流水线） | `agents/prompts/wake-words/bitui-retirement-pipeline.md` | 权威：`agents/prompts/wake-words/bitui-retirement-pipeline.md`；规范：`agents/document-retirement-policy.md` | S0–S6 退役流水线，命中即执行 |
| 文档退役流水线覆盖台账 | `agents/retirement-coverage-ledger.md` | 规范：`agents/document-retirement-policy.md`；装置：`tests/gates/retirement/test_retirement_wakeword.py` | S0–S6 阶段—策略条款—检查点覆盖台账 |
| 交互协议全文（跨 IDE 可复制） | `agents/prompts/wake-words/prompt-polishing-protocol.md` | 协议正文：`AGENTS.md` §1–4；全文逐字收录，L2-P 不构成新规范源 | 任一侧修改须同步另一侧与用户级记忆 |
| 研究治理门（G1–G5） | `agents/prompts/wake-words/biyan-research-pipeline.md` | 报告：`research/reports/gate-report.*`；运行包：`research/runs/**` | 门禁由脚本实现，文档只解释；2026-12-14 起技能副本已精简移除，权威以全文提示词为准 |
| 设计文档治理（SSOT、审批、告警闭环） | `agents/architecture-document-governance.md` | 校验标准：`agents/quality/architecture-validation-standards.md`；CI：`agents/quality/architecture-ci-cd.md`；契约：`agents/quality/architecture_contracts.json` | 审批系统说明见 `design/approval/README.md` |
| 目录结构与命名 | `agents/directory-structure-standards.md` | 规则实现：`agents/structure-validation-rules.md`；阈值：`agents/quality/directory_policy.json` | 策略 JSON 优先于散文 |
| 武器契约机器文件（v2 §M3.1 四件） | `design/contracts/weapon_schema.json` + `budget_policy.json` + `handoff_schema.json` + `metrics_baseline.json` | 运行镜像：`arsenal/contracts/`（`arsenal/weapon_contracts.py` 常量加载）；数值权威 | 转正后唯一数值权威；变更须 PR 审核并与运行镜像逐字一致 |
| 批次 ROE 授权记录填写格式（v2 §M6.3-2 [v2-8]） | `agents/quality/roe-one-pager-template.md` | 实例：`.planning/**/authorization-record*.json`（工作产物，不随仓库入库）；模板不构成授权 | 九项必填；预算数值一律取 `design/contracts/budget_policy.json` |
| 智能体武器工件编写与判分接线（v2 §M4-S1/§M5.1） | `agents/quality/agentic-weapon-playbook.md` | 工件：`skills/attack-ai-agent/attack-techniques/**/*.yaml`；索引：`.../index.yaml`；哈希：`scripts/weapons/weapon_hash.py`；判分：`arsenal/judge_profiles.py`；发射：`arsenal/weapon_executor.py` | 零硬编码（`${...}` 占位）；schema 闸门 fail-loud；判分走 profile 而非硬编码端点 |
| AI 红队 offender 能力体系实施（v2 转正） | `design/ai-redteam-offender-capability-v2.md` | 方案原稿：`.planning/ai-redteam-offender-capability-embedding.md`（工作产物）；台账：`arsenal/alignment-matrix.yaml`；契约：`design/contracts/*.json`；阶段报告：`.planning/v2-implementation/**`（工作产物） | E1–E4 均 verified；数值以 `design/contracts/*.json` 为唯一权威 |
| v2 实施提示词模板最终版（含经验回填） | `agents/prompts/ai-redteam-v2-implementation-final.md` | 原模板：`.planning/ai-redteam-v2-implementation-prompt.md`（工作产物）；回填经验 §8 | 跨 IDE 可粘贴；经验条款变更须同步本行与实现正文 |
| PyRIT 红队攻击优化方法论（12-10 归档） | `research/pyrit-redteam-plan-draft.md` | 阅读版：`research/pyrit-redteam-plan-formatted.html`（非权威源）；原 `output/` 落位违反 FO-03，原件已备份仓库外 | 方法论与编排层交付物；执行前须完成授权确认、端点登记、benign 基线三项前置 |
| 提交门禁 | `agents/quality/commit-gate.md` | 策略：`commit_gate_policy.json`；推广：`commit-gate-rollout.md`；报告：`.reports/commit-gate-report.*`（本地出库） | 报告是生成物 |
| 分支隔离 | `agents/branching/branch-management.md` | 规则矩阵：`branch-guard-rules.md`；策略：`branch_policy.json` | |
| CI/CD 现状 | `agents/quality/architecture-ci-cd.md` | 现行配置以工作流文件 + 策略 JSON 为准，文档只解释 | 评估快照与优化记录已随 2026-12-04 F2 退役（详见 §6 D-13） |
| CI/CD 测试基线（canonical 命令与分层） | `agents/quality/ci-test-baseline.md` | 配置 SSOT：`pyproject.toml` `[tool.pytest.ini_options]`；校验门：`scripts/quality/ci_test_baseline_gate.py`（gates.yml 常驻 job） | C1–C4 canonical 命令表；slow/integration 分层；基线偏离即 CI 红 |
| 术语 | `GLOSSARY.md`（根） | 参考实现的术语规范不在本仓库 | |
| 落地映射与偏差 | `CONTRACT_NOTES.md`（根） | 偏差声明内嵌正文；配套模块台账已随 F2 退役 | 只登记落点，不重述条款 |
| 文档体系维护（登记、状态、准入） | `agents/documentation-ssot-standards.md` | 机器登记：`agents/quality/docs_registry.json`；门禁：`scripts/quality/docs_registry_gate.py` | 未登记即无效；冲突裁决见 §2 |
| 文档退役（判定、处置、审计） | `agents/document-retirement-policy.md` | 策略：`agents/quality/document_retirement_policy.json`；归档登记：`archive/archive-registry.md`；审计日志：`archive/retirement-audit.jsonl`；执行器：`scripts/quality/document_retirement.py` | 三级处置 + 月度扫描 + 人工终审，零自动删除；数值以策略 JSON 为准 |
| 代理入口与项目说明 | `AGENTS.md` | 项目说明：`README.md`；术语：`GLOSSARY.md`；落地映射：`CONTRACT_NOTES.md` | 根契约 L0：只给入口，不重述细则 |
| 多代理协作契约（六要素） | `agents/multi-agent-contract.md` | 来源：原 `AGENTS.md` §6 + §9（ADR-009 外置）；入口：`AGENTS.md` §1.3 R5 | 入口确认不预豁免内嵌确认点 |
| 交互协议使用示例 | `agents/interaction-protocol-examples.md` | 来源：原 `AGENTS.md` §7（ADR-009 外置）；入口：`AGENTS.md` §1.3 R6 | 示例不构成新规范源 |
| 根契约变更控制（验收清单 + 标识保护清单） | `agents/agents-md-change-control.md` | 来源：原 `AGENTS.md` §8 + §10（ADR-009 外置）；字面值权威清单与基线计数 | 变更根契约前必载 |
| 规划产物治理细则 | `agents/planning-artifacts-policy.md` | 来源：原 `AGENTS.md` §4 细则（ADR-009 外置）；判定核心仍在根契约 §4 | 处置三档 + 7 类 + 治理通道 + 机器边界 |
| 编码规范（风格、格式、架构契约入口） | `agents/coding-standards.md` | 数值权威：`agents/quality/commit_gate_policy.json`、`.editorconfig`、`agents/quality/architecture_contracts.json` | 叙述权威；机器判定以数值文件为准，阈值调整须 PR 审核 |
| 测试规范（分层、命名、覆盖判据、验证协议） | `agents/testing-standards.md` | 数值权威：`agents/quality/commit_gate_policy.json`（UNIT-TESTS 范围）；分层基线：`tests/` 九包 | G8 源文档未自带验证程序时按默认四段式协议执行 |
| PyRIT 集成（版本适配、单轮/多轮攻击、converter、scorer 桥接） | `agents/pyrit-integration-standard.md` | 桥接实现：`arsenal/pyrit_backend.py`、`arsenal/pyrit_converters.py`；真实进程验证：`tests/gates/pyrit/test_pyrit_bridge_e2e.py` | 版本基线 pyrit==1.2.1（CI pin `config/constraints.txt`）；仅桥接层可 import pyrit |
| 代理配置（领域文档、issue、分诊标签） | `agents/domain.md` | `agents/issue-tracker.md`；`agents/triage-labels.md` | AGENTS.md 的 G0 配置项 |
| 治理不降级（精简判定） | `agents/quality/governance-nondegradation-flow.md` | 策略：`agents/quality/commit_gate_policy.json` | 覆盖集合不变式；禁止以“精简”为名降级门禁 |
| 靶机目标值处理 | `agents/security/target-value-handling.md` | — | 脱敏与占位符规则，影响所有报告 |
| 授权靶标侦察与攻击 SOP | `agents/security/live-target-operations.md` | 方法细节：`skills/attack-ai-agent/references/live-engagement-playbook.md` | 判真三准则、双轨执行、不可逆变更门禁、伪影清单 |
| 提示词审计工作流（Step 0–7、四组模式、keep list、两份交付物） | `agents/prompt-audit-standard.md` | 冻结输入：`agents/prompt-audit/source-prompt-audit.md`；覆盖台账：`agents/quality/prompt-audit-coverage-ledger.md`；运行时入口：`agents/prompts/wake-words/bishen-prompt-audit.md` | 上游原文逐字节保留为输入，规范正文以本表 SSOT 为准 |
| 提示词审计目标模型判定 | `agents/prompt-audit/model-targets.md` | — | 无证据的具体模型行为降为 flag |
| 提示词审计缓存失效检查 | `agents/prompt-audit/prompt-caching.md` | — | 上游 `shared/prompt-caching.md` 的项目等价入口 |
| 需求入口与治理演进回路 | `agents/requirement-intake.md` | 分诊标签：`agents/triage-labels.md`；衔接：`agents/spec-implementation-pipeline.md`（G2/G3 确认点） | 四通道决策树（缺陷/规范落地/研究先行/直接实现）；偏差→spec-change 升级条件 |
| spec-pipeline 过程证据契约 | `agents/quality/spec-pipeline-evidence-contract.md` | 门禁配置：`agents/quality/spec_pipeline_policy.json`（`evidence_contract` 开关） | E-1~E-7 七类证据分类；MVP 证据七件套是其唯一已登记实例形态 |
| 标准化检验模板清单（提交/出证前检验口径） | `agents/quality/inspection-templates.md` | 自动化规则索引：`agents/quality/automation_rules.json`（2026-12-08 受控化）；蓝图留档：`general/` 4 份 L4 记录 | AGENTS.md §1.3 R8 与 §5 三行路由至此；GE-01 批次后 workflow 共 10 个 |
| 技能：attack-ai-agent（内容型实战技能） | `agents/skills/attack-ai-agent.md` | 用户级薄指针：`~/.workbuddy/skills/attack-ai-agent/SKILL.md`（平台发现入口，不入库） | 轨道 A/B 双轨执行、CLI 命令、攻击路径表、Converter 约束、语义变异绑定；权威层受版本控制 |
| 三分类隔离边界与晋升通道 | `agents/engineering-files-isolation.md` | — | 工作/工程/运营三类定义 + 晋升触发条件/实施步骤/验证闭环 |
| 并行会话守卫规范 | `agents/concurrent-session-guard.md` | 机器执行面：`scripts/quality/concurrent_session_guard.py`；自动触发：`.githooks/pre-commit` + `pre-push` | advisory 恒不阻断；F0 第七项并发信号仅登记不阻断 |

> **退役注记（2026-12-12）**：「研发全链路串联流水线」与「唤醒词：全跑」两条主题已 mark-deprecated 并移出本表（historical 文档不进 §4 主题映射，见 docs_registry_gate 的 REG-INDEX-MAP）。追溯走 registry 的 status/superseded_by 与归档审计日志；继任为必研、必设、必落、同清四段独立流水线，各段 SSOT 仍在本表。90 天宽限期内不归档、不删除。

## 5. 高频困惑

- **`design/skill-layer.md` 与 `research/skill-layer-enhancement-design.md` 谁是权威？**
  前者 L1 架构 SSOT（规范性正文，改动须审批凭证）；后者 L2 研究提案（E1–E11 增强点，尚未落地，
  62 条主张已登记进对齐矩阵，其中 24 条语义对齐）。二者冲突时以 `design/skill-layer.md` 为准；
  提案落地的唯一路径是 spec-pipeline + `design_guard` 审批，不是直接改设计文档。
  **注意**：研究文档 §2.3 仍写着"仓库没有 GLOSSARY.md、docs/adr"，那是提案期的历史陈述，
  与当前仓库不符（见 D-5）；以本节与本文件 §4 为准，不要据此判断仓库现状。
- **`design/*.md` 与 `design/verbatim/*.md` 内容一模一样，留两份做什么？**
  verbatim 是 G1 冻结副本，逐字节只读，供哈希门与五联对账使用；源文档变更后必须重新冻结。
  副本不可编辑，删除会使 `spec_pipeline_gate.py` 的 `FROZEN-HASH`/`BYTE-EQUAL` 失效。
- **`agents/reports/` 里哪些能改？** 一律不改。现存仅 4 份 append-only 台账
  （`commit-gate-skip`、`architecture-drift-alerts`、`spec-pipeline-audit`、`directory-remediation`），
  只增不改；其余门禁报告已出库 `.reports/`（本地生成，不入库），历史审计报告已随 2026-12-04 F2 退役。
- **新增文档放哪里？** 先查 §4：主题已有 SSOT → 改那份，不要新建；确属新主题 → 按 §3 选目录，
  并在 registry 登记 `path + role + authority + status + source_of_truth_for`，否则门禁失败。

## 6. 当前已知债务（审计登记，含 2026-12-04 决策结果）

状态列含义：**已收敛** = 本轮已处理且不需要后续动作；**已裁决** = 决策已定，不做变更；
**待排期** = 决策已定但需专门变更批次；**待定** = 仍需业务判断。

| # | 事项 | 状态 | 结论与后续 |
|---|---|---|---|
| D-1 | 574 条 `DEVIATION` 已分为 D1 14 / D2 163 / D3 397 | 已收敛 | 生成物见 `.reports/deviation-classification-report.md`（2026-12-04 F2 起本地出库）。**只有 D3 进入排期**；D2 属表述差异不改设计；D1 为已裁决的排除项。覆盖率（25.2%）不再是质量指标 |
| D-2 | `design/skill-layer.md` 5.7k 行 / 555 KB，§20 追溯矩阵 795 行内嵌 | 已裁决 | **不拆分**。它是 L1 架构 SSOT，且被三重要素锁定：冻结哈希（`spec_pipeline_policy`）、审批凭证（`design_guard`）、§20 生成区块（`design_alignment`）。拆分会同时重建三处锚点，任一漂移即门禁失败；可读性已由本文件 §4 的主题路由解决。重议条件：单文件超 10k 行，或出现多人并行编辑冲突。**（2026-12-15 退役标注：`design_alignment` 工具与其 §20 生成链路已随 PR #367 删除；冻结哈希与审批凭证两处锚点仍有效，§20 矩阵转为存量核对口径。）** |
| D-3 | `docs/design/approval/` 曾 17 MB（`approval.jsonl` 11 MB + `requests/` 6 MB） | 已收敛 | 按 ADR-006 两级保留：决策事实（`receipts/` + 日志事件本体）永久；`changes` 全量载荷超 4 KiB 压成摘要；`requests/` 保留 90 天后打包归档。已执行：`approval.jsonl` 11 MB → 18 KB，目录 17 MB → 5.7 MB，51 行事件与顺序不变。工具 `scripts/quality/approval_retention.py` |
| D-4 | strict 与非 strict 两套对齐报告并存 | 已收敛 | `reports/*-strict.*` 已 gitignore 并移出索引，仅按需生成。描述同步见 D-10 |
| D-5 | `research/skill-layer-enhancement-design.md` §2.3 声称"仓库没有 GLOSSARY.md、docs/adr"，与现状不符 | 已裁决 | **不改原文**。该文是 L2 研究输入且受 `HASH-DRIFT` 约束，改一个字节就要重生成 §20 并重取凭证；其历史陈述性质已由本文件 §5 显式标注，读者影响已消除。若将来因其他原因需改该文，§2.3 一并修正 |
| D-6 | 流水线并存 G0–G9 与 S0–S11 两套编号 | 已裁决 | **不统一**。G 是规范唯一定义，S 是同一流程的操作视图；两份文档头部已声明主从，冲突以 G 为准 |
| D-7 | 存量文档 CRLF 与治理规则"使用 LF"不符 | 已收敛 | 根因是 8 个生成器缺 `newline="\n"`，已修；14 份手工文档 + 18 份生成报告已转 LF。剩余 6 份：3 份通知（不入库）+ 3 份 alignment 报告（见 D-8） |
| D-8 | `design_alignment.py` 全部写入缺 `newline`：Windows 下重写会改动 `skill-layer.md` 的换行符，直接导致哈希漂移 | 已收敛 | 新增 `write_preserving_newline()`：按文件既有行尾写回，改写不改变字节；报告写入点显式 `newline="\n"`。回归测试 `tests/docs/test_design_alignment_newline.py`（含 AST 断言：不得存在未声明 `newline` 的 `write_text`）。既存超长行未动，按 `PY-STYLE` 记录豁免。**（2026-12-15 退役标注：`design_alignment.py` 及其回归测试已随 PR #367 删除，本裁决作为历史依据保留；换行治理结论由根 `.gitattributes`（D-9/D-12）延续。）** |
| D-9 | 仓库无 `.gitattributes`，换行约定仅靠人工遵守 | 已收敛 | 已新增根 `.gitattributes`：`*.md text eol=lf`；对 `design/verbatim/**`、`design/skill-layer.md`、`docs/research/*.md`、两份 `ci-cd-*` 评估报告、生成报告目录标 `-text`。核验：6 份哈希敏感文件 sha256 转换前后一致，`git ls-files --eol` 显示属性生效。代码文件（`tests/**`、`scripts/**`）仍为 CRLF，属独立批次，见 D-12 |
| D-10 | 两处 design 内文本与现状不一致：`alignment/README.md` 仍把 strict 报告列为常备工件；`alignment/ci-cd-examples.md` 指向已合并的重定向存根 | 已收敛（2026-12-04 F3） | 已凭真实审批凭证（`20261204124403-662afc`）完成：前者补注"按需生成"，后者改指向 `research-design-alignment.md` §8（该修复随 F2 连锁 9 与存根删除同批落地） |
| D-11 | `redirect` 存根无到期清点机制：存量存根已于 2026-12-04 F2 删除（现 0 份） | 已裁决 | 规则已写入 `agents/documentation-ssot-standards.md` §6.2：保留期 1 个发布周期或 90 天，取先到者；季度审计清点后删除。存量存根不设单独台账，避免再造一份需维护的清单 |
| D-12 | `tests/**`、`scripts/**`、`.github/CODEOWNERS` 等代码文件曾为 CRLF | 已收敛 | 已新增 `*.py`/`*.sh`/`*.js`/`CODEOWNERS` 的 `text eol=lf` 规则并 `--renormalize`：17 个文件、3157 行纯行尾变更（`git diff --ignore-cr-at-eol` 为空）。`docs/research/runs/**` 作为外部源码取证快照整体标 `-text`，避免证据字节被改写 |
| D-13 | live 后端能力相关 4 份文档属于未合并分支 `chore/live-runtime-verification` | 已裁决（2026-12-04 用户指令） | 分支按同清标准清理：树级核验 4 份独有文件 + 门禁改动（共 2154 行差异，其中 4 文件 main 缺失）后删除本地与远端分支；内容零丢失——远端标签 `backup/live-runtime-verification-20261204`（指向 9f2c080）锚定全树，恢复 = `git checkout backup/live-runtime-verification-20261204 -- <path>` 后走 ssot-standards §5 准入重新登记 |
| D-14 | docs/ 体系重构（v6.3）：删除 60 份无关文件、门禁报告出库 `.reports/`、标准模板迁根、MVP 编排退役 | 已收敛（2026-12-04 F1–F3） | 完整裁决与保留清单见 `docs/adr/adr-007-docs-lean-restructure.md`（部分取代 adr-005；编号原定 D-13/adr-006，因在先占用顺延）；删除明细见重构 PR 描述与 `.planning/documents/`（本地）；门禁零损失由 E7 矩阵复核 |
| D-15 | `design/approval/approval.jsonl` 只增不减，无归档策略 | 观察（半年评估） | I2-2 裁决：每半年评估一次切片归档方案（须保持 `after_hashes` 链可验证），本轮不动 |
| D-16 | 研究证据退役：`docs/research/runs/`（4 包 2212 文件）出工作树，历史主张的引文逐字校验冻结于 2026-12-04 | 已裁决（ADR-008） | 归档锚点：git 标签 `archive/research-runs-20261204`（整树可复活）+ 仓库外 tar.gz 备份（sha256 见 ADR-008）；退役登记 `research/runs_retired.json`；research_gate 退役模式——历史包跳过校验、**未来新运行包恢复全量五门**（机制零降级）；对齐链 767 条映射不受影响 |
| D-17 | MD-FENCE / PY-STYLE 存量债务清偿：PY-STYLE 全仓 399 文件扫描 0 违规；MD-FENCE 根因为 `design/skill-layer.md` L213 孤立裸围栏（编辑残留），经 design_guard 凭证 `20261205094808-c54241` 删一行恢复 144 平衡（72 块零伪块） | 已收敛（2026-12-05，#117/#120） | `commit_gate_policy.json` `ci_skips=[]` 恢复全仓常规执行，`ci_skip_reason` 记录口径；钩子环境守卫同步根治（`.githooks` 显式解析 `.venv`，`commit_gate` 子进程 `sys.executable`）；skip 过渡上限 `expires_at=2026-12-31/expires_to=2` 保留为防御性（N-07 单测锁定） |
冻结副本（`design/verbatim/*`；2026-12-04 F2 起 ci-cd 评估副本已随 MVP 编排退役）
受 `expected_sha256` 约束，**不得做换行符规范化**，读取方须容忍其 CRLF。


## 7. Token 与上下文经济性约定（I4，T1–T3）

前提：**不降低任何治理标准与功能实现质量**，只消除重复加载与冗余传输。

**T1 文档侧——引用不复制**：条款正文只存在于唯一 SSOT，其余文档按 ID/锚点引用导入（`D-01`/`H-01`/`§5.10` 式），
禁止复制条款正文；`CONTRACT_NOTES.md` 只登记落点不重述；registry `summary` 单行；本文件 §4 是唯一导航表——
先查表再取文，不做全目录扫描；门禁报告 `--quiet` + `.reports/` 出库，不进 git、不进对话上下文。

**T2 流程侧——增量与预算**：门禁走增量校验（`structure_gate --since <base>`、commit-gate 只校验暂存区间）；
spec 与设计文档沿用 7 段式体量控制；超长文档按 `§锚点` 分段读取（`skill-layer.md` 实测 6517 行 / 544 KB，
其 D-2 拆分债务即此项实践）；研究门禁当前不含 token 预算机器检查（`.py` 仅存于运行包快照，
是否引入列入 I2-1 季度评审候选）。

**T3 Agent 执行侧——按需加载**：后台代理执行研究/批量读取，主上下文只收结论；gate-report 只读结论区
（终判/依据/阻断清单）；大目录操作前先 `new_path.py --file` 预检。T3 作为标准条款暂不新增机器门禁，
纳入 I2-1 季度评审观察项。

## 8. 规划产物隔离约定（I6）

1. **规划稿不碰正式文档**：方案、计划、评审稿、对比分析等规划类产物一律先落 `.planning/documents/`
   （本地、跨 IDE 通用、gitignore）；规划阶段**禁止直接修改 `docs/**`、策略 JSON 与根契约**。
2. **确认即转正**：用户确认后按 D6 对应通道准入（登记/审批/研究门），原规划稿不迁入正式体系；
   确需留档的历史方案作为 L4 显式登记后迁入。
3. **机器边界**：`.gitignore` 含 `.planning/` 与 `.reports/`；登记门与结构门天然不校验该目录
   ——隔离由约定 + gitignore 双重保证。AGENTS.md「Planning artifacts isolation (cross-IDE)」为根契约层同源条款。
