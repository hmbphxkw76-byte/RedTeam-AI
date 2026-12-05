# 规划产物治理细则

> **状态**：active（L1，现行）｜**主题**：规划产物治理细则（处置三档、工作产物类别、治理通道、机器边界）
> **索引**：`docs/README.md` §4｜**校验**：`python scripts/quality/docs_registry_gate.py --root .`
> **来源**：承接自 `AGENTS.md` 原 §4 细则（2026-12-05 渐进式披露重构，ADR-009）；引用重映射见 `docs/agents/agents-md-change-control.md` §5。加载时机：`AGENTS.md` §1.3 R3（进入治理通道时）。

> **分工声明**：产物判定核心（两类产物互斥定义、三项分类测试、冲突规则、规划期硬禁令）内联于 `AGENTS.md` §4，为零延迟判定的唯一权威；本文件仅承接其细则并在此扩展，不重复判定核心条款。

## 1. 处置三档（原 §4 Tier 1–3，逐字承接）

1. **Tier 1 — default ignore**：一次性工作纸、探索性草稿、临时清单留在 `.planning/`，永不推送。
2. **Tier 2 — criteria exception → controlled**：具备长期审计价值、外部复现需求或 CI 消费的产物（即使名为 acceptance report / evidence / execution record），按测试判为工程产物，提交时完成 `docs_registry.json` 注册并接受门禁。
3. **Tier 3 — summary promotion**：值得共享但无需全文受控的产物，经 `docs/README.md` §8「确认即转正」条款蒸馏为受控文档（ADR / 结论摘要）；原始工作纸仍留在 `.planning/`。

## 2. `.planning/` 允许的工作产物类别（原 §4 逐字承接）

`.planning/` 下允许的工作产物类别（7 类）：规划稿 planning drafts / proposals；执行记录 execution records；验收报告 acceptance / verification reports；评审报告 review reports；backlog；证据 evidence；临时清单 temporary / scratch checklists。

- 工作产物先进入 `.planning/documents/`（gitignored、永不提交）。
- 逐类命名与路径规则的权威本地约定：`.planning/README.md`。

## 3. 治理通道与机器边界（原 §4 逐字承接）

- 用户明确确认后，定稿文档经对应治理通道进入仓库：registry registration（新增/删除/移动文档）、`design_guard` approval（设计变更）或 research gate（研究变更）。工作文件默认不迁移进正式体系；保留仅通过显式 L4 注册实现。
- 工程产物仅由 SSOT 链管理：`docs/README.md` §4 topic→SSOT map、同一次提交中完成 `docs_registry.json` 注册，并通过 registry / structure / commit 门禁（规划期与产物互斥硬禁令以根契约 §4 为权威，本文不重复）。
- 机器边界：`.gitignore` 包含 `.planning/`，registry 与 structure 门禁从不扫描该目录。
