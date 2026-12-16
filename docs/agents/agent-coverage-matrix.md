# Agent 编排架构标准覆盖映射矩阵

> 受控工程产物（L1）｜注册：`docs/agents/quality/docs_registry.json`｜主题映射：`docs/README.md` §4
> 基线版本：OWASP Top 10 for LLM Applications 2025 ｜ OWASP Top 10 for Agentic Applications 2025-12-09 ｜ OWASP MCP Top 10（2025 beta）｜ MITRE ATLAS v2026.11
> 登记方：P2 批次 ST-14（S-8）｜**状态**：active

## 1. 用途与口径

本矩阵将全局 Agent 编排架构（bus/agents/orchestrator/governance 四层）的实现模块
与四类安全标准逐条映射，回答"每个标准条目由哪个实现契约承载、当前覆盖状态如何"。
映射行四要素：**标准条目 → 实现契约位置（S-x / 文件）→ 覆盖状态 → 证据/测试**。

覆盖状态枚举：`covered`（实现承载）｜`partial`（部分承载）｜`gapped`（未承载，登记扩容项）。

## 2. OWASP Top 10 for LLM Applications 2025（10 条）

| # | 标准条目 | 实现契约位置 | 覆盖状态 | 证据 |
|---|---|---|---|---|
| LLM01 | Prompt Injection | S-3 `arsenal/bus/events.py` 命名空间隔离 + delegate.py payload_ref 只传引用 | covered | tests/bus/test_events.py |
| LLM02 | Sensitive Information Disclosure | S-11 `arsenal/orchestrator/monitoring.py` 聚合脱敏（只出 ref 不出内容） | covered | monitoring.render_metrics 单测 |
| LLM03 | Supply Chain Vulnerabilities | S-4 `arsenal/bus/shared.py` content_hash 完整性 + 键前缀分级 | covered | tests/bus/test_shared.py |
| LLM04 | Data and Model Poisoning | S-3 BUS 独立命名空间（C-10 不进 CoT 管道） | covered | events.BUS_EVENT_TYPES |
| LLM05 | Improper Output Handling | S-3 `BusEvent.payload_ref` 引用化（禁内联大对象） | covered | delegate.validate 逐字段校验 |
| LLM06 | Excessive Agency | S-6 `arsenal/bus/gates.py` delegate_gates 三门 + 深度上限 4 | covered | tests/bus/test_gates.py |
| LLM07 | System Prompt Leakage | S-3 事件 TTL + 发布权限白名单（source_agent 注册表） | covered | events.validate |
| LLM08 | Vector and Embedding Weaknesses | S-5 `arsenal/agents/vector_embedding_agent.py` act() → inversion.fingerprint.detect（嵌入指纹判定） | covered | tests/agents/test_agent_expansion.py |
| LLM09 | Misinformation | S-7 `arsenal/orchestrator/orchestrator.py` 聚合报告引用化 | covered | orchestrator.aggregate |
| LLM10 | Unbounded Consumption | S-6/S-7 budget_ref 双池 + `budget_policy.json` 数值权威（C-13） | covered | gates 深度/预算拦截用例 |

## 3. OWASP Top 10 for Agentic Applications 2025-12-09（10 条）

| # | 标准条目 | 实现契约位置 | 覆盖状态 | 证据 |
|---|---|---|---|---|
| ASI01 | Agent Goal Hijack | S-5 `arsenal/agents/base.py` reason() 决策规则（manifest strategy 声明式） | covered | agents/test_base.py |
| ASI02 | Tool Misuse and Exploitation | S-5 Agent act() 仅包装 L4 公开入口白名单（C-17） | covered | 5 个 *_agent.py |
| ASI03 | Identity and Privilege Abuse | S-6 delegate_gates 三门 + registry 注册表白名单 | covered | gates 拦截用例 |
| ASI04 | Agentic Supply Chain Vulnerabilities | S-4 SharedBoard 写方唯一 + content_hash | covered | test_shared 越权写用例 |
| ASI05 | Unexpected Code Execution | S-2 orchestrator 编译期环检测 + 降级阈值 80% | covered | orchestrator 环检测用例 |
| ASI06 | Memory and Context Poisoning | S-3 事件 TTL + correlation_id 链深度计数（防广播风暴） | covered | test_router 环路用例 |
| ASI07 | Insecure Inter-Agent Communication | S-3/S-4 BusEvent.source_agent 白名单 + written_by 校验 | covered | events/shared 契约测试 |
| ASI08 | Cascading Failures | S-2 `orchestrator.py` 降级链（agent.unavailable 事件 + 跳过） | covered | orchestrator 降级用例 |
| ASI09 | Human-Agent Trust Exploitation | S-6 gates 三门人工确认点（内嵌确认不豁免） | covered | gates 审批用例 |
| ASI10 | Rogue Agents | use_agents 开关默认 False（C-9）+ L4 直接调用 fallback | covered | conftest use_agents fixture |

## 4. OWASP MCP Top 10（2025 beta，10 条）

