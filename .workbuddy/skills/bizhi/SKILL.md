---
name: bizhi
description: "唤醒词：必治。用于治理演进与不降级流水线：命中即按偏差→强制升级→目标域分流→覆盖集合不变式校验→闭环执行；禁止以精简为名降级门禁。"
---

# 必治（治理回路）

## 别名

`治理回路`、`/治理` 是同一入口的用户可达别名；不触发独立分支。

## 固定入口（只读指针，不复制全文）

- 可复制提示词全文：`docs/agents/prompts/wake-words/bizhi-governance-loop.md`
- 偏差回路：`docs/agents/requirement-intake.md` §4
- 不降级判定：`docs/agents/quality/governance-nondegradation-flow.md`
- 门禁策略：`docs/agents/quality/commit_gate_policy.json` 等 `*_policy.json`

## 参数契约

| 参数 | 形式 | 必填 | 默认 | 约束 |
|---|---|---|---|---|
| 偏差 / 门禁变更 / 治理差距 | 位置参数 | 是 | — | 由「全跑」F7 转入时也须给出偏差清单 |

## 执行顺序

1. 聚合偏差，按同类 ≥2 次触发强制升级判定。
2. 按目标域分流：design 域走 design_guard；agents 域走 PR + registry；机器策略走 PR 审核。
3. 变更前后门禁覆盖集合对比，diff 必须为空；未闭环项登记进入下一轮。

## 不可违反

- 策略 JSON 变更必须 PR 审核；design 域任何写入必须有 design_guard 凭证。
- 规划稿不得直接迁入正式体系。
- 触发升级条件而未发起治理变更本身登记为新偏差。

## 输出格式

偏差汇总表 → 升级判定与通道 → 变更记录 → 不降级校验结果 → 未闭环项清单。
