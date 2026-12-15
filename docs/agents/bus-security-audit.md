# Agent Bus 安全审计规范

> 受控工程产物（L1）｜注册：`docs/agents/quality/docs_registry.json`｜主题映射：`docs/README.md` §4
> 登记方：P2 批次 ST-22（S-14）｜**状态**：active（基线规范，新增威胁按同模式扩展）

## 1. 用途

对 Agent Bus 三通道（委托/事件/共享状态）的五类威胁各设防护规则 + 审计要求 +
违规处置。每类威胁标注实现契约位置（S-x 与文件路径），实现变更时同步回填
本索引（防文档与实现脱节）。

## 2. 威胁①：消息伪造

**攻击面**：伪造 from_agent/to_agent 冒充已注册 Agent 发起委托或发布事件。

| 项 | 内容 |
|---|---|
| 防护规则 | from_agent/to_agent 必在 AgentRegistry 白名单（身份门）；BusEvent.source_agent 白名单校验；未注册 → ContractError |
| 实现契约 | S-3 `arsenal/bus/delegate.py` validate(registry=...)；S-3 `arsenal/bus/events.py` validate |
| 审计要求 | security.impersonation 事件 + escalation 台账（伪造方、伪造目标、时间戳） |
| 违规处置 | 拒绝 + 审计事件 + 台账登记；连续伪造 → 源 Agent 冻结 |

## 3. 威胁②：事件注入

**攻击面**：向 Event Bus 注入恶意事件（伪造 source_agent 或走私命名空间）。

| 项 | 内容 |
|---|---|
| 防护规则 | event_type 必落 BUS 7 命名空间（is_bus_event 判定）；source_agent 白名单；payload 只出引用 |
| 实现契约 | S-3 `arsenal/bus/events.py` BUS_EVENT_TYPES + validate；S-3 `arsenal/bus/router.py` subscribe 前缀校验 |
| 审计要求 | security.event_injection 事件（注入事件类型、来源、内容哈希） |
| 违规处置 | validate 拒绝 + 审计；命名空间走私 → ContractError |

## 4. 威胁③：共享状态越权读写

**攻击面**：越权改写他人写入的 key，或读取受限前缀内容。

| 项 | 内容 |
|---|---|
| 防护规则 | 写方唯一（written_by 校验）+ 键前缀分级读权限 + content_hash 完整性三层 |
| 实现契约 | S-4 `arsenal/bus/shared.py` SharedBoard.write / read / 前缀表 |
| 审计要求 | security.shared_state 事件（越权方、key、前缀、操作类型） |
| 违规处置 | ContractError + 审计；篡改（哈希失配）→ 安全事件 + 条目冻结 |

## 5. 威胁④：委托深度攻击

**攻击面**：构造超深委托链（depth > 4）耗尽预算或绕过审批。

| 项 | 内容 |
|---|---|
| 防护规则 | depth ≤ 4（REDTEAM_TREE_DEPTH_CAP，policy JSON 数值权威）；超限直接拒绝，不降级放行 |
| 实现契约 | S-6 `arsenal/bus/delegate.py` validate depth_cap；S-6 `arsenal/bus/gates.py` delegate_gates |
| 审计要求 | security.depth_attack 事件（链路径、深度、发起方） |
| 违规处置 | 拒绝 + 审计；深度攻击模式（同源重复）→ 源 Agent 降级 |

## 6. 威胁⑤：预算操纵

**攻击面**：伪造 budget_ref 指向无效分配，或透支消耗绕过双池上限。

| 项 | 内容 |
|---|---|
| 防护规则 | budget_ref 必指向有效分配记录（预算门）；消耗 ≤ 分配；透支检测（budget.overdraft） |
| 实现契约 | S-7 `arsenal/orchestrator/orchestrator.py` allocate/aggregate；S-6 `arsenal/bus/gates.py` 预算门 |
| 审计要求 | security.budget_manipulation 事件（budget_ref、分配记录、消耗差额） |
| 违规处置 | 拒绝 + 审计；透支 → 降级链（跳过 + agent.unavailable） |

## 7. 审计事件汇总

五类威胁统一走 security.* 命名空间事件（BUS_EVENT_TYPES 前缀 security 承载），
escalation 台账登记（classify_failure 三分类映射：agent_unavailable /
budget_exhausted_delegate / gate_rejected）。

## 8. 契约位置索引（实现变更回填锚点）

| 威胁 | S-x | 文件 | 回填状态 |
|---|---|---|---|
| ① 消息伪造 | S-3 | delegate.py / events.py | 已回填（ST-10 用例） |
| ② 事件注入 | S-3 | events.py / router.py | 已回填（ST-10 用例） |
| ③ 越权读写 | S-4 | shared.py | 已回填（ST-10 用例） |
| ④ 深度攻击 | S-6 | delegate.py / gates.py | 已回填（ST-10 用例） |
| ⑤ 预算操纵 | S-6/S-7 | gates.py / orchestrator.py | 部分回填（透支检测待 NEW） |
