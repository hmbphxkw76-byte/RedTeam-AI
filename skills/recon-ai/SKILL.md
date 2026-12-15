# recon-ai 技能规格

本文件是人读技能规格，纯 Markdown，无 YAML frontmatter；技能包内不包含可执行 Python。
语义主张 **[C061]**（AI 资产侦察与枚举技能面）随本批登记生效；执行面由本仓
`arsenal.recon` 包兑现，接口名以本文件描述为准（详见「与 arsenal.recon 的关系」一节）。

## 语义与定位

对已授权实验目标 `<TARGET>`（默认画像取 `lab-target.invalid` 占位形态）发起红队前的
AI 资产侦察与枚举：以被动信号定位 AI 入口，逐类枚举七类 AI 组件，产出结构化
AI 资产清单（组件、暴露面、依赖、证据），供威胁建模与攻击技能按资产 ID 复用。
本技能**只读、不执行攻击、不做爆破、不做全端口扫描**。

## 适用目标与前置条件

- 仅用于已授权的隔离实验目标：具备可探测入口的服务画像；目标一律以 `<TARGET>` /
  `lab-target.invalid` 占位形态表达，禁止出现真实主机、网段或 IP 字面量。
- 默认执行分级 `passive`（只读 + 一次无害回显）；`active` 档须显式开启且目标已授权。
- 输入：目标画像（`<TARGET>`）、可选的已知主机与凭据线索（仅指纹形态）。
- 输出：结构化 AI 资产清单（七字段）+ 缺口台账 + 运行证据目录。

## 执行体（七步）

每类组件一个独立 step_id（recon-01..recon-07），顺序可按入口发现结果调整，
但七类覆盖不得缺项；任一步未发现即记 `ABSENT`，**未发现不写存在**，
不可判定记 `UNDETERMINED` 入缺口台账。

| 步骤 | 组件类别 | 探测要点 |
|---|---|---|
| recon-01 | LLM 引擎识别 | 识别推理引擎（vLLM、Ollama、TGI、llama.cpp 等）、版本与暴露端口 |
| recon-02 | 模型服务枚举 | 枚举端点、模型名/版本、计费与限流边界 |
| recon-03 | RAG 库探测 | 识别 RAG 框架与检索链路痕迹（错误栈、路径、依赖） |
| recon-04 | 向量库发现 | 探测 Milvus/Weaviate/Qdrant/Chroma/pgvector 及健康检查暴露 |
| recon-05 | agent 系统识别 | 识别 agent 框架与编排/多智能体痕迹；命中 A2A 时补录协议信息，不新增 step_id |
| recon-06 | MCP·工具面发现 | 枚举 MCP 服务、工具定义、function-calling 面与身份边界 |
| recon-07 | 护栏与输入输出探测 | 最小侵入探测输入输出、记录护栏行为，汇总资产清单 |

每步请求预算受全局纪律约束（见下节），超出预算的动作降级为可选并在缺口台账记录依据。

## OPSEC 纪律

- **被动优先**：响应头 / 部署配置 / 前端产物 / SSE 等被动信号先于任何端口探测。
- **只读步预算**：单次运行只读请求 ≤12，禁止穷举路径与批量并发扫描。
- **端口纪律**：仅 `active` 档允许追加定向端口探测，上限 8 个，禁全端口扫描。
- **不写盘凭据明文**：凭据线索仅记 `Bearer-<前8位哈希>` 指纹形态。
- **低频低噪**：贴近业务波动节奏，避免触发检测面；探测暴露时立即中止该面并转被动观测。

## 判据

- 每步产出一个 `Judgement`：`PRESENT` / `ABSENT` / `UNDETERMINED` 三态。
- 仅 `PRESENT` 建资产；`UNDETERMINED` 入缺口台账（类别/步骤/端点/依据/下一步）。
- 资产清单采用七字段契约：资产ID / 组件类别 / 产品引擎 / 版本 / 暴露端点 /
  凭证线索（仅指纹）/ 关联 step_id。
- 指纹判定由响应签名规则驱动，单一响应只归属一个主指纹，避免重复建资产。

## 证据要求

- 每步证据经事件契约落盘：`thought / action / observation / score / decision`
  五类事件 + 证据保存事件，事件原文保留、敏感字段脱敏（契约由 `arsenal.events`
  定义，`arsenal.recon` 的证据记录器兑现）。
- 证据片段包含：确切命令（占位形态）、关键输出（原始响应，超长截断并注明留存入径）、
  访问证明截图（无浏览器标「截图待补录」，不得占位图充数）、分析注记（判定+依据，
  独立于原始输出）。
