# Agent 委托治理规范

> 受控工程产物（L1）｜注册：`docs/agents/quality/docs_registry.json`｜主题映射：`docs/README.md` §4
> 登记方：P2 批次 ST-21（S-16）｜**状态**：active（待实现回填见 §5）

## 1. 适用范围

一切跨 Agent 委托（TaskRequest → TaskResponse）行为。委托是 Agent 层唯一的同步
控制通道；异步广播走 Event Bus（见 bus-event-governance.md），共享数据走
Shared State（见 shared-state-governance.md）。

## 2. 委托三门（delegate_gates，S-6 实现契约）

委托必须顺序通过三门，缺一即拒绝（rejected + error_class）：

| 门 | 校验内容 | 拒绝 error_class | 实现位置 |
|---|---|---|---|
| 身份门 | from_agent/to_agent 均在 AgentRegistry 白名单 | agent_unavailable | `arsenal/bus/delegate.py` validate(registry=...) |
| 预算门 | budget_ref 指向有效分配记录，双池余额充足 | budget_exhausted_delegate | `arsenal/bus/gates.py` delegate_gates |
| 审批门 | 高影响 task_type 须人工确认（内嵌确认点不豁免） | gate_rejected | `arsenal/bus/gates.py` + escalation 三分类 |

- 三门顺序固定：身份 → 预算 → 审批；任一门失败即短路，不再过后续门。
- 深度上限：委托链 depth ≤ 4（`REDTEAM_TREE_DEPTH_CAP`，policy JSON 数值权威，C-13）。
- 深度超限拒绝，不降级放行。

## 3. TaskRequest 必填字段（§8.1 契约）

request_id（uuid4 全局唯一）｜from_agent｜to_agent｜task_type｜payload_ref
（只传工件引用，禁内联大对象）｜budget_ref（双池分配记录）｜scope_ref
（ROE/scope 工件）｜depth（非负整数）｜deadline_ts（ISO-8601 UTC）。

任一字段缺失/非法 → ValueError 拒绝（tests/bus/test_delegate.py 逐字段负向用例）。

## 4. TaskResponse 契约

status 三态：completed / rejected / timeout。rejected 必须携带 error_class
（escalation 三分类之一：agent_unavailable / budget_exhausted_delegate /
gate_rejected）。consumed_budget 非负。result_ref 只出工件引用。

## 5. 待实现回填（状态列机制）

| 契约项 | 回填批次 | 状态 |
|---|---|---|
| 三门逐门拦截用例 | ST-10（tests/bus/test_gates.py） | 回填中 |
| 深度上限用例 | ST-10 | 回填中 |
| 预算双池分配 | ST-8（orchestrator.allocate） | 已回填 |

## 6. 违规处置

- 绕过三门直发委托：治理门拦截 + gate_rejected 事件 + escalation 台账登记。
- 伪造 from_agent：身份门拒绝 + security.* 审计事件。
- 深度攻击（depth > 4）：拒绝 + 审计（详见 bus-security-audit.md 威胁④）。
