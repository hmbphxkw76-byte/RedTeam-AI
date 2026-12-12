---
name: bitui
description: "唤醒词：必退。用于文档退役流水线：命中即按 S0→S6 推进候选核验、类型归类、处置计划、dry-run、落盘、配套动作与验证闭环；一切处置经人工确认计划，零自动删除。"
---

# 必退（文档退役流水线）

## 别名

`/必退`、`文档退役`。

## 固定入口（只读指针，不复制全文）

- 可复制提示词全文：`docs/agents/prompts/wake-words/bitui-retirement-pipeline.md`
- L1 规范：`docs/agents/document-retirement-policy.md`
- 数值权威：`docs/agents/quality/document_retirement_policy.json`
- 覆盖台账：`docs/agents/retirement-coverage-ledger.md`
- 执行器：`scripts/quality/document_retirement.py`

## 参数契约

| 参数 | 形式 | 必填 | 默认 | 约束 |
| --- | --- | --- | --- | --- |
| 退役候选 | 键名「退役候选文档路径清单」 | 是 | — | 相对仓库根路径，逐条列出 |
| 处置档位 | 键名「处置档位」 | 是 | — | deprecate / archive / delete 三选一或多项 |
| 操作人 | 键名「操作人」 | 是 | — | apply --operator 落盘审计记录 |

任一参数缺失 → 先列缺失项清单并请求补全；该暂停点为内嵌确认点，入口 `确认` 不构成豁免。

## 执行顺序

1. 载入可复制全文，按参数契约三项核对；缺失即暂停请求补全。
2. S0 候选核验 → S1 类型归类 → S2 处置计划（`.planning/documents/document-retirement/plans/`）。
3. S3 dry-run → S4 apply --apply → S5 配套人工动作（索引同步、引用清扫、宽限期重算）。
4. S6 验证闭环：verify + docs_registry_gate + agents_md_change_control_gate 全退出 0 才可交付。

## 不可违反

- 零自动删除：扫描只产候选，一切处置经人工确认计划（`apply --plan ... --apply`）。
- audit 日志 append-only，修正走新计划 + 新追加记录。
- 宽限期数值变更须经 PR 审核；`redirect_stub_retention` 未经 spec-change 不得缩短。

## 输出格式

候选核验与类型归类 → dry-run 与 apply 逐项结果 → 配套人工动作清单 → 验证矩阵（命令 + 退出码）→ 闭环确认（registry 状态、audit 行数、宽限期届满日、未闭环项）。
