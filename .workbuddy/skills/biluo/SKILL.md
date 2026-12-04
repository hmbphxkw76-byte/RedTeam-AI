---
name: biluo
description: "唤醒词：必落。用于任何 docs/** 规范、模板或提示词文档的落地：命中即按 spec-pipeline G0–G9 执行，规范落地与 /spec-pipeline 为别名。"
---

# 必落（规范落地流水线）

## 别名

`规范落地`、`/spec-pipeline`、`/规范落地`、`按流程执行` 是同一入口；既有 `.workbuddy/skills/spec-pipeline/SKILL.md` 为原入口，本封装只新增唤醒词，不改其 G 编号权威。

## 固定入口（只读指针，不复制全文）

- 可复制提示词全文：`docs/agents/prompts/wake-words/biluo-spec-pipeline.md`
- 流程唯一定义：`docs/agents/spec-implementation-pipeline.md`
- 操作视图：`docs/agents/quality/spec-pipeline-implementation-manual.md`
- 既有技能入口：`.workbuddy/skills/spec-pipeline/SKILL.md`

## 参数契约

| 参数 | 形式 | 必填 | 默认 | 约束 |
|---|---|---|---|---|
| 源文档 | 位置参数 | 否 | 当前预览或最近编辑的 `docs/**` 文档 | 必须是规范/模板/提示词类 |
| 实例 id | `--instance <id>` | 否 | 策略中的全部实例 | 对应 `spec_pipeline_policy.json` |

## 执行顺序

1. 读取全文入口，按 G0→G9 推进；G2、G3 的确认点独立执行。
2. G1 冻结源文档并记录 SHA-256；G5 每票 `/tdd` 红→绿；G7 输出 Standards 与 Spec 双轴报告。
3. G9 五联对账等式成立后才收口。

## 不可违反

- 源文档与冻结副本不得就地修改；变更走独立 spec-change。
- G2 seam、G3 工单图确认不被入口确认预豁免。
- 形态合规不等于效果，必须有真实执行证据。

## 输出格式

流程执行记录 → 门禁结果 → 覆盖对账 → 偏差说明。
