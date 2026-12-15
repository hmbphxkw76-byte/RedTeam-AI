# Bus 事件治理规范

> 受控工程产物（L1）｜注册：`docs/agents/quality/docs_registry.json`｜主题映射：`docs/README.md` §4
> 登记方：P2 批次 ST-21（S-16）｜**状态**：active（待实现回填见 §5）

## 1. 适用范围

Event Bus 全部行为：BusEvent 发布、订阅、路由、TTL 生命周期。Event Bus 是
Agent 层唯一的异步广播通道；同步控制走委托（见 agent-delegation-governance.md）。

## 2. 发布权限白名单（S-3 实现契约）

- 发布者（source_agent）必须在 AgentRegistry 注册表白名单内，否则 ContractError。
- 事件类型必须落在 BUS 独立命名空间（7 前缀：agent/delegate/budget/asset/
  evasion/defense/task），`is_bus_event()` 判定；BUS 前缀事件不进现有五类
  CoT / 五类运行事件管道（C-10 隔离）。
- payload 只出引用（payload_ref），禁内联内容（与委托同口径）。

## 3. 事件 TTL 与生命周期

- BusEvent.ttl 非负；发布即校验。
- correlation_id 链深度计数：同 correlation 链超 32 次判环（RuntimeError，
  防广播风暴；tests/bus/test_router.py 环路用例）。
- 事件序列 seq 由发布方单调分配；消费方按序确认（ack）。

## 4. 订阅规则（BusRouter）

- 订阅前缀必须属 BUS 命名空间（subscribe 校验）。
- 前缀路由分发：event_type 前缀命中订阅即分发，命中数返回。
- 取消订阅幂等（unsubscribe 未知名返回 False 不抛错）。
- 订阅生命周期随 Agent 注册表：Agent 注销时级联取消其订阅。

## 5. 待实现回填（状态列机制）

| 契约项 | 回填批次 | 状态 |
|---|---|---|
| 命名空间隔离用例 | ST-10（tests/bus/test_events.py） | 已回填 |
| 环路深度用例 | ST-10（tests/bus/test_router.py） | 已回填 |
| TTL 过期清理 | gapped（登记 NEW 扩容项） | 待回填 |

## 6. 违规处置

- 未注册 Agent 发布事件：ContractError + security.* 审计事件。
- 命名空间走私（run.* 前缀事件冒充 BUS 事件）：validate 拒绝。
- 广播风暴（correlation 链超限）：RuntimeError 断路 + 审计。
