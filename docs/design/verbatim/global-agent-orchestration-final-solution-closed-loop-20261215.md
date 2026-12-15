# 全局 Agent 编排分布式架构重构 — 整体最终解决方案（问题解决完整闭环）

> **状态**：working（工作产物，仅存 `.planning/`，不入库）
> **日期**：2026-12-15
> **唤醒词**：`必解`
> **L1 规范**：`docs/agents/closed-loop-problem-solving.md`
> **校验器**：`scripts/quality/closed_loop_gate.py`
> **整合输入**：`.planning/agent-bus-architecture-closed-loop-20261215.md`（Agent Bus 架构）+ `.planning/governance-and-remaining-sync-optimization-closed-loop-20261215.md`（治理与同步优化合并版）+ `.planning/agent-global-diagram-optimization-closed-loop-20261215.md`（Agent 全局图对齐 OWASP/ATLAS）
> **效力声明**：本文档为三份前置方案的统一收敛稿，定位为唯一权威实施蓝图；生效后三份前置方案标记 superseded（处置步骤见 ST-1），其可复用交付物定义全部并入本文档的 S-x/ST-x 体系。

---

## 零、目标架构总纲（设计基线）

### 0.1 四层分布式架构

将 RedTeam-AI 由「声明式技能 + 单一确定性 Runtime」改造为「全局 Agent 编排多个独立子 Agent」的分布式架构，四层职责如下：

```
┌────────────────────────────────────────────────────────────────────────┐
│ L1 全局编排层  GlobalOrchestrator（arsenal/orchestrator/）               │
│   decompose（任务分解）→ sort（DAG 拓扑 + 环检测）→                       │
│   select（AgentCard 能力匹配路由）→ allocate（双池预算分配/回收）→         │
│   aggregate（结果聚合 + Agent 不可用降级）                                │
├────────────────────────────────────────────────────────────────────────┤
│ L2 通信总线层  Agent Bus（arsenal/bus/）                                 │
│   Command Bus：TaskRequest/TaskResponse 同步直达（9+6 字段契约）          │
│   Event Bus：  BusEvent 异步发布/订阅（独立事件命名空间）                  │
│   Shared State：SharedEntry 黑板（写方唯一 + content_hash 校验）          │
│   Transport：  MessageTransport Protocol（InMemory / File 双实现）        │
│   Router：     订阅管理与事件路由                                         │
│   Gates：      delegate_gates（复用 tool→supervision→approval 三门）      │
├────────────────────────────────────────────────────────────────────────┤
│ L3 子智能体层  Sub-Agents（arsenal/agents/）                             │
│   P0×5：Recon / Attack / Weapon / Report / ThreatModel                   │
│   P1×12：a2a 双薄壳转正 + weapons/supply_chain/mcp/inversion 等域扩展     │
│   P2×14：OWASP/ATLAS 缺口 Agent（GAP-01~14）→ 终态 31 个（上限 35）       │
│   每个 Agent：observe()→reason()→act() 自主循环 + AgentCard 注册          │
├────────────────────────────────────────────────────────────────────────┤
│ L4 执行底座层（现有 15 个 arsenal 子包，零破坏保留）                       │
│   core(Runtime/EventLog/CLI) planner(三门) weapons(双池) recon           │
│   reporting threat_model governance contracts adapters backends          │
│   campaign infrastructure inversion mcp supply_chain                     │
└────────────────────────────────────────────────────────────────────────┘
```

依赖方向单一：L1→L2、L1→L3（经注册表）、L3→L2、L3→L4；L3 内部子 Agent 之间零直接 import，仅经 L2 三通道交互。

### 0.2 多智能体协作机制（三通道模型摘要）

| 通道 | 契约 | 语义 | 独立性保障 |
|---|---|---|---|
| Command Bus | `TaskRequest`（9 字段）/`TaskResponse`（6 字段）frozen dataclass | 同步委托：编排器→子 Agent、子 Agent→子 Agent | 只传引用（payload_ref/result_ref），不传活对象 |
| Event Bus | `BusEvent`（7 字段）+ 独立命名空间 | 异步发布/订阅：状态变更广播 | 发布权限 = 注册表白名单；不触发现有 5 类 CoT 消费者 |
| Shared State | `SharedEntry`（6 字段）黑板 | 跨 Agent 状态共享：资产清单/预算余额/规避技术库 | 写方唯一（written_by 校验）+ content_hash 防篡改 + 键前缀读权限分级 |

委托必过治理门：任一委托经 `delegate_gates()` 复用 `_pre_gates` 三门序列，未过门返回 `rejected`；委托深度 ≤ 4。完整协议字段表与时序见「八、多智能体协作协议规范」。

### 0.3 现状勘察证据基线（2026-12-15 实测）

| 证据点 | 位置 | 现状 |
|---|---|---|
| 单技能 CLI 入口 | `arsenal/core/cli.py:70-71`（`run --skill`）、`:981`（main） | 无跨技能编排子命令 |
| 确定性执行循环 | `arsenal/core/runtime.py:586`（Runtime.run）、`:694`（for step in plan） | 无自主决策分支 |
| 事件模型 | `arsenal/core/events.py:27-33`（RUN_EVENT_TYPES 5 类）、`:20-26`（COT_TYPES 5 类） | 无 bus 命名空间 |
| 三门治理 | `arsenal/planner/planner.py:117-138`（_pre_gates）、`:62`（PlanRunner）、`:83`（run_plan） | 仅单技能内部门 |
| 技能装载 | `arsenal/planner/skills.py:53`（load_skill）、`:105`（strategy 字段）、`:137`（list_skills，10 技能包） | 声明式 manifest，非智能体 |
| A2A 原型 | `arsenal/campaign/a2a.py:58`（AgentCard）、`:114`（LocalRegistry）、`:141`（Orchestrator）、`:176`（local_transport） | 攻击薄壳定位（a2a-03/a2a-05），非生产通信层 |
| campaign 编排 | `arsenal/campaign/runner.py:47`（execute_plan）、`:106`（run_attack） | 单 campaign 内串联 |
| 场景注册表 | `scenarios/registry.py:17-18`（ScenarioSpec frozen dataclass） | 无 depends_on 依赖字段 |
| 武器双池预算 | `arsenal/weapons/weapon_scheduler.py:284-302`（baseline_pool/escalation_pool 读 budget_policy.json）、`:42`（CompositionCycleError） | 武器级，无 Agent 级分配 |
| 失败分类 | `arsenal/governance/escalation.py:46-74`（classify_failure：defense/params/infra/protocol） | 无 Agent 委托失败分类 |
| 测试框架 | `tests/conftest.py`（仅 `_isolate_process_state` autouse fixture）；`tests/` 无 bus/agents/orchestrator 目录；`tests/contracts/multi-agent/` 仅覆盖 a2a 薄壳 | 无 Agent 层测试与开关 |
| 规划产物 | `.planning/` 三份前置方案 + 约 30 个一次性运行日志（b*.log、full-*.log、g*.txt、v1/v2-*.log、tongqing-pytest*.txt 等） | 冗余工作产物待治理 |
| 治理注册表 | `docs/agents/quality/docs_registry.json`（根目录无 docs_registry.json）；`docs/agents/quality/directory_policy.json` 存在 | 新层文档未注册 |

### 0.4 行业标准对齐定位

编排模式 = Orchestrator-Worker（业界 supervisor 模式）+ 黑板（Shared State）+ 事件驱动（Event Bus）三模式组合；协议语义对齐 A2A Agent Card（复用 `a2a.py:58` AgentCard 先例）与 MCP 工具接入（现有 `arsenal/mcp/`）；安全治理对齐 OWASP Agentic ASI07（不安全智能体间通信 → 白名单 + 深度上限 + 预算引用校验）；作战覆盖对齐 MITRE ATLAS v2026.11 战术链与 OWASP LLM/ASI/MCP Top 10（31 Agent 全局图，映射表落为受控工程产物）。

---

## 一、输入区

### {{上次问题描述}} = 三份前置规划文档分别定义了 Agent Bus 通信层（arsenal/bus/ 6 文件 + agent 包装层 + Global Orchestrator，约束为独立 repo 开发）、治理与 CI/CD 同步优化（18 个子项：委托治理、事件治理、共享状态治理、预算治理、校验器扩展、测试门禁、可观测性、安全审计）、Agent 全局图扩容（14 个新增 Agent 对齐 OWASP LLM/Agentic/MCP Top 10 与 MITRE ATLAS v2026.11，终态 31 个 Agent）。三者独立成稿、口径不一：bus 方案定位独立 repo，图优化方案定位现仓库 17→31 扩容，治理方案横跨两者且 ST 依赖交叉。用户现在要求以单一整体方案对当前 RedTeam-AI 项目做架构重构，改造为全局 Agent 编排多个独立子 Agent 的分布式架构，统一收敛架构设计、协作机制、目录规范、迁移路径与验收标准。

### {{问题子项清单}} = SUB-1 三份前置方案口径分裂（独立 repo vs 现仓库扩容 vs 治理同步），无统一权威架构决策与收敛稿；SUB-2 无全局编排器：CLI 一次仅跑一个技能（`arsenal/core/cli.py:70-71`），campaign 编排仅限单 campaign 内（`arsenal/campaign/runner.py:106`），无任务分解、依赖排序、Agent 选择、预算分配、结果聚合；SUB-3 无标准化智能体间通信协议：事件模型仅 5 类运行事件（`arsenal/core/events.py:27-33`），无 TaskRequest/TaskResponse 消息契约，a2a.py Transport 为测试薄壳 callable 非生产协议；SUB-4 无共享状态层：跨 Agent 数据仅靠文件落盘与 handoff_schema.json（仅武器间升级用途），无黑板模式；SUB-5 技能非智能体：`arsenal/planner/skills.py:53` load_skill 读声明式 manifest，`arsenal/core/runtime.py:694` 确定性 for 循环执行，无 observe/reason/act 自主循环；SUB-6 治理门不覆盖 Agent 间委托：`arsenal/planner/planner.py:117` _pre_gates 仅单技能内部门；`arsenal/governance/escalation.py:46` 失败分类仅武器语义，无委托失败分类；SUB-7 无智能体状态管理：Runtime 实例用完即弃，无 Agent 生命周期状态机、注册表与 Agent 级预算分配回收；SUB-8 Agent 全局图无标准覆盖映射权威：31 Agent 目标（OWASP LLM/ASI/MCP Top 10 + MITRE ATLAS v2026.11）未与现有 10 个技能包建立映射，未落为受控工程产物，无分阶段扩展路径；SUB-9 测试体系未含 Agent 层：tests/ 无 bus/agents/orchestrator 目录，conftest.py 无 use_agents 开关，确定性断言与自主循环冲突未隔离；SUB-10 目录结构无 Agent 架构落位与冗余清理规范：新增层落位未定，.planning/ 约 30 个一次性运行日志冗余，三份前置方案待收敛归档，根目录 mvp-generation-prompt-template.md 归属待复核，死代码无扫描基线；SUB-11 可观测性缺失：无 Agent 运行状态、委托链路、预算消耗、总线延迟、共享状态的监控指标接口；SUB-12 迁移路径缺失：manifest → Agent 无迁移规范，10 个技能包如何升级为子 Agent、P0→P1→P2 分阶段节奏未定义；SUB-13 无 Agent 级评分维度：评分仅覆盖单步观测，无自主决策有效性、委托响应延迟、Shared State 贡献度三维度；SUB-14 通信通道安全审计规范缺失：消息伪造、事件注入、共享状态越权读写、委托深度攻击、预算操纵五类威胁无基线审计文档；SUB-15 校验器无 Agent 间委托专项校验：closed_loop_gate.py 仅做通用 SUB 链结构校验，无委托深度/预算引用链的专项判定；SUB-16 四域治理规则未落为受控工程产物：委托/事件/共享状态/预算治理规则内嵌于方案正文与实现契约，docs/agents/ 无对应权威文档且未注册。

