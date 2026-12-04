# 需求入口与治理演进规范

> **状态**：active（L1，现行）｜**主题**：需求入口决策与偏差→治理演进回路
> **索引**：`docs/README.md` §4｜**校验**：`python scripts/quality/docs_registry_gate.py --root .`

## 1. 目的与适用范围

本规范回答持续开发中的第一跳问题：**一条新需求（issue、用户指令、会话提出的改动）应当进入哪条治理通道**。
它衔接既有三段链路——`/research` 五阶段门（G1–G5，见 [`research-design-alignment.md`](research-design-alignment.md)）、
研究→设计对齐与变更分流（同文件 §8）、文档→代码落地流水线（G0–G9，见 [`spec-implementation-pipeline.md`](spec-implementation-pipeline.md)）——
但不替代它们：入口判定只决定**从哪里进**，通道内部的门禁与产物要求以各自规范为准。

适用范围：一切要求仓库产生变更的输入。与 `AGENTS.md` 交互协议的关系见 §3.3。

## 2. 需求入口决策树

按序回答四个判定问题，第一条命中即生效（与 `docs/README.md` §2 裁决风格一致，不存在"两路并行"）：

| # | 判定问题 | 命中通道 | 说明 |
|---|---|---|---|
| Q1 | 是否为缺陷（实际行为与已登记的 L1 规范/设计相悖，且无需改动规范本身即可修复）？ | **通道 A：缺陷修复** | `hotfix/*` 或 `bugfix/*` 任务分支直达；不需要 spec-pipeline。质量由 commit-gate L0–L6、pytest 与（必要时）G8 仓库门禁链兜底。修复若暴露规范自身错误，转 Q2 并登记偏差（§4） |
| Q2 | 变更产物是否仅为文档、提示词、模板、台账类内容（不产生新的代码行为）？ | **通道 B：规范落地** | 唤醒词「规范落地」触发 spec-pipeline 全流程 G0–G9；源文档 = 该规范/模板本身。新增 `docs/**` 文档须同批完成 registry 登记（`docs_registry.json`）与 §4 索引行 |
| Q3 | 是否命中架构变更信号（架构/模块边界、接口契约、信任边界、权限模型、门禁规则、状态机、废弃替换——与 `research-design-alignment.md` §8.2 白名单同语义）？ | **通道 C：研究先行** | 先走 `/research` G1–G5 产出研究文档并通过研究治理门；再经 §8 变更分流（架构类须 `design_guard` 审批）更新设计；若结论需要落地为代码，回到通道 B 以设计文档为 spec 源 |
| Q4 | 以上均未命中（小型功能增强，且已有设计章节可承载）？ | **通道 D：直接实现** | issue 分诊（`triage-labels.md`）后直接进入 spec-pipeline G2–G9；源文档 = 承载该功能的设计章节或专项规范；若既有章节无法承载，升级为通道 C |

### 2.1 各通道的最小准入证据

| 通道 | 进入前必须存在 | 进入前必须通过 |
|---|---|---|
| A | 可复现缺陷描述（issue 或会话记录）、与规范的冲突点 | 无前置门；修复后过全部门禁 |
| B | 已定稿的源文档（规划稿须先经用户确认出 `.planning/` 隔离区） | registry 无同主题 SSOT（否则改既有文档，见 `docs/README.md` §5） |
| C | 需求描述 + 架构信号关键词命中记录 | 研究治理门 PASS；`docs/research/` 登记 |
| D | 设计章节锚点（§编号）+ 条款清单来源 | 该章节在 `docs/design/skill-layer.md` 或其他 L1 设计文档中可解析 |

### 2.2 通道与分诊标签的映射

五个分诊标签（`triage-labels.md`）按主责映射到通道：缺陷类 → A；文档/规范类 → B；架构/研究类 → C；
功能增强类 → D。标签与判定问题冲突时，以 §2 的判定问题为准（标签是路由辅助，不是裁决依据）。

## 3. 与既有机制的衔接

### 3.1 与规划产物隔离

通道 B 的源文档若尚在 `.planning/` 中，必须先经用户确认并按 `docs/README.md` §8「确认即转正」进入正式体系，
才能作为 G1 冻结输入。规划稿本身不得直接冻结。

### 3.2 与研究/设计门

