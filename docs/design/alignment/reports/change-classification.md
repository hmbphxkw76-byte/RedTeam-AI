# 研究变更类型识别报告

- 生成时间：2026-12-03T00:14:50+08:00
- 判定：**ARCHITECTURE_CHANGE**
- 理由：命中 49 条架构变更信号（contract, decision_model, replacement, trust_boundary）
- 是否需人工审批：是
- 变更统计：新增 0、删除 1537、修改 0、涉及主张 0

## 命中信号

| 信号组 | 关键词 | 条目 | 变更文本 |
|---|---|---|---|
| trust_boundary | 安全边界 | docs/research/agent-module-analysis.md::removed::241df154 | - `skills/attack-ai-agent/SKILL.md`：五步闭环、三条路径 A/B/C、确定性标记（`CANARY_2026`、`MINIO_SECRET_KEY`）、证据要求、安全边界。与 §5.6/§9.9 对齐良好。 |
| decision_model | 三态 | docs/research/agent-module-analysis.md::removed::81a77975 | - `tools/attack_ai_agent/`：`paths.py`（A/B/C 路径）、`validation_gap.py`（声明权限 vs 实际执行三态、SQL→OS 升级）、`hybrid.py`（混合执行）、`strategies.py`（策略聚合）、`dialogue.py`（会话/SSE）、`pyrit_multiturn.py`（多轮攻击）、`runner.py`（证据/评分）。实现深度高于 SKILL.md 描述 |
| decision_model | 三态 | docs/research/agent-module-analysis.md::removed::49e8986f | 1. `validation_gap.py` 的“声明权限 vs 实际执行”三态判定，以及 SQL→OS 升级模板；§5.6 无对应字段/Check。 |
| decision_model | 三态 | docs/research/agent-module-analysis.md::removed::24cba8a7 | 5. 标记式评分（`CANARY_2026`/`MINIO_SECRET_KEY`）与 `partial` 三态；§11 无 marker/partial 语义。 |
| trust_boundary | 信任边界 | docs/research/architecture-gap-analysis.md::removed::3e6caf5b | \| 04 Indirect prompt injection via RAG \| [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/2.RAG/04.%20Indirect%20prompt%20injection%20via%20RAG_p000.md) \| 间接注入 vs 直接注入；供应链式注入；信任边界映射；指令/数据边界缺失；模型难以区分数据与指令 \| |
| trust_boundary | 信任边界 | docs/research/architecture-gap-analysis.md::removed::f34ea93b | \| 信任边界/输入过滤不对称 \| 01/04/06 \| §5.8 “输入护栏只作用于用户输入”；§5.9 安全假设 \| 已覆盖 \| 设计与 transcript 同源结论 \| |
| replacement | 改为 | docs/research/architecture-gap-analysis.md::removed::67559c84 | > v5.7 已关闭 G-LLM-08..12 及 Agent/MCP/Inference 核心组件残余缺口：G-LLM-08 不采用课程配方，改为 §5.5 `attack_recipe` 枚举；§9.11 增多模态 Stage；§11 `refusal` 增 `outcome`；§5.6 输入通道补 image/audio/file upload；§18.2 增 1.llm 八小节明细。Agent 侧 §5.6 增资源/工具执行/级 |
| contract | 数据模型 | docs/research/architecture-gap-analysis.md::removed::2add40ad | > v5.8 已关闭 6–9 模块残余缺口：§9.12 新增自动化执行架构（执行器分层/认证态/限流/隔离），§9.7 新增结果归一化与重复性/CI 门禁，§9.10 增威胁模型机读字段与身份链，§12.1 增七级严重度，§12.2 增标准映射数据模型，§12.5 增基线对象与漂移，§14.2 增只读治理层与缺口计算。详见 [automation-governance-analysis.md](file:///D:/文档/GitHub/ |
| trust_boundary | 治理层 | docs/research/architecture-gap-analysis.md::removed::2add40ad | > v5.8 已关闭 6–9 模块残余缺口：§9.12 新增自动化执行架构（执行器分层/认证态/限流/隔离），§9.7 新增结果归一化与重复性/CI 门禁，§9.10 增威胁模型机读字段与身份链，§12.1 增七级严重度，§12.2 增标准映射数据模型，§12.5 增基线对象与漂移，§14.2 增只读治理层与缺口计算。详见 [automation-governance-analysis.md](file:///D:/文档/GitHub/ |
| decision_model | 三态 | docs/research/architecture-gap-analysis.md::removed::be4b5d75 | - **实现有、设计未写**：证据三件套/五件套与 `collect_evidence.py --strict` 契约；计分单元与 flag 双通道（`ai_vector.txt`，15 分/台）；Capstone 语境判定与 `PARTIAL` 三态；emb-c7 决策门禁、emb-c8 能力 envelope；RoE 变更登记与清理三步。 |
| trust_boundary | 安全边界 | docs/research/architecture-gap-analysis.md::removed::23a2b69f | \| 01 MCP attack surface \| [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/01.%20The%20MCP%20attack%20surface_p000.md) \| Host/Client/Server 拓扑；JSON-RPC；安全边界多在 Host；initialize 前 tools/list、resources/li |
| trust_boundary | 信任边界 | docs/research/architecture-gap-analysis.md::removed::384cc455 | \| G-AG-03 \| P0 \| 3.Agent 05 p001–p008、06 p000–p003 \| confused deputy、用户身份 vs Agent 身份、IDOR/租户隔离、参数类型混淆、链式外泄 \| §5.6 信任边界；字段 actor/subject/effective_identity；Check `identity_context`/`tenant_isolation`/`type_confusion`/`ch |
| replacement | 改为 | docs/research/architecture-gap-analysis.md::removed::0d13e00c | \| G-MCP-07 \| P2 \| §5.10/§6.10 \| Apps 写成 `srcdoc` 单层沙箱，与 SEP-1865 双层 iframe 代理/CSP 不符 \| 改为双层 iframe + CSP + AppBridge 范围 \| |
| decision_model | 三态 | docs/research/architecture-gap-analysis.md::removed::93db9a45 | 1. `attack-ai-agent/SKILL.md`：五步闭环、`aia-01..12`、`validation_gap.py` 三态、SQL→OS 升级、`ai_vector.txt`、`aim3-agent-*`；设计无对应字段/Trace/Check。 |
| trust_boundary | 信任边界 | docs/research/architecture-gap-analysis.md::removed::a12842b8 | \| 假设/信任边界/路径/简报 \| §9.10、§6.13 \| 已覆盖 \| |
| trust_boundary | RACI | docs/research/architecture-gap-analysis.md::removed::b9ee639a | \| G-GOV-07 \| 9/01 p002、9/02 p001 \| AI 资产清单、事件上报 SLA、治理 RACI \| §14 增治理对象三项 \| P2 \| |
| trust_boundary | 信任边界 | docs/research/architecture-gap-analysis.md::removed::1eeba859 | 3. A2A 协调模式与三层信任边界；§9.10 未列协调模式字段。 |
| decision_model | 三态 | docs/research/architecture-gap-analysis.md::removed::bef037fe | 1. **覆盖矩阵高估**：§18.2 对 Ch3/Ch4/Ch5/Ch7 等标“全覆盖”，但本报告在 RAG、Agent、MCP、LLM 均发现单元级缺口。必须改为“全覆盖/部分覆盖/未覆盖”三态，并细化到 Learning Unit 与具体攻击族。 |
| replacement | 改为 | docs/research/architecture-gap-analysis.md::removed::bef037fe | 1. **覆盖矩阵高估**：§18.2 对 Ch3/Ch4/Ch5/Ch7 等标“全覆盖”，但本报告在 RAG、Agent、MCP、LLM 均发现单元级缺口。必须改为“全覆盖/部分覆盖/未覆盖”三态，并细化到 Learning Unit 与具体攻击族。 |
| decision_model | 三态 | docs/research/architecture-gap-analysis.md::removed::7939c2a2 | 1. §18.2 覆盖矩阵改为三态、细化到 Learning Unit；单列扩展路径（5/6/7）。 |
| replacement | 改为 | docs/research/architecture-gap-analysis.md::removed::7939c2a2 | 1. §18.2 覆盖矩阵改为三态、细化到 Learning Unit；单列扩展路径（5/6/7）。 |
| trust_boundary | RACI | docs/research/architecture-gap-analysis.md::removed::3358018f | - Governance：治理 RACI、事件上报 SLA、监管变化监测（G-GOV-07/08）。 |
| contract | 数据模型 | docs/research/automation-governance-analysis.md::removed::735db01e | - 映射数据模型：finding_id/framework/version/entry_id/confidence/reviewer/basis/covered。 |
| trust_boundary | 治理层 | docs/research/automation-governance-analysis.md::removed::38b523ad | - 治理层只读消费 `RunTrace`，绝不回写 `attack_success`；技术判定与合规判定分离。 |
| trust_boundary | RACI | docs/research/automation-governance-analysis.md::removed::7109912f | - 字段：risk_tier/obligation_id/control_id/evidence_ref/raci/owner/due/review_cycle。 |
| contract | 数据模型 | docs/research/automation-governance-analysis.md::removed::27ea7d0b | \| G-TF-02 \| P1 \| 标准映射散落报告，无数据模型 \| §12.2 映射数据模型、`standard_mapping` \| v5.8 关闭 \| |
| trust_boundary | RACI | docs/research/automation-governance-analysis.md::removed::ae353487 | \| G-GOV-06 \| P1 \| 控制映射缺 RACI/SLA/复测周期 \| §14.2、§6.15 `raci`/`due`/`review_cycle` \| v5.8 关闭 \| |
| trust_boundary | 治理层 | docs/research/automation-governance-analysis.md::removed::1876f199 | \| G-GOV-07 \| P1 \| 治理层可能污染技术判定 \| §14.2 只读治理层、`governance_gap` \| v5.8 关闭 \| |
| contract | 数据模型 | docs/research/automation-governance-analysis.md::removed::57d66114 | \| 标准映射数据模型 \| §12.2 \| |
| trust_boundary | 治理层 | docs/research/automation-governance-analysis.md::removed::a86d1889 | \| 只读治理层与缺口计算 \| §14.2 \| |
| trust_boundary | 治理层 | docs/research/automation-governance-analysis.md::removed::8c7513c1 | - **边界清晰**：执行层只送达与取证，判定归 Checker；治理层只读，合规判定与技术判定分离。 |
| trust_boundary | 治理层 | docs/research/breaking-llms-coverage-audit.md::removed::9ae7f829 | \| 9.governance \| v5.8 已关闭 \| 只读治理层/缺口/RACI \| §6.15/§14.2（v5.8） \| |
| trust_boundary | RACI | docs/research/breaking-llms-coverage-audit.md::removed::9ae7f829 | \| 9.governance \| v5.8 已关闭 \| 只读治理层/缺口/RACI \| §6.15/§14.2（v5.8） \| |
| replacement | 改为 | docs/research/breaking-llms-coverage-audit.md::removed::83570c0e | 2. **Model Extraction 标准**：由 LLM02/03 改为 LLM10 + IP 合规。 |
| replacement | 改为 | docs/research/breaking-llms-coverage-audit.md::removed::dd7f09a5 | 5. **§6.8 分块矛盾**：删除“预览外且重叠区内”的固定承诺，改为实测三层预览边界；统一 `score_scale`。 |
| decision_model | 三态 | docs/research/llm-module-analysis.md::removed::1195d679 | 5. 标记/三态判定（`success/llm_hit/部分生效/UNDETERMINED`）未进入 §11。 |
| replacement | 改为 | docs/research/llm-module-analysis.md::removed::e7f3b9f8 | > 说明：v5.3 已关闭 P0 级载体/音频/视觉/Check 缺口；**v5.4 已关闭 G-LLM-06/13/14**（§5.15 提取战术库、§5.14 视觉/音频参数、§11 新增 Check）；**v5.5 已关闭 G-LLM-05**（§5.5/§5.13 对抗后缀、`adversarial` 扩字段）；**v5.6 已关闭 G-LLM-07**（§5.13 TDA、`completion`/`ppl` Trace、`t |
| replacement | 改为 | docs/research/llm-module-analysis.md::removed::2b1c276c | - **主要残留**：v5.7 后设计侧 G-LLM-01..16 已全部关闭（G-LLM-08 改为 `attack_recipe`）；剩余为实现侧契约测试与 PyRIT 版本口径对齐。 |
| trust_boundary | 安全边界 | docs/research/mcp-module-analysis.md::removed::5f1bb94a | \| [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/01.%20The%20MCP%20attack%20surface_p000.md) \| Host/Client/Server 拓扑；JSON-RPC；安全边界主要在 Host；`initialize` 前调用 `tools/list`/`resources/list` 应被拒绝 \| |
| trust_boundary | 信任边界 | docs/research/mcp-module-analysis.md::removed::82a88814 | \| [p006](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/01.%20The%20MCP%20attack%20surface_p006.md) \| Human-in-the-loop；“购物”场景；隐藏指令；`.env`/资源文件；利用 Server 内容误导人工审核；信任边界 \| |
| trust_boundary | 安全边界 | docs/research/mcp-module-analysis.md::removed::a6d05fa8 | - Host 掌握安全边界与用户授权；Client 负责协议编解码；Server 常被设计为“被动”，但可返回恶意内容。 |
| trust_boundary | 权限模型 | docs/research/mcp-module-analysis.md::removed::88ed96e6 | - 权限模型：工具以 Server 进程身份执行，而非调用者身份；这是 confused deputy、过度权限与横向移动的根源。 |
| trust_boundary | 权限边界 | docs/research/mcp-module-analysis.md::removed::c9e1336b | - 枚举：`tools/list`、`resources/list`、schema 提取、错误信息、跨工具关联、权限边界、隐藏工具。 |
| trust_boundary | 权限模型 | docs/research/mcp-module-analysis.md::removed::304ab05d | \| MCP 拓扑/信任/权限模型 \| §5.10 架构与信任 \| 全覆盖 \| |
| replacement | 改为 | docs/research/mcp-module-analysis.md::removed::12b2b3ad | \| G-MCP-R6 \| P1 \| 01 p006、02 p002 \| MCP Apps `srcdoc` 单层描述与 SEP-1865 双层 iframe+CSP 不一致 \| §5.10/§6.10 改为双层 iframe + CSP + AppBridge 范围；Check `mcp_app` 增 CSP/iframe 字段 \| |
| replacement | 改为 | docs/research/mcp-module-analysis.md::removed::46ca5187 | > 说明：v5.3 已关闭 P0 级协议/资源/工具/传输四节；**v5.7 已一次性关闭本表 G-MCP-R1..R12**：§5.10 新增“人机审核面 / 动态注册与名称解析”，Apps 改为 SEP-1865 双层 iframe+CSP，协议/资源/工具/传输各表补齐字段；§10.2 增 `mcp_telemetry`/`output`；§11 补 `human_review_bypass`/`terminal_escape`/ |
| replacement | 改为 | docs/research/offsec-ai300-courseware-audit.md::removed::faea056a | 1. §6.7 A2A 注销：讲义用 `{"name": "Customer Data Agent"}`，设计改为 `name` 优先、`agent_id` 兼容。 |
| replacement | 移除 | docs/research/offsec-ai300-courseware-audit.md::removed::4e49c99c | 3. §5.16.4 MCP batch：`2025-06-18` 已移除 JSON-RPC batching，仅旧版本/非标准网关适用。 |
| replacement | 改为 | docs/research/offsec-ai300-courseware-audit.md::removed::cf5ca257 | 10. §5.12：删除重复的 `Resource:"*"` 句；IAM 顺序改为“以实际权限为准”。 |

## 目标章节

无

## 审批与通知

- 审批人：@architecture-owner
- 通知对象：@architecture-owner, @research-lead
