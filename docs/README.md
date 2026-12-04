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
| `docs/specs/` | L2-P | 流水线 G2 产出的 7 段式 spec | 规范正文（只能引用） |
| `docs/agents/` | L1 | 工程治理规范：分支、目录、提交、流水线、研究对齐 | 架构设计正文 |
| `docs/agents/quality/` | L1/L3 | 门禁策略 JSON、覆盖台账、校验清单 | 一次性报告的最终归档 |
| `docs/agents/prompts/` | L2-P | 可复用提示词（主控 / 模块 / 代码约束 / 同步清理） | 规范正文 |
| `docs/agents/reports/` | L3 | 门禁与审计的机读报告、历史审计报告 | 规范、任务书 |
| `docs/research/` | L2 | 研究成果与运行包证据 | 规范、实施指令 |
| `docs/general/` | L4 | 进行中的任务书、风险台账、验证报告、未定稿笔记 | 长期有效的规范；定稿后必须迁出并登记 |

> `docs/general/` 是**入口暂存区**而非永久归宿：定稿即迁入 `design/`（走审批）或 `agents/`，
> 或标记 `historical`。同一主题在 `general/` 停留不得超过 2 个迭代。

## 4. 主题 → 唯一权威文档

| 主题 | 唯一 SSOT | 派生 / 输入 / 历史 | 说明 |
|---|---|---|---|
| 架构设计（Skill 层、四层边界、Trace、判定 DSL） | `design/skill-layer.md` | 输入：`research/*-findings.md`、`research/skill-layer-enhancement-design.md`；派生：`design/alignment/reports/**`、`skill-layer.md` §20 托管区块 | §20 是生成区块，禁止手改；研究主张经 `registry.json` 映射 |
| MVP 生成规范（D/F/M/BC/B 条款） | `mvp-generation-prompt-template.md`（仓库根，2026-12-04 F1 迁根） | 冻结：`design/verbatim/` 同名副本；台账：`agents/quality/mvp-template-coverage-ledger.md` | 条款变更须走独立 spec-change 并重冻结 |
| MVP 执行编排（T01–T16、五联对账） | `design/mvp-development-instruction-set.md` | spec：`specs/…-spec.md`；工单：`agents/quality/mvp-development/tickets.md`；台账：`…/coverage-ledger.md` | 编排文档按引用导入规范，不复制条款正文 |
| 文档 → 代码落地流水线（G0–G9） | `agents/spec-implementation-pipeline.md` | 运行手册：`agents/quality/spec-pipeline-implementation-manual.md`；提示词：`agents/prompts/spec-pipeline-master.md` 等；校验：`…-verification-checklist.md`；门禁配置：`agents/quality/spec_pipeline_policy.json` | 运行手册是同一流水线的操作视图，编号 S0–S11，不得与 G 编号并用 |
| 研究 → 设计对齐与变更分流 | `agents/research-design-alignment.md` | 规则：`design/alignment/validation-rules.md`；配置：`design/alignment/{routing_rules,policy,owners}.json`；变更分类报告：`design/alignment/reports/change-classification.*` | 原 `research-design-sync-workflow.md` 已并入本文 §8 |
| 研究治理门（G1–G5） | `.workbuddy/skills/research/SKILL.md` | 报告：`research/reports/gate-report.*`；运行包：`research/runs/**` | 门禁由脚本实现，文档只解释 |
| 设计文档治理（SSOT、审批、告警闭环） | `agents/architecture-document-governance.md` | 校验标准：`agents/quality/architecture-validation-standards.md`；CI：`agents/quality/architecture-ci-cd.md`；契约：`agents/quality/architecture_contracts.json` | 审批系统说明见 `design/approval/README.md` |
| 目录结构与命名 | `agents/directory-structure-standards.md` | 规则实现：`agents/structure-validation-rules.md`；阈值：`agents/quality/directory_policy.json` | 策略 JSON 优先于散文 |
| 提交门禁 | `agents/quality/commit-gate.md` | 策略：`commit_gate_policy.json`；推广：`commit-gate-rollout.md`；报告：`agents/reports/commit-gate-report.*` | 报告是生成物 |
| 分支隔离 | `agents/branching/branch-management.md` | 规则矩阵：`branch-guard-rules.md`；策略：`branch_policy.json` | |
| CI/CD 现状 | `agents/quality/architecture-ci-cd.md` | 评估快照：`agents/quality/ci-cd-governance-assessment-20261203-frozen.md`（冻结源）；优化记录：`…/cicd-optimization-report.md`；历史基线：`agents/reports/ci-cd-audit-20261203.md` | 现行配置以工作流文件 + 策略 JSON 为准，文档只解释 |
| 术语 | `GLOSSARY.md`（根） | 参考实现的术语规范不在本仓库 | |
| 落地映射与偏差 | `CONTRACT_NOTES.md`（根） | 台账：`agents/quality/mvp-development/coverage-ledger.md` | 只登记落点，不重述条款 |
| 文档体系维护（登记、状态、准入） | `agents/documentation-ssot-standards.md` | 机器登记：`agents/quality/docs_registry.json`；门禁：`scripts/quality/docs_registry_gate.py` | 未登记即无效；冲突裁决见 §2 |
| 代理入口与项目说明 | `AGENTS.md` | 项目说明：`README.md`；术语：`GLOSSARY.md`；落地映射：`CONTRACT_NOTES.md` | 根契约 L0：只给入口，不重述细则 |
| 代理配置（领域文档、issue、分诊标签） | `agents/domain.md` | `agents/issue-tracker.md`；`agents/triage-labels.md` | AGENTS.md 的 G0 配置项 |
| 治理不降级（精简判定） | `agents/quality/governance-nondegradation-flow.md` | 策略：`agents/quality/commit_gate_policy.json` | 覆盖集合不变式；禁止以“精简”为名降级门禁 |
| 靶机目标值处理 | `agents/security/target-value-handling.md` | — | 脱敏与占位符规则，影响所有报告 |
| 提示词审计工作流（Step 0–7、四组模式、keep list、两份交付物） | `agents/prompt-audit-standard.md` | 冻结输入：`agents/prompt-audit/source-prompt-audit.md`；覆盖台账：`agents/quality/prompt-audit-coverage-ledger.md`；运行时入口：`.workbuddy/skills/prompt-audit/SKILL.md` | 上游原文逐字节保留为输入，规范正文以本表 SSOT 为准 |
| 提示词审计目标模型判定 | `agents/prompt-audit/model-targets.md` | — | 无证据的具体模型行为降为 flag |
| 提示词审计缓存失效检查 | `agents/prompt-audit/prompt-caching.md` | — | 上游 `shared/prompt-caching.md` 的项目等价入口 |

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
- **`agents/quality/…-frozen.md` 与 `agents/reports/…md` 内容相同？**
  同上：`cicd-governance-assessment` 的冻结副本是 spec-pipeline 的输入，报告目录存的是源。