### {{根因清单}} = RC-1 编排入口为单技能 CLI 且 campaign 编排域受限（`arsenal/core/cli.py:70-71` run --skill、`:981` main 无编排子命令；`arsenal/campaign/runner.py:47,106` execute_plan/run_attack 仅单 campaign 内串联）；RC-2 事件与状态机制为单进程内五类事件、无消息契约与共享状态层（`arsenal/core/events.py:27-33` RUN_EVENT_TYPES=run.started/run.finished/plan.dry_run/approval/cleanup；arsenal/contracts/handoff_schema.json 仅武器间升级）；RC-3 智能体间交互仅有攻击薄壳原型（`arsenal/campaign/a2a.py:141` Orchestrator.delegate_to_role、`:114` LocalRegistry、`:176` local_transport），语义定位为 a2a-03 冒充/a2a-05 投毒攻击模拟，非生产通信与编排设施；RC-4 技能执行体为确定性步骤循环且技能为声明式数据（`arsenal/core/runtime.py:694` for step in plan、`arsenal/planner/skills.py:53` load_skill 读 manifest）；RC-5 治理门序列与失败分类均为单技能武器语义（`arsenal/planner/planner.py:117-138` _pre_gates 三门；`arsenal/governance/escalation.py:46-74` classify_failure 返回 defense/params/infra/protocol）；RC-6 预算管理为武器级双池且无 Agent 级分配层（`arsenal/weapons/weapon_scheduler.py:284-302` 从 arsenal/contracts/budget_policy.json 读 baseline_pool/escalation_pool，代码不硬编码 0.6/0.4）；RC-7 测试框架为单技能确定性设计（tests/conftest.py 无 use_agents fixture，仅 _isolate_process_state autouse；tests/ 无 bus/agents/orchestrator 目录；tests/contracts/multi-agent/ 仅覆盖 a2a 薄壳）；RC-8 三份前置规划文档各自定义交付边界且互相冲突（bus 方案约束 C-6 独立 repo 开发；图优化方案约束 C-1 现仓库保留 17 Agent 扩至 31；治理方案 18 子项横跨两层），目录建议冲突（独立 repo 树 vs 现仓库扩展）；RC-9 场景注册表无依赖表达（`scenarios/registry.py:17-18` ScenarioSpec frozen dataclass 无 depends_on 字段，静态注册表无 DAG）；RC-10 无生命周期与可观测性设施（无 Agent 注册表与状态机，运行可见性仅 EventLog 落盘事件，无监控指标接口）；RC-11 标准覆盖映射未工程化（31 Agent 映射表仅存在于图优化方案文档正文，未落为受控工程产物，未注册 docs/agents/quality/docs_registry.json）；RC-12 目录治理未覆盖新架构落位与冗余清理（新增 bus/agents/orchestrator 目录未定归属；.planning/ 约 30 个一次性运行日志（b*.log/full-*.log/g*.txt/v1-v2-*.log/tongqing-pytest*.txt/pytest-output.txt 等）与三份前置方案、根目录 mvp-generation-prompt-template.md 待处置；死代码无 vulture 扫描基线）；RC-13 无迁移规范（10 个技能包无对应 Agent 类与迁移路径，manifest skill_type/steps/strategy 到 Agent observe/reason/act 的映射规则未定义）；RC-14 评分维度为步骤级（`arsenal/core/runtime.py:31` 导入 `arsenal/governance/scoring.py` 的 score_observation 对单步观测评分，无 Agent 级维度模块）；RC-15 通信通道无安全审计规范（全仓无 bus-security-audit 类受控文档；`arsenal/campaign/a2a.py:70-111` 冒充/投毒仅有攻击薄壳语义，无防护与审计基线）；RC-16 校验器无委托场景专项校验（`scripts/quality/closed_loop_gate.py:113-132` G2 仅按 SUB 链做通用结构校验，无委托深度/预算引用链专项判定）；RC-17 四域治理规则未落为受控文档（委托/事件/共享状态/预算治理规则仅存在于前置方案正文与本文档 S-3/S-4/S-6/S-7 契约描述，`docs/agents/` 无对应权威文档、`docs/agents/quality/docs_registry.json` 无注册条目）。

### {{影响范围}} = 新增 `arsenal/bus/`（7 文件：__init__/events/delegate/shared/transport/router/gates）；新增 `arsenal/agents/`（P0 阶段 7 文件：__init__/base + 5 个核心 Agent；P2 终态 ≤33 文件）；新增 `arsenal/orchestrator/`（3 文件：__init__/orchestrator/monitoring）；现有文件改动 ≤10 个且每文件 ≤50 行：`arsenal/governance/escalation.py`（≤50 行）、`arsenal/core/events.py`（≤5 行）、`arsenal/core/cli.py`（≤30 行）、`scenarios/registry.py`（≤10 行）、`tests/conftest.py`（≤10 行）、`README.md`、`docs/README.md`、`docs/agents/quality/docs_registry.json`（注册条目）、`scripts/quality/closed_loop_gate.py`（委托专项扩展单列 ≤200 行，独立函数，不计入 ≤50 行/文件上限）；新增 `tests/bus/`、`tests/agents/`、`tests/orchestrator/`、`tests/integration/` 四个测试目录（≤14 个测试文件）；新增 `scripts/benchmark/bus_performance.py`、`arsenal/governance/agent_scoring.py`（≤200 行独立模块）；新增受控文档 `docs/agents/agent-coverage-matrix.md`、`docs/agents/skill-to-agent-migration.md`、4 份治理文档（agent-delegation-governance/bus-event-governance/shared-state-governance/orchestrator-budget-governance）、`docs/agents/bus-security-audit.md`，注册条目增量合计 = 7；`.planning/` 内三份前置方案标记 superseded 并归档至 `.planning/archive/`，约 30 个一次性运行日志清单化处置；`skills/` 10 个技能包按迁移规范分三阶段 Agent 化（manifest 保留为声明式来源，不删除）。

### {{已知约束条件}} = C-1 现有 15 个 arsenal 子包为 L4 执行底座零破坏保留：Runtime 确定性循环、_pre_gates 三门本体、武器双池、recon/reporting/threat_model 执行体均不修改语义，Agent 层为增量包装且保留直接调用路径 fallback；C-2 遵循 Protocol 注入模式（ApproverFn `planner.py:27`、Transport `a2a.py:53` 先例），核心逻辑零 IO，IO 经注入 transport 兑现，测试替身走内存（InMemoryTransport）；C-3 消息契约用 frozen dataclass（与 ApprovalRequest/GateOutcome/AgentCard/ScenarioSpec 同模式）；C-4 定位于现仓库内演进（收敛 bus 方案独立 repo 设定），不新建仓库；scenarios/ 顶层包路径保留（SCENARIOS-PATH-GUARD 门禁约束），不移动场景代码；C-5 Agent 间委托必过现有 _pre_gates 三门序列（gates.py 仅做适配层，不修改 _pre_gates 本体），委托深度上限 4（REDTEAM_TREE_DEPTH_CAP），阈值从 policy 读取禁止硬编码；C-6 预算数值权威为 arsenal/contracts/budget_policy.json 双池（baseline_pool/escalation_pool），Agent 级分配为双池上层划分，不新增第三池，禁止硬编码 0.6/0.4；C-7 新增路径创建/移动/重命名前必须过 `scripts/scaffold/new_path.py` 预检（AGENTS.md Directory structure governance；仅预检，加 --apply 才写入）；C-8 现有门禁策略不降级：commit_gate_policy.json 不新增不删减策略项；closed_loop_gate.py 如扩展须保持单技能闭环校验回归 100% PASS；C-9 use_agents 开关默认 False，现有确定性测试行为不变（向后兼容）；C-10 事件扩展新类型独立命名空间（agent.*/delegate.*/budget.*/asset.*/defense.*/evasion.*/task.*），不触发现有五类 CoT 与五类运行事件消费者语义；C-11 清理动作零自动删除：.planning/ 冗余日志与三份前置方案逐项人工确认清单后处置，代码删除仅对扫描证据确认的死代码逐项执行并过目录预检；C-12 Agent 总数上限 35，分三阶段：P0=5 核心、P1=17、P2=31；C-13 数值权威外置：委托深度、写频率、延迟阈值等全部从 policy JSON 读取，禁止硬编码；C-14 新增受控文档必须同提交注册 `docs/agents/quality/docs_registry.json` 并更新 `docs/README.md` §4 主题映射。

### {{验收基准}} = 方案文档通过 closed_loop_gate.py G0-G7 全部校验（退出码 0）；P0 核心层新增文件 ≤16 个、新增代码 ≤2000 行；现有文件改动 ≤10 个且每个 ≤50 行；Agent 数量 P0=5、P1=17、P2=31 且 ≤35；治理门拦截率 100%（未过门委托 0 执行）、委托深度 ≤4 强制生效；Command Bus 端到端延迟 <1ms（内存）/ <10ms（文件）、Event Bus 吞吐 ≥1000 events/s；Shared State 写方唯一校验率 100%、越权读拦截率 100%；use_agents 默认 False 且现有测试回归 100% PASS；31 Agent 对 OWASP LLM/ASI/MCP Top 10 覆盖率 100%、ATLAS 16 战术覆盖率 100%、关键技术覆盖率 ≥80%；监控指标 = 5 个；三份前置方案 superseded 标记率 100%、冗余日志处置清单执行率 100%；死代码删除项 100% 具备扫描证据与预检记录；迁移规范含 ≥3 个映射示例且 10 个技能包台账 100% 登记；Agent 级评分维度 = 3 且现有评分测试回归 100% PASS；安全审计威胁覆盖 = 5 类；四域治理受控文档 = 4 份且每份 ≤300 行、注册条目增量合计 = 7；closed_loop_gate.py 委托专项扩展 ≤200 行（单列）且单技能闭环回归 100% PASS。

---

## 二、编号与映射总则

编号体系：根因 RC-x ｜ 子项 SUB-x ｜ 约束 C-x ｜ 方案 S-x ｜ 实施步骤 ST-x ｜ 验证项 V-x ｜ 新增问题 NEW-x

映射链规则：每条 SUB-x 必须可追溯至 ≥1 条 RC-x，并经 ≥1 条 S-x → ≥1 条 ST-x → ≥1 条 V-x 闭环。

---

## 三、模块 A：解决方案生成

### 表 A-1 方案映射总表

