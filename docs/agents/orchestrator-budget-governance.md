# 编排器预算治理规范

> 受控工程产物（L1）｜注册：`docs/agents/quality/docs_registry.json`｜主题映射：`docs/README.md` §4
> 登记方：P2 批次 ST-21（S-16）｜**状态**：active（待实现回填见 §5）

## 1. 适用范围

GlobalOrchestrator 的 Agent 级预算行为：分配、消耗、回收、透支检测。
预算数值权威外置 `arsenal/contracts/budget_policy.json`（C-13），编排器
只读消费，不新增第三池（C-6）。

## 2. 双池模型（同源数值分层消费）

| 池 | 用途 | 数值来源 |
|---|---|---|
| baseline_pool（默认 0.6） | 常规执行 | budget_policy.json |
| escalation_pool（默认 0.4） | 升级/应急 | budget_policy.json |

- Agent 级分配 = 双池总和按 Agent 数均分（orchestrator.allocate）。
- 委托预算门校验 budget_ref 指向有效分配记录（delegate_gates 预算门）。

## 3. Agent 级生命周期

- **分配**：decompose → sort → allocate 产出每 Agent 分配上限（写
  budget:* 黑板，引用化）。
- **消耗**：TaskResponse.consumed_budget 回填实际消耗；超分配拒绝。
- **回收**：aggregate 回收未消耗预算（budget.recycled 事件），不沉淀。
- **透支检测**：消耗 > 分配 → budget.overdraft 事件 + 治理告警；
  连续透支 → 委托降级（跳过 + agent.unavailable 事件，S-2 降级链）。

## 4. 数值权威外置（C-13）

- 委托深度上限（=4）、写频率阈值、延迟阈值、预算双池比例全部从 policy
  JSON 读取；代码禁硬编码（tests 以 policy 替身验证）。
- policy 变更走治理变更控制（agents-md-change-control 同通道）。

## 5. 待实现回填（状态列机制）

| 契约项 | 回填批次 | 状态 |
|---|---|---|
| 分配用例 | ST-10（tests/orchestrator/test_orchestrator.py） | 已回填 |
| 回收用例 | ST-10 | 已回填 |
| 透支检测 | gapped（登记 NEW 扩容项：预算策略调优） | 待回填 |

## 6. 违规处置

- 预算操纵（budget_ref 伪造）：预算门拒绝 + security.* 审计。
- 透支：budget.overdraft 事件 + 降级链触发。
- 硬编码数值：lint 门禁拦截（policy JSON 唯一权威）。