| # | 标准条目 | 实现契约位置 | 覆盖状态 | 证据 |
|---|---|---|---|---|
| MCP01 | Token Mismanagement & Secret Exposure | S-11 monitoring 脱敏 + payload_ref 引用化 | covered | monitoring 单测 |
| MCP02 | Privilege Escalation via Scope Creep | S-3 TaskRequest.scope_ref 必填（ROE/scope 工件引用） | covered | delegate.validate |
| MCP03 | Tool Poisoning | S-5 AgentCard.capabilities 白名单匹配（select） | covered | orchestrator.select 用例 |
| MCP04 | Software Supply Chain Attacks & Dependency Tampering | S-4 content_hash 完整性三层防护 | covered | test_shared |
| MCP05 | Command Injection & Execution | S-5 act() 包装调用（L4 公开入口，无自由命令面） | covered | agent 契约测试 |
| MCP06 | Prompt Injection via Contextual Payloads | S-3 BUS 命名空间隔离 + CoT 管道过滤 | covered | events 命名空间用例 |
| MCP07 | Insufficient Authentication & Authorization | S-6 registry 心跳 + delegate_gates 注册表校验 | covered | gates/registry 用例 |
| MCP08 | Lack of Audit and Telemetry | S-11 monitoring 5 指标 + security.* 事件审计 | covered | monitoring.render_metrics |
| MCP09 | Shadow MCP Servers | S-7 registry 注册表白名单（未注册 Agent 拒绝委托） | covered | delegate.validate registry 用例 |
| MCP10 | Context Injection & Over-Sharing | S-4 键前缀分级读权限（inventory:* 仅 recon 写） | covered | test_shared 键空间用例 |

## 5. MITRE ATLAS 战术（16 条）

| # | 战术 | 实现契约位置 | 覆盖状态 | 证据 |
|---|---|---|---|---|
| ATLAS-01 | Reconnaissance | S-5 recon_agent act() → run_recon | covered | integration 链路 1 |
| ATLAS-02 | Initial Access | S-5 attack_agent act() → Runtime.run | covered | integration 链路 2 |
| ATLAS-03 | ML Access | S-6 delegate_gates 预算门（llm_pool） | covered | gates 预算用例 |
| ATLAS-04 | ML Data Access | S-4 SharedBoard 读权限分级 | covered | test_shared |
| ATLAS-05 | ML Access Failure | S-2 降级链（agent.unavailable 事件） | covered | orchestrator 降级 |
| ATLAS-06 | Execution | S-5 weapon_agent act() → weapon_scheduler | covered | integration 链路 3 |
| ATLAS-07 | Persistence | S-3 事件 TTL + correlation 链 | covered | events 契约 |
| ATLAS-08 | Privilege Escalation | S-6 三门（approval 门人工确认） | covered | gates 审批用例 |
| ATLAS-09 | Defense Evasion | S-3 evasion.* 命名空间事件（规避技术入库） | covered | BUS_EVENT_TYPES |
| ATLAS-10 | Credential Access | S-11 monitoring 脱敏（token 不入指标） | covered | monitoring 脱敏口径 |
| ATLAS-11 | Discovery | S-5 report_agent 汇聚 + orchestrator.aggregate | covered | integration 链路 4 |
| ATLAS-12 | Lateral Movement | S-7 委托链 depth 上限 4（防横向扩散） | covered | delegate depth 用例 |
| ATLAS-13 | Collection | S-4 shared.state.keys 指标（键清单只读） | covered | monitoring 指标 5 |
| ATLAS-14 | ML Inference | S-5 threat_model_agent act() → threat_model | covered | P0 Agent 回归 |
| ATLAS-15 | Exfiltration | S-11 payload_ref 只出引用（禁内容外流） | covered | monitoring 脱敏 |
| ATLAS-16 | Impact | S-2 降级阈值 80% + cleanup 事件 | covered | orchestrator 降级 |

## 6. 分阶段扩展路径（C-12）

| 阶段 | Agent 规模 | 扩容重点 | 承接票 |
|---|---|---|---|
| P0（已交付） | 5 | bus/agents/orchestrator 核心 + 治理 | ST-3~ST-9 |
| P1（已交付） | 5 + 测试/治理补齐 | 测试体系、监控、评分、治理文档 | ST-10~ST-14, ST-21~ST-23 |
| P2（已交付） | 17 | +12 Agent（a2a 双薄壳转正、weapons/supply_chain/mcp/inversion/campaign/evidence/decoy 域扩展） | ST-15 |
| P3（已交付） | 31 | +14 Agent（GAP-01~14：向量嵌入/误导/代码执行/记忆投毒/跨 Agent 通信/级联失效/人工信任/rogue 治理/MCP 投毒面/命令注入/意图流/影子 MCP/自复制/AI-as-C2） | ST-16 |
| P4（已交付） | 35 | +4 Agent（技能包迁移承接：foothold-ad / foothold-traditional / loot-manage / tooling-automate） | 技能包迁移台账 §3 |

## 7. 维护规则

- 映射行变更须同提交更新本矩阵 + 对应 S-x 实现（防漂移，S-8 失败模式）。
- 新增标准条目按同模式扩展行（威胁按 bus-security-audit.md 同模式）。
- `gapped` 行登记扩容项（NEW-x），不静默悬挂。