| RC-x | SUB-x | S-x | 方案概述 | 量化预期（指标+阈值） | 依据约束 |
|---|---|---|---|---|---|
| RC-8 | SUB-1 | S-1 | 统一架构决策：现仓库四层架构（L1 编排/L2 总线/L3 子智能体/L4 执行底座）为唯一权威；本文档为收敛稿，三份前置方案标记 superseded 归档；独立 repo 设定废止 | 前置方案 superseded 标记率 100%（=3 份）；权威蓝图文档数 = 1 | C-4, C-11 |
| RC-1, RC-9 | SUB-2 | S-2 | 新增 GlobalOrchestrator（arsenal/orchestrator/orchestrator.py）：decompose/sort/select/allocate/aggregate 五方法；scenarios/registry.py ScenarioSpec 增加 depends_on 字段构建 DAG；拓扑排序复用 CompositionCycleError 模式做环检测；Agent 不可用降级路径 | 编排器方法数 = 5；depends_on 字段存在 = true；环检测拒绝率 100%；降级场景覆盖 ≥3 种 | C-1, C-13 |
| RC-2, RC-3 | SUB-3 | S-3 | 新增 Agent Bus 双通道（arsenal/bus/）：Command Bus（TaskRequest 9 字段/TaskResponse 6 字段 frozen dataclass）+ Event Bus（BusEvent 7 字段 + BUS_EVENT_TYPES 独立命名空间 ≥7 种）+ MessageTransport Protocol（5 方法，InMemory/File 双实现）+ BusRouter 订阅路由 | Protocol 方法数 = 5；双实现一致率 100%；新增事件类型 ≥7 且现有 5 类不变；Command 延迟 <1ms（内存）/<10ms（文件） | C-2, C-3, C-10 |
| RC-2 | SUB-4 | S-4 | 新增 Shared State 黑板（arsenal/bus/shared.py）：SharedEntry 6 字段（key/value/written_by/content_hash/timestamp/ttl），写方唯一校验、content_hash 防篡改、键前缀读权限分级（inventory:* 公开、budget:* 仅 orchestrator、defense:* 仅 report） | SharedEntry 字段数 = 6；写方唯一校验率 100%；越权读拦截率 100% | C-2, C-3, C-13 |
| RC-4 | SUB-5 | S-5 | 新增 Agent 抽象基类（arsenal/agents/base.py）：observe()/reason()/act() 三方法自主循环；AgentCard 注册（复用 a2a.py AgentCard 先例）；现有 Runtime/run_recon/weapon_scheduler/report_gen/threat_model 作为 act() 执行工具被包装，直接调用路径保留 fallback | 基类方法数 = 3；P0 Agent 实现数 = 5；现有执行体直接调用路径回归 100% PASS | C-1, C-2, C-3 |
| RC-5 | SUB-6 | S-6 | 新增 delegate_gates 委托治理适配（arsenal/bus/gates.py）：复用 _pre_gates 三门序列，未过门返回 TaskResponse(status=rejected)；委托深度 ≤4；arsenal/governance/escalation.py 新增 agent_unavailable/budget_exhausted_delegate/gate_rejected 三类失败分类（≤50 行独立分支） | 治理门拦截率 100%（未过门委托 0 执行）；深度上限强制率 100%；新增失败分类 = 3；escalation 改动 ≤50 行 | C-1, C-5, C-13 |
| RC-6, RC-10 | SUB-7 | S-7 | 新增 Agent 生命周期与注册表（arsenal/agents/base.py 内 AgentRegistry：register/unregister/heartbeat，复用 LocalRegistry 先例）：状态机 idle/running/completed/failed；Agent 级预算分配回收（读 budget_policy.json 双池做上层划分，Agent 完成后未消耗预算回收，委托前余额校验） | 注册表三方法存在 = true；状态机状态数 = 4；预算回收率 100%；透支委托拒绝率 100% | C-2, C-6, C-13 |
| RC-11 | SUB-8 | S-8 | OWASP/ATLAS 映射表落为受控工程产物 docs/agents/agent-coverage-matrix.md（LLM/ASI/MCP 各 10 条 + ATLAS 16 战术逐条映射 Agent），注册 docs_registry.json；P1 扩容 12 个（17 终态）、P2 扩容 14 个（31 终态，GAP-01~14），每批次 ≤7 个 | 映射覆盖率：LLM/ASI/MCP 各 = 100%、ATLAS 16 战术 = 100%、关键技术 ≥80%；Agent 数 P1=17、P2=31、上限 35 | C-12, C-14 |
| RC-7 | SUB-9 | S-9 | 测试体系：新增 tests/bus/（6 文件）、tests/agents/（3 文件）、tests/orchestrator/（1 文件）、tests/integration/（4 文件 5 链路）；tests/conftest.py 增加 use_agents fixture（默认 False）；Agent 行为用契约测试（输入→输出映射）替代确定性断言，全部经 InMemoryTransport 替身 | 测试文件数 = 14；use_agents 默认 = False；现有测试回归 100% PASS；集成链路 = 5 条全 PASS | C-2, C-8, C-9 |
| RC-12 | SUB-10 | S-10 | 目录规范与清理：新增层落位（arsenal/bus/、arsenal/agents/、arsenal/orchestrator/、tests 四目录）全部过 new_path.py 预检；三份前置方案 superseded 归档 .planning/archive/；约 30 个一次性运行日志清单化处置；根目录 mvp-generation-prompt-template.md 归属复核；vulture 死代码扫描基线 → 证据化逐项删除 | 新目录预检通过数 = 7；superseded 标记率 100%；日志处置清单执行率 100%；死代码删除项证据覆盖率 100% | C-7, C-11 |
| RC-10 | SUB-11 | S-11 | 新增 arsenal/orchestrator/monitoring.py：5 个只读指标（agent.status/delegation.chain/budget.consumption/bus.latency/shared.state.keys），JSON 输出，聚合脱敏不暴露 payload | 监控指标数 = 5；接口只读（无状态修改路径）= true | C-2, C-13 |
| RC-13 | SUB-12 | S-12 | 新增受控文档 docs/agents/skill-to-agent-migration.md：manifest skill_type→Agent 类、steps→observe()、strategy→reason() 的映射规范，含 ≥3 个迁移示例；10 个技能包迁移状态台账（P0/P1/P2 节奏），manifest 保留为声明式来源 | 迁移示例数 ≥3；技能包台账登记率 100%（=10）；manifest 文件保留率 100% | C-1, C-14 |
| RC-14 | SUB-13 | S-13 | 新增 arsenal/governance/agent_scoring.py：AgentScore frozen dataclass 三维度（decision_effectiveness 自主决策有效性 / delegation_latency 委托响应延迟 / shared_state_contribution 共享状态贡献度），独立模块不修改现有 score() | AgentScore 字段数 = 3；现有评分测试回归 100% PASS | C-1, C-2 |
| RC-15 | SUB-14 | S-14 | 新增受控文档 docs/agents/bus-security-audit.md：消息伪造/事件注入/共享状态越权读写/委托深度攻击/预算操纵五类威胁的防护规则与审计要求（与 S-3/S-4/S-6/S-7 实现契约逐条对应），注册 docs_registry | 威胁覆盖 = 5 类；注册条目增量 = 1 | C-11, C-14 |
| RC-16 | SUB-15 | S-15 | 扩展 scripts/quality/closed_loop_gate.py：新增独立函数 validate_agent_delegation_closed_loop()（≤200 行）识别 TaskRequest/TaskResponse 闭环文档并校验委托深度/预算引用链；现有单技能校验路径不变 | 扩展行数 ≤200（单列）；单技能闭环回归 100% PASS | C-8 |
| RC-17 | SUB-16 | S-16 | 新增 4 份治理受控文档（agent-delegation-governance / bus-event-governance / shared-state-governance / orchestrator-budget-governance，每份 ≤300 行），规则与 S-3/S-4/S-6/S-7 实现契约一一对应（文档 = 权威规范，实现 = 执行层），注册 docs_registry 与 docs/README.md §4 | 治理文档 = 4 份；注册条目增量 = 4 | C-14 |

### 表 A-2 方案明细

| S-x | 完整方案描述 | 风险 | 回滚方案 | 残余风险 |
|---|---|---|---|---|
| S-1 | 本文档登记为全局 Agent 编排架构唯一权威蓝图；`agent-bus-architecture-closed-loop-20261215.md`、`governance-and-remaining-sync-optimization-closed-loop-20261215.md`、`agent-global-diagram-optimization-closed-loop-20261215.md` 三份前置方案头部追加 superseded 标记（指向本文档路径）后移入 `.planning/archive/`；架构决策固定为现仓库内四层演进（L1/L2/L3/L4），废止独立 repo 设定；后续一切 Agent 架构变更以本文档 ST-x 体系为基线做增量闭环 | 本文档与三份前置方案的可复用定义可能存在细节偏差 | 以本文档表 A-1/A-2 的 S-x 定义为准，前置方案仅作历史依据；冲突项在 ST-1 归档时逐条核对登记 | 低（收敛稿先行，实施以本文档为唯一依据） |
| S-2 | `arsenal/orchestrator/orchestrator.py` 定义 GlobalOrchestrator 类五方法：decompose(读 ScenarioSpec.depends_on 构建 DAG)→sort(拓扑排序，环依赖抛 CompositionCycleError 同模式异常)→select(按 AgentCard.capabilities 与 task_type 匹配路由)→allocate(读 budget_policy.json 双池为每个 Agent 划分预算上限)→aggregate(汇总 TaskResponse，生成 run 级聚合报告)；Agent 不可用降级：select 阶段检查 AGENT_REGISTRY，不可用 Agent 跳过 + 发 agent.unavailable 事件 + 继续编排剩余节点；`scenarios/registry.py` ScenarioSpec 增加 `depends_on: tuple[str, ...] = ()` 字段（≤10 行） | DAG 成环或 Agent 全员不可用导致编排失败 | 环检测在 sort 前置（编译期拒绝）；降级后编排完成率阈值 80%（≥80% 节点可用才继续，否则整轮回滚为 dry_run） | 低（降级事件可审计） |
| S-3 | `arsenal/bus/` 七文件：`events.py`（BusEvent frozen dataclass 7 字段：event_id/event_type/source_agent/payload_ref/timestamp/ttl/correlation_id + BUS_EVENT_TYPES 常量 ≥7 种独立命名空间）；`delegate.py`（TaskRequest 9 字段：request_id/from_agent/to_agent/task_type/payload_ref/budget_ref/scope_ref/depth/deadline_ts；TaskResponse 6 字段：request_id/status/result_ref/consumed_budget/gate_receipts/error_class；status ∈ completed/rejected/timeout）；`transport.py`（MessageTransport Protocol 5 方法：send_request/resolve_response/publish_event/subscribe/ack；InMemoryTransport 内存 dict；FileTransport 落盘 `<run_dir>/bus/`）；`router.py`（BusRouter：订阅注册表 + event_type 前缀路由 + 环路深度计数）；`__init__.py` 导出面。`arsenal/core/events.py` 追加 BUS_EVENT_TYPES 常量引用（≤5 行），现有 RUN_EVENT_TYPES 五类不动 | 事件命名空间与现有消费者语义冲突 | 新命名空间独立常量 + emit 过滤（BUS 前缀事件不进 CoT 管道）；FileTransport 独立目录与现有 events.jsonl 分离 | 低（命名空间隔离） |
| S-4 | `arsenal/bus/shared.py` 定义 SharedEntry frozen dataclass 6 字段（key/value/written_by/content_hash/content_hash 校验复用 EventLog.canonical_json 哈希模式；写方唯一：同 key 新写入的 written_by 必须与既有 entry 一致否则 ContractError；读权限按键前缀分级：inventory:*/evasion:* 公开读、budget:* 仅 orchestrator、defense:* 仅 report-agent；落盘 `<run_dir>/shared/<key>.json`，测试替身内存 dict；写频率阈值从 policy 读取（C-13） | 并发写竞态或越权读 | SharedEntry 不可变 + content_hash 校验拒绝脏写；越权读写记审计事件后拒绝 | 低（不可变 + 哈希 + 前缀分级三层防护） |
| S-5 | `arsenal/agents/base.py` 定义 Agent 抽象基类（observe(task, context)→reason(observation)→act(decision) 三方法 + run() 驱动循环 + AgentCard 字段）与 AgentRegistry；P0 五个 Agent：`recon_agent.py`（包装 arsenal/recon/ 执行体）、`attack_agent.py`（包装 Runtime.run，dry_run 路径保留）、`weapon_agent.py`（包装 weapon_scheduler）、`report_agent.py`（包装 report_gen）、`threat_model_agent.py`（包装 threat_model）；每个 Agent 的 act() 调用 L4 执行体、observe() 读 Shared State/TaskRequest、reason() 基于 manifest strategy 字段决策（连接声明式与自主层）；直接调用路径 fallback：Runtime/执行体原入口不动，现有 CLI 与测试不受影响 | Agent 自主循环与确定性执行语义冲突 | Agent 层为可选包装（use_agents 开关默认 False）；保留 L4 直接调用路径，Agent 失败自动回落 | 低（增量层，零语义替换） |
| S-6 | `arsenal/bus/gates.py` 定义 delegate_gates(request: TaskRequest, gates_runner)→TaskResponse：三门适配（tool gate → supervision gate → approval gate，逐门产出 GateOutcome 写入 gate_receipts），任一门阻断返回 TaskResponse(status=rejected, error_class=gate_rejected)；深度检查：request.depth > 4 直接拒绝；`arsenal/governance/escalation.py` classify_failure 增加独立分支（不改现有防御/参数/基础设施/协议四分类）：agent_unavailable（目标 Agent 不在注册表）、budget_exhausted_delegate（委托前双池余额不足）、gate_rejected（治理门阻断），改动 ≤50 行 | 适配层与 _pre_gates 签名耦合 | gates.py 仅消费 PlanRunner 公开接口（tools/supervise/approver 三缝），_pre_gates 本体零改动；escalation 扩展为独立 if 分支可整体回退 | 低（适配层隔离） |
| S-7 | `arsenal/agents/base.py` 内 AgentRegistry 类：register(card)/unregister(agent_id)/heartbeat()（复用 a2a.py LocalRegistry 语义）；Agent 状态机四态 idle/running/completed/failed（状态迁移记录为 agent.* 事件）；预算分配回收：GlobalOrchestrator.allocate 读 budget_policy.json 双池按 task_type 划分 Agent 上限；Agent 完成或失败后未消耗预算回收到全局池；delegate_gates 委托前校验余额，不足返回 rejected(error_class=budget_exhausted_delegate) | Agent 级预算与武器级双池边界模糊 | 分层管理：Agent 级为上层划分（编排期），武器级为下层执行（runtime 期），数值同源 budget_policy.json；边界写入迁移文档 | 低（同源数值 + 分层消费） |
| S-8 | 新增受控文档 `docs/agents/agent-coverage-matrix.md`：OWASP LLM Top 10（10 条）→ Agent、OWASP ASI Top 10（10 条）→ Agent、OWASP MCP Top 10（10 条）→ Agent、MITRE ATLAS v2026.11 16 战术 → Agent 逐条映射，P0/P1/P2 阶段列标注；同提交注册 docs/agents/quality/docs_registry.json + docs/README.md §4 主题映射；扩容节奏：P1 增 12 个（a2a.py 双薄壳转正 2 + weapons 域 2 + supply_chain 域 2 + mcp 域 2 + inversion 域 1 + campaign 域 1 + evidence/decoy 域 2，终态 17）；P2 增 14 个（前置图优化方案 GAP-01~14：Vector Embedding/Misinformation/Unexpected Code Execution/Memory Context Poisoning/Insecure Inter-Agent Comm/Cascading Failures/Human-Agent Trust/Rogue Agent/MCP Tool Poisoning/MCP Command Injection/MCP Intent Flow/Shadow MCP Server/LLM Self-Replication/AI-as-C2，终态 31），每批次 ≤7 个 | 映射表与 Agent 实施进度脱节 | 映射表设 status 列（covered/pending），每批次完成后回填；未覆盖条目保留 pending 显式可见 | 低（台账化管理） |
| S-9 | 测试体系四目录：`tests/bus/`（test_events/test_delegate/test_shared/test_transport/test_router/test_gates 6 文件）、`tests/agents/`（test_base/test_recon_agent/test_attack_agent 3 文件）、`tests/orchestrator/`（test_orchestrator 1 文件）、`tests/integration/`（4 文件承载 5 条链路：recon→attack、attack→weapon、weapon→report、orchestrator→recon→report、full-chain，全部 InMemoryTransport 替身零外部依赖）；`tests/conftest.py` 增加 use_agents fixture（默认 False，≤10 行）；Agent 行为契约测试模式：给定输入与 policy 固定，断言 TaskResponse.status/gate_receipts/事件序列，不断言 LLM 自由文本 | Agent 测试依赖未完成实施或破坏现有确定性断言 | 测试与实现同批次交付（同 ST 验收）；use_agents 默认 False 隔离；集成测试只读验证不修改目标状态 | 低（替身隔离 + 开关隔离） |
| S-10 | 目录规范与清理（详见「七、目录组织规范」）：① 新增 7 个目录（arsenal/bus/、arsenal/agents/、arsenal/orchestrator/、tests/bus/、tests/agents/、tests/orchestrator/、tests/integration/）逐个过 `python scripts/scaffold/new_path.py --dir <path>` 预检；② 三份前置方案文档头部追加 superseded 标记后移入 `.planning/archive/`；③ `.planning/` 一次性运行日志（b1-commit.log…v2-health3.log、full-*.log、g*.txt、g2-*.txt、cg*.log、gs.log、tongqing-pytest*.txt、pytest-output.txt、b*-smoke.txt、v1-gate*.log、v2-*.log、hang-detect.log、f-gate.txt 等）生成处置清单（移入 .planning/archive/logs/ 或删除），逐项人工确认；④ 根目录 `mvp-generation-prompt-template.md` 归属复核（过 new_path.py 预检，未过则迁 docs/ 下规范位置）；⑤ `vulture arsenal/ --min-confidence 80` 生成死代码基线报告落 `.reports/dead-code/baseline.json`，删除仅对报告确认项逐条执行并留预检记录 | 清理误伤在用文件 | 三项测试分类（destination/lifecycle/location）先行；清单逐项人工确认（C-11 零自动删除）；删除前 git 可回退 | 低（证据化 + 可回退） |
| S-11 | `arsenal/orchestrator/monitoring.py` 定义只读监控接口：5 个指标——agent.status（四态计数）、delegation.chain（TaskRequest→TaskResponse 时延序列）、budget.consumption（双池余额 + Agent 级消耗）、bus.latency（Command p50/p95/p99 + Event 吞吐）、shared.state.keys（键清单 + 读写计数）；`render_metrics()→dict` 纯函数 + 可选 JSON 文件输出，无 HTTP 服务依赖（保持零网络纪律），聚合脱敏不暴露 payload 内容 | 指标暴露敏感信息 | 仅输出聚合计数与时延分位，payload 引用只出 ref 不出内容 | 低（脱敏口径固定） |
| S-12 | 新增受控文档 `docs/agents/skill-to-agent-migration.md`：映射规范三条——manifest skill_type → Agent 类名与注册 role、manifest steps → observe() 上下文收集清单、manifest strategy → reason() 决策规则（naive/single_track/multi_track 等策略到推理模板的对照）；≥3 个完整迁移示例（attack-ai-agent→AttackAgent、recon-ai→ReconAgent、threat-model→ThreatModelAgent，含 manifest 片段与 Agent 代码对照）；10 个技能包迁移台账表（skill 名 → 目标 Agent → 阶段 P0/P1/P2 → 状态）；同提交注册 docs_registry.json + docs/README.md §4；manifest 文件保留为声明式来源不删除 | 迁移文档与后续实现漂移 | 文档标注映射为规范模板，新 skill_type 按同模式扩展；每批次完成后回填台账状态列 | 低（台账回填机制） |
| S-13 | 新增 `arsenal/governance/agent_scoring.py`（≤200 行）：`score_agent()` 函数接收 Agent 运行结果（TaskResponse + gate_receipts + Shared State 读写计数），返回 AgentScore frozen dataclass 三字段——decision_effectiveness（observe→reason→act 循环效率 = 有效决策数/总循环数）、delegation_latency（TaskRequest→TaskResponse 时延 ms）、shared_state_contribution（写入 key 数 + 读取命中数）；独立模块零 IO，数据由调用方注入；现有 `arsenal/governance/scoring.py` 的 score()/score_observation() 零修改 | Agent 级评分与步骤级评分边界混淆 | 独立模块 + 独立数据入参，与 score() 无共享状态；回归测试锁定现有评分行为 | 低（独立模块隔离） |
| S-14 | 新增受控文档 `docs/agents/bus-security-audit.md`（≤400 行）：五类威胁各设防护规则 + 审计要求 + 违规处置——①消息伪造（from_agent/to_agent 必在 AGENT_REGISTRY，否则 ContractError）；②事件注入（BusEvent.source_agent 白名单校验）；③共享状态越权读写（written_by + 键前缀分级校验 + 审计事件）；④委托深度攻击（depth > 4 拒绝，阈值从 policy 读取）；⑤预算操纵（budget_ref 必须指向有效分配记录，余额不足拒绝）；每类威胁标注对应的实现契约位置（S-3/S-4/S-6/S-7）与审计事件类型；同提交注册 docs_registry + docs/README.md §4 | 审计文档与实现演进脱节 | 文档设契约位置索引列，实现变更时同步回填；标注"基线规范，新增威胁按同模式扩展" | 低（索引化绑定） |
| S-15 | 扩展 `scripts/quality/closed_loop_gate.py`：新增独立函数 `validate_agent_delegation_closed_loop()`（≤200 行）——识别含 TaskRequest/TaskResponse 契约的闭环文档，专项校验：委托链完整性（SUB→S→ST→V 之外增查 delegate_gates/深度上限/budget_ref 引用三要素）、D-1 委托场景行覆盖；现有 `validate_closed_loop()` 与 G0-G7 主路径零修改，CLI 增加 `--mode delegation` 可选参数（默认单技能模式，向后兼容） | 扩展引入单技能闭环校验回归 | 独立函数 + 可选参数默认值不变；回归锁定 tests/gates/structure/test_closed_loop_gate.py 全 PASS | 低（独立函数隔离） |
| S-16 | 新增 4 份治理受控文档（每份 ≤300 行）：`agent-delegation-governance.md`（delegate_gates 三门映射 + 必填字段 + 深度上限，对应 S-6）、`bus-event-governance.md`（发布权限白名单 + 事件 TTL + 订阅规则，对应 S-3）、`shared-state-governance.md`（写方唯一 + 读权限分级 + 写频率阈值，对应 S-4）、`orchestrator-budget-governance.md`（Agent 级分配/回收/透支检测，对应 S-7）；每份文档含"实现契约位置"章节引用对应 S-x 与文件路径；同提交注册 docs_registry（增量 = 4）+ docs/README.md §4 主题映射 | 治理文档与实现漂移（文档先于代码） | 每份文档设"待实现回填"状态列，对应 ST 完成后回填校验结果（对齐 ST-10 同步校验模式） | 低（状态列机制） |