- **`agents/reports/` 里哪些能改？** 一律不改。`commit-gate-report`、`structure-report`、
  `directory-health-report` 等由门禁重写；`ci-cd-audit-20261203.md` 等为冻结历史证据，
  被其他文档按行号引用，改动会破坏证据链。
- **新增文档放哪里？** 先查 §4：主题已有 SSOT → 改那份，不要新建；确属新主题 → 按 §3 选目录，
  并在 registry 登记 `path + role + authority + status + source_of_truth_for`，否则门禁失败。

## 6. 当前已知债务（审计登记，含 2026-12-04 决策结果）

状态列含义：**已收敛** = 本轮已处理且不需要后续动作；**已裁决** = 决策已定，不做变更；
**待排期** = 决策已定但需专门变更批次；**待定** = 仍需业务判断。

| # | 事项 | 状态 | 结论与后续 |
|---|---|---|---|
| D-1 | 574 条 `DEVIATION` 已分为 D1 14 / D2 163 / D3 397 | 已收敛 | 生成物见 `agents/reports/deviation-classification-report.md`。**只有 D3 进入排期**；D2 属表述差异不改设计；D1 为已裁决的排除项。覆盖率（25.2%）不再是质量指标 |
| D-2 | `design/skill-layer.md` 5.7k 行 / 555 KB，§20 追溯矩阵 795 行内嵌 | 已裁决 | **不拆分**。它是 L1 架构 SSOT，且被三重要素锁定：冻结哈希（`spec_pipeline_policy`）、审批凭证（`design_guard`）、§20 生成区块（`design_alignment`）。拆分会同时重建三处锚点，任一漂移即门禁失败；可读性已由本文件 §4 的主题路由解决。重议条件：单文件超 10k 行，或出现多人并行编辑冲突 |
| D-3 | `docs/design/approval/` 曾 17 MB（`approval.jsonl` 11 MB + `requests/` 6 MB） | 已收敛 | 按 ADR-006 两级保留：决策事实（`receipts/` + 日志事件本体）永久；`changes` 全量载荷超 4 KiB 压成摘要；`requests/` 保留 90 天后打包归档。已执行：`approval.jsonl` 11 MB → 18 KB，目录 17 MB → 5.7 MB，51 行事件与顺序不变。工具 `scripts/quality/approval_retention.py` |
| D-4 | strict 与非 strict 两套对齐报告并存 | 已收敛 | `reports/*-strict.*` 已 gitignore 并移出索引，仅按需生成。描述同步见 D-10 |
| D-5 | `research/skill-layer-enhancement-design.md` §2.3 声称"仓库没有 GLOSSARY.md、docs/adr"，与现状不符 | 已裁决 | **不改原文**。该文是 L2 研究输入且受 `HASH-DRIFT` 约束，改一个字节就要重生成 §20 并重取凭证；其历史陈述性质已由本文件 §5 显式标注，读者影响已消除。若将来因其他原因需改该文，§2.3 一并修正 |
| D-6 | 流水线并存 G0–G9 与 S0–S11 两套编号 | 已裁决 | **不统一**。G 是规范唯一定义，S 是同一流程的操作视图；两份文档头部已声明主从，冲突以 G 为准 |
| D-7 | 存量文档 CRLF 与治理规则"使用 LF"不符 | 已收敛 | 根因是 8 个生成器缺 `newline="\n"`，已修；14 份手工文档 + 18 份生成报告已转 LF。剩余 6 份：3 份通知（不入库）+ 3 份 alignment 报告（见 D-8） |
| D-8 | `design_alignment.py` 全部写入缺 `newline`：Windows 下重写会改动 `skill-layer.md` 的换行符，直接导致哈希漂移 | 已收敛 | 新增 `write_preserving_newline()`：按文件既有行尾写回，改写不改变字节；报告写入点显式 `newline="\n"`。回归测试 `tests/docs/test_design_alignment_newline.py`（含 AST 断言：不得存在未声明 `newline` 的 `write_text`）。既存超长行未动，按 `PY-STYLE` 记录豁免 |
| D-9 | 仓库无 `.gitattributes`，换行约定仅靠人工遵守 | 已收敛 | 已新增根 `.gitattributes`：`*.md text eol=lf`；对 `design/verbatim/**`、`design/skill-layer.md`、`docs/research/*.md`、两份 `ci-cd-*` 评估报告、生成报告目录标 `-text`。核验：6 份哈希敏感文件 sha256 转换前后一致，`git ls-files --eol` 显示属性生效。代码文件（`tests/**`、`scripts/**`）仍为 CRLF，属独立批次，见 D-12 |
| D-10 | 两处 design 内文本与现状不一致：`alignment/README.md` 仍把 strict 报告列为常备工件；`alignment/ci-cd-examples.md` 指向已合并的重定向存根 | 待审批 | 方案已定：前者补注"按需生成"，后者改指向 `research-design-alignment.md` §8。两文件均在 `design_guard` 范围内，须真实审批凭证；**禁止自授凭证**，故留待人工批准 |
| D-11 | `redirect` 存根无到期清点机制：当前 1 份（`agents/research-design-sync-workflow.md`） | 已裁决 | 规则已写入 `agents/documentation-ssot-standards.md` §6.2：保留期 1 个发布周期或 90 天，取先到者；季度审计清点后删除。存量存根不设单独台账，避免再造一份需维护的清单 |
| D-12 | `tests/**`、`scripts/**`、`.github/CODEOWNERS` 等代码文件曾为 CRLF | 已收敛 | 已新增 `*.py`/`*.sh`/`*.js`/`CODEOWNERS` 的 `text eol=lf` 规则并 `--renormalize`：17 个文件、3157 行纯行尾变更（`git diff --ignore-cr-at-eol` 为空）。`docs/research/runs/**` 作为外部源码取证快照整体标 `-text`，避免证据字节被改写 |
| D-13 | live 后端能力相关 4 份文档属于未合并分支 `chore/live-runtime-verification` | 待定 | 本轮 SSOT PR 已将其移出（不夹带其他会话在途成果），对应登记表条目与索引行同步删除。待该分支合并后重新登记 `docs/general/live-backend/**` 并回填 §4 主题行 |
两处冻结副本（`design/verbatim/*` 与 `agents/quality/ci-cd-governance-assessment-20261203-frozen.md`）
受 `expected_sha256` 约束，**不得做换行符规范化**，读取方须容忍其 CRLF。