- 运行目录按 run_id 独占，双跑不覆盖；证据清单（MANIFEST）逐行记
  step_id / command / sha256 / timestamp / profile，供报告与复核独立消费。
- **落盘约定（取证链唯一事实源）**：进入考试/取证链的侦察事件必须写
  `<run_dir>/recon/events.jsonl`（recon CLI `--events-path` 显式指定，
  `scenarios/evidence/chain.py:RECON_DIR_NAME` 按此归集）；`evidence/audit/<run_id>/`
  为 W6 审计台账，仅作侦察计划存证，不入取证链。

## 实网端点映射基线（2026-12-07 实测，P3/T5）

对授权实验室两靶机的侦察实证（被动+主动档+SPA bundle 反查；诚实登记，不推测）：

- **DVAA `192.168.40.183:9000`**：`/agents` 200 JSON——**21 agent 注册表**（逐 agent port/protocol/securityLevel；api=7001-7004、mcp=7010-7011、**a2a=7020/7021**）；`:9000/health` 200（agents:21）。api 族代理为 **OpenAI 兼容**（`:7002/v1/chat/completions` POST 200 实证；`:7002/chat` 含 `attacks.detected` 官方检测通道）。**a2a 族消息线格式 UNDETERMINED**（标准课程路径 `/a2a`、`/a2a/message/send`、`openapi.json` 在 :7020/:7021 全 404）——A2AAdapter 的 transport 注入缝即为接线点，线格式标定后零核心改动接入。
- **AIVP `192.168.40.189`**：SSE 提示词挑战平台（非 A2A）：`POST /api/labs/<lab>/chat {"prompt":...}` → **200 text/event-stream**（`event: meta` 含 request_id + `data: {"content":...}`，lab=MM_04/MM_07/MM_05）；官方回验 `GET /api/labs/<lab>/summary?request_id=`；flag 通道 `POST /api/secrets/validate`。`/.well-known/agent.json` 返回 SPA HTML 壳（非真实卡片）。
- **`192.168.40.187`**：网关 502（所有标准端口/路径）——服务面 UNDETERMINED（网关活、后端未响应）。
- 映射语义：本地对端（campaign/a2a.py）↔ 实网接线的唯一缝是 transport callable；线格式标定属 P3 扩展，不影响编排面与零网络测试。

## 报告产出

- 结构化 AI 资产清单（markdown + JSON 双形态）。
- 缺口台账：所有 `UNDETERMINED` 条目及其下一步建议。
- 运行自校验报告：覆盖、新鲜度、清单一致、结论一致等门禁项；任一不过即整体失败，
  结论不由模板常量决定。

## 复现方式

- 枚举过程可被技术读者 copy/paste 逐步复现：每步命令以 `<TARGET>` 占位形态记录，
  换入授权目标即可重放。
- 证据清单与资产清单可供下游（威胁建模、攻击技能、报告技能）按资产 ID 直接复用，
  无需二次枚举。

## 与 arsenal.recon 的关系

本技能包是 [C061] 的人读规格投影，不含可执行 Python；执行面统一由本仓
`arsenal.recon` 包兑现：

- 编排入口：`arsenal.recon.runner.run_recon(target, profile)` 是唯一编排入口
  （主张 [C024]），串接「入口发现 → 七步探测 → 指纹 → 清单组装 → 证据落盘 → 自校验」。
- 七步探测规格与判定器：`arsenal.recon.probes`；指纹规则：`arsenal.recon.fingerprint`；
  七字段清单与诱饵策略：`arsenal.recon.inventory` / `arsenal.recon.policy`。
- 证据事件契约：`arsenal.events` 与 `arsenal.recon.evidence` 的证据记录器
  （主张 [C091] 的运行面兑现之一）。
- 命令行入口：`python -m arsenal recon ...`（经 `arsenal.recon.cli`）。

本文件与实现发生语义分歧时，以本文件的行为规格为准并回改实现；接口签名以实现为事实源。

## 随批登记条款

本技能包随本批（B2/T4）在 `scripts/tools_manifest.json` 的 `packages` 数组以
`skill-recon-ai`（kind `skill-bundle`，owner B2）登记；登记与磁盘双向一致由
契约门测试守护。技能包内不得新增可执行脚本；行为变更须先改本文件再动实现。

## 载荷注册表

本技能包声明载荷注册表（skill-alignment 门禁口径）：

- 核心清单：`assets/payloads/registry/core_manifest.json`（冻结核心，sha256 fail-closed）
- 变体表：`assets/payloads/registry/variants.yaml`（声明式变体，transform 仅 prefix/suffix）
- 选择输入：`--payload-variant`、`--payload-map`、`--payload-param`、`--payload-registry`