### 模块 A 自检

A-自检1 遗漏扫描：RC-1→S-2 覆盖 SUB-2；RC-2→S-3 覆盖 SUB-3、S-4 覆盖 SUB-4；RC-3→S-3 覆盖 SUB-3；RC-4→S-5 覆盖 SUB-5；RC-5→S-6 覆盖 SUB-6；RC-6→S-7 覆盖 SUB-7；RC-7→S-9 覆盖 SUB-9；RC-8→S-1 覆盖 SUB-1；RC-9→S-2 覆盖 SUB-2；RC-10→S-7 覆盖 SUB-7、S-11 覆盖 SUB-11；RC-11→S-8 覆盖 SUB-8；RC-12→S-10 覆盖 SUB-10；RC-13→S-12 覆盖 SUB-12；RC-14→S-13 覆盖 SUB-13；RC-15→S-14 覆盖 SUB-14；RC-16→S-15 覆盖 SUB-15；RC-17→S-16 覆盖 SUB-16。SUB-1 至 SUB-16 每条均有 ≥1 个 S-x 覆盖，RC-1 至 RC-17 每条均产出 ≥1 个 S-x。PASS

A-自检2 异常场景扫描：S-1 失败模式为收敛稿与前置方案细节偏差，回滚以前置方案为历史依据、本文档为准；S-2 失败模式为 DAG 成环或 Agent 全员不可用，回滚编译期环检测 + 降级阈值 80%；S-3 失败模式为事件命名空间与现有消费者冲突，回滚独立常量隔离；S-4 失败模式为并发写竞态，回滚不可变 + 哈希 + 前缀分级三层防护；S-5 失败模式为自主循环与确定性语义冲突，回滚 use_agents 开关默认 False + L4 直接调用 fallback；S-6 失败模式为适配层耦合 _pre_gates 签名，回滚仅消费三缝公开接口；S-7 失败模式为预算分层边界模糊，回滚同源数值分层消费；S-8 失败模式为映射表与进度脱节，回滚 status 台账回填；S-9 失败模式为测试依赖未完成实施，回滚同批次交付 + 替身隔离；S-10 失败模式为清理误伤，回滚三项测试分类 + 人工确认 + git 可回退；S-11 失败模式为指标泄露，回滚聚合脱敏；S-12 失败模式为文档漂移，回滚台账回填；S-13 失败模式为 Agent 级评分与步骤级评分边界混淆，回滚独立模块隔离（score() 零修改）；S-14 失败模式为审计文档与实现脱节，回滚注册回退 + 契约位置索引回填；S-15 失败模式为校验器扩展引入回归，回滚独立函数整体移除并恢复备份；S-16 失败模式为治理文档与实现漂移，回滚注册回退 + 状态列机制回填。边界条件：并发委托、事件消费者不存在、Agent 不可用、键不存在、预算透支、深度超限、环依赖、清理误伤、评分回归、审计脱节、校验器回归、治理文档漂移均覆盖。PASS

A-自检3 矛盾扫描：S-1 与 C-4 一致（现仓库内演进废止独立 repo）；S-2 与 C-1 一致（ScenarioSpec 仅增字段不改语义）且与 C-13 一致（降级阈值从 policy 读取）；S-3 与 C-10 一致（独立命名空间）且与 C-2/C-3 一致（Protocol 注入 + frozen dataclass）；S-4 与 C-3/C-13 一致；S-5 与 C-1 一致（L4 零破坏 + fallback）且与 C-9 一致（开关默认 False）；S-6 与 C-5 一致（复用三门不修改本体）且与 C-13 一致（深度上限从 policy 读取）；S-7 与 C-6 一致（双池上层划分不新增第三池）；S-8 与 C-12/C-14 一致（上限 35 + 注册表登记）；S-9 与 C-8/C-9 一致（不降级门禁 + 默认 False）；S-10 与 C-7/C-11 一致（预检 + 零自动删除）；S-11 与 C-2 一致（零网络纯函数）；S-12 与 C-1/C-14 一致（manifest 保留 + 注册表登记）；S-13 与 C-1/C-2 一致（独立模块零 IO + frozen dataclass，score() 零修改）；S-14 与 C-11/C-14 一致（文档层规范 + 注册表登记）；S-15 与 C-8 一致（独立函数不改现有单技能校验路径，扩展 ≤200 行单列）；S-16 与 C-14 一致（注册表 + docs/README.md §4 主题映射）。无冲突。PASS

模块 A 自检：PASS

---

## 四、模块 B：实施方案落地

### 表 B-1 实施计划总表

