# ADR-007: docs 体系精简重构（报告出库、模板迁根、MVP 编排退役）

> **状态**：active（L1，现行）｜**主题**：决策：docs/ 收敛结构、生成报告入库边界收窄与一次性编排退役
> **索引**：`docs/README.md` §4｜**校验**：`python scripts/quality/docs_registry_gate.py --root .`

- 状态：Accepted
- 日期：2026-12-04
- 相关：`docs/adr/adr-005-generated-artifact-retention.md`（部分取代）、`docs/adr/adr-001-frozen-source-reference-model.md`、`docs/agents/quality/commit_gate_policy.json`、`docs/agents/quality/spec_pipeline_policy.json`、`.gitignore`、`.reports/`
- 编号注记：本决策原计划编号 adr-006；因 `adr-006-approval-artifact-retention.md`（审批工件两级保留）已在先占用该编号，顺延为 adr-007。

## 上下文

docs/ 在多轮治理后累计了三类不再承载现行事实的内容：历史门禁报告与一次性审计（34 份）、
已闭环 MVP 的执行编排系列（6 份）、一次性模块提示词（12 份）与配套一次性提示词；另有
redirect 存根 1 份与 adr-002（其决策事实已由 `tests/seams/` 代码承载）。同时存在两个结构性问题：

1. **报告入库噪音**：门禁报告作为生成物入库，每次运行都产生整文件 diff，掩盖真实改动。
2. **模板位置错配**：标准实施提示词模板（`mvp-generation-prompt-template.md`）是跨目录的
   规范输入，却位于 `docs/design/` 之下，且 `LEGACY-SPEC-PIPELINE` 的 `when` 过滤器未覆盖迁根后的路径。

## 决策

1. **删除 60 份无关文件**（reports 34 / modules 12 / 一次性提示词 1 / cicd 冻结与台账 2 /
   MVP 编排 6 / 历史记录 3 / redirect 存根 1 / adr-002 1）。**保留裁决**：prompt-audit 专项 5 份
   （`prompt-audit-standard.md`、`prompt-audit/`×3、`quality/prompt-audit-coverage-ledger.md`）与
   `docs/agents/prompts/repo-sync-clean.md` 经 v6.2 审阅确认保留——前者被 AGENTS.md §Prompt audit
   与技能层规范性引用，后者被"仓库同清"用户级跨会话协议引用为完整版模板。
2. **门禁报告出库 `.reports/`**（gitignore 本地化，不入库）；**4 份 append-only 台账保留原位**
   `docs/agents/reports/`（`commit-gate-skip.jsonl`、`architecture-drift-alerts.jsonl`、
   `spec-pipeline-audit.jsonl`、`directory-remediation.jsonl`——路径不变，append-only 连续性）。
   审批证据链（`design/approval/{requests,receipts,approval.jsonl}`）继续强制入库。
3. **标准实施提示词模板迁根**：`git mv` 至仓库根（字节零修改，sha256 `57a0c2af…` 前后一致），
   `spec_pipeline_policy.json` 单实例 `source` 改指根路径，`LEGACY-SPEC-PIPELINE` `when` 增加根路径；
   `verbatim/` 收敛为仅根模板冻结副本。
4. **MVP 执行编排退役**：同类落地按根模板 + G0–G9 重新登记实例即可，能力不受损；
   `mvp-development-instruction-set` 与 `cicd-governance-assessment` 实例自
   `spec_pipeline_policy.json` 注销（56 checks → 21 checks，按实例缩表）。
5. **研究门 S0 登记**：`skill-layer-enhancement-design.md`（设计提案，非研究发现）经
   `legacy_exemptions.json` 显式登记，状态由 unmanaged 转 exempt。

## 后果

- **部分取代 ADR-005** 中"`docs/agents/reports/` 保留入库"的条目：报告类生成物不再入库；
  append-only 台账与审批证据链的入库边界不变（ADR-005 本身不改，ADR 不可变）。
- `adr-001` L8"相关"行对开发指令集的 code-span 引用随退役失效（非 markdown 链接，
  不触发 REG-LINK；adr-001 本身不改）。
- `docs_registry.json` 由 94 收敛至 60 documents；`docs/` 文件数 2394 → 2335
  （−60 删除 +1 本 ADR，规范锚值 2334±10 内）。
- 门禁与治理零损失：9 个 LEGACY 门、structure hook/CI 承接、分支保护 5 项必需检查全保留
  （E7 零损失矩阵复核）；对齐映射 767/193/574 与研究 4 包/2187 来源完全一致。
