# 交互协议使用示例

> **状态**：active（L1，现行）｜**主题**：交互协议判定示例
> **索引**：`docs/README.md` §4｜**校验**：`python scripts/quality/docs_registry_gate.py --root .`
> **来源**：逐字承接自 `AGENTS.md` 原 §7（2026-12-05 渐进式披露重构，ADR-009）；除本声明外内容零修改，引用重映射见 `docs/agents/agents-md-change-control.md` §5。加载时机：`AGENTS.md` §1.3 R6。示例服务于 `AGENTS.md` §2 协议层的行为对齐，不构成新规范源。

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