| ST-x | 对应 S-x | 阶段 | 前置依赖 | 交付物 | 验收点（量化） | 执行方 | 回滚触发 |
|---|---|---|---|---|---|---|---|
| ST-1 | S-1 | P0 准备 | 无 | 三份前置方案头部 superseded 标记 + 移入 .planning/archive/；本文档登记为权威蓝图 | superseded 标记数 = 3；archive 目录含 3 份归档文件；本文档校验器退出码 = 0 | 独立开发者 | 归档文件缺失或标记缺失 |
| ST-2 | S-10 | P0 准备 | 无 | 7 个新目录 new_path.py 预检记录；.planning 冗余日志处置清单；vulture 死代码基线报告 | 预检通过目录数 = 7；处置清单行数 ≥30；基线报告可解析 = true | 独立开发者 | 预检拒绝或报告缺失 |
| ST-3 | S-3, S-4 | P1 核心层 | ST-1, ST-2 | arsenal/bus/__init__.py + events.py + delegate.py + shared.py | 文件数 = 4；BusEvent 7 字段；TaskRequest 9 字段；TaskResponse 6 字段；SharedEntry 6 字段 | 独立开发者 | 契约校验失败 |
| ST-4 | S-3 | P1 核心层 | ST-3 | arsenal/bus/transport.py + router.py | 文件数 = 2；Protocol 方法数 = 5；InMemory/File 双实现；路由前缀 ≥7 | 独立开发者 | 双实现一致性失败 |
| ST-5 | S-6 | P1 核心层 | ST-3 | arsenal/bus/gates.py + arsenal/governance/escalation.py 扩展 | gates 适配三门数 = 3；深度上限 = 4；escalation 改动 ≤50 行且新增分类 = 3；现有分类测试回归 100% PASS | 独立开发者 | 现有分类回归失败 |
| ST-6 | S-5, S-7 | P1 核心层 | ST-3 | arsenal/agents/__init__.py + base.py（Agent 基类 + AgentCard + AgentRegistry + 状态机） | 文件数 = 2；基类方法数 = 3；注册表方法数 = 3；状态机状态数 = 4 | 独立开发者 | 基类定义缺失 |
| ST-7 | S-5 | P1 核心层 | ST-6 | 5 个 P0 Agent：recon_agent/attack_agent/weapon_agent/report_agent/threat_model_agent | Agent 文件数 = 5；每个含 observe/reason/act；L4 调用点 ≥1 处/个；直接调用路径回归 100% PASS | 独立开发者 | L4 调用失败或回归失败 |
| ST-8 | S-2, S-7 | P1 核心层 | ST-6 | arsenal/orchestrator/__init__.py + orchestrator.py + scenarios/registry.py 增加 depends_on | 编排器文件数 = 2；方法数 = 5；depends_on 字段 = true；环检测拒绝率 100%；降级场景 ≥3 | 独立开发者 | 环检测或降级失败 |
| ST-9 | S-3, S-2 | P1 核心层 | ST-4, ST-8 | arsenal/core/events.py 增加 BUS_EVENT_TYPES（≤5 行）+ arsenal/core/cli.py 增加 orchestrate 子命令（≤30 行） | 新增事件类型 ≥7 且现有 5 类不变；orchestrate --help 退出码 = 0；cli 改动 ≤30 行 | 独立开发者 | CLI 解析失败 |
| ST-10 | S-9 | P2 治理与验证 | ST-5, ST-6, ST-7, ST-8 | tests/bus/ 6 文件 + tests/agents/ 3 文件 + tests/orchestrator/ 1 文件 + tests/conftest.py use_agents fixture（≤10 行） | 测试文件数 = 10；每文件用例数 ≥5；use_agents 默认 = False；现有测试回归 100% PASS | 独立开发者 | 回归失败 |
| ST-11 | S-9 | P2 治理与验证 | ST-10 | tests/integration/ 4 文件承载 5 条链路（InMemoryTransport 替身） | 链路数 = 5；每条覆盖模块 ≥3 个；全部 PASS | 独立开发者 | 链路失败 |
| ST-12 | S-3 | P2 治理与验证 | ST-4 | scripts/benchmark/bus_performance.py（3 类基准，JSON 报告） | 基准类型数 = 3；Command 内存延迟 <1ms；Event 吞吐 ≥1000 events/s；报告可解析 = true | 独立开发者 | 基准超标 |
| ST-13 | S-11 | P2 治理与验证 | ST-7, ST-8 | arsenal/orchestrator/monitoring.py | 指标数 = 5；render_metrics 纯函数 = true；输出无 payload 内容 = true | 独立开发者 | 指标缺失或泄露 |
| ST-14 | S-8 | P2 治理与验证 | ST-7 | docs/agents/agent-coverage-matrix.md + docs_registry.json 注册 + docs/README.md §4 登记 | 映射表 4 节齐全；LLM/ASI/MCP 各 10 条 + ATLAS 16 战术逐条映射；注册条目增量 = 1 | 独立开发者 | 注册冲突或映射缺失 |
| ST-15 | S-8, S-12 | P3 扩容与迁移 | ST-14 | P1 扩容 12 个 Agent（a2a 双薄壳转正 + 域扩展，每批次 ≤7） | AGENT_REGISTRY 条目数 = 17；每新增 Agent 三方法实现率 = 100%；订阅事件 ≥1/个 | 独立开发者 | 注册表计数偏离 |
| ST-16 | S-8 | P3 扩容与迁移 | ST-15 | P2 扩容 14 个 Agent（GAP-01~14，每批次 ≤7） | AGENT_REGISTRY 条目数 = 31 且 ≤35；三方法实现率 = 100% | 独立开发者 | 计数偏离或上限突破 |
| ST-17 | S-12 | P3 扩容与迁移 | ST-7 | docs/agents/skill-to-agent-migration.md + 10 技能包台账 + 注册 | 迁移示例数 ≥3；台账行数 = 10；manifest 保留率 100%；注册条目增量 = 1 | 独立开发者 | 文档缺失或注册失败 |
| ST-18 | S-10 | P4 收尾清理 | ST-2, ST-17 | 冗余日志清单化处置执行；mvp-generation-prompt-template.md 归属处置；死代码证据化删除 | 清单执行率 100%；模板归属处置完成 = true；死代码删除项证据覆盖率 100% | 独立开发者 | 误删或证据缺失 |
| ST-19 | S-1 | P4 收尾清理 | ST-15 | README.md + docs/README.md 追加四层架构章节（不改写现有章节） | README 新增章节 ≥1；docs/README.md §4 新增行数 ≥3；现有章节零改动 = true | 独立开发者 | 文档结构冲突 |
| ST-20 | S-1~S-16 | P4 收尾清理 | ST-1~ST-24 | 全量验证复跑：全部 V-x + 现有测试回归 + 本文档校验器复跑 | V-x 全 PASS 率 = 100%；pytest 全量回归 100% PASS；校验器退出码 = 0 | 独立开发者 | 任一 V-x FAIL |
| ST-21 | S-16 | P2 治理与验证 | ST-5 | 4 份治理受控文档 + docs_registry.json 注册（增量 = 4）+ docs/README.md §4 主题映射 | 文档数 = 4；每份 ≤300 行；注册增量 = 4；每份含实现契约位置章节 | 独立开发者 | 注册冲突或文档缺失 |
| ST-22 | S-14 | P2 治理与验证 | ST-5, ST-7 | docs/agents/bus-security-audit.md + 注册（增量 = 1） | 威胁覆盖 = 5 类；每类含防护规则 + 审计要求；注册增量 = 1 | 独立开发者 | 威胁覆盖不足 |
| ST-23 | S-13 | P2 治理与验证 | ST-7 | arsenal/governance/agent_scoring.py（≤200 行） | AgentScore 字段数 = 3；score() 零修改 = true；现有评分测试回归 100% PASS | 独立开发者 | 评分回归失败 |
| ST-24 | S-15 | P3 扩容与迁移 | ST-21 | scripts/quality/closed_loop_gate.py 委托专项扩展（独立函数 ≤200 行 + --mode delegation 可选参数） | 扩展行数 ≤200；单技能闭环回归 100% PASS；validate_agent_delegation_closed_loop 可调用 = true | 独立开发者 | 回归失败 |

### 表 B-2 实施顺序说明

阶段 P0 准备（含备份）：ST-1（前置方案收敛归档）与 ST-2（目录预检 + 清理清单 + 死代码基线）可并行，无相互依赖。备份对象：`arsenal/core/events.py`、`arsenal/core/cli.py`、`arsenal/governance/escalation.py`、`scenarios/registry.py`、`tests/conftest.py` 复制到 `.planning/backups/`。ST-1 中前置方案归档前先核对本文档表 A-1/A-2 已完整吸收其交付物定义，冲突项登记后方可标记 superseded。

阶段 P1 核心层：ST-3（bus 契约四文件）→ ST-4（transport + router，依赖 ST-3）∥ ST-5（gates + escalation 扩展，依赖 ST-3）；ST-6（Agent 基类与注册表，依赖 ST-3）→ ST-7（P0 五 Agent，依赖 ST-6，五文件可并行）∥ ST-8（编排器 + depends_on，依赖 ST-6）；ST-9（events + cli 扩展，依赖 ST-4 与 ST-8）。

阶段 P2 治理与验证：ST-10（单元测试 + fixture，依赖 ST-5~ST-8）→ ST-11（集成链路，依赖 ST-10）∥ ST-12（基准脚本，依赖 ST-4）∥ ST-13（监控，依赖 ST-7/ST-8）∥ ST-14（映射表，依赖 ST-7）∥ ST-21（四域治理文档，依赖 ST-5）∥ ST-22（安全审计规范，依赖 ST-5/ST-7）∥ ST-23（Agent 评分模块，依赖 ST-7）。

阶段 P3 扩容与迁移：ST-15（P1 扩容至 17，依赖 ST-14，两批次各 ≤7）→ ST-16（P2 扩容至 31，依赖 ST-15，两批次各 ≤7）∥ ST-17（迁移规范与台账，依赖 ST-7）∥ ST-24（校验器委托专项扩展，依赖 ST-21）。

阶段 P4 收尾清理：ST-18（清理执行，依赖 ST-2 与 ST-17）∥ ST-19（文档更新，依赖 ST-15）→ ST-20（全量验证复跑，依赖全部）。

依赖关系无环。可并行组：ST-1∥ST-2；ST-4∥ST-5（ST-3 后）；ST-7∥ST-8（ST-6 后）；ST-11∥ST-12∥ST-13∥ST-14∥ST-21∥ST-22∥ST-23；ST-15 内两批次∥；ST-24（ST-21 完成后与 ST-15/ST-16/ST-17 并行）；ST-18∥ST-19。中断恢复：按 P0→P1→P2→P3→P4 阶段顺序重跑未完成 ST，已完成 ST 以对应 V-x 复跑确认。

### 模块 B 自检

B-自检1 遗漏扫描：S-1→ST-1,ST-19,ST-20；S-2→ST-8,ST-20；S-3→ST-3,ST-4,ST-9,ST-12；S-4→ST-3；S-5→ST-6,ST-7；S-6→ST-5；S-7→ST-6,ST-8；S-8→ST-14,ST-15,ST-16；S-9→ST-10,ST-11；S-10→ST-2,ST-18；S-11→ST-13；S-12→ST-17；S-13→ST-23；S-14→ST-22；S-15→ST-24；S-16→ST-21。依赖无环：ST-1∥ST-2→ST-3→ST-4∥ST-5∥ST-6→ST-7∥ST-8→ST-9→ST-10→ST-11∥ST-21∥ST-22∥ST-23→ST-24（依赖 ST-21）∥ST-15∥ST-16∥ST-17→ST-18∥ST-19→ST-20。每条 S-x 有 ≥1 条 ST-x 承接。PASS

B-自检2 异常场景扫描：ST-1 失败回滚恢复前置方案原路径与原头部；ST-2 失败回滚不出预检记录不建目录；ST-3/ST-4 失败回滚删除未完成文件恢复备份；ST-5 失败回滚恢复 escalation.py 备份与删除 gates.py；ST-6/ST-7 失败回滚删除新增文件，L4 直接调用路径不受影响；ST-8 失败回滚恢复 scenarios/registry.py 备份与删除编排器文件；ST-9 失败回滚恢复 events.py/cli.py 备份；ST-10/ST-11 失败回滚删除未通过测试文件并复核 use_agents 默认值；ST-12/ST-13 失败回滚删除脚本/模块；ST-14/ST-17 失败回滚回退注册条目与删除文档；ST-15/ST-16 失败回滚注册表回退到上一批次计数；ST-18 失败回滚逐项恢复处置前状态（清单留存原路径映射）；ST-19 失败回滚恢复 README 备份；ST-20 失败回滚标注待复跑并定位对应 ST 重跑；ST-21 失败回滚回退注册条目（增量 = 4）并删除未完成文档；ST-22 失败回滚回退注册条目（增量 = 1）并删除审计文档；ST-23 失败回滚删除 agent_scoring.py（独立模块零波及）；ST-24 失败回滚恢复 closed_loop_gate.py 备份（独立函数整体移除）。中途断点恢复按 P0→P4 阶段顺序重跑未完成阶段。PASS

B-自检3 矛盾扫描：ST-3~ST-4 契约字段数（9/6/7/6）与模块 A 量化预期一致；ST-5 验收点（三门适配 + ≤50 行 + 3 分类）与模块 A 一致；ST-8 验收点（5 方法 + depends_on + 环检测 + 降级 ≥3）与模块 A 一致；ST-9 改动行数（events ≤5、cli ≤30）与影响范围声明一致；ST-10~ST-11 测试文件数（10+4）与 S-9 一致；ST-14~ST-16 覆盖率与 Agent 计数（5→17→31、上限 35、批次 ≤7）与模块 A 及 C-12 一致；ST-17 台账（=10）与 S-12 一致；ST-18 清理证据率（100%）与 C-11 一致；ST-21~ST-23 验收点（4 份 ≤300 行、5 类威胁、3 维度回归 PASS）与模块 A 量化预期一致；ST-24 验收点（≤200 行 + 单技能闭环回归 PASS）与 C-8 一致；现有文件改动合计 9 个（events/cli/escalation/registry/conftest/README/docs README/docs_registry/closed_loop_gate）≤10，其中 8 个 ≤50 行、closed_loop_gate.py 委托专项扩展单列 ≤200 行，与验收基准一致。无违反 C-x 的步骤。PASS

模块 B 自检：PASS

---

## 五、模块 C：验证方案校验