通道 C 产出的研究文档变更后，由 `research-to-design-sync.yml` 自动分类；架构类变更必须由开发者本人在本地
`design_guard` 审批后写入设计（`research-design-alignment.md` §8.3）。入口判定不跳过、不代理该审批。

### 3.3 与交互协议（确认语义衔接）

`AGENTS.md` 交互协议的「确认」驱动机制与本规范的关系：

1. 通道判定的结果（含判定依据）向用户输出后，用户以「确认」或任一等价明确肯定作出回应，即视为**通道选择已确认**；
2. 通道内部规范自带的人工确认点（spec-pipeline G2 的 seam 确认、G3 的工单图批准）是**独立的内嵌确认点**，
   不被入口层的整体「确认」预先豁免；到达该点时仍须按各自规范取得确认；
3. 入口判定本身不产生对外写操作；未获授权的外部写入（issue、PR、CI 配置）一律按 spec-pipeline
   不可变约束 5 处理。

### 3.4 全链路流转卡与交接凭证

「全跑」入口按本文 §2 判定通道后建立流转卡，落 `.planning/flow-cards/<YYYYMMDD>-<slug>.md`（本地、gitignore）。
卡片只登记结论与凭证指针：需求 ID、原始描述、通道判定与命中证据、F0–F7 状态、C1/C2/C3 凭证指针、偏差登记与结论。

- 通道 A/D 也持卡，可极简为「判定 + 凭证 + 结论」三栏；不因走轻量路径而免登记。
- F0 出口指针：`.planning/flow-cards/<id>/f0-check.json` 记录 6 项自检（分支/钩子/脚本/配置/远端/门禁冒烟）的 PASS/BLOCK 与证据，无报告即 F0 未完成；F7 关闭时把结论追加到 `.planning/documents/flow-card-summary.md`（append-only、gitignored）。二者均为本地证据，不新增门禁。
- 卡片只追加不覆写，状态单调前进；同一需求只有一张在途卡，回退必须登记原因。
- C1 = research gate PASS + manifest.outputs；C2 = design_guard 凭证 ID（架构类）+ verify PASS + §锚点；
  C3 = G9 五联对账等式 + 零 `NEW-DEVIATION`/`HASH-DRIFT`/`TGT-MISSING`。凭证构成详见
  `research-design-alignment.md` §8.10 与 `full-chain-pipeline.md` §3。
- 本卡片不替代任何 SSOT，不复制条款正文，也不新增门禁；判定仍以既有门禁机器终判为准。

## 4. 偏差 → 治理演进回路

spec-pipeline G9 与各门禁运行中登记的偏差，按以下回路决定是否升级为治理变更：

1. **迭代汇总**：每个迭代（或每次 spec-pipeline 收口）将偏差台账按类型聚合一 次，输出三列结论：
   偏差 ID、是否重复出现、处置建议（无需治理变更 / 发起 spec-change / 登记观察）。
2. **强制升级条件**（任一命中即必须发起对应治理变更，不得仅登记了事）：
   - 同类偏差在一个迭代内重复出现 **≥2 次** → 发起 spec-change（或修订对应策略 JSON / 提示词模板）；
   - 偏差的处置需要改动门禁规则、策略 JSON、workflow 或根契约 → 按目标域走对应通道：
     `docs/design/**` 走 `design_guard` 审批，`docs/agents/**` 走 PR + registry 登记，机器策略走「策略 JSON 变更须经 PR 审核」（`branch-management.md` §9）；
   - 偏差根因是提示词与目标模型/仓库现状不符 → 触发「提示词审计」（`prompt-audit-standard.md`）。
3. **汇总产物落点**：迭代偏差汇总属规划产物，落 `.planning/documents/`；其中被采纳的治理变更条目
   经确认后按 §2 通道 B/C 进入正式体系，原汇总稿不迁入。
4. **回路不闭环即偏差**：触发升级条件而未发起治理变更的，本身登记为新偏差，进入下一轮汇总。

## 5. 边界

- 本规范不定义任何新门禁或机器校验；它是既有门禁体系的路由层。
- 通道判定与机器策略（`*_policy.json`、`branch_policy.json`）冲突时，按 `docs/README.md` §2 裁决顺序以机器策略为准。
- 本规范不修改「治理不降级」判定式（`governance-nondegradation-flow.md`）；新增门禁仍须满足覆盖集合不变式。
