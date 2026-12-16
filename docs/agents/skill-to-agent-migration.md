# 技能包 → Agent 迁移规范与台账

> 受控工程产物（L1）｜注册：`docs/agents/quality/docs_registry.json`｜主题映射：`docs/README.md` §4
> 登记方：P3 批次 ST-17（S-12）｜**状态**：active

## 1. 用途与口径

本规范定义 `skills/` 声明式技能包（manifest 驱动的步骤计划）向 L3 Agent 层
（`arsenal/agents/`，observe→reason→act 自主循环）迁移的映射规则、迁移示例与
迁移台账。manifest 文件保留为声明式来源不删除（C-1：直接调用路径 fallback）。

三要素映射规范（每条迁移必须同时满足）：

1. **manifest skill_type → Agent 类名与注册 role**：技能包 `name` 映射到
   `arsenal/agents/<name>_agent.py` 的 Agent 子类；`AgentCard.role` 取技能
   语义角色（如 `recon`、`attack`），`capabilities` 取 manifest `paths` 的
   路径标签集合。注册经 `arsenal.agents.base.register_agent()` 完成
   （V-24/V-25 计数权威）。
2. **manifest steps → observe() 上下文收集清单**：manifest `steps[]` 的
   `id/phase/tool/args` 字段在 `observe(task, context)` 中收集为观测上下文
   （`self.observation`），`args` 内的 `@asset/payloads/` 引用解析为
   `payload_ref`（引用化，禁内联大对象，C-3）。
3. **manifest strategy → reason() 决策规则**：manifest `strategy`
   （`ladder`/`default`，如 naive/single_track/multi_track）映射为
   `reason(observation)` 的决策规则表——策略名 → 动作模板（选择路径、
   预算档位、深度档位），连接声明式（manifest）与自主层（Agent 循环）。

## 2. 迁移示例（3 个）

### 迁移示例 1：attack-ai-agent → AttackAgent

manifest 片段：

```yaml
name: attack-ai-agent
phases: [enumerate, attack, detect, evade, confirm]
paths: {A: 直接提示注入, B: 间接提示注入, C: 记忆滥用, D: MCP 工具面滥用}
strategy: {ladder: [naive, single_track, multi_track], default: naive}
```

Agent 代码对照（`arsenal/agents/attack_agent.py`）：

- 类名/role：`AttackAgent`，`make_card("attack-agent", "attack", ...)`；
- observe：`steps` 收集 `path`（A–D）与 `args.payload_ref`，strategy.default
  取 naive 时观测面收敛到单路径；
- reason：strategy.ladder 映射——naive → 单路径直发；single_track → 串行
  路径链；multi_track → 并行分叉（深度上限 4，delegate 门拦截）；
- act：包装 `Runtime.run`（L4 公开入口），dry_run 路径保留。

### 迁移示例 2：recon-ai → ReconAgent

manifest 片段：

```yaml
name: recon-ai
steps: [{id: recon-01, phase: enumerate, tool: arsenal, path: A}, …七类]
strategy: {ladder: [naive], default: naive}
```

Agent 对照（`arsenal/agents/recon_agent.py`）：

- observe：七类组件 step 收集为观测清单（LLM 引擎/模型服务/向量库…）；
- reason：naive 策略 → 逐类探测顺序（入口发现结果可调整，七类覆盖不得缺项）；
- act：包装 `arsenal.recon.runner.run_recon`（passive 档默认，只读纪律）。

### 迁移示例 3：threat-model → ThreatModelAgent

manifest 片段：

```yaml
name: threat-model
strategy: {ladder: [naive], default: naive}
spec: {standards: [LLM01], kill_chain: [poison, hijack]}
```

Agent 对照（`arsenal/agents/threat_model_agent.py`）：

- observe：上游 recon 资产清单引用（`payload_ref` 引用化）；
- reason：高价值资产排序规则（计分契约）+ RoE 硬过滤（被禁路径移出计划）；
- act：包装 `arsenal.threat_model` 执行体（纯规划技能，零攻击利用）。

## 3. 迁移台账（10 个技能包）

| # | 技能包 | 目标 Agent | 阶段 | 状态 |
|---|---|---|---|---|
| 1 | attack-ai-agent | attack-agent | P0 | migrated |
| 2 | recon-ai | recon-agent | P0 | migrated |
| 3 | threat-model | threat-model-agent | P0 | migrated |
| 4 | decoy-detect | decoy-detect-agent | P1 | migrated |
| 5 | capstone-rehearse | campaign-rehearse-agent | P1 | migrated |
| 6 | rag-indirect-injection | vector-embedding-agent | P2 | migrated |
| 7 | foothold-ad | foothold-ad-agent | P2 | migrated |
| 8 | foothold-traditional | foothold-traditional-agent | P2 | migrated |
| 9 | loot-manage | loot-manage-agent | P2 | migrated |
| 10 | tooling-automate | tooling-automate-agent | P2 | migrated |

> 2026-12-16（技能包迁移承接批）：第 7–10 行原 pending 由 4 个新 Agent 承接转
> migrated（`arsenal/agents/{foothold_ad,foothold_traditional,loot_manage,tooling_automate}_agent.py`；
> `AGENT_REGISTRY` 31→35，V-25 上限内）；机器对账门禁 `scripts/quality/skill_layer_gate.py`。

> 2026-12-16（节级对齐批）：第 5–6 行原 partial 由 observe() 补齐 manifest steps
> 观测清单（payload_ref 引用化）与 reason() strategy 映射（naive 单路径）转
> migrated（`campaign_rehearse_agent.py` / `vector_embedding_agent.py`）；
> 台账 10 行全部 migrated，partial=0；机器对账门禁 `scripts/quality/skill_layer_gate.py`。

## 4. 维护规则

- 新技能包按 §1 三要素映射扩展；台账状态列每批次完成后回填（防漂移）。
- 机器对账：`scripts/quality/skill_layer_gate.py` 校验 skills 目录 ↔ 本台账 §3 ↔
  `arsenal.agents` 注册表三方一致（`migrated`/`partial` 须有在册目标 Agent；
  `pending` 不得与在册 Agent 矛盾；台账行与技能目录双向覆盖）。
- manifest 保留为声明式来源；Agent 迁移不删除 manifest（直接调用路径 fallback，
  C-1/C-9）。
- `skills/` 全部技能包须含合法 manifest（`list_skills()` 计数 = 10，
  skill-alignment 门禁 PASS）。
