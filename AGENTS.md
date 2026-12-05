# AGENTS.md

> 文档类型：仓库级多代理协作契约（repository-level, cross-IDE）
> 生效范围：本仓库全部会话、全部 IDE 与模型平台
> 标识保护声明：所有反引号包裹的路径、占位符、变量标识、唤醒词、门禁编号与章节引用均与优化前逐字一致；结构重排与表述统一不改变其语义与效力。2026-12-05 P1 修复轮新增第三份载体路径字面值（见 §2.4 与附录 B），其余标识逐字保持。

## 目录

1. [总则](#1-总则)
2. [Interaction protocol (mandatory for every session)](#2-interaction-protocol-mandatory-for-every-session)
   - 2.1 Default path — prompt polishing / optimization
   - 2.2 Exemptions — execute directly, no prompt polishing
   - 2.3 Confirmation-driven execution
   - 2.4 Persistence and precedence
3. [Wake-word registry (cross-IDE)](#3-wake-word-registry-cross-ide)
4. [Planning artifacts isolation (cross-IDE)](#4-planning-artifacts-isolation-cross-ide)
5. [Agent skills](#5-agent-skills)
6. [多代理协作契约](#6-多代理协作契约)
7. [使用示例](#7-使用示例)
8. [验证与验收](#8-验证与验收)
9. [附录 A：待确认清单](#9-附录-a待确认清单)
10. [附录 B：标识与占位符保护清单](#10-附录-b标识与占位符保护清单)

> 体例说明：§2–§4 章节标题保留英文原文作为跨 IDE 稳定锚点；正文与决策以中文为准。

---

## 1. 总则

### 1.1 目的与效力

本文档定义本仓库会话级行为契约、唤醒词流水线入口、产物治理边界与多代理协作规则。规则优先于助手默认行为，并在用户级长期记忆中保持镜像，跨 IDE 与模型平台持续生效。

### 1.2 术语表

| 术语 | 定义 |
| --- | --- |
| 优化提示词 | 指令型输入经完整意图解析后产出、等待 `确认` 的交付物；其本身不含原任务执行结果 |
| 唤醒词 | 命中即直接触发对应流水线的双字指令；共七个，见 §3 |
| SSOT | Single Source of Truth，唯一权威来源；同一主题只允许一个权威文档 |
| 工作产物 | 价值随会话或决策耗尽的过程性文件，仅存于 `.planning/` |
| 工程产物 | 需要长期维护、版本控制与门禁校验的规范性文件或交付物，存于受控位置并注册 |
| 门禁 | 提交前或 CI 中执行的自动校验，失败即阻断流程 |
| 交接凭证 | 流水线阶段之间传递的、可核验的产物引用，见 `docs/agents/full-chain-pipeline.md` |
| 内嵌确认点 | 流水线内部必须由人工确认的节点；入口 `确认` 不预豁免 |

### 1.3 阅读与执行顺序

1. 先读 §2，判定当前输入是否进入提示词优化路径或命中豁免。
2. 若命中唤醒词，按 §3 取全文并直接执行流水线。
3. 涉及文件与文档变更时，先执行 §4 分类，再查 §5 对应能力域入口。
4. 多代理协作时按 §6 六要素契约核对职责、输入输出、流程与异常。
5. 交付前按 §7 示例对齐行为；变更本契约文档时，按 §8 清单逐项验收。

---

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
- 合并、提交、推送及全部唤醒词指令（如 `同清`、`必落`、`全跑`）：直接执行对应操作，不进行提示词优化；判定口径为 git 操作语义与唤醒词字面命中，自然语言中的同形动词（如「提交一份报告」）不豁免。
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

七个双字唤醒词共用同一语法：`必研`（研究门禁 G1–G5）、`必设`（研究→设计对齐 S0–S7 + design_guard）、`必落`（spec-pipeline G0–G9；别名 `规范落地` / `/spec-pipeline`）、`同清`（repo sync-clean；别名 `仓库同清` / `仓库同步清理` / `repo-sync-clean`）、`全跑`（end-to-end F0–F7 chain）、`必审`（prompt audit Steps 0–7）、`必治`（deviation→governance loop）。命中唤醒词即直接执行流水线；疑问句与 `/` 指令见 §2 豁免条款。

- 可复制完整提示词（自包含、与 IDE/模型无关）：`docs/agents/prompts/{wake-words/biyan-research-pipeline,wake-words/bishe-design-pipeline,wake-words/biluo-spec-pipeline,wake-words/quanpao-full-chain,wake-words/bishen-prompt-audit,wake-words/bizhi-governance-loop,repo-sync-clean}.md`。
- 编排定义与交接凭证：`docs/agents/full-chain-pipeline.md`（F0–F7、C1–C3、HF-01–HF-06）。
- WorkBuddy 专用薄封装：`.workbuddy/skills/{biyan,bishe,biluo,tongqing,quanpao,bishen,bizhi}/SKILL.md`（仅指针；跨 IDE 使用从不依赖它们）。
- 入口 `确认` 绝不预豁免内嵌人工确认点（G2 seam、G3 ticket graph、design_guard approve）。

> 路径展开说明：花括号组按 bash 展开读取；`repo-sync-clean.md` 位于 `docs/agents/prompts/` 根目录，其余六份位于 `docs/agents/prompts/wake-words/`。

**调用规范**：

1. 命中即取对应全文，从第一步机械执行，不重新推导流程。
2. 遇到所属流水线声明的内嵌确认点时暂停并等待人工确认，入口 `确认` 不构成豁免；已知映射：`必落` → G2 seam、G3 ticket graph；`必设` → design_guard approve；其余流水线以其全文声明为准。
3. 跨 IDE 使用时以完整提示词全文为准，不依赖 `.workbuddy/` 薄封装。

---

## 4. Planning artifacts isolation (cross-IDE)

两类产物互斥，**禁止混用**：

- **Working / planning artifacts**（过程性文件 — working papers、中间产物、非受控文件）：其价值随产生它的会话或决策耗尽。仅存于 `.planning/`（gitignored、永不提交、永不注册）。
- **Engineering artifacts**（工程性文件 — 规范性文档、受控文档、交付物）：权威、版本化、经门禁校验。仅存于受控位置（`docs/**`、policy JSON、根契约）并在 `docs_registry.json` 注册。

**分类测试 — 按顺序执行，三项必须全部一致**：

1. **Destination**：是否晋升进入 SSOT / 受控体系？是 = engineering；否 = working。
2. **Lifecycle**：交付后是否需要长期维护 + 版本控制 + 门禁执行？是 = engineering；否 = working。
3. **Location**：`docs/**` 且有注册条目 = engineering；`.planning/**` 且被 gitignore = working。

**冲突规则**：三项不一致时，以 destination + lifecycle 覆盖 location；在文件头标记 `> STATUS: migration pending`，并通过对应治理通道闭环。禁止将工作产物放入受控位置（SSOT 污染），禁止将工程产物当作可丢弃的规划草稿。

分类仅由上述三项测试决定，**绝不依据文件名、后缀或类别标签** — 名为 report / evidence / log 的文件不因此变为受控，也不因此变为可丢弃。处置分三档：

1. **Tier 1 — default ignore**：一次性工作纸、探索性草稿、临时清单留在 `.planning/`，永不推送。
2. **Tier 2 — criteria exception → controlled**：具备长期审计价值、外部复现需求或 CI 消费的产物（即使名为 acceptance report / evidence / execution record），按测试判为工程产物，提交时完成 `docs_registry.json` 注册并接受门禁。
3. **Tier 3 — summary promotion**：值得共享但无需全文受控的产物，经 `docs/README.md` §8「确认即转正」条款蒸馏为受控文档（ADR / 结论摘要）；原始工作纸仍留在 `.planning/`。

`.planning/` 下允许的工作产物类别（7 类）：规划稿 planning drafts / proposals；执行记录 execution records；验收报告 acceptance / verification reports；评审报告 review reports；backlog；证据 evidence；临时清单 temporary / scratch checklists。

- 工作产物先进入 `.planning/documents/`（gitignored、永不提交）。处于规划阶段时，**禁止直接修改 `docs/**`、policy JSON 或根契约** — 未确认的计划不得污染 SSOT。
- 用户明确确认后，定稿文档经对应治理通道进入仓库：registry registration（新增/删除/移动文档）、`design_guard` approval（设计变更）或 research gate（研究变更）。工作文件默认不迁移进正式体系；保留仅通过显式 L4 注册实现。
- 工程产物仅由 SSOT 链管理：`docs/README.md` §4 topic→SSOT map、同一次提交中完成 `docs_registry.json` 注册，并通过 registry / structure / commit 门禁。禁止任何工程产物存在于 `.planning/`。
- 机器边界：`.gitignore` 包含 `.planning/`，registry 与 structure 门禁从不扫描该目录。权威本地约定（中文，含逐类命名与路径规则）见 `.planning/README.md`。

---

## 5. Agent skills

本节为能力域索引。每一项给出「职责边界 → 权威规则 → 禁止动作 → 验证方式」的入口；详细条款以所链接文档为准，索引本身不替代权威文档。

### 5.1 Issue tracker

Issues 与 specs 以 GitHub issues 形式存在于 `hmbphxkw76-byte/ai300`，通过 `gh` CLI 管理。权威文档：`docs/agents/issue-tracker.md`。**禁止**：脱离 `gh` CLI 另建跟踪渠道。

### 5.2 Triage labels

五个 canonical triage roles 与 canonical label names 1:1 映射。权威文档：`docs/agents/triage-labels.md`。**禁止**：自定义标签替代 canonical 名称。

### 5.3 Domain docs

单上下文入口：仓库根目录 `GLOSSARY.md` 与 `docs/adr/`。权威文档：`docs/agents/domain.md`。

### 5.4 Branch isolation

三层受保护分支工作流：`docs/agents/branching/branch-management.md`。规则目录与验证矩阵：`docs/agents/branching/branch-guard-rules.md`。**禁止**：直接向受保护分支提交。

### 5.5 Commit gate

左移预提交检查：`docs/agents/quality/commit-gate.md`。本地配置与团队铺开：`docs/agents/quality/commit-gate-rollout.md`。**禁止**：未经 `skip.allowed_rules` 授权与理由登记的跳过；使用 `--no-verify`。

### 5.6 Document retirement

退役标准、三档处置（mark-deprecated / archive / immediate-cleanup）、月度扫描流程与 append-only 审计日志：`docs/agents/document-retirement-policy.md`。机器可读策略（数值权威）：`docs/agents/quality/document_retirement_policy.json`。执行器：`scripts/quality/document_retirement.py` — `scan` 只读；每次处置均需人工确认计划（`apply --plan ... --apply`）；零自动删除。审计完整性以 `LEGACY-DOC-RETIREMENT` 接入 commit gate。

### 5.7 Spec implementation pipeline

所有 `docs/**` 规范/模板落地遵循标准技能流水线：规范定义 `docs/agents/spec-implementation-pipeline.md`（G0–G9）。同一流水线的操作视图为 `docs/agents/quality/spec-pipeline-implementation-manual.md`（步骤 S0–S11）；它**永不覆盖** G 编号定义。逐文档条款覆盖台账位于 `docs/agents/quality/`。唤醒词 "规范落地"（亦为 `/规范落地`、`/spec-pipeline`）经 `.workbuddy/skills/spec-pipeline/SKILL.md` 触发完整流程；对齐门禁在 CI 中通过 `.github/workflows/spec-pipeline-gate.yml` 运行。

### 5.8 Prompt audit

审计对象：`AGENTS.md`、技能、规则、命令、提示词模板与请求构造代码中不再适配目标模型或仓库的指令。规范流程：`docs/agents/prompt-audit-standard.md`（Steps 0–7、四组模式、keep list、两份交付物）。唤醒词 "提示词审计"（亦为 `/prompt-audit`、`prompt audit`）触发 `.workbuddy/skills/prompt-audit/SKILL.md`。审计**始终**产出报告与建议 diff，未经明示同意**绝不**应用编辑；上游源逐字保留于 `docs/agents/prompt-audit/source-prompt-audit.md`。

### 5.9 Requirement intake

新需求通过四通道决策树（bugfix / spec landing / research-first / direct implementation）进入治理链，并带偏差→治理变更反馈环：`docs/agents/requirement-intake.md`。

### 5.10 Spec evidence contract

spec-pipeline 实例可选择启用机器校验的过程证据（类 E-1~E-7，门禁规则 `EVID-CONTRACT`）：`docs/agents/quality/spec-pipeline-evidence-contract.md`。新实例注册脚手架：`scripts/scaffold/new_spec_instance.py`。

### 5.11 Skill architecture template (mandatory)

`skills/` 下每个新建或修改的技能包必须由 `skills/templates/skill-architecture-prompt.md` 生成：冻结核心模板、声明式变体注册表、显式选择输入、证据来源均为强制项。一致性由 `scripts/quality/skill-alignment/skill_alignment_gate.py` 校验，接入 commit gate（`LEGACY-SKILL-ALIGNMENT`）与 `.github/workflows/skill-alignment-gate.yml`。

### 5.12 Python environment (mandatory for every platform and contributor)

在任何安装或项目命令之前，必须**在本仓库根目录**创建专用虚拟环境：

```bash
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# macOS / Linux: source .venv/bin/activate
python -m pip install -e ".[test]"
```

将项目依赖安装到全局或系统 Python **严格禁止**，以避免跨项目版本冲突与环境污染。Live PyRIT 模式额外要求在**该虚拟环境内**安装 `pyrit>=1.2.1`（`python -m pip install -e ".[pyrit]"`）。离线 demo 与单元测试不需要 PyRIT；缺失时 `auto` 后端降级为 `fake` 并发出警告。

### 5.13 Architecture document governance

SSOT、版本控制、权限、审批与漂移闭环：`docs/agents/architecture-document-governance.md`。校验规则：`docs/agents/quality/architecture-validation-standards.md`。CI/CD 配置：`docs/agents/quality/architecture-ci-cd.md`。机器可读契约：`docs/agents/quality/architecture_contracts.json`；门禁：`scripts/quality/architecture_consistency_gate.py`。

### 5.14 Documentation single source of truth (mandatory for every document change)

入口、权威等级（L0–L4）与 topic→SSOT map：`docs/README.md`。维护规则：`docs/agents/documentation-ssot-standards.md`。机器可读注册表：`docs/agents/quality/docs_registry.json`；门禁：`scripts/quality/docs_registry_gate.py`（`LEGACY-DOCS-REGISTRY`）。

创建文档前检查 `docs/README.md` §4：主题已有 SSOT 时**更新该文档**，禁止新增平行版本。每个新建或变更的文档必须在同一次提交中注册（`path`/`role`/`authority`/`status`/`source_of_truth_for`）。研究文档是输入（L2），永不作为规范：与 `docs/design/**` 冲突时，设计 SSOT 胜出。

### 5.15 Directory structure governance (mandatory for every new path)

创建、移动或重命名任何文件或目录前，运行 `python scripts/scaffold/new_path.py --file|--dir|--move|--rename <path>`（仅预检；加 `--apply` 才写入）。标准：`docs/agents/directory-structure-standards.md`；可执行规则：`docs/agents/structure-validation-rules.md`；机器可读阈值与归属映射：`docs/agents/quality/directory_policy.json`。同一规则运行于 `.githooks/pre-commit`、CI job `directory-structure / verify` 与周期健康扫描 `scripts/quality/directory/health_gate.py`。IDE 入口位于 `.vscode/tasks.json`。

---

## 6. 多代理协作契约

本节**不新增代理**，仅将 §2–§5 已定义的执行职责映射为可核验的六要素契约。表中 `待确认` 表示源文档未定义该项，禁止推断填充；汇总见 §9。

### 6.1 职责边界

| 执行职责 | 必须承担 | 明确不承担 |
| --- | --- | --- |
| 交互协议执行器 | 意图解析、豁免判定、提示词产出、确认门控 | 确认前执行原任务；润色 `确认` 本身 |
| 唤醒词流水线执行器 | 七个唤醒词全文执行、内嵌确认点暂停、凭证交接 | 预豁免 G2/G3/design_guard；依赖薄封装跨 IDE 执行 |
| 需求受理分流器 | 四通道判定、偏差回流治理变更 | 绕过分流直接改 `docs/**` |
| Issue / Triage 管理员 | `gh` CLI 管理 issue/spec、canonical 标签 1:1 映射 | 另建跟踪渠道；自定义 triage 标签 |
| 规划产物管理员 | `.planning/` 分类、冲突规则、治理通道移交 | 规划阶段修改 `docs/**`；默认迁移工作产物 |
| 文档 SSOT 与架构治理器 | L0–L4 判定、同提交注册、架构契约校验 | 新建平行 SSOT；将 L2 研究文档当规范 |
| 规格落地与证据执行器 | G0–G9 主定义、S0–S11 操作视图、覆盖台账、可选证据 | 以 S 编号覆盖 G 编号定义 |
| 提示词审计执行器 | Steps 0–7 扫描、报告与建议 diff、源快照保护 | 未经明示同意应用编辑；改动源快照 |
| 文档退役执行器 | 只读 `scan`、人工确认计划、append-only 审计日志 | 自动删除；绕过确认计划执行处置 |
| 门禁执行器 | 分支、提交、目录、技能对齐四类门禁 | 跳过门禁；直接提交受保护分支 |
| 环境守卫 | 仓库根 `.venv` 创建、依赖安装、后端降级提示 | 全局安装依赖；在仓库外建环境 |

### 6.2 输入规范

| 执行职责 | 输入来源 | 格式与前置条件 | 校验方式 |
| --- | --- | --- | --- |
| 交互协议执行器 | 用户原始输入；最近一次优化提示词 | 指令型命令；确认触发时须存在待确认提示词 | §2.1 六项要求逐项核对 |
| 唤醒词流水线执行器 | 唤醒词及别名；完整提示词全文；流水线定义 | 命中 `必研`/`必设`/`必落`/`同清`/`全跑`/`必审`/`必治` 之一 | 全文存在性与别名覆盖检查 |
| 需求受理分流器 | 新需求描述 | 可判定四通道之一 | 四通道决策树逐条比对 |
| Issue / Triage 管理员 | issue 与 spec 文本 | `hmbphxkw76-byte/ai300`；五个 canonical triage roles | `gh` CLI 读取回验 |
| 规划产物管理员 | 工作纸、中间产物、用户确认 | 先入 `.planning/documents/` | 三项分类测试一致性 |
| 文档 SSOT 与架构治理器 | `docs/README.md` §4、`docs_registry.json`、`docs/agents/quality/architecture_contracts.json` | 变更文档须有确定 topic | §4 + §5.14 注册字段完整性 |
| 规格落地与证据执行器 | `docs/**` 规范/模板；G0–G9、S0–S11；E-1~E-7 | 实例已选择是否启用 `EVID-CONTRACT` | 逐条覆盖台账核对 |
| 提示词审计执行器 | `AGENTS.md`、技能、规则、命令、模板、请求构造代码 | 源快照逐字保留于 `docs/agents/prompt-audit/source-prompt-audit.md` | 四组模式 + keep list 核对 |
| 文档退役执行器 | 退役标准、policy JSON、扫描结果 | `scan` 完成后才有处置输入 | 人工确认计划存在性 |
| 门禁执行器 | 分支状态、提交内容、目标路径、技能包 | 预检先行 | 各 gate 返回码 |
| 环境守卫 | 仓库根目录、依赖声明 | 仓库根可写 | `.venv` 路径与安装来源检查 |

### 6.3 输出规范

| 执行职责 | 产物 | 路径或落点 | 必含字段 |
| --- | --- | --- | --- |
| 交互协议执行器 | 优化后提示词；确认后的原任务结果 | 会话输出 | 任务目标、分解、实施标准、验收标准、确认门控 |
| 唤醒词流水线执行器 | 流水线结果；交接凭证 C1–C3、HF-01–HF-06 | `docs/agents/full-chain-pipeline.md` 定义 | 阶段编号、凭证引用、确认点状态 |
| 需求受理分流器 | 分流结论与治理链入口 | `docs/agents/requirement-intake.md` 定义 | 通道、偏差项、回流目标 |
| Issue / Triage 管理员 | GitHub issue 与标签映射 | `hmbphxkw76-byte/ai300` | issue 标识、canonical 标签 |
| 规划产物管理员 | 工作产物；确认后入库产物 | `.planning/documents/` → 受控位置 | 分类结论、注册记录或迁移计划 |
| 文档 SSOT 与架构治理器 | 更新后的 SSOT 与注册记录 | `docs/**` + `docs_registry.json` | `path`/`role`/`authority`/`status`/`source_of_truth_for` |
| 规格落地与证据执行器 | 落地结果、覆盖台账、可选过程证据 | `docs/agents/quality/` | 条款覆盖行、证据类别 E-1~E-7 |
| 提示词审计执行器 | 审计报告 + 建议 diff | 会话输出 | 四组模式扫描结果、覆盖台账、建议 diff |
| 文档退役执行器 | 扫描报告、确认计划、append-only 审计日志 | `docs/agents/document-retirement-policy.md` 定义 | 处置档位、确认人、时间戳 |
| 门禁执行器 | 门禁结果与修复项 | pre-commit / CI job / 健康扫描 | 失败规则、修复建议 |
| 环境守卫 | `.venv` 与已安装依赖 | 仓库根 `.venv` | Python 版本、依赖来源、后端状态 |

### 6.4 调用流程与交接凭证

| 执行职责 | 步骤序列 | 依赖 | 停止条件 |
| --- | --- | --- | --- |
| 交互协议执行器 | 解析 → 判定豁免 → 润色输出 → 等待 `确认` → 执行 | 最近一次优化提示词 | 用户未确认；确认含新增要求需重新润色 |
| 唤醒词流水线执行器 | 命中 → 取全文 → 逐阶段执行 → 确认点暂停 → 凭证交接 | 完整提示词全文 | 所属流水线内嵌确认点未完成（映射见 §3） |
| 需求受理分流器 | 需求 → 四通道判定 → 分流 → 偏差回流 | `docs/agents/requirement-intake.md` | 通道无法判定 |
| Issue / Triage 管理员 | 建/更新 issue → 打 canonical 标签 → 跟踪 | `gh` CLI | issue 不存在或标签非 canonical |
| 规划产物管理员 | 入 `.planning/documents/` → 确认 → registry / design_guard / research gate → 入库 | 用户明确确认 | 未确认阶段尝试写入受控位置 |
| 文档 SSOT 与架构治理器 | 查 `docs/README.md` §4 → 更新 SSOT → 同提交注册 → 门禁 | registry 与门禁脚本 | 主题已有 SSOT 却新建平行文档 |
| 规格落地与证据执行器 | G0–G9 主定义 → S0–S11 操作视图 → 覆盖台账 → CI gate | `.github/workflows/spec-pipeline-gate.yml` | G 编号定义被 S 编号覆盖 |
| 提示词审计执行器 | Steps 0–7 → 四组模式扫描 → 台账核对 → 报告 + 建议 diff | 源快照 | 未获明示同意进入应用阶段 |
| 文档退役执行器 | `scan` → 人工确认计划 → `apply --plan ... --apply` | 人工确认 | 无确认计划或自动删除 |
| 门禁执行器 | 预检 → `--apply` → 提交门禁 → CI job | 对应 gate 脚本 | 任一 gate 失败 |
| 环境守卫 | `python -m venv .venv` → 激活 → `python -m pip install -e ".[test]"` → 可选 `pyrit>=1.2.1` | 仓库根目录 | 检测到全局安装或系统 Python |

### 6.5 异常处理机制

| 异常类别 | 判定 | 处置 | 升级或回退 | 责任归属 |
| --- | --- | --- | --- | --- |
| 策略冲突 | 与 §2、§3、§4 强制规则冲突 | 立即终止并报告，不覆盖既有规则 | 回退到冲突前状态 | 交互协议执行器 |
| 标识变更 | 变量、占位符、路径字面值被改动 | 立即回滚并核对附录 B | 重新执行标识逐字比对 | 发起变更的职责 |
| 确认缺失 | G2 seam、G3 ticket graph、design_guard approve 或用户 `确认` 未出现 | 暂停等待 | 不得推进到下一阶段 | 对应流水线执行器 |
| 门禁失败 | registry / structure / commit / skill 对齐任一 gate 失败 | 停在失败步骤 | 修复后重跑同一 gate | 门禁执行器 |
| 路径越界 | 目标不在允许位置 | 先运行 `new_path.py` 预检 | 未注册不得写入 | 目录结构治理职责 |
| 环境冲突 | 检测到全局 Python 或缺失 `pyrit>=1.2.1` | 停止安装 | 在 `.venv` 内重试或声明降级 | 环境守卫 |
| 证据缺失 | 输入/输出/流程/异常要素在源文档无定义 | 标记为 `待确认` | 禁止推断填充，见 §9 | 对应执行职责 |
| 源文档冲突 | 研究文档与 `docs/design/**` 冲突 | 设计 SSOT 胜出 | 记录差异并走治理通道 | 文档 SSOT 与架构治理器 |

### 6.6 验证标准

| 执行职责 | 可量化检查项 |
| --- | --- |
| 交互协议执行器 | 六项优化要求逐项命中；确认前原任务执行次数 = 0 |
| 唤醒词流水线执行器 | 七个唤醒词及全部别名覆盖；内嵌确认点暂停次数与流水线定义一致 |
| 需求受理分流器 | 四通道覆盖 = 4；偏差回流记录存在 |
| Issue / Triage 管理员 | canonical 标签映射数 = 5，无自定义标签 |
| 规划产物管理员 | 三项分类测试一致率 = 100%；受控位置工作产物数 = 0 |
| 文档 SSOT 与架构治理器 | 同提交注册字段完整率 = 100%；平行 SSOT 数 = 0 |
| 规格落地与证据执行器 | 逐条覆盖台账无空缺；S 编号覆盖 G 编号次数 = 0 |
| 提示词审计执行器 | 两份交付物齐备；未经同意应用编辑次数 = 0；源快照逐字一致 |
| 文档退役执行器 | `scan` 只读；自动删除次数 = 0；处置均有人工确认计划 |
| 门禁执行器 | 四类门禁均有失败阻断记录；跳过门禁次数 = 0 |
| 环境守卫 | `.venv` 位于仓库根；全局安装次数 = 0；降级警告存在 |

---

## 7. 使用示例

**示例 1 — 指令型输入（默认路径）**

- 输入：`优化 AGENTS.md 文档`
- 行为：不执行优化；输出完整优化提示词，列明任务目标、步骤、验收标准。
- 验证：输出中无被修改后的文档内容。

**示例 2 — 豁免输入（直接执行）**

- 输入：`/spec-pipeline`
- 行为：跳过润色，直接按 `docs/agents/spec-implementation-pipeline.md`（G0–G9）执行。
- 验证：不输出优化提示词；输出中含 G 编号阶段记录。

**示例 3 — 唤醒词 + 内嵌确认点**

- 输入：`必落`
- 行为：直接执行 spec-pipeline 全文（G0–G9）；遇 G2 seam、G3 ticket graph 时暂停等待人工确认。
- 验证：入口 `确认` 未被当作内嵌确认点的豁免。

**示例 4 — 新文档进入仓库**

- 输入：新增一份审计报告文档
- 行为：先查 `docs/README.md` §4 → 若主题已有 SSOT 则更新该文档 → 否则入 `.planning/documents/`，待用户确认后走 registry registration / `design_guard` approval / research gate；同提交完成 `docs_registry.json` 注册。
- 验证：`path`/`role`/`authority`/`status`/`source_of_truth_for` 五项齐全；无平行 SSOT。

---

## 8. 验证与验收

本节清单适用于对本文档（AGENTS.md）本身的变更；其他交付按 §5 对应能力域的验证方式验收。变更本文档时逐项核对；任一项为否即不得交付。

- [ ] 标识保护：附录 B 中每一项字面值在优化后文档中逐字存在，数量一致。
- [ ] 语义完整：§2–§5 每条规则均有对应落点，无遗漏条款。
- [ ] 结构合规：单一根节点；目录覆盖全部 L1/L2 章节；编号连续无跳级。
- [ ] 要素完整：§6.1–§6.6 中每个执行职责在六张表中均有条目，缺失项全部进入 §9。
- [ ] 无歧义：模糊限定词已替换为可判定条件；每条规则含触发条件、必须动作与验证方式。
- [ ] 输出合规：完整文档 + 优化点与调整依据表齐备；无 diff-only、无新增省略。
- [ ] 一致性：三份载体（本文件、跨 IDE 副本、用户级长期记忆）无冲突。

---

## 9. 附录 A：待确认清单

源文档未定义、本次未推断填充的要素：

| 执行职责 | 缺失要素 | 状态 |
| --- | --- | --- |
| 全部执行职责 | 超时阈值、重试次数上限 | 待确认 |
| 交互协议执行器 | 优化提示词的最大长度与最少子任务数 | 待确认 |
| 唤醒词流水线执行器 | 各流水线阶段的具体时限 | 待确认 |
| Issue / Triage 管理员 | issue 字段模板与必填项 | 待确认 |
| 规划产物管理员 | 工作产物的命名细则（以 `.planning/README.md` 为准，未在本文件重复） | 已定义（指针：`.planning/README.md`） |
| 文档退役执行器 | 确认人角色范围 | 待确认 |
| 门禁执行器 | gate 失败后的责任人指派规则 | 待确认 |

> 说明：`待确认` 为状态标签，不是变量标识；未引入任何新的路径、门禁编号或配置键名。

---

## 10. 附录 B：标识与占位符保护清单

以下字面值逐字保留，禁止修改：

- **唤醒词与别名**：`必研`、`必设`、`必落`、`同清`、`全跑`、`必审`、`必治`、`规范落地`、`/规范落地`、`/spec-pipeline`、`仓库同清`、`仓库同步清理`、`repo-sync-clean`、`提示词审计`、`/prompt-audit`、`prompt audit`、`确认`。
- **阶段与凭证编号**：`G1–G5`、`S0–S7`、`G0–G9`、`S0–S11`、`F0–F7`、`C1–C3`、`HF-01–HF-06`、`Steps 0–7`、`E-1~E-7`、`L0–L4`。
- **门禁标识**：`EVID-CONTRACT`、`LEGACY-DOC-RETIREMENT`、`LEGACY-SKILL-ALIGNMENT`、`LEGACY-DOCS-REGISTRY`、`directory-structure / verify`。
- **路径与文件**：`.planning/`、`.planning/documents/`、`.planning/README.md`、`docs/**`、`docs/design/**`、`docs/README.md` §4、`docs/README.md` §8、`docs_registry.json`、`GLOSSARY.md`、`docs/adr/`、`.venv`、`.gitignore`、`.githooks/pre-commit`、`.vscode/tasks.json`、`skills/`、`docs/agents/prompts/{wake-words/biyan-research-pipeline,wake-words/bishe-design-pipeline,wake-words/biluo-spec-pipeline,wake-words/quanpao-full-chain,wake-words/bishen-prompt-audit,wake-words/bizhi-governance-loop,repo-sync-clean}.md`、`.workbuddy/skills/{biyan,bishe,biluo,tongqing,quanpao,bishen,bizhi}/SKILL.md`、`.workbuddy/skills/spec-pipeline/SKILL.md`、`.workbuddy/skills/prompt-audit/SKILL.md`、`.github/workflows/spec-pipeline-gate.yml`、`.github/workflows/skill-alignment-gate.yml`、`docs/agents/prompts/wake-words/prompt-polishing-protocol.md`。
- **脚本与命令**：`python -m venv .venv`、`python -m pip install -e ".[test]"`、`python -m pip install -e ".[pyrit]"`、`pyrit>=1.2.1`、`apply --plan ... --apply`、`python scripts/scaffold/new_path.py --file|--dir|--move|--rename <path>`、`--apply`、`scripts/quality/document_retirement.py`、`scripts/scaffold/new_spec_instance.py`、`scripts/quality/skill-alignment/skill_alignment_gate.py`、`scripts/quality/architecture_consistency_gate.py`、`scripts/quality/docs_registry_gate.py`、`scripts/quality/directory/health_gate.py`。
- **注册字段与状态标记**：`path`/`role`/`authority`/`status`/`source_of_truth_for`、`> STATUS: migration pending`、`auto`、`fake`、`gh`、`hmbphxkw76-byte/ai300`、`scan`。
- **章节引用**：`§2 exemptions`、`docs/README.md` §4、`docs/README.md` §8。