### 表 C-1 量化验证表

| V-x | 对应 ST-x / S-x | 指标名 | 阈值（对齐验收基准） | 测量方法 | 证据来源 | 复跑次数 |
|---|---|---|---|---|---|---|
| V-1 | ST-1 / S-1 | 前置方案 superseded 标记数 | = 3 | `Select-String -Path .planning\archive\*.md -Pattern "superseded" \| Measure-Object \| Select -Expand Count` | 文件系统 | 3 |
| V-2 | ST-2 / S-10 | 新目录预检通过数 | = 7 | 逐目录执行 `python scripts/scaffold/new_path.py --dir <path>` 核对退出码 = 0 的记录条数 | 命令输出日志 | 3 |
| V-3 | ST-2 / S-10 | 死代码基线报告可解析 | = true | `python -c "import json;json.load(open('.reports/dead-code/baseline.json'))"` 退出码 = 0 | Python 运行时 | 3 |
| V-4 | ST-3 / S-3 | TaskRequest 字段数 | = 9 | `python -c "from arsenal.bus.delegate import TaskRequest;print(len(TaskRequest.__dataclass_fields__))"` | Python 运行时 | 3 |
| V-5 | ST-3 / S-4 | SharedEntry 写方唯一校验率 | = 100% | `python -m pytest tests/bus/test_shared.py -q` 全 PASS（含越权写负向用例） | pytest 输出 | 3 |
| V-6 | ST-4 / S-3 | MessageTransport Protocol 方法数 | = 5 | `python -c "from arsenal.bus.transport import MessageTransport;print(len(MessageTransport.__protocol_members__))"` | Python 运行时 | 3 |
| V-7 | ST-4 / S-3 | InMemory/File 双实现一致率 | = 100% | `python -m pytest tests/bus/test_transport.py -q` 全 PASS | pytest 输出 | 3 |
| V-8 | ST-5 / S-6 | 治理门拦截率 | = 100%（未过门委托 0 执行） | `python -m pytest tests/bus/test_gates.py -q` 全 PASS（含三门逐门阻断与深度超限用例） | pytest 输出 | 3 |
| V-9 | ST-5 / S-6 | escalation.py 改动行数与新增分类数 | ≤50 行且新增分类 = 3 | `git diff --stat arsenal/governance/escalation.py` + `python -c "from arsenal.governance.escalation import classify_failure;print(classify_failure({'agent_delegate':True,'error':'agent_unavailable'}))"` 返回 agent_unavailable | git diff + Python 运行时 | 3 |
| V-10 | ST-6 / S-5 | Agent 基类方法数 | = 3 | `python -c "from arsenal.agents.base import Agent;print(len([m for m in ('observe','reason','act') if hasattr(Agent,m)]))"` | Python 运行时 | 3 |
| V-11 | ST-7 / S-5 | P0 Agent 实现文件数 | = 5 | `Get-ChildItem arsenal\agents\*_agent.py \| Measure-Object \| Select -Expand Count` | 文件系统 | 3 |
| V-12 | ST-7 / S-5 | L4 直接调用路径保留回归 | 100% PASS | `python -m pytest tests/seams/test_runtime_demo.py tests/seams/test_cli_seam.py -q` 全 PASS | pytest 输出 | 3 |
| V-13 | ST-8 / S-2 | GlobalOrchestrator 方法数 | = 5 | `python -c "from arsenal.orchestrator.orchestrator import GlobalOrchestrator;print(len([m for m in ('decompose','sort','select','allocate','aggregate') if hasattr(GlobalOrchestrator,m)]))"` | Python 运行时 | 3 |
| V-14 | ST-8 / S-2 | ScenarioSpec.depends_on 字段存在 | = true | `python -c "from scenarios.registry import ScenarioSpec;print('depends_on' in ScenarioSpec.__dataclass_fields__)"` | Python 运行时 | 3 |
| V-15 | ST-8 / S-2 | DAG 环检测拒绝率与降级场景覆盖 | 拒绝率 = 100% 且降级场景 ≥3 | `python -m pytest tests/orchestrator/test_orchestrator.py -q` 全 PASS（含环依赖负向与 3 种不可用场景） | pytest 输出 | 3 |
| V-16 | ST-9 / S-3 | 新增 bus 事件类型数与现有事件不变 | 新增 ≥7 且现有 5 类不变 | `python -c "from arsenal.core.events import RUN_EVENT_TYPES,BUS_EVENT_TYPES;print(len(BUS_EVENT_TYPES)>=7 and len(RUN_EVENT_TYPES)==5)"` | Python 运行时 | 3 |
| V-17 | ST-9 / S-2 | orchestrate 子命令注册 | --help 退出码 = 0 | `python -m arsenal.core.cli orchestrate --help` 退出码 = 0 且输出含 orchestrate | CLI 输出 | 3 |
| V-18 | ST-10 / S-9 | Agent 层单元测试文件数 | = 10 | `Get-ChildItem tests\bus,tests\agents,tests\orchestrator -Filter test_*.py \| Measure-Object \| Select -Expand Count` | 文件系统 | 3 |
| V-19 | ST-10 / S-9 | use_agents 默认值与现有测试回归 | 默认 = False 且回归 100% PASS | `Select-String -Path tests\conftest.py -Pattern "return False" -Context 0,1` + `python -m pytest tests/ --ignore=tests/agents --ignore=tests/orchestrator --ignore=tests/integration -q` 全 PASS | grep + pytest 输出 | 3 |
| V-20 | ST-11 / S-9 | 集成链路数与通过率 | = 5 且 100% PASS | `python -m pytest tests/integration/ -q` 全 PASS 且收集数 ≥5 | pytest 输出 | 3 |
| V-21 | ST-12 / S-3 | 基准类型数与 Command 内存延迟 | 类型 = 3 且延迟 <1ms | `python scripts/benchmark/bus_performance.py --json` 输出含 3 类基准且 command_inmemory_p99 < 1.0 | 基准脚本 JSON 输出 | 3 |
| V-22 | ST-13 / S-11 | 监控指标数 | = 5 | `python -c "from arsenal.orchestrator.monitoring import METRIC_NAMES;print(len(METRIC_NAMES))"` | Python 运行时 | 3 |
| V-23 | ST-14 / S-8 | 标准覆盖映射完整性 | LLM/ASI/MCP 各 10 条 = 100% 且 ATLAS 16 战术 = 100% 且注册条目增量 = 1 | 逐条核对文档 4 节映射行数（10+10+10+16）+ `python -c "import json;d=json.load(open('docs/agents/quality/docs_registry.json'));print(len([e for e in d['entries'] if 'agent-coverage-matrix' in e.get('path','')]))"  = 1` | 文档核对 + 注册表 | 3 |
| V-24 | ST-15 / S-8 | P1 Agent 注册表条目数 | = 17 | `python -c "from arsenal.agents.base import AGENT_REGISTRY;print(len(AGENT_REGISTRY))"` | Python 运行时 | 3 |
| V-25 | ST-16 / S-8 | P2 Agent 注册表条目数 | = 31 且 ≤35 | `python -c "from arsenal.agents.base import AGENT_REGISTRY;print(len(AGENT_REGISTRY) in (31,) and len(AGENT_REGISTRY)<=35)"` | Python 运行时 | 3 |
| V-26 | ST-17 / S-12 | 迁移示例数与技能包台账 | 示例 ≥3 且台账 = 10 行 | `Select-String -Path docs\agents\skill-to-agent-migration.md -Pattern "迁移示例" \| Measure-Object` 计数 ≥3 + 台账表数据行 = 10 + `python -c "from arsenal.planner.skills import list_skills;print(len(list_skills())==10)"` | 文档核对 + Python 运行时 | 3 |
| V-27 | ST-18 / S-10 | 清理项证据覆盖率 | 冗余日志处置执行率 = 100% 且死代码删除项证据覆盖率 = 100% | 处置清单逐行核对 archive 路径存在性 + 删除项逐条比对预检记录与基线报告条目 | 清单 + 预检日志 | 3 |
| V-28 | ST-19 / S-1 | 架构章节更新 | README 新增章节 ≥1 且 docs/README.md §4 新增行 ≥3 | `Select-String -Path README.md -Pattern "四层架构"` 计数 ≥1 + `Select-String -Path docs\README.md -Pattern "arsenal/bus\|arsenal/agents\|arsenal/orchestrator"` 计数 ≥3 | grep 输出 | 3 |
| V-29 | ST-20 / S-1~S-16 | 全量验证通过率 | V-x 全 PASS 率 = 100% 且校验器退出码 = 0 | `python scripts/quality/closed_loop_gate.py --root . --target .planning/global-agent-orchestration-final-solution-closed-loop-20261215.md --json .reports/closed-loop/final-check.json` 退出码 = 0 | 校验器 JSON 报告 | 3 |
| V-30 | ST-20 / S-1~S-16 | 代码量与改动面控制 | P0 新增文件 ≤16、新增代码 ≤2000 行、现有文件改动 ≤10 个且每个 ≤50 行（closed_loop_gate.py 委托专项扩展单列 ≤200 行） | `Get-ChildItem arsenal\bus,arsenal\agents,arsenal\orchestrator -Filter *.py \| Measure-Object`（P0 计数）+ 行数合计 + `git diff --stat` 改动文件清单逐文件 ≤50 行核对（closed_loop_gate.py 按 ≤200 行单列核对） | 文件系统 + git diff | 3 |
| V-31 | ST-21 / S-16 | 治理受控文档数与注册条目增量 | 文档 = 4 且每份 ≤300 行且注册增量 = 4 | 四文档逐份 `wc -l` + `python -c "import json;d=json.load(open('docs/agents/quality/docs_registry.json'));print(sum(1 for e in d['entries'] if e.get('path','').endswith('-governance.md')))"` = 4 | 文件系统 + 注册表 | 3 |
| V-32 | ST-22 / S-14 | 安全审计威胁覆盖数与注册 | = 5 类且注册增量 = 1 | `Select-String -Path docs\agents\bus-security-audit.md -Pattern "威胁" \| Measure-Object` 计数 ≥5 + 注册表含 bus-security-audit 路径计数 = 1 | 文档核对 + 注册表 | 3 |
| V-33 | ST-23 / S-13 | AgentScore 维度数与评分回归 | = 3 且现有评分测试 100% PASS | `python -c "from arsenal.governance.agent_scoring import AgentScore;print(len(AgentScore.__dataclass_fields__))"` + `python -m pytest tests/contracts/test_scoring_negation.py tests/contracts/test_scoring_fallback_and_mutation.py -q` 全 PASS | Python 运行时 + pytest 输出 | 3 |
| V-34 | ST-24 / S-15 | 校验器扩展行数与单技能闭环回归 | ≤200 行且回归 100% PASS | `git diff --stat scripts/quality/closed_loop_gate.py` + `python -m pytest tests/gates/structure/test_closed_loop_gate.py -q` 全 PASS + `python -c "from scripts.quality.closed_loop_gate import validate_agent_delegation_closed_loop;print(callable(validate_agent_delegation_closed_loop))"` = True | git diff + pytest + Python 运行时 | 3 |

### 表 C-2 复测与回归方案

| 复测触发条件 | 复测范围 | FAIL 处置 | UNVERIFIABLE 处置 |
|---|---|---|---|
| 任一 V-x 未达阈值 | 对应 ST-x 的全部验证项 | 回滚到 .planning/backups/ 备份，修复后重跑对应 ST-x 整组 | 改写测量方法后重出该 V-x，不允许长期滞留此状态 |
| 现有测试回归失败（V-12/V-19） | tests/ 全量现有测试 | 回滚 events.py/cli.py/escalation.py/registry.py/conftest.py 对应扩展，恢复备份后精简重跑 | N/A（pytest 可测量） |
| 治理门拦截率 < 100%（V-8） | tests/bus/test_gates.py 全部用例 | 检查 gates.py 三门适配与深度检查逻辑，修复后整组重跑 | N/A（pytest 可测量） |
| Agent 计数偏离（V-24/V-25） | AGENT_REGISTRY 全部条目 | 回退注册表至上一批次，核对新增 Agent 三方法与订阅后重跑 | N/A（Python 运行时可测量） |
| 基准超标（V-21） | bus_performance.py 3 类基准 | 检查 transport 实现序列化路径，优化后重跑；连续 3 次超标升级为设计评审 | N/A（脚本可测量） |
| 映射表缺条（V-23） | agent-coverage-matrix.md 4 节 | 补齐缺失映射行并回填 status 后重跑 | N/A（文档可核对） |
| 校验器 BLOCK（V-29） | 本文档 G0-G7 | 按 BLOCK 项回修文档后整轮重跑，不得只补差异片段 | N/A（校验器可测量） |
| AgentScore 维度偏离或评分回归失败（V-33） | agent_scoring.py + 现有评分测试 | 检查独立模块隔离与 score() 零修改，修复后重跑 | N/A（pytest 可测量） |
| 校验器扩展回归失败（V-34） | tests/gates/structure/test_closed_loop_gate.py 全部用例 | 回滚独立函数恢复备份，精简后重跑 | N/A（pytest 可测量） |
| 治理文档与实现漂移（V-31） | 4 份治理文档状态列 | 按状态列回填实现契约位置后重跑 | N/A（文档可核对） |
| 清理误伤（V-27） | 处置清单与删除记录 | 从 .planning/backups/ 与 git 历史逐项恢复，重审三项测试分类后重跑 | N/A（清单可核对） |

