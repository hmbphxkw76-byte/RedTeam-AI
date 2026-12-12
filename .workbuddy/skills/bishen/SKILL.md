---
name: bishen
description: "唤醒词：必审。用于提示词审计流水线：命中即按 Step 0–7 冻结原文、四组模式扫描、覆盖台账核对，只出审计报告与建议 diff，绝不自动应用修改。"
---

# 必审（提示词审计流水线）

## 别名

`提示词审计`、`/prompt-audit`、`prompt audit` 是同一入口；既有 `.workbuddy/skills/prompt-audit/SKILL.md` 为原入口，本封装只新增唤醒词。

## 固定入口（只读指针，不复制全文）

- 可复制提示词全文：`docs/agents/prompts/wake-words/bishen-prompt-audit.md`
- 规范：`docs/agents/prompt-audit-standard.md`
- 冻结输入：`docs/agents/prompt-audit/source-prompt-audit.md`
- 覆盖台账：`docs/agents/quality/prompt-audit-coverage-ledger.md`

## 参数契约

| 参数 | 形式 | 必填 | 默认 | 约束 |
|---|---|---|---|---|
| 待审对象 | 位置参数 | 是 | — | 提示词、技能、规则、命令或请求构建代码 |

## 执行顺序

1. 冻结待审原文并记录 SHA-256，逐字节保留。
2. 判定目标模型；无证据的模型行为降为 flag。
3. 四组模式扫描 + keep list + 覆盖台账核对，产出报告与建议 diff。

## 不可违反

- 建议 diff 不自动应用；未获明确同意时零修改。
- 不以未经核验的模型断言作为判定依据。

## 输出格式

仓库内：审计报告 → 建议 diff → 覆盖台账更新 → 待用户确认的应用清单。
跨 IDE（2026-12-12 精简分支）：审计报告 → 建议 diff → 覆盖台账更新项（仓库侧待办）→ 待用户确认的应用清单；开篇声明机器校验未执行。
