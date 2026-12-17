# AGENTS.md
> 文档类型：仓库级多代理协作契约（repository-level, cross-IDE）｜生效范围：本仓库全部会话、全部 IDE 与模型平台
> 版本标识：v3.5 ｜ 结构基线：2026-12-15（治理四项偏差修正批次）｜ 最后审核：2026-12-15
> 定期校准：每季度首周执行 `docs/agents/agents-md-change-control.md` §2 验收清单全项复核并登记结果；外置文档发生结构性变更时即时复核指针。标识保护声明：受保护字面值的权威清单与基线计数外置于 `docs/agents/agents-md-change-control.md`；本文件任何变更前必须先载入该文档并执行其验收清单。渐进式披露声明：本文件为 L0 判定核心（§2–§4）+ L1 路由索引（§1.3、§5）+ L2 指针区（§6）；细则与附录按场景路由外置。2026-12-05 重构决策：`docs/adr/adr-009-agents-md-progressive-disclosure.md`。
## 目录
1. [总则](#1-总则)：术语表精简版 + 场景路由表
2. [Interaction protocol (mandatory for every session)](#2-interaction-protocol-mandatory-for-every-session)
3. [Wake-word registry (cross-IDE)](#3-wake-word-registry-cross-ide)
4. [Planning artifacts isolation (cross-IDE)](#4-planning-artifacts-isolation-cross-ide)
5. [Agent skills](#5-agent-skills)：能力域索引
6. [外置文档指针区](#6-外置文档指针区)
> 体例说明：§2–§4 章节标题保留英文原文作为跨 IDE 稳定锚点；正文与决策以中文为准。
## 1. 总则
### 1.1 目的与效力
本文档定义本仓库会话级行为契约、唤醒词流水线入口与产物治理边界；规则优先于助手默认行为，跨 IDE 与模型平台持续生效。多代理协作细则、使用示例、本文件变更验收与标识保护清单等低频内容经 §6 指针区外置、按需加载；本文件仅保留每轮判定所需最小集合。根目录配套约定：`README.md`（项目说明）、`GLOSSARY.md`（术语 SSOT）、`CONTRACT_NOTES.md`（落地映射与偏差）。
### 1.2 术语表（精简版）
| 术语 | 定义 |
| --- | --- |
| 优化提示词 | 指令型输入经完整意图解析后产出、等待 `确认` 的交付物；其本身不含原任务执行结果 |
| 唤醒词 | 命中即直接触发对应流水线的固定指令词（主词双字，别名与全文见 §3）；共八个 |
| SSOT | Single Source of Truth，唯一权威来源；同一主题只允许一个权威文档 |
| 工作产物 | 价值随会话或决策耗尽的过程性文件，仅存于 `.planning/` |
| 工程产物 | 需要长期维护、版本控制与门禁校验的规范性文件或交付物，存于受控位置并注册 |
| 运营数据 | 靶机实测证据与运行记录（`evidence/**`、`engagements/**`、`*.local.yaml`），按既有契约管理，不属工作/工程产物二分 |
| 门禁 | 提交前或 CI 中执行的自动校验，失败即阻断流程 |
| 内嵌确认点 | 流水线内部必须由人工确认的节点；入口 `确认` 不预豁免 |
> 外置术语：`交接凭证` — 流水线阶段之间传递的、可核验的产物引用，定义见 `docs/agents/full-chain-pipeline.md`。
### 1.3 场景路由表
| # | 场景 / 任务类型 | 判定动作 | 落点 |
| --- | --- | --- | --- |
| R1 | 任意输入的协议判定（润色 / 豁免 / 确认） | 每轮先执行，零延迟 | §2（内联） |
| R2 | 唤醒词及别名命中 | 字面命中即取全文执行 | §3（内联）→ 唤醒词全文 |
| R3 | 文件 / 文档新增、修改、移动 | 先三项测试分类，再入治理通道 | §4（内联）→ `docs/agents/planning-artifacts-policy.md` |
| R4 | 能力域操作（issue / 分支 / 门禁 / SSOT / 退役 / 环境等） | 按域查索引 | §5（内联）→ 各权威文档 |
| R5 | 多代理协作（职责 / 输入输出 / 流程 / 异常 / 验证） | 协作开始时加载 | `docs/agents/multi-agent-contract.md` |
| R6 | 行为对齐（判定示例参照） | 交付前按需加载 | `docs/agents/interaction-protocol-examples.md` |
| R7 | 变更本契约文档 | 变更前必载，逐项验收 | `docs/agents/agents-md-change-control.md` |
| R8 | 攻击线检验（A1 技能准入 / A3 成功率度量 / A4 归证完整性） | 出证或提交前加载对应模板 | `docs/agents/quality/inspection-templates.md` |
| R9 | 针对问题的解决方案输出（修复 / 缺陷 / 偏差 / 故障排查） | 按闭环四段结构组织交付；`必解` 命中即取全文直接执行 | `docs/agents/closed-loop-problem-solving.md`（内联）→ 可复制正文 + 校验器 |
| R10 | 文档退役处置（废弃 / 归档 / 清理） | `必退` 命中即取全文直接执行；一切处置经人工确认计划，零自动删除 | `docs/agents/document-retirement-policy.md`（内联）→ 策略 JSON + 执行器 |
> 路由规则：R1/R2 为每轮必经；R3–R9 按需加载；任何落点 ≤ 2 跳可达，指针失效视为门禁失败。
## 2. Interaction protocol (mandatory for every session)

以下规则适用于本仓库每一次会话，优先于默认助手行为；同时镜像到用户级长期记忆，跨 IDE 与模型平台持续有效。

### 2.1 Default path — prompt polishing / optimization

**触发条件**：收到**指令型命令**且不匹配 §2.2 任一豁免。

**必须动作**：最终输出为**优化后的提示词**；原任务不执行。按行业通用提示词工程最佳实践，满足以下全部要求：

- **Full intent parsing (100%)**：完整识别原始输入的核心目标、隐含需求与约束边界，信息零遗漏保留。
- **Task decomposition**：按可独立执行的粒度拆分复杂任务，显式说明每个子任务的依赖与执行顺序，形成完整清晰的执行链。
- **Implementation path and standards**：补充具体实施路径、可执行标准与技术要求，为每一步定义操作规范与质量验收标准。
- **Verification and alignment**：补充多维度事后验证规则、可量化验收标准与结果对齐机制，说明比对输出与预期的具体方法。
- **Ambiguity elimination**：消除歧义表述、需求遗漏、执行漂移与模糊边界；优化后的指令不得留下模糊表达或多种解释空间。
- **Self-sufficiency**：优化后的提示词必须明确、完整、可执行，使接收方无需补充任何信息即可准确理解意图并立即开展工作。

**禁止动作**：在用户确认前执行原任务；以摘要或 diff 替代完整优化提示词。

**验证方式**：输出中不含原任务执行结果；上述六项要求逐项可核。

### 2.2 Exemptions — execute directly, no prompt polishing

**触发条件**：输入满足以下任一条件。

**必须动作**：直接执行，不进入提示词优化流程。

- 以 `/` 开头（斜杠或技能指令，如 `/spec-pipeline`）：完全跳过优化流程，直接执行对应任务。
- 包含疑问符号（`?` 或 `？`）：直接给出完整回答，不进行提示词优化。
- 合并、提交、推送及全部唤醒词指令（如 `同清`、`必落`）：直接执行对应操作，不进行提示词优化；判定口径为 git 操作语义与唤醒词字面命中，自然语言中的同形动词（如「提交一份报告」）不豁免。
- 明确确认，例如 `确认`：直接执行最近一次输出的优化提示词；确认本身永不润色。

**验证方式**：豁免场景下不输出优化提示词，直接进入执行结果交付。

### 2.3 Confirmation-driven execution

**触发条件**：存在已输出的优化提示词，且收到 `确认`。

**必须动作**：

- 优化后的提示词仅为交付物；底层任务**仅在**用户回复 `确认` 后执行。
- 收到 `确认` 后，完整执行最近一次输出的优化提示词：遵守其任务拆分、实施标准、验证规则与可量化验收要求；不再润色、不复述、不追加提问。
- 若确认消息附带新增或修改要求，将该部分视为新的指令型输入：先润色并输出修订提示词，等待下一次 `确认` 后再执行。修订提示词必须包含原任务全量内容与变更部分；下一次 `确认` 前，原提示词与变更部分均不执行。
- 若 `确认` 前没有优化提示词，先请用户指明目标提示词再执行。

**禁止动作**：以确认消息本身为对象进行润色；在要求变更后直接执行未修订的旧提示词。

### 2.4 Persistence and precedence

**必须动作**：

- 这些规则在每次后续会话自动生效。
- 同时存储于本文件（项目级，经 `AGENTS.md` 约定跨 IDE）、跨 IDE 副本 `docs/agents/prompts/wake-words/prompt-polishing-protocol.md` 与用户级长期记忆（跨项目）三份载体。
- 对这些规则的任何变更必须同时应用到全部副本。

**验证方式**：变更前后逐处核对三份载体（本文件、跨 IDE 副本、用户级长期记忆）内容一致；口径：本文件与跨 IDE 副本逐字一致，用户级长期记忆语义等价（以 §2.1–§2.4 四个小节标题为核对锚点）。

---
## 3. Wake-word registry (cross-IDE)
八个双字唤醒词共用同一语法：`必研`（研究门禁 G1–G5）、`必设`（研究→设计对齐 S0–S7 + design_guard）、`必落`（spec-pipeline G0–G9；别名 `规范落地` / `/规范落地` / `/spec-pipeline`）、`同清`（repo sync-clean；别名 `仓库同清` / `仓库同步清理` / `repo-sync-clean`）、`必审`（prompt audit Steps 0–7；别名 `提示词审计` / `/prompt-audit` / `prompt audit`）、`必治`（deviation→governance loop）、`必解`（problem-solving closed loop：方案→实施→验证对齐→闭环确认 + G0–G7 校验）、`必退`（document retirement S0–S6：候选核验→类型归类→处置计划→dry-run→落盘→配套动作→验证闭环；别名 `/必退` / `文档退役`）。命中唤醒词即直接执行流水线；疑问句与 `/` 指令见 §2 豁免条款。
- 可复制完整提示词（自包含、与 IDE/模型无关）：`docs/agents/prompts/{wake-words/biyan-research-pipeline,wake-words/bishe-design-pipeline,wake-words/biluo-spec-pipeline,wake-words/bishen-prompt-audit,wake-words/bizhi-governance-loop,repo-sync-clean}.md`。路径展开说明：花括号组按 bash 展开读取；`repo-sync-clean.md` 位于 `docs/agents/prompts/` 根目录，该组中五份位于 `docs/agents/prompts/wake-words/`。
- `必解` 独立入口（不并入既有花括号字面值）：可复制全文 `docs/agents/prompts/wake-words/bixie-closed-loop.md`；规范 `docs/agents/closed-loop-problem-solving.md`；覆盖台账 `docs/agents/closed-loop-coverage-ledger.md`；校验器 `scripts/quality/closed_loop_gate.py`。
- `必退` 独立入口（不并入既有花括号字面值）：可复制全文 `docs/agents/prompts/wake-words/bitui-retirement-pipeline.md`；规范 `docs/agents/document-retirement-policy.md`；数值权威 `docs/agents/quality/document_retirement_policy.json`；覆盖台账 `docs/agents/retirement-coverage-ledger.md`；执行器 `scripts/quality/document_retirement.py`。
- 历史编排定义（已退役）：`docs/agents/full-chain-pipeline.md`（F0–F7、C1–C3、HF-01–HF-06，registry status=historical，仅作历史回放依据）。
- 调用规范：①命中即取对应全文，从第一步机械执行，不重新推导流程；②遇到所属流水线声明的内嵌确认点时暂停并等待人工确认，入口 `确认` 不构成豁免——已知映射：`必落` → G2 seam、G3 ticket graph，`必设` → design_guard approve，其余流水线以其全文声明为准；③跨 IDE 使用时以完整提示词全文为准，不依赖 `.workbuddy/` 薄封装。
## 4. Planning artifacts isolation (cross-IDE)
三类产物互斥，**禁止混用**：**工作产物**（过程性文件 — working papers、中间产物、非受控文件）价值随会话或决策耗尽，仅存于 `.planning/`（gitignored、永不提交、永不注册）；**工程产物**（规范性文档、受控文档、交付物）权威、版本化、经门禁校验，仅存于受控位置（`docs/**`、policy JSON、根契约）并在 `docs_registry.json` 注册；**运营数据**（靶机实测证据与运行记录 — `evidence/**`、`engagements/**`、`*.local.yaml`）按既有契约管理，不属工作/工程产物二分体系。
**分类测试 — 按顺序执行，三项必须全部一致**：1. **Destination**：是否晋升进入 SSOT / 受控体系？是 = engineering；否 = working。2. **Lifecycle**：交付后是否需要长期维护 + 版本控制 + 门禁执行？是 = engineering；否 = working。3. **Location**：`docs/**` 且有注册条目 = engineering；`.planning/**` 且被 gitignore = working。
**冲突规则**：三项不一致时，以 destination + lifecycle 覆盖 location；在文件头标记 `> STATUS: migration pending`，并通过对应治理通道闭环。分类仅由三项测试决定，**绝不依据文件名、后缀或类别标签**。
**硬禁令**：处于规划阶段时，**禁止直接修改 `docs/**`、policy JSON 或根契约** — 未确认的计划不得污染 SSOT；禁止将工作产物放入受控位置（SSOT 污染）；禁止任何工程产物存在于 `.planning/`。
**晋升通道**：工作产物晋升为工程产物须满足以下触发条件之一：①被 ≥2 份工程文档引用；②维护期 >30 天；③用户显式要求。晋升实施六步：晋升申请（含目标路径与注册字段）→ 三项测试重分类须得 engineering → 合规审查（SEC-SECRETS/靶机脱敏/内容核对）→ 迁移写入受控位置并同提交注册 `docs_registry.json` 与 `docs/README.md` §4 → `.planning` 源文件同提交删除 → 验证（docs_registry 门 PASS、无重复 SSOT、gitignore 差集为空）。细则：`docs/agents/engineering-files-isolation.md`；Tier 三档处置、7 类工作产物、治理通道细节：`docs/agents/planning-artifacts-policy.md`；权威本地命名约定：`.planning/README.md`。
## 5. Agent skills
能力域索引：详细条款以所链接权威文档为准，索引本身不替代权威文档；每行给出「权威文档与关键规则 | 禁止动作」。未列入本表的 L1 权威文档，以 `docs/README.md` §4 主题映射为兜底路由（指针失效视为门禁失败）。
| 能力域 | 权威文档与关键规则 | 禁止动作 |
| Issue tracker | `docs/agents/issue-tracker.md`；Issues 与 specs 以 GitHub issues 形式存在于 `hmbphxkw76-byte/RedTeam-AI`，通过 `gh` CLI 管理 | 脱离 `gh` CLI 另建跟踪渠道 |
| Triage labels | `docs/agents/triage-labels.md`；五个 canonical triage roles 与 canonical label names 1:1 映射 | 自定义标签替代 canonical 名称 |
| Domain docs | `docs/agents/domain.md`；单上下文入口：仓库根目录 `GLOSSARY.md` 与 `docs/adr/` | 无显式禁止动作 |
| Coding standards | `docs/agents/coding-standards.md`（叙述权威）；数值权威：`docs/agents/quality/commit_gate_policy.json`、`.editorconfig`、`docs/agents/quality/architecture_contracts.json`（机器判定以数值文件为准，阈值调整须经 PR 审核） | 未经 PR 审核修改数值阈值；绕过门禁判定 |
| Testing standards | `docs/agents/testing-standards.md`（分层九包、命名、覆盖判据、G8 默认四段式协议）；数值权威：`docs/agents/quality/commit_gate_policy.json`（UNIT-TESTS 触发范围） | 跳过失败用例；在未经 G2 核准的接缝上放置测试 |
| Branch isolation | `docs/agents/branching/branch-management.md`；规则目录与验证矩阵：`docs/agents/branching/branch-guard-rules.md` | 直接向受保护分支提交 |
| Commit gate | `docs/agents/quality/commit-gate.md`（左移预提交检查）；本地配置与团队铺开：`docs/agents/quality/commit-gate-rollout.md` | 未经 `skip.allowed_rules` 授权与理由登记的跳过；使用 `--no-verify` |
| Governance nondegradation | `docs/agents/quality/governance-nondegradation-flow.md`（门禁覆盖集合不变式；禁止以「精简」为名降级门禁） | 未评估覆盖集合影响即删减门禁或策略 JSON |
| Document retirement | `docs/agents/document-retirement-policy.md`（退役标准、三档处置、月度扫描、append-only 审计日志）；机器可读策略：`docs/agents/quality/document_retirement_policy.json`；执行器 `scripts/quality/document_retirement.py` — `scan` 只读，每次处置均需人工确认计划（`apply --plan ... --apply`），零自动删除；审计完整性以 `LEGACY-DOC-RETIREMENT` 接入 commit gate；唤醒词 `必退`（亦为 `/必退`、`文档退役`）经 `docs/agents/prompts/wake-words/bitui-retirement-pipeline.md` 触发 S0–S6 全流程 | 自动删除；绕过人工确认计划 |
| Spec implementation pipeline | `docs/agents/spec-implementation-pipeline.md`（G0–G9）；操作视图 `docs/agents/quality/spec-pipeline-implementation-manual.md`（S0–S11）；唤醒词 `规范落地`（亦为 `/规范落地`、`/spec-pipeline`）经 `docs/agents/prompts/wake-words/biluo-spec-pipeline.md` 触发；对齐门禁在 CI 中通过 `.github/workflows/governance-reports.yml`（GE-01）运行 | S 编号覆盖 G 编号定义 |
| Full-chain orchestration | `docs/agents/full-chain-pipeline.md`（端到端编排流水线、三张交接凭证、硬失败规则与流转卡）；入口唤醒词见 §3 | 凭证缺失启动下一阶段；编排层新增门禁 |
| Prompt audit | `docs/agents/prompt-audit-standard.md`（Steps 0–7、四组模式、keep list、两份交付物）；唤醒词 `提示词审计`（亦为 `/prompt-audit`、`prompt audit`）经 `docs/agents/prompts/wake-words/bishen-prompt-audit.md` 触发；审计始终产出报告与建议 diff，未经明示同意绝不应用编辑；上游源逐字保留于 `docs/agents/prompt-audit/source-prompt-audit.md` | 未经明示同意应用编辑 |
| Requirement intake | `docs/agents/requirement-intake.md`；新需求经四通道决策树进入治理链，带偏差→治理变更反馈环 | 绕过分流直接改 `docs/**` |
| Research & design alignment | `docs/agents/research-design-alignment.md`（研究治理门、研究→设计变更分流、`design_guard` 审批）；研究文档为 L2 输入永不作为规范；入口唤醒词见 §3 | 架构类变更未经审批凭证写入设计文档 |
| Spec evidence contract | `docs/agents/quality/spec-pipeline-evidence-contract.md`；机器校验的过程证据（类 E-1~E-7，门禁规则 `EVID-CONTRACT`）；新实例注册脚手架 `scripts/scaffold/new_spec_instance.py` | 无显式禁止动作 |
| Skill architecture template | `skills/templates/skill-architecture-prompt.md`（冻结核心模板、声明式变体注册表、显式选择输入、证据来源均为强制项）；一致性由 `scripts/quality/skill-alignment/skill_alignment_gate.py` 校验，接入 commit gate（`LEGACY-SKILL-ALIGNMENT`）与 `.github/workflows/skill-alignment-gate.yml` | 未由模板生成技能包 |
| Python environment | 任何安装或项目命令之前，必须在**本仓库根目录** `python -m venv .venv` 并激活（Windows PowerShell `.\.venv\Scripts\Activate.ps1`；macOS / Linux `source .venv/bin/activate`），随后 `python -m pip install -e ".[test]"`（`pyrit>=1.2.1` 已并入 default dependencies，2026-12-17 D4 清理移除冗余 `[pyrit]` extra，旧 extra 安装命令作废）；离线 demo 与单元测试不需要 PyRIT，缺失时 `auto` 后端降级为 `fake` 并发出警告；权威职责定义：`docs/agents/multi-agent-contract.md` §1 环境守卫 | 将项目依赖安装到全局或系统 Python；在仓库外建环境 |
| Architecture document governance | `docs/agents/architecture-document-governance.md`（SSOT、版本控制、权限、审批与漂移闭环）；校验规则 `docs/agents/quality/architecture-validation-standards.md`；CI/CD 配置 `docs/agents/quality/architecture-ci-cd.md`；机器可读契约 `docs/agents/quality/architecture_contracts.json`；门禁 `scripts/quality/architecture_consistency_gate.py` | 无显式禁止动作 |
| Documentation SSOT | 入口、权威等级（L0–L4）与 topic→SSOT map：`docs/README.md`；维护规则 `docs/agents/documentation-ssot-standards.md`；机器可读注册表 `docs/agents/quality/docs_registry.json`；门禁 `scripts/quality/docs_registry_gate.py`（`LEGACY-DOCS-REGISTRY`）。创建文档前检查 `docs/README.md` §4：主题已有 SSOT 时**更新该文档**，禁止新增平行版本；每个新建或变更的文档必须在同一次提交中注册（`path`/`role`/`authority`/`status`/`source_of_truth_for`）；研究文档是输入（L2），永不作为规范 | 主题已有 SSOT 时新建平行文档 |
| Directory structure governance | 创建、移动或重命名任何文件或目录前，运行 `python scripts/scaffold/new_path.py --file|--dir|--move|--rename <path>`（仅预检；加 `--apply` 才写入）；标准 `docs/agents/directory-structure-standards.md`；可执行规则 `docs/agents/structure-validation-rules.md`；机器可读阈值与归属映射 `docs/agents/quality/directory_policy.json`；同一规则运行于 `.githooks/pre-commit`、CI job `directory-structure / verify` 与周期健康扫描 `scripts/quality/directory/health_gate.py` | 未经预检新建、移动或重命名路径 |
| Security target handling | `docs/agents/security/target-value-handling.md`（靶机实测值脱敏与占位符规则，约束全部报告与证据） | 明文写入未脱敏实测值 |
| 攻击技能准入 | `docs/agents/quality/inspection-templates.md` TPL-A1（架构模板四强制、manifest 五阶段、standards+atlas 必填、载荷冻结哈希、executable/capability-doc 分层）；门禁：`LEGACY-SKILL-ALIGNMENT` + `LEGACY-ASSET-MANIFEST` | 未由模板生成技能包；变体改变步骤判定语义 |
| 攻击效果度量 | `docs/agents/quality/inspection-templates.md` TPL-A3（verdict 五级语义、judge 单向降级、复现性三跑一致、live 三重门、DI-4 离线口径）；门禁：`SCENARIOS-PATH-GUARD` + `arsenal verify --cleanup` | 无标记推测判定；人工改判 verdict |
| 归证完整性 | `docs/agents/quality/inspection-templates.md` TPL-A4（七件套齐全、replay 逐字节、preflight 三不边界、sha256 封存、清理闭环）；门禁：preflight + 封存 verify + cleanup 残留阻断 | 手工修改证据文件；残留未清出报告 |
| Problem-solving closed loop | `docs/agents/closed-loop-problem-solving.md`（常设规则、正文 SHA 锚定、G0–G7 对齐验证流程）；可复制全文 `docs/agents/prompts/wake-words/bixie-closed-loop.md`；覆盖台账 `docs/agents/closed-loop-coverage-ledger.md`；流水线内校验器 `scripts/quality/closed_loop_gate.py`（退出码 1 不得交付为闭环成立） | 以摘要或 diff 替代四段闭环；D2 场景宣布整体完成；正文哈希漂移未走变更控制 |
| Attack skill (attack-ai-agent) | `docs/agents/skills/attack-ai-agent.md`（内容型实战技能：轨道 A/B 双轨执行、CLI 命令、攻击路径表、Converter 约束、语义变异绑定）；权威层受版本控制，与 arsenal/skills/config 工程产物同仓库演进 | 将权威层迁出仓库；与 arsenal 演进脱钩 |
## 6. 外置文档指针区
| 外置文档 | 承接内容（原 AGENTS.md 章节） | 加载时机（§1.3 路由） |
| --- | --- | --- |
| `docs/agents/multi-agent-contract.md` | 原 §6 多代理协作契约（六要素）全文 + 原 §9 附录 A 待确认清单 | R5 多代理协作开始时 |
| `docs/agents/interaction-protocol-examples.md` | 原 §7 使用示例全文 | R6 交付前对齐 |
| `docs/agents/agents-md-change-control.md` | 原 §8 验证与验收清单（已按新结构改写）+ 原 §10 附录 B 标识保护清单与基线计数 | R7 变更本文件前必载 |
| `docs/agents/planning-artifacts-policy.md` | 原 §4 细则：Tier 三档处置、7 类工作产物、治理通道细节、机器边界 | R3 进入治理通道时 |
| `docs/agents/engineering-files-isolation.md` | 三分类隔离边界规则 + 晋升通道细则 | R3 产物分类判定时 |
> 外置文档均为工程产物：同一次提交完成 `docs_registry.json` 注册与 `docs/README.md` §4 登记，并受 registry / structure / commit 门禁约束；决策记录：`docs/adr/adr-009-agents-md-progressive-disclosure.md`。