### 模块 C 自检

C-自检1 遗漏扫描：ST-1→V-1；ST-2→V-2,V-3；ST-3→V-4,V-5；ST-4→V-6,V-7；ST-5→V-8,V-9；ST-6→V-10；ST-7→V-11,V-12；ST-8→V-13,V-14,V-15；ST-9→V-16,V-17；ST-10→V-18,V-19；ST-11→V-20；ST-12→V-21；ST-13→V-22；ST-14→V-23；ST-15→V-24；ST-16→V-25；ST-17→V-26；ST-18→V-27；ST-19→V-28；ST-20→V-29,V-30；ST-21→V-31；ST-22→V-32；ST-23→V-33；ST-24→V-34。每条 ST-x 有 ≥1 条 V-x 覆盖；每条 V-x 四要素齐全（指标名 + 数值阈值 + 测量方法 + 证据来源）；V-x 数量 34 ≥ ST-x 数量 24。PASS

C-自检2 异常场景扫描：复测失败回滚到备份重跑对应 ST-x 整组；无法复现改写测量方法后重出 V-x；验证动作仅读文件系统/Python 运行时/pytest/校验器输出，不修改目标状态（清理类 V-27 为清单核对只读）。PASS

C-自检3 矛盾扫描：V-4/V-5/V-6 阈值（9/6 字段、100%、5 方法）与模块 A 量化预期一致；V-8/V-9 阈值（100%、≤50 行、3 分类）与模块 A 一致；V-16/V-17 阈值（≥7 且 5 类不变、退出码 0）与模块 A 一致；V-21/V-22 阈值（<1ms、=5）与模块 A 一致；V-23~V-25 阈值（100%、≥80% 经 ST-14 验收点承载、17/31/35）与模块 A 及 C-12 一致；V-29/V-30 阈值（100%、≤2000 行、≤10 文件、≤50 行，校验器扩展单列 ≤200 行）与验收基准一致；V-31~V-34 阈值（4 份 ≤300 行且注册 = 4、5 类威胁且注册 = 1、3 维度回归 PASS、≤200 行且回归 PASS）与模块 A 量化预期及验收基准一致。验证阈值与验收基准一致。PASS

模块 C 自检：PASS

---

## 六、闭环确认区

### 表 D-1 问题覆盖清单

| SUB-x | 子项描述 | 对应 RC-x | 对应 S-x | 对应 ST-x | 对应 V-x | 状态 | 量化验收值 | 证据引用 |
|---|---|---|---|---|---|---|---|---|
| SUB-1 | 三份前置方案口径分裂，无统一权威架构决策 | RC-8 | S-1 | ST-1,ST-19,ST-20 | V-1,V-28,V-29 | 待确认 | superseded 标记 = 3；权威蓝图 = 1 | 待执行（ST-1） |
| SUB-2 | 无全局编排器与场景依赖表达 | RC-1,RC-9 | S-2 | ST-8,ST-9,ST-20 | V-13,V-14,V-15,V-17 | 待确认 | 方法数 = 5；depends_on = true；环检测 100% | 待执行（ST-8） |
| SUB-3 | 无标准化智能体间通信协议 | RC-2,RC-3 | S-3 | ST-3,ST-4,ST-9,ST-12 | V-4,V-6,V-7,V-16,V-21 | 待确认 | Protocol = 5 方法；延迟 <1ms（内存） | 待执行（ST-3,ST-4） |
| SUB-4 | 无共享状态黑板层 | RC-2 | S-4 | ST-3 | V-5 | 待确认 | SharedEntry 6 字段；写方唯一 100% | 待执行（ST-3） |
| SUB-5 | 技能为声明式数据非自主智能体 | RC-4 | S-5 | ST-6,ST-7 | V-10,V-11,V-12 | 待确认 | 基类 3 方法；P0 Agent = 5 | 待执行（ST-6,ST-7） |
| SUB-6 | 治理门与失败分类不覆盖 Agent 间委托 | RC-5 | S-6 | ST-5 | V-8,V-9 | 待确认 | 拦截率 100%；新增分类 = 3 | 待执行（ST-5） |
| SUB-7 | 无智能体生命周期、注册表与 Agent 级预算 | RC-6,RC-10 | S-7 | ST-6,ST-8 | V-10,V-13,V-15 | 待确认 | 注册表 3 方法；状态机 4 态；回收 100% | 待执行（ST-6,ST-8） |
| SUB-8 | 标准覆盖映射未工程化且无分阶段扩展路径 | RC-11 | S-8 | ST-14,ST-15,ST-16 | V-23,V-24,V-25 | 待确认 | OWASP/ATLAS 覆盖 100%；Agent 5→17→31 | 待执行（ST-14~ST-16） |
| SUB-9 | 测试体系未含 Agent 层且无确定性隔离开关 | RC-7 | S-9 | ST-10,ST-11 | V-18,V-19,V-20 | 待确认 | 测试文件 = 14；use_agents = False；回归 100% | 待执行（ST-10,ST-11） |
| SUB-10 | 目录落位与冗余清理规范缺失 | RC-12 | S-10 | ST-2,ST-18 | V-2,V-3,V-27 | 待确认 | 预检 = 7 目录；处置执行率 100% | 待执行（ST-2,ST-18） |
| SUB-11 | 可观测性监控指标缺失 | RC-10 | S-11 | ST-13 | V-22 | 待确认 | 指标 = 5；只读脱敏 = true | 待执行（ST-13） |
| SUB-12 | manifest 到 Agent 的迁移路径缺失 | RC-13 | S-12 | ST-17 | V-26 | 待确认 | 示例 ≥3；台账 = 10；manifest 保留 100% | 待执行（ST-17） |
| SUB-13 | 无 Agent 级评分维度 | RC-14 | S-13 | ST-23 | V-33 | 待确认 | AgentScore 字段数 = 3；评分回归 100% PASS | 待执行（ST-23） |
| SUB-14 | 通信通道安全审计规范缺失 | RC-15 | S-14 | ST-22 | V-32 | 待确认 | 威胁覆盖 = 5；注册增量 = 1 | 待执行（ST-22） |
| SUB-15 | 校验器无 Agent 间委托专项校验 | RC-16 | S-15 | ST-24 | V-34 | 待确认 | 扩展 ≤200 行；单技能回归 100% PASS | 待执行（ST-24） |
| SUB-16 | 四域治理规则未落为受控文档与注册 | RC-17 | S-16 | ST-21 | V-31 | 待确认 | 文档 = 4 份 ≤300 行；注册增量 = 4 | 待执行（ST-21） |

### 闭环判定

D2 命中：表 D-1 中 SUB-1 至 SUB-16 全部为待确认状态（本文档为规划蓝图，尚未进入实施）。闭环未成立。下一步动作按批次推进：

| 待确认项 | 下一步动作 | 责任人 | 时限 |
|---|---|---|---|
| 待确认-SUB-1 | 执行 ST-1：前置方案 superseded 归档 + 本蓝图过校验器 | 独立开发者 | 2026-12-22 |
| 待确认-SUB-10 | 执行 ST-2：目录预检 + 清理清单 + 死代码基线 | 独立开发者 | 2026-12-22 |
| 待确认-SUB-3 | 执行 ST-3/ST-4：bus 契约与传输层 | 独立开发者 | 2026-12-24 |
| 待确认-SUB-6 | 执行 ST-5：delegate_gates + escalation 扩展 | 独立开发者 | 2026-12-24 |
| 待确认-SUB-5 | 执行 ST-6/ST-7：Agent 基类 + P0 五 Agent | 独立开发者 | 2026-12-26 |
| 待确认-SUB-2 | 执行 ST-8/ST-9：编排器 + depends_on + CLI/events 扩展 | 独立开发者 | 2026-12-26 |
| 待确认-SUB-4 | 随 ST-3 交付 SharedEntry（同批次验收） | 独立开发者 | 2026-12-24 |
| 待确认-SUB-7 | 随 ST-6/ST-8 交付注册表与预算分配（同批次验收） | 独立开发者 | 2026-12-26 |
| 待确认-SUB-9 | 执行 ST-10/ST-11：测试体系 + 集成链路 | 独立开发者 | 2026-12-29 |
| 待确认-SUB-11 | 执行 ST-13：监控指标接口 | 独立开发者 | 2026-12-29 |
| 待确认-SUB-8 | 执行 ST-14~ST-16：映射表 + P1/P2 扩容 | 独立开发者 | 2027-01-12 |
| 待确认-SUB-12 | 执行 ST-17：迁移规范与台账 | 独立开发者 | 2027-01-12 |
| 待确认-SUB-10 | 执行 ST-18：清理执行（依赖 ST-2 清单） | 独立开发者 | 2027-01-15 |
| 待确认-SUB-1 | 执行 ST-19/ST-20：文档更新 + 全量验证复跑 | 独立开发者 | 2027-01-19 |
| 待确认-SUB-13 | 执行 ST-23：agent_scoring.py 评分模块 | 独立开发者 | 2026-12-29 |
| 待确认-SUB-14 | 执行 ST-22：bus-security-audit.md 安全审计规范 | 独立开发者 | 2026-12-29 |
| 待确认-SUB-15 | 执行 ST-24：closed_loop_gate.py 委托专项扩展 | 独立开发者 | 2027-01-12 |
| 待确认-SUB-16 | 执行 ST-21：四域治理受控文档与注册 | 独立开发者 | 2026-12-29 |

### 新增问题登记

| NEW-x | 现象 | 初步定位 | 处置建议 | 标注 |
|---|---|---|---|---|
| NEW-1 | Agent 自主循环的输出断言标准未定义（reason() 自由文本不可确定性断言） | 自主层与确定性断言天然冲突 | 契约测试细则（输入→输出映射 + 事件序列断言）单独立项 | 超出本闭环范围 |
| NEW-2 | 31 Agent 终态的 DAG 可视化与依赖分析工具缺失 | 编排复杂度随 Agent 数增长 | 引入 DAG 渲染与环分析辅助工具单独立项 | 超出本闭环范围 |
| NEW-3 | 跨进程/跨机分布式 transport（gRPC/消息队列）演进未定义 | 当前 transport 限于内存与文件双实现 | 按同 Protocol 扩展第三实现单独立项 | 超出本闭环范围 |
| NEW-4 | MITRE ATLAS v2026.11 Hardware 平台（硬件侧信道/硬件木马）未在 31 Agent 覆盖内 | 图优化方案 NEW-2 沿袭 | 后续迭代 Hardware Attack Agent 单独立项 | 超出本闭环范围 |
| NEW-5 | 监控接口对接外部 APM（Prometheus/OpenTelemetry）未定义 | 当前为纯函数 JSON 输出无 HTTP 服务 | 适配器模式扩展单独立项 | 超出本闭环范围 |
| NEW-6 | Agent 级预算划分比例的数值权威演进（双池到 Agent 上限的分配策略调优） | 划分规则首发于 orchestrator-budget 逻辑 | budget_policy.json 增加 agent_allocation 段走变更控制 | 超出本闭环范围 |
| NEW-7 | a2a.py 双薄壳转正后与生产 Agent 注册表的语义边界（攻击模拟态 vs 编排态）需持续区隔 | 转正仅复用 AgentCard/Registry 结构，攻击语义字段（rogue/poisoned_history）不进入生产注册表 | 迁移文档中设语义隔离条款单独立项 | 超出本闭环范围 |

---

## 七、目录组织规范（目标目录树与清理清单）

### 7.1 目标目录树（P2 终态）

