---
name: bishe
description: "唤醒词：必设。用于研究→架构设计对齐流水线：命中即按 S0–S7 + §8 变更分流执行，架构类变更必须经 design_guard 批准后才写入。"
---

# 必设（研究→架构设计对齐流水线）

## 别名

`/必设`、`必设流水线` 是同一入口的用户可达别名；不触发独立分支。

## 固定入口（只读指针，不复制全文）

- 可复制提示词全文：`docs/agents/prompts/wake-words/bishe-design-pipeline.md`
- 流程定义：`docs/agents/research-design-alignment.md`
- 校验规则：`docs/design/alignment/validation-rules.md`
- 审批闸门：`.workbuddy/skills/research/scripts/approval/design_guard.py`

## 参数契约

| 参数 | 形式 | 必填 | 默认 | 约束 |
|---|---|---|---|---|
| 研究文档或设计变更请求 | 位置参数 | 否 | 最近输入中的对应文档/请求 | 前置研究门必须 PASS |

## 执行顺序

1. 读取全文入口，按 S0–S7 与 §8 变更分流执行。
2. 先 `design_alignment verify`，确认证据词命中率 ≥0.6 且阻塞为 0。
3. 命中架构信号走 `design_guard submit → approve → execute`；增强类自动放行。
4. 写入后重新 sync + verify，核对结构签名不变。

## 不可违反

- 架构变更未批准零写入。
- §20 托管区块禁止手工编辑；删除研究条目触发 REG-MISSING。
- design_guard approve 是独立人工确认点，不被入口确认预豁免。

## 输出格式

verify 终判 → 对齐统计 → 变更分类 → 审批凭证 ID → 写入摘要 → 阻塞项 → 下一步提示「可接必落」。
