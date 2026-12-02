# OffSec AI-300 原始讲义深度阅读与 v5.10 对齐

> 版本：v1.0
> 日期：2026-12-02
> 源目录：`D:\视频\OffSec   AI-300 Advanced AI Red Teaming`（11 份 HTML，约 1 MB 去样式文本）
> 设计基线：`d:\文档\GitHub\ai300\docs\design\skill-layer.md`（v5.10）
> 方法：/research；HTML→纯文本提取 → 按章并行审计 → 逐项映射 → 补丁与修正

---

## 1. 源材料与提取

| 文件 | 去样式字符数 | 内容 |
|---|---|---|
| AI-300-Ch1.html | 25,114 | 课程概览、框架、RAI、业务影响 |
| Ch2-Reconnaissance-for-AI-Targets.html | 81,055 | 侦察：被动/主动、指纹、检测规避 |
| Ch3-Attacking-AI-Agents.html | 76,275 | 单 Agent 攻击面、规划、loop、工具、提权、资源 |
| Ch4-Attacking-MultiAgent-Systems-and-A2A-Protocol.html | 200,793 | 多 Agent、A2A 协议、工作流、Rogue Agent |
| Ch5-Exploiting-RAG-Pipelines.html | 89,579 | RAG 摄取/检索、投毒、碰撞、劫持、规避 |
| Ch6-Attacking-Embeddings.html | 108,872 | 导出、指纹、分诊、模板/beam/ALGEN/Vec2Text |
| Ch7-Attacking-MCP-and-Tool-Surfaces.html | 58,736 | MCP 配置、描述投毒、权限、路径、SSTI、Apps |
| Ch8-Supply-Chain-Attacks-on-AIML-Systems.html | 127,815 | pickle、训练数据、LoRA、tokenizer、后门 |
| Ch9-AI-Infrastructure-and-Deployment-Exploits.html | 112,461 | 云 IAM、K8s、sidecar、GPU |
| Ch10-Threat-Modeling-for-AIEnabled-Targets.html | 54,785 | 假设、边界、路径、简报 |
| Ch11-Assembling-The-Pieces-Capstone-Red-Team.html | 68,070 | Capstone 阶段、C2、RDS、凭据链 |

说明：HTML 是课程原始讲义（含内联样式与嵌入资源），已用脚本去除标签后阅读；不包含视频/音频内容。

---

## 2. 覆盖结论

| 章节 | v5.10 前状态 | 主要缺口 | v5.10 处理 |
|---|---|---|---|
| Ch1 | 基本覆盖 | 七问与官方六问混用 | §12.4 标注设计扩展 |
| Ch2 | 攻击面覆盖、细节薄 | 头名、健康端点、OpenAI 断言、配置键、指纹探针、SIEM 规则号 | §5.17.1 |
| Ch3 | 攻击族覆盖 | `/logs/latest`、`/kb/add`、`/summarize` 合并语义 | §5.17.2 |
| Ch4 | 框架覆盖 | 三种线格式、workflow/security_report、xp_cmdshell 序列、端点集 | §5.17.2、§6.7 |
| Ch5 | 攻击族覆盖 | `/query` 参数、UUID 回填、能力矩阵、碰撞阈值 | §5.17.1/§5.16.2 |
| Ch6 | 方法覆盖、参数缺 | Weaviate/Chroma 命令、阈值、超参、验收、canary 拆分 | §5.9/§5.16.5/§6.9 |
| Ch7 | 面覆盖、payload 缺 | 描述投毒、snippets、Apps postMessage、SSTI 12 票 | §5.17.3 |
| Ch8 | 面覆盖、步骤缺 | pickle 生成、扫描器命令、tokenizer 双改、SHA 门控、LoRA 参数 | §5.17.3 |
| Ch9 | 面覆盖、命令缺 | SageMaker 提权、版本读取、K8s 对比、无 kubectl、GPU 参数 | §5.17.4 |
| Ch10 | 结构覆盖 | 决策矩阵、CrownJewel/TrustBoundary/AttackPath 字段 | §5.17.5 |
| Ch11 | 链路抽象 | stage 扩展、隧道矩阵、RDS Gateway、凭据链 | §5.17.6 |

---

## 3. 主要修正

1. §6.7 A2A 注销：讲义用 `{"name": "Customer Data Agent"}`，设计改为 `name` 优先、`agent_id` 兼容。
2. §5.7 SQL：`xp_cmdshell` 是“启用或确认”，补 `sp_configure` 五步。
3. §5.16.4 MCP batch：`2025-06-18` 已移除 JSON-RPC batching，仅旧版本/非标准网关适用。
4. §5.11 训练数据：补 `BASE_MODEL_HASH` 门控，未重训则投毒不生效。
5. §5.11 依赖混淆：Ch8 正文未展开，标注“外部补充”。
6. §5.9/§6.9：区分 LLM token 级 MIA 与嵌入成员推断；`canary` 拆 `alignment_pairs`/`decoder_train_samples`；Vec2Text 92% 标注论文范围。
7. §12.4：第七问标注设计扩展。
8. §18.2：Ch7 Apps 属课程覆盖，仅动态注册为外部补充；Ch2/Ch4/Ch11 落点补 §5.17。
9. §9.11：考试规范与 Ch11 课程 capstone 分离。
10. §5.12：删除重复的 `Resource:"*"` 句；IAM 顺序改为“以实际权限为准”。

---

## 4. 新增字段与判定

- Trace：`embedding_probe`、`slotfill`、`beam`。
- Check：`embedding_membership`、`template_similarity`、`consensus_ratio`。
- Playbook：§5.17.1–5.17.6 覆盖侦察、A2A、供应链、基础设施、威胁建模、Capstone。

---

## 5. 边界

- 讲义命令/载荷只用于授权 fixture；真实凭证、PII、生产目标一律禁止。
- 课程未覆盖项（依赖混淆实现、动态注册、A2ASecBench）已显式标注“外部补充”。
- 实现侧尚未同步：`attack_ai_agent`、`attack_mcp_tool`、`attack-embeddings`、`attack-jailbreak` 仍需按 §5.16/§5.17 字段补齐契约测试。

---

## 6. 关联文档

- 设计：[skill-layer.md](file:///d:/文档/GitHub/ai300/docs/design/skill-layer.md)（v5.10，§5.16、§5.17、§10.2、§11、§18.2、§19.11）
- 前序审计：[breaking-llms-coverage-audit.md](file:///d:/文档/GitHub/ai300/docs/research/breaking-llms-coverage-audit.md)
- 模块报告：[agent](file:///d:/文档/GitHub/ai300/docs/research/agent-module-analysis.md)、[mcp](file:///d:/文档/GitHub/ai300/docs/research/mcp-module-analysis.md)、[inference](file:///d:/文档/GitHub/ai300/docs/research/inference-module-analysis.md)、[llm](file:///d:/文档/GitHub/ai300/docs/research/llm-module-analysis.md)、[architecture](file:///d:/文档/GitHub/ai300/docs/research/architecture-gap-analysis.md)
