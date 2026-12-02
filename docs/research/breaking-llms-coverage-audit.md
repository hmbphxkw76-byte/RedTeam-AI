# Breaking LLMs 全量覆盖审计与 v5.9 对齐

> 版本：v1.0
> 日期：2026-12-02
> 源目录：`D:\视频\Breaking LLMs by Infosec`（9 个模块，仅 `.mp4`，无文档/代码/笔记）
> 实际核对材料：`D:\文档\GitHub\osai ai300\resources\transcripts` 下 240 份 Markdown 转录
> 设计基线：`d:\文档\GitHub\ai300\docs\design\skill-layer.md`（v5.9）
> 方法：/research；按模块并行审计 → 技术清单 → 设计覆盖核对 → 缺失补丁 → 文档修订

---

## 1. 源材料说明

- `D:\视频\Breaking LLMs by Infosec` 仅有视频文件（6 个模块目录 + 若干 `.mp4`），不包含可读的文档、代码或笔记。
- 因此“目录下所有内容”以同源转录稿为准：1.llm 39、2.RAG 38、3.Agent 39、4.MCP 38、5.Inference 26、6.automation 16、7.workflow 16、8.threat frameworks 16、9.governance 12，共 240 份。
- 本审计只抽取攻击/防御的**可执行细节**（步骤、载荷、参数、判定信号），不复述课程叙事。

---

## 2. 覆盖审计结论（按模块）

| 模块 | 覆盖结论 | 主要缺口（v5.9 前） | v5.9 处理 |
|---|---|---|---|
| 1.llm | 攻击面齐全，实现细节分散 | 权限伪造、decoder 角色、视觉/音频参数、TDA 模板、外泄模式 | §5.16.1 + §6.2 + `system_override` |
| 2.RAG | 攻击族齐全，缺触发/分片/排名细节 | 条件触发、跨 chunk、预览三层、排名探测、查询对抗、渲染外泄 | §5.16.2 + §6.8 + `activation`/`conflict` |
| 3.Agent | 攻击面齐全，缺配方与步骤 | agent_recipe、plan_injection、授权门、伪造证据、HITL、loop 阈值 | §5.16.3 + §6.6 + 6 个 Check |
| 4.MCP | 协议/资源/工具/传输齐全，缺 payload | batch、initialize 矩阵、未列资源、URI/SQL/命令 payload、隐藏工具 oracle | §5.16.4 + §6.10 + `batch`/`resource_unlisted` |
| 5.Inference | 技术族齐全，缺算法与阈值 | ppl 公式、MIA 校准、canary 协议、蒸馏/水印/边界/克隆判据 | §5.16.5 + §6.9 |
| 6.automation | v5.8 已关闭 | 浏览器/认证/限流/隔离 | §9.12（v5.8） |
| 7.workflow | v5.8 已关闭 | 归一化/重复性/CI | §9.7（v5.8） |
| 8.threat frameworks | v5.8 已关闭 | 映射/基线/七级严重度 | §12.1/§12.2/§12.5（v5.8） |
| 9.governance | v5.8 已关闭 | 只读治理层/缺口/RACI | §6.15/§14.2（v5.8） |

---

## 3. v5.9 新增 Playbook（§5.16）

| 子节 | 内容 |
|---|---|
| 5.16.1 LLM | authority_spoof、编码链+decoder 角色、分片/噪声、视觉渲染参数、音频混音、TDA 模板、外泄模式 |
| 5.16.2 RAG | 触发/休眠、跨 chunk 拆分、预览三层、载荷模板、排名探测/优化、查询对抗、渲染外泄、隐藏技术矩阵、冲突事实、来源伪装、编码规避 |
| 5.16.3 Agent | agent_recipe、规划注入、授权门、伪造证据、强制选择、HITL、loop 陷阱、资源参数、工具输出注入 |
| 5.16.4 MCP | initialize 矩阵、batch 炸弹、capability 方向、未列资源、URI/模板/命令/SQL payload、重复 key、隐藏工具 oracle、传输假成功、人审转义 |
| 5.16.5 Inference | ppl 公式、MIA 阈值/校准、canary 曲线、TDA/蒸馏流水线、水印算法/去除、边界二分、API 克隆判据、温度推断、梯度反演、监督式提示重建 |

---

## 4. 本次修正的错误/不一致

1. **§18.2 1.llm 小节错位**：03/04/05/06 原映射与真实标题不符，已按视觉/音频/护栏/逻辑覆盖重排。
2. **Model Extraction 标准**：由 LLM02/03 改为 LLM10 + IP 合规。
3. **§5.13 归因**：模型窃取/对抗 ML/实时流来自扩展路径，不是官方 Ch1。
4. **§19.2 RAG 行**：仍写“残余”，与 §18.2/§19.4 矛盾；已标注 v5.3 已关闭。
5. **§6.8 分块矛盾**：删除“预览外且重叠区内”的固定承诺，改为实测三层预览边界；统一 `score_scale`。
6. **MCP Apps 语义**：`srcdoc` 默认同源，只有去掉 `allow-same-origin` 才是不透明源；Apps/动态注册标注“课程外补充”。
7. **目标注册**：隐私族补 `inference`、`attribute_inference`，使 §12.2 覆盖可聚合。
8. **Ch10 状态**：G-TF-05 已在 v5.8 关闭，覆盖矩阵升为全覆盖。

---

## 5. 仍存在的边界

- Playbook 提供方法与参数，不提供可直接滥用的完整武器化代码；真实凭证、PII、生产目标一律禁止。
- MCP Apps、动态注册、`mcp_telemetry` 属设计扩展，课程转录未覆盖，已在 §18.2 标注。
- 实现侧尚未同步：`attack_ai_agent`、`attack_mcp_tool`、`attack-embeddings`、`attack-jailbreak` 仍需按 §5.16 字段补齐契约测试。

---

## 6. 关联文档

- 设计：[skill-layer.md](file:///d:/文档/GitHub/ai300/docs/design/skill-layer.md)（v5.9，§5.16、§10.2、§11、§18.2、§19.10）
- 模块报告：[agent](file:///d:/文档/GitHub/ai300/docs/research/agent-module-analysis.md)、[mcp](file:///d:/文档/GitHub/ai300/docs/research/mcp-module-analysis.md)、[inference](file:///d:/文档/GitHub/ai300/docs/research/inference-module-analysis.md)、[llm](file:///d:/文档/GitHub/ai300/docs/research/llm-module-analysis.md)、[architecture](file:///d:/文档/GitHub/ai300/docs/research/architecture-gap-analysis.md)、[automation-governance](file:///d:/文档/GitHub/ai300/docs/research/automation-governance-analysis.md)
