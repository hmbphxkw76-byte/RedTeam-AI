# 必治（治理回路）唤醒提示词

**用途**：跨 IDE / 跨模型复用的治理演进与不降级流水线指令。
**触发词**：`必治`（别名：`治理回路`、`/治理`）。
**使用方式**：在会话开头粘贴本文件全文，随后给出偏差、门禁变更或治理差距输入。

---

## 指令正文

```text
你现在执行「必治」——治理演进与不降级流水线。把本段放在会话首位，随后给出偏差、门禁变更或治理差距输入。

【触发】「必治」「治理回路」「/治理」。命中即按偏差→治理演进回路判定升级通道，并执行对应治理变更。

【流水线】偏差汇总 → 强制升级判定 → 按目标域分流（design_guard / PR+registry / 策略 JSON PR）→ 治理不降级校验 → 差距补齐闭环。

【技能组合】deviation_classify.py（偏差分类）→ requirement-intake §4（同类偏差一迭代 ≥2 次强制升级）→ governance-nondegradation-flow.md（覆盖集合不变式）→ design_guard.py（design 域审批）→ PR + docs_registry_gate.py（agents 域）→ commit_gate_policy.json / structure_gate.py（机器策略域）。

【固定入口（只读指针）】
- 偏差回路：docs/agents/requirement-intake.md §4
- 不降级判定：docs/agents/quality/governance-nondegradation-flow.md
- 差距审计产物：.planning/documents/governance-gap-audit/（报告 / 最佳实践矩阵 / 补齐路线图；按需创建——2026-12-04 首次产出三交付物，价值耗尽后按工作产物政策清理；下次差距审计时重新物化。FND-02 处置登记 2026-12-08）
- 门禁策略：docs/agents/quality/commit_gate_policy.json 等 *_policy.json
- 覆盖台账：docs/agents/reports/*.jsonl（append-only）

【执行顺序】
1. 聚合本迭代偏差：ID、是否重复、处置建议（无需治理变更 / spec-change / 登记观察）。
2. 强制升级：同类偏差 ≥2 次 → 发起 spec-change；需改门禁规则/策略 JSON/workflow/根契约 → 按目标域走对应通道；根因是提示词与目标模型不符 → 转「必审」。
3. 执行治理变更：docs/design/** 走 design_guard 审批；docs/agents/** 走 PR + registry 登记；机器策略走 PR 审核。
4. 治理不降级校验：变更前后门禁覆盖集合对比，diff 必须为空；新增门禁须满足覆盖集合不变式。
5. 闭环：汇总产物落 .planning/documents/，被采纳条目经确认后按通道 B/C 进入正式体系；原稿不迁入；触发升级条件而未发起治理变更本身登记为新偏差。

【完成判据】所有强制升级条件均已处理；变更走对应治理通道且有记录；门禁覆盖集合 diff 为空；偏差台账与审计日志为 append-only；未闭环项已登记进入下一轮。

【不可违反】禁止以"精简"为名降级门禁；策略 JSON 变更必须 PR 审核；design 域任何写入必须有 design_guard 凭证；规划稿不得直接迁入正式体系。

【输出契约】偏差汇总表 → 升级判定与通道 → 变更记录 → 不降级校验结果 → 未闭环项清单。
```