```
RedTeam-AI/
  arsenal/
    bus/                        # [新增 L2] 通信总线（7 文件）
      __init__.py
      events.py                 # BusEvent + BUS_EVENT_TYPES
      delegate.py               # TaskRequest / TaskResponse
      shared.py                 # SharedEntry 黑板 + 读权限分级
      transport.py              # MessageTransport Protocol + InMemory/File
      router.py                 # BusRouter 订阅路由
      gates.py                  # delegate_gates 三门适配 + 深度上限
    agents/                     # [新增 L3] 子智能体（P2 终态 ≤33 文件）
      __init__.py
      base.py                   # Agent 基类 + AgentCard + AgentRegistry + 状态机
      recon_agent.py            # P0
      attack_agent.py           # P0
      weapon_agent.py           # P0
      report_agent.py           # P0
      threat_model_agent.py     # P0
      （P1 +12：a2a 双薄壳转正 2、weapons 2、supply_chain 2、mcp 2、inversion 1、campaign 1、evidence/decoy 2）
      （P2 +14：GAP-01~14 对应 Agent）
    orchestrator/               # [新增 L1] 全局编排（3 文件）
      __init__.py
      orchestrator.py           # GlobalOrchestrator 五方法
      monitoring.py             # 五指标只读监控
    core|planner|campaign|weapons|recon|reporting|threat_model|governance|
    contracts|adapters|backends|infrastructure|inversion|mcp|supply_chain
                                # [L4 保留] 执行底座，目录与语义零变更
      governance/agent_scoring.py             # [新增] Agent 级评分三维度（S-13，≤200 行，score() 零修改）
  scenarios/                    # [保留] 顶层场景包（SCENARIOS-PATH-GUARD 约束，不移动）
  skills/                       # [保留] 10 技能包为声明式来源，按迁移台账逐步 Agent 化
  tests/
    bus/ agents/ orchestrator/ integration/   # [新增] Agent 层测试（14 文件）
    contracts|gates|seams|scenarios|disclosure|docs|payload-registry|
    quality|release|scaffold|skill-alignment  # [保留] 既有测试
  scripts/
    benchmark/bus_performance.py              # [新增] 性能基准
    quality/ scaffold/ ...                    # [保留]
  docs/
    agents/agent-coverage-matrix.md           # [新增受控] 标准覆盖映射
    agents/skill-to-agent-migration.md        # [新增受控] 迁移规范
    agents/agent-delegation-governance.md     # [新增受控] 委托治理（对应 S-6）
    agents/bus-event-governance.md            # [新增受控] 事件治理（对应 S-3）
    agents/shared-state-governance.md         # [新增受控] 共享状态治理（对应 S-4）
    agents/orchestrator-budget-governance.md  # [新增受控] 预算治理（对应 S-7）
    agents/bus-security-audit.md              # [新增受控] 通信安全审计（对应 S-14）
    agents/quality/docs_registry.json         # 注册表（注册条目增量合计 = 7）
  .planning/
    archive/                    # [新增] 前置方案归档区（3 份 superseded 文档）
    archive/logs/               # [新增] 一次性运行日志处置区
    backups/                    # [新增] 实施备份区
    global-agent-orchestration-final-solution-closed-loop-20261215.md  # 本蓝图
```

落位纪律：① 新增目录创建前逐个过 `python scripts/scaffold/new_path.py --dir <path>` 预检；② 依赖方向 L1→L2、L1→L3、L3→L2、L3→L4 单向，禁止反向 import；③ 子 Agent 文件命名 `*_agent.py`，一文件一 Agent 类；④ 顶层包不新增（不建第三 Python 包根，一切新层置于 arsenal/ 命名空间内）。

### 7.2 冗余与废弃对象清理清单（证据化）

| 对象 | 现状证据 | 处置动作 | 把关步骤 |
|---|---|---|---|
| .planning/ 一次性运行日志约 30 个 | b1~b6-commit.log、b*-smoke.txt、cg-v.log、cg.log、gs.log、full-*.log（7 个）、g-*.txt、g2-*.txt（6 个）、v1-gate*.log（3）、v1-final.log、v2-*.log（6）、hang-detect.log、f-gate.txt、tongqing-pytest*.txt（2）、pytest-output.txt、docs-commit.log、policy-commit.log、gates-only.log | 逐项移入 .planning/archive/logs/（价值随会话耗尽的工作产物） | ST-2 生成清单 → 人工逐项确认 → ST-18 执行 → V-27 核对 |
| 三份前置方案闭环文档 | agent-bus-architecture / governance-and-remaining-sync-optimization / agent-global-diagram-optimization（均 20261215） | 头部追加 superseded 标记（指向本蓝图）后移入 .planning/archive/ | ST-1 执行，前置核对表 A-1/A-2 已吸收其定义 |
| 根目录 mvp-generation-prompt-template.md | 模板类文档，引用 docs/design/ 系列规范 | 归属复核：过 new_path.py 预检定去留（预检不过则迁 docs/ 规范位置） | ST-18 执行，处置记录留档 |
| __pycache__/ 目录 | arsenal/scenarios/tests 内多处编译缓存 | 确认 .gitignore 覆盖（编译缓存不属工程产物，仓库内不追踪） | ST-2 核查 git status 无追踪即登记为合规 |
| 死代码与重复逻辑 | 无扫描基线 | vulture --min-confidence 80 生成基线 → 报告确认项逐条删除 | ST-2 建基线 → ST-18 证据化删除 → V-27 核对 |
| 既有闭环文档（历史批次） | closed-loop-debt-remediation-20261214、directory-optimization-closed-loop-20261214、closed-loop-ci-consistency-fix-20261215、closed-loop-portability-fix-20261215、closed-loop-stale-refs-cleanup-20261215、closed-loop-dryrun-20261212 | 保持原位不动（已完成的独立闭环记录，非本方案冲突物） | 不处置（超出本闭环范围的既有工作产物） |

---

## 八、多智能体协作协议规范

### 8.1 Command Bus 消息契约（同步委托）

TaskRequest（frozen dataclass，9 字段）：

| 字段 | 类型 | 语义 | 校验规则 |
|---|---|---|---|
| request_id | str | 委托唯一标识 | uuid4，全局唯一 |
| from_agent | str | 发起方 agent_id | 必须在 AGENT_REGISTRY |
| to_agent | str | 目标方 agent_id | 必须在 AGENT_REGISTRY，否则 rejected(agent_unavailable) |
| task_type | str | 任务类型（recon/attack/weapon/report/threat_model/…） | 与目标 AgentCard.capabilities 匹配 |
| payload_ref | str | 输入工件引用 | 指向 <run_dir> 落盘工件路径，不内联大对象 |
| budget_ref | str | 预算引用 | 指向 budget_policy.json 双池分配记录，余额不足 rejected(budget_exhausted_delegate) |
| scope_ref | str | 授权范围引用 | 指向 ROE/scope 工件 |
| depth | int | 委托深度 | > 4 直接拒绝（REDTEAM_TREE_DEPTH_CAP，数值从 policy 读取） |
| deadline_ts | str | 截止时间 | ISO-8601 UTC，超时返回 status=timeout |

TaskResponse（frozen dataclass，6 字段）：request_id / status（completed|rejected|timeout）/ result_ref（输出工件引用）/ consumed_budget（实际消耗）/ gate_receipts（三门 GateOutcome 轨迹）/ error_class（rejected 时取 escalation 新增三分类之一）。

### 8.2 Event Bus 事件契约（异步广播）

BusEvent（frozen dataclass，7 字段）：event_id / event_type / source_agent / payload_ref / timestamp / ttl / correlation_id。

事件命名空间（BUS_EVENT_TYPES，≥7 前缀）：`agent.*`（生命周期四态迁移）、`delegate.*`（委托发出/过门/返回）、`budget.*`（分配/消耗/回收/透支）、`asset.*`（资产发现/更新）、`evasion.*`（规避技术入库）、`defense.*`（防御观测）、`task.*`（任务分解/聚合）。发布权限 = source_agent 在 AGENT_REGISTRY 白名单；订阅经 BusRouter 前缀路由；BUS 前缀事件不进入现有五类 CoT 消费者管道（C-10 隔离）。

### 8.3 Shared State 黑板契约（状态共享）

SharedEntry（frozen dataclass，6 字段）：key / value / written_by / content_hash / timestamp / ttl。

键空间分级：`inventory:*`（资产清单，公开读，recon-agent 唯一写）、`budget:*`（预算余额，仅 orchestrator 读写）、`evasion:*`（规避技术库，公开读，weapon-agent 唯一写）、`defense:*`（防御画像，仅 report-agent 读，defense 域 Agent 唯一写）。content_hash 复用 canonical_json 确定性哈希；写方唯一违反 → ContractError；越权读写 → 拒绝 + 审计事件。

### 8.4 委托时序（八步标准流）

```
Orchestrator.decompose(scenario.depends_on → DAG)
  → Orchestrator.sort(拓扑序 + 环检测)
  → Orchestrator.select(AgentCard.capabilities 匹配 + 可用性检查，不可用→降级事件)
  → Orchestrator.allocate(双池上限划分，写 budget:* 黑板)
  → delegate_gates(TaskRequest)            # tool → supervision → approval 三门
  → InMemory/File Transport.send_request   # 同步直达或落盘
  → 目标 Agent.run(): observe(黑板+TaskRequest) → reason(strategy 规则) → act(L4 执行体)
      （循环至完成/预算耗尽/深度耗尽，深度每层 +1，>4 拒绝）
  → Transport.resolve_response → TaskResponse
  → Orchestrator.aggregate(回收未消耗预算 + 发布 task.* 事件 + 聚合报告)
```

### 8.5 独立性与低耦合纪律

① 子 Agent 相互零 import，一切交互经 L2 三通道；② Agent 对 L4 单向依赖且仅消费公开入口（Runtime.run/run_recon/weapon_scheduler/generate_report/threat_model），L4 内部结构变更不波及 Agent；③ 每个 Agent 可独立注册/摘除（注册表 heartbeat 摘除即退出编排，降级路径接管）；④ 契约先行：跨 Agent 只交换落盘工件引用（payload_ref/result_ref），对齐现有 run_dir 工件化先例；⑤ 每个 Agent 独立可测（InMemoryTransport 替身 + use_agents 开关）。

---

## 九、分阶段落地对齐方案（必落衔接）

### 9.1 批次与 spec-pipeline 实例映射

| 批次 | 范围 | 落地方式 | 退出条件 |
|---|---|---|---|
| P0（准备） | ST-1, ST-2 | 直接执行（工作产物区操作 + 预检记录，无产品代码） | V-1/V-2/V-3 PASS |
| P1（核心层） | ST-3~ST-9 | 必落 spec-pipeline 实例一（G0-G9，seam = bus+agents+orchestrator 新层边界，无既有文件接缝冲突） | V-4~V-17 全 PASS + pytest 全量回归 PASS |
| P2（治理与验证） | ST-10~ST-14, ST-21~ST-23 | 必落 spec-pipeline 实例二（seam = tests 四目录 + escalation/events/cli/registry/governance 受控扩展点） | V-18~V-23, V-31~V-33 全 PASS |
| P3（扩容与迁移） | ST-15~ST-17, ST-24 | 工程化批量推进（映射表驱动，每批次 ≤7 Agent，模板化生成 + 契约测试批量验收；ST-24 校验器扩展随批验收） | V-24~V-26, V-34 全 PASS |
| P4（收尾） | ST-18~ST-20 | 直接执行 + 全量复跑 | V-27~V-30 全 PASS + 校验器退出码 0 |

必落衔接要点：① P1/P2 各自以本蓝图对应 ST 集合为 spec 输入（spec-pipeline 的 G2 seam 判定走「新增独立层，不动既有接缝」口径）；② 实例注册：批次启动前先经 `gh` CLI 在 `hmbphxkw76-byte/RedTeam-AI` 登记对应 spec issue（对齐 `docs/agents/issue-tracker.md`，禁止脱离 gh 另建跟踪渠道），issue 正文直接引用本蓝图 ST 编号，不重写需求；③ 触发方式：每批次以 `/spec-pipeline`（唤醒词 `规范落地`）启动，spec 正文以本文档对应批次行 + ST 行为准；④ 内嵌确认点（G2 seam 核准、G3 ticket 图）按必落全文暂停等待人工确认，本蓝图不预豁免；⑤ 退出证据：批次 V-x 全 PASS（3 次复跑一致）+ pytest 全量回归 PASS + commit gate PASS。

### 9.2 更高效工程化路径（替代逐 ST 串行）

① 并行度：ST-4∥ST-5∥ST-6 三线并行（契约冻结后无相互依赖），P1 周期内总线/治理/智能体三组独立推进；② 模板化：P2/P3 的 26 个扩容 Agent 由 base.py 模板 + manifest 映射规范批量生成，人工只审 reason() 决策规则与事件订阅面；③ 契约测试先行：V-4~V-10 的契约断言可先于实现写就（frozen dataclass 字段数、Protocol 方法数为静态可验），实现即对齐；④ 单批次合流验收：P1 末一次跑 V-4~V-17 整组 + 集成链路，替代逐 ST 等待。

### 9.3 质量校验标准（每批次通用）

环境守卫：venv 激活 + `python -m pip install -e ".[test]"` 先行；批次退出 = 对应 V-x 全 PASS（复跑 3 次一致）+ `python -m pytest tests/ -q` 全量回归 PASS + commit gate PASS + 数值阈值改动（如有）走 PR 审核；任何批次 FAIL 按「表 C-2 复测与回归方案」处置，禁止跳过失败用例。

---

## 十、校验器调用

```bash
python scripts/quality/closed_loop_gate.py --root . --target .planning/global-agent-orchestration-final-solution-closed-loop-20261215.md --json .reports/closed-loop/20261215-global-agent-orchestration.json
```

预期：G0–G7 全部 PASS，退出码 0。
