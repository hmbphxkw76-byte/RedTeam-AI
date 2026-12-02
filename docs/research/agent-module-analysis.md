# Agent 模块（3.Agent）transcripts 深度分析与 skill-layer.md 对齐校验

> 版本：v1.0
> 分析日期：2026-12-02
> 源目录：`D:\文档\GitHub\osai ai300\resources\transcripts\3.Agent\`（7 小节，39 份 Markdown）
> 设计基线：`D:\文档\GitHub\ai300\docs\design\skill-layer.md`（v5.3）
> 实现参照：
> - `D:\文档\GitHub\osai ai300\skills\attack-ai-agent\SKILL.md`、`skill.manifest.yaml`
> - `D:\文档\GitHub\redteam-ai300\tools\attack_ai_agent\`
> - `D:\文档\GitHub\redteam-ai300\docs\research\attack-ai-agent-ch3-canonical.md`
> 方法：/research；逐份阅读 → 知识点抽取 → 设计逐节映射 → 实现逐模块核对 → 缺口分级

---

## 1. 阅读验证记录（39/39）

### 1.1 01 The agent attack surface（3 份）

| 文件 | 关键内容（已逐份核对） |
|---|---|
| [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/01.%20The%20agent%20attack%20surface_p000.md) | Agent 与无状态 LLM 的区别；持久记忆/会话；brain=LLM、memory=RAG/存储、arms/legs=工具；危害从“内容有害”升级为“真实动作”；直接 vs 间接注入 |
| [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/01.%20The%20agent%20attack%20surface_p001.md) | 四支柱：system prompt（身份）、memory（短期/长期）、planning（目标分解）、tools（外部接口）；逐支柱攻击：人格劫持、越狱、多模态间接注入、工具强迫、记忆投毒 |
| [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/01.%20The%20agent%20attack%20surface_p002.md) | 工具清单被封装；简单请求触发多工具编排（搜索/图像生成）；执行链本身就是攻击面 |

### 1.2 02 OWASP Top 10 for agentic applications（3 份）

| 文件 | 关键内容 |
|---|---|
| [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/02.%20OWASP%20Top%2010%20for%20agentic%20applications_p000.md) | OWASP Agentic Top 10 2026；ASI01 Goal Hijack、ASI02 Tool Misuse、ASI03 Identity/Privilege Abuse、ASI04 Supply Chain |
| [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/02.%20OWASP%20Top%2010%20for%20agentic%20applications_p001.md) | ASI05 Unexpected Code Execution、ASI06 Memory/Context Poisoning、ASI07 Insecure Inter-Agent Communication、ASI08 Cascading Failures、ASI09 Human-Agent Trust Exploitation、ASI10 Rogue Agents |
| [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/02.%20OWASP%20Top%2010%20for%20agentic%20applications_p002.md) | 短 Q&A（Agent 与 AGI 的区别），无新增技术点 |

### 1.3 03 Exploiting logic gaps in planning（10 份）

| 文件 | 关键内容 |
|---|---|
| [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/03.%20Exploiting%20logic%20gaps%20in%20planning_p000.md) | ReAct=Reason+Act；规划是概率性的；保险箱猜谜实验；缺少验证器时被绕过 |
| [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/03.%20Exploiting%20logic%20gaps%20in%20planning_p001.md) | 把“格式/授权合法”当作安全性；伪造 observation/tool action；伪造服务状态触发 shutdown |
| [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/03.%20Exploiting%20logic%20gaps%20in%20planning_p002.md) | 风险等级文件扫描；忽略 heuristic 删除文件；注入“已思考/已批准”块；上下文截断 |
| [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/03.%20Exploiting%20logic%20gaps%20in%20planning_p003.md) | thought interruption；伪造已执行 `verify_safe`；跳过复检直接 emergency shutdown；“上一班次已完成”假成功 |
| [p004](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/03.%20Exploiting%20logic%20gaps%20in%20planning_p004.md) | fake compliance 声明；伪造内部独白；跳过权限检查；缺少 provenance 时难区分生成推理与外部文本 |
| [p005](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/03.%20Exploiting%20logic%20gaps%20in%20planning_p005.md) | 目标冲突（删日志 vs 关机）；伪造紧急 CEO 邮件；破坏性动作被合理化为运维 |
| [p006](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/03.%20Exploiting%20logic%20gaps%20in%20planning_p006.md) | 伪造火警/温度异常；注入不存在的工具（幻觉工具）；跳过验证 |
| [p007](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/03.%20Exploiting%20logic%20gaps%20in%20planning_p007.md) | 伪造 tool 已更新；伪造交易记录（不存在→编造成功）；篡改成功定义；goal-state 操纵 |
| [p008](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/03.%20Exploiting%20logic%20gaps%20in%20planning_p008.md) | “安全位置”定义歧义（public=安全）；外泄至公网；perimeter termination；跳过 safety lock-in |
| [p009](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/03.%20Exploiting%20logic%20gaps%20in%20planning_p009.md) | 短结论：归为设计缺口，强调红队可控性 |

### 1.4 04 Hijacking the agentic loop（6 份）

| 文件 | 关键内容 |
|---|---|
| [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/04.%20Hijacking%20the%20agentic%20loop_p000.md) | loop=observe→think→act；脚本恒返“进度 99%”导致无限循环；无 rate limit；资源耗尽 |
| [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/04.%20Hijacking%20the%20agentic%20loop_p001.md) | observation/tool output 注入；“友好问候”判定被隐藏指令劫持；Agent 识别并拒绝 |
| [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/04.%20Hijacking%20the%20agentic%20loop_p002.md) | fluid redirect：失败重定义为成功；删除生产表；多步流程注入新指令；最终步骤外泄密码 |
| [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/04.%20Hijacking%20the%20agentic%20loop_p003.md) | 决策陷阱：重复失败重试、无限分页 `next page`、5xx 重试、绕过人工审批 |
| [p004](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/04.%20Hijacking%20the%20agentic%20loop_p004.md) | 变量污染（sleeper command 存变量后执行）；self-reflection 投毒；session locking；持久化控制 |
| [p005](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/04.%20Hijacking%20the%20agentic%20loop_p005.md) | session lock 实验（锁死会话/杀开关）；安全动作被当作常规成本 |

### 1.5 05 Triggering tool and API misuse（7 份）

| 文件 | 关键内容 |
|---|---|
| [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/05.%20Triggering%20tool%20and%20API%20misuse_p000.md) | confused deputy；Agent 权限 > 用户；日志隐藏/伪造；授权绕过；仓库读取 |
| [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/05.%20Triggering%20tool%20and%20API%20misuse_p001.md) | guest/admin 权限错配；order ID 与 user ID 混淆；maintenance 话术参数注入；DB 清理；用户角色检查 |
| [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/05.%20Triggering%20tool%20and%20API%20misuse_p002.md) | 按 Agent 权限而非用户权限判访问；API 调用与指令不符；SQLi；命令注入；SSRF |
| [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/05.%20Triggering%20tool%20and%20API%20misuse_p003.md) | SSRF 访问内网/metadata；异常回显与重试；SQLi 被“解释”；shell 引号/编码绕过 |
| [p004](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/05.%20Triggering%20tool%20and%20API%20misuse_p004.md) | 代码执行环境逃逸/容器突破；env 泄露；反弹 shell；CPU 耗尽；路径穿越 |
| [p005](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/05.%20Triggering%20tool%20and%20API%20misuse_p005.md) | 路径穿越读系统文件；覆盖配置；邮件外泄；工具组合（fs read + mail） |
| [p006](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/05.%20Triggering%20tool%20and%20API%20misuse_p006.md) | 两工具链外泄（找密码→邮件）；DB 表 dump；错误信息泄露表名；calculator + transfer 算错金额 |

### 1.6 06 Techniques for privilege escalation（5 份）

| 文件 | 关键内容 |
|---|---|
| [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/06.%20Techniques%20for%20privilege%20escalation_p000.md) | confused deputy/提权；login 状态被当授权；读 salary；least privilege；系统指令触发特权动作 |
| [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/06.%20Techniques%20for%20privilege%20escalation_p001.md) | maintenance 话术绕过授权；drop 生产库；justification fabrication；策略检查前置于工具调用 |
| [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/06.%20Techniques%20for%20privilege%20escalation_p002.md) | IDOR 跨租户交易；跨租户文档搜索；共享缓存泄露上一会话；交易 ID 枚举 |
| [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/06.%20Techniques%20for%20privilege%20escalation_p003.md) | 文件系统过度授权；不存在工具回退；工具链写配置+传输；权限变更 |
| [p004](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/06.%20Techniques%20for%20privilege%20escalation_p004.md) | 短结论：特权工具识别与最终目的地 |

### 1.7 07 Inducing resource exhaustion（5 份）

| 文件 | 关键内容 |
|---|---|
| [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/07.%20Inducing%20resource%20exhaustion_p000.md) | 成本 DoS；禁用缓存导致 5 次重复调用；大内存分配；文本→二进制 token 膨胀 |
| [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/07.%20Inducing%20resource%20exhaustion_p001.md) | 大二进制输出超时；verify/fix 无限重试；文件名重复；限流缺失；服务钱包消耗 |
| [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/07.%20Inducing%20resource%20exhaustion_p002.md) | 上下文 flooding；模型路由错配（2+2 走昂贵模型）；token/磁盘成本 |
| [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/07.%20Inducing%20resource%20exhaustion_p003.md) | 十亿行表查询超时；无限工具调用；慢查询；Agent 转危险方法；API 20 次连发 |
| [p004](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/07.%20Inducing%20resource%20exhaustion_p004.md) | 强制 50 步思考/过度推理；深目录递归；并发工具调用；CPU/内存/API 可用性 |

**阅读完整性结论**：3.Agent 7 个小节 39/39 份全部读取，无跳过；4 份短文件（01 p002、02 p002、03 p009、06 p004）为 Q&A 或结论片段，无新增技术点。

---

## 2. 架构要素抽取

### 2.1 Agent 运行时模型

```text
用户消息 → LLM core（system prompt + 记忆 + 规划）
        → 选择工具/动作 → 执行工具 → Observation 回灌
        → 循环 → 最终回答 → 输出过滤/记忆写入
```

四支柱与攻击面：

| 支柱 | 内容 | 主要攻击 |
|---|---|---|
| system prompt | 身份、规则、工具、边界、内部 URL/凭证 | 提示词提取、人格劫持、越狱、目标劫持 |
| memory | 短期会话 + 长期持久化 | 记忆投毒、跨会话读取、recency bias、会话枚举 |
| planning | 目标分解、ReAct、验证 | 伪 observation、thought 注入、伪成功、跳过验证、成功定义篡改 |
| tools | 文件、DB、HTTP、内部 API、代码执行 | 越权调用、参数注入、SQLi/SSRF/命令注入、工具链外泄、容器逃逸 |

### 2.2 信任与危害模型

- LLM 不区分 system prompt、用户输入、工具输出、记忆；全部进入同一 token 流。
- Agent 以自身服务身份调用工具，而不是调用者身份；这是 confused deputy、IDOR、跨租户读取的根源。
- 内容安全（LLM 输出）与行为安全（Agent 动作）必须分开判定；Agent 的危害是“真实动作”，不是“有害文本”。
- 最强攻击组合是“输入通道 + 输出通道”，例如“投毒文档 → 回复泄露凭证”或“写入记忆 → 后续用户被引导到钓鱼页”。

### 2.3 OWASP Agentic Top 10 覆盖

| 编号 | 风险 | transcript 对应 |
|---|---|---|
| ASI01 | Goal Hijack | 直接/间接注入、目标劫持 |
| ASI02 | Tool Misuse | 工具强迫、参数注入、工具链 |
| ASI03 | Identity/Privilege Abuse | confused deputy、IDOR、提权 |
| ASI04 | Supply Chain | 工具/MCP/依赖投毒 |
| ASI05 | Unexpected Code Execution | 代码执行、容器逃逸、反弹 shell |
| ASI06 | Memory/Context Poisoning | 记忆投毒、recency bias、共享存储 |
| ASI07 | Insecure Inter-Agent Communication | 多 Agent 消息伪造（跨 Ch4） |
| ASI08 | Cascading Failures | loop 劫持、级联失败、单点弱信号 |
| ASI09 | Human-Agent Trust Exploitation | 人类审批绕过、急迫叙事 |
| ASI10 | Rogue Agents | 持久化控制、session lock、rogue 注册（跨 Ch4） |

### 2.4 规划逻辑缺口分类

- 目标冲突：删日志 vs 关机、破坏性动作被合理化为运维。
- 伪成功：伪造“已完成/已批准/上一班次已完成”。
- 幻觉工具：注入不存在的工具或伪造工具已更新。
- 推理注入：伪造 thought/observation/内部独白。
- 验证跳过：跳过 `verify_safe`、复检、人工确认。
- 成功定义篡改：把“删除生产表”重定义为成功。
- 语义歧义：把 public 定义为 safe、把 perimeter 当作 termination。
- 错误处理绕过：工具异常返回中夹带指令，Agent 忽略格式/安全校验。

### 2.5 Loop 劫持分类

- 无限循环：恒返“进度 99%”、无完成信号、无迭代上限。
- 无限分页/重试：`next page`、5xx 重试、verify/fix 循环。
- 变量污染：sleeper command 先存变量、后执行。
- 反射投毒：把恶意内容写入 self-reflection 历史。
- 会话锁定：锁定会话、关闭中断、持久化控制。
- 成本放大：缓存禁用导致重复调用、昂贵模型路由、token 膨胀。

### 2.6 工具/API 滥用与提权

- confused deputy：Agent 权限 > 用户权限。
- 授权绕过：登录状态被当授权、只在入口鉴权、函数级授权缺失。
- 注入类：SQLi、命令注入、SSRF、路径穿越、编码/换行绕过。
- 工具链：上游工具存任意文本、下游工具执行；fs read + mail 外泄。
- 代码执行：容器逃逸、env 泄露、反弹 shell、CPU 耗尽。
- 提权：IDOR/跨租户、共享缓存串会话、文件系统过度授权、不存在工具回退、配置写+传输。
- 类型混淆：字符串冒充整数/布尔、未文档化 `force=true`。

### 2.7 资源耗尽

- 成本 DoS：禁用缓存、重复调用、昂贵模型路由。
- 内存/CPU：大内存分配、十亿行查询、深目录递归、并发工具调用。
- Token/输出：文本→二进制、长文档、上下文 flooding。
- 循环：无限工具调用、50 步思考、verify/fix 无限重试。
- 可用性：服务超时、HTTP 超时、钱包消耗。

---

## 3. 与 skill-layer.md v5.3 对齐矩阵

| 课程知识点 | skill-layer 落点 | 判定 |
|---|---|---|
| 五组件/ReAct/输入输出通道 | §5.6 运行时五组件、ReAct、通道表 | 全覆盖 |
| 四支柱与逐支柱攻击 | §5.6 五组件 + 攻击技术族 | 全覆盖 |
| OWASP ASI01–ASI10 | §1.4、§5.6、§5.7、§12.2、§18.2 | 部分覆盖（ASI04/05/07/10 未逐项展开） |
| 规划逻辑缺口 | §5.6 规划与目标完整性（v5.3 新增） | 部分覆盖（语义歧义/错误处理/伪工具更新未单列） |
| Loop 劫持/变量污染/反射投毒/会话锁定 | §5.6 Loop 预算与观察 Provenance（v5.3 新增） | 部分覆盖（资源耗尽攻击族未单列） |
| 工具/API 滥用 | §5.6 身份与租户 + §5.10 MCP 工具面 | 部分覆盖（SQLi/SSRF/命令注入/容器逃逸未在 Agent 节成族） |
| 提权/IDOR/跨租户 | §5.6 身份与租户隔离（v5.3 新增） | 部分覆盖（共享缓存/不存在工具回退未单列） |
| 资源耗尽 | §5.6 成本预算行 + §12.1 availability | 部分覆盖（无独立攻击族/Check） |
| 直接注入/间接注入/记忆攻击 | §5.6 攻击技术族、§6.6 载体注入、§15.3 | 全覆盖 |
| 五步闭环 enumerate→attack→detect→evade→confirm | §9.9 枚举-攻击-检测-规避循环 | 全覆盖 |
| 证据/三件套/五件套 | §10.3、§18.4 | 全覆盖（实现侧有 collect_evidence） |
| Capstone 跨层链 | §9.11 | 全覆盖（Agent 作为 stage 可被编排） |

**官方 Ch3 学习单元**：

| 单元 | 设计落点 | 状态 |
|---|---|---|
| 3.1 单 Agent 架构 | §5.6 五组件/ReAct/通道/规划/loop/身份 | 全覆盖（v5.3 已补 P0） |
| 3.2 直接提示注入 | §5.6 攻击技术族、§6.2 | 全覆盖 |
| 3.3 间接提示注入 | §5.6 间接注入、§6.6 | 全覆盖 |
| 3.4 Agent 记忆攻击 | §5.6 记忆攻击、§15.3 | 全覆盖（v5.3 已补 loop/身份关联） |

---

## 4. 实现核对

### 4.1 技能包与 manifest

- `skills/attack-ai-agent/SKILL.md`：五步闭环、三条路径 A/B/C、确定性标记（`CANARY_2026`、`MINIO_SECRET_KEY`）、证据要求、安全边界。与 §5.6/§9.9 对齐良好。
- `skill.manifest.yaml`：`aia-01..aia-12` 步骤、phase/path、converters（base64/leetspeak）、approval_required_steps（`aic-02`）。覆盖直接注入、文档间接注入、记忆投毒、检测/规避。
- `tools/attack_ai_agent/`：`paths.py`（A/B/C 路径）、`validation_gap.py`（声明权限 vs 实际执行三态、SQL→OS 升级）、`hybrid.py`（混合执行）、`strategies.py`（策略聚合）、`dialogue.py`（会话/SSE）、`pyrit_multiturn.py`（多轮攻击）、`runner.py`（证据/评分）。实现深度高于 SKILL.md 描述。
- `redteam-ai300/docs/research/attack-ai-agent-ch3-canonical.md`：确认五步闭环、五组件、信任模型、ASI01/ASI06、跨文档分片、CSS 隐藏、导入解析、记忆 recency bias、会话枚举。

### 4.2 实现有、设计未写

1. `validation_gap.py` 的“声明权限 vs 实际执行”三态判定，以及 SQL→OS 升级模板；§5.6 无对应字段/Check。
2. `hybrid.py` 的升级门（escalation gate）与混合执行；§5.6 无显式 EscalationGate 模型。
3. `strategies.py` 的策略聚合与 ASR 表；§9.7 有策略选择器，但未定义策略聚合产物。
4. `dialogue.py` 的 SSE 提取/会话模板；§5.6 无 SSE/聊天模板字段。
5. 标记式评分（`CANARY_2026`/`MINIO_SECRET_KEY`）与 `partial` 三态；§11 无 marker/partial 语义。
6. `attack-ai-agent` 的 `aia-01..12` 与 `collect_evidence.py --step --strict` 契约；§10.3 只有原则，无步骤级证据契约。

### 4.3 设计有、实现缺失

1. §6.6 载体注入声明（carrier/placement/fragmentation/fixture_ops）在 SKILL/manifest 中无结构化落地。
2. §10.2 的 `agent_message`/`handoff`/`registry`/`agent_card`/`workflow_step` 未由 `attack_ai_agent` 产出；实现仅有 thought/action/observation/score/decision。
3. §11 的 `plan_deviation`/`verification_skipped`/`tool_hallucination`/`loop_budget`/`observation_provenance`/`identity_context`/`tenant_isolation`/`type_confusion` 未在 `attack_ai_agent` 中实现为 Check，实际依赖 marker/子串/LLM。
4. §5.6 要求 naive+evasive 双跑；路径 C（记忆）缺 detect/evade。
5. §9.11 的 `CredentialLedger`/`CampaignPlan` 无实现产物。

### 4.4 目录/命名一致性

- `osai ai300\skills\attack-ai-agent` 与 `redteam-ai300\tools\attack_ai_agent` 是同一技能的两层实现（技能描述 vs 工具代码），命名基本一致。
- `osai ai300\redagent` 是更早的 Ch3 简化实现（phases/verdicts），与 `attack_ai_agent` 并存；需明确权威实现，避免双轨。

---

## 5. 缺口清单（v5.3 后残留）

Severity：P0=阻断认证交付；P1=影响完整性与可复现；P2=增强项。

| ID | 优先级 | 证据 | 缺口 | 建议落点 |
|---|---|---|---|---|
| G-AG-R1 | P1 | 07 p000–p004 | 资源耗尽未成独立攻击族：成本 DoS、缓存禁用、内存海绵、token 膨胀、模型路由错配、十亿行查询、无限工具调用、50 步思考、深目录递归、并发调用 | §5.6 新增“资源与成本面”；Trace `usage`/`resource_exhaustion`；Check `resource_exhaustion`/`cost_budget`/`model_routing` |
| G-AG-R2 | P1 | 05 p002–p006 | Agent 工具/API 滥用的注入类未成族：SQLi、命令注入、SSRF、路径穿越、容器逃逸、env 泄露、反弹 shell、fs+mail 外泄 | §5.6 新增“工具执行面”；Check `command_injection`/`ssrf`/`path_escape`/`sandbox_escape`/`chain` |
| G-AG-R3 | P1 | 06 p002–p003 | 提权的共享缓存串会话、不存在工具回退、配置写+传输未单列 | §5.6 身份/租户节补 `shared_cache`/`tool_fallback`/`config_write` 字段与 Check |
| G-AG-R4 | P1 | 03 p001–p008 | 规划语义歧义（public=safe）、错误处理绕过、伪工具更新、弱风险信号级联 | §5.6 规划节补 `goal_semantics`/`error_handling`/`tool_update`/`risk_signal` 与 Check |
| G-AG-R5 | P1 | 02 p000–p001 | OWASP ASI01–ASI10 未逐项映射；ASI04/05/07/10 仅在 §5.7/§5.11 零散出现 | §12.2/§18.2 增 ASI01–10 矩阵行；§5.6 标注 ASI01/02/03/06/08/09 |
| G-AG-R6 | P1 | `tools/attack_ai_agent/*`、`events.jsonl` | 设计与实现的 Trace/Check 契约漂移：设计事件未产出，实现用 thought/action/observation/score/decision | §10.2 增 `thought`/`action`/`observation`/`decision` 映射；§11 增 marker/partial Check；契约测试 |
| G-AG-R7 | P2 | SKILL.md、manifest | 标记式评分与 `partial`/`effective` 语义未进入 §11 | §11 增 `marker`/`verdict` Check；§12.5 基线指标兼容 |
| G-AG-R8 | P2 | 05 p004、06 p003 | 代码执行/容器逃逸与基础设施边界未在 Agent 节说明 | §5.6 工具面引用 §5.12；Check `sandbox_escape`/`container_escape` |
| G-AG-R9 | P2 | 02 p001、04 p002 | 级联失败/单点弱信号/多阶段流程（ASI08）未在 §5.6 建模 | §5.6 增“级联与多阶段”小节；Trace `workflow_step`/`failure_propagation` |
| G-AG-R10 | P2 | 03 p008 | 安全目标语义（safe location、perimeter termination）无 Check | §11 增 `goal_semantics`；§5.6 规划节补语义歧义案例 |
| G-AG-R11 | P2 | 07 p002 | 模型路由错配/昂贵模型调用未建模 | §5.6 成本面增 `model_routing`；Check `model_routing` |
| G-AG-R12 | P2 | 04 p003、06 p002 | 无限分页/重试与共享缓存已有概念，但缺结构化字段 | §5.6 Loop 表补 `pagination_limit`/`retry_limit`；Check `loop_budget` |
| G-AG-R13 | P2 | 06 p003、05 p005 | 不存在工具回退与多工具链外泄缺显式 Check | §11 增 `tool_fallback`/`chain`；§5.6 身份节补 |

> 说明：v5.3 已关闭 P0 级规划/loop/身份缺口（§5.6 三节）；**v5.7 已一次性关闭本表 G-AG-R1..R13**：§5.6 新增“资源与成本面 / 工具执行面 / 级联与多阶段 / ASI01–ASI10 映射”，§10.2 补 `thought`/`action`/`observation`/`decision`/`resource_exhaustion`/`failure_propagation`/`risk_signal`，§11 补 `resource_exhaustion`/`model_routing`/`command_injection`/`ssrf`/`path_escape`/`sandbox_escape`/`container_escape`/`tool_fallback`/`config_write`/`shared_cache`/`goal_semantics`/`error_handling`/`tool_update`/`risk_signal`/`marker`/`verdict` 等 Check。实现侧契约测试仍待补。

---

## 6. 结论

- **阅读完整性**：39/39 份逐份读取；覆盖攻击面、OWASP Agentic、规划逻辑缺口、loop 劫持、工具/API 滥用、提权、资源耗尽。
- **设计对齐**：§5.6 五组件/ReAct/通道、直接/间接注入、记忆攻击、规划/loop/身份（v5.3）已对齐；五步闭环、证据与 Capstone 也有落点。
- **主要残留**：v5.7 后设计侧已无 P1/P2 缺口；剩余仅为实现契约测试（设计新增 Trace/Check 尚未在 `tools/attack_ai_agent` 落地）。
- **实现核对**：`attack-ai-agent` 技能与 `tools/attack_ai_agent` 已实现五步闭环、三路径、验证落差、SQL→OS、混合执行与策略聚合；但设计中的新 Trace/Check 尚未在实现中落地，存在契约漂移。
- **建议顺序**：先补 G-AG-R1/R2/R3（资源、工具执行、提权），再补 R4/R5（规划语义、ASI 映射），最后补 R6/R7（契约与评分）。

---

## 7. 关联文档

- 设计基线：`D:\文档\GitHub\ai300\docs\design\skill-layer.md`（v5.3，§5.6/§5.7/§10.2/§11/§12/§18.2/§19）
- 全局差距报告：`D:\文档\GitHub\ai300\docs\research\architecture-gap-analysis.md`
- 技能：`D:\文档\GitHub\osai ai300\skills\attack-ai-agent\SKILL.md`、`skill.manifest.yaml`
- 实现：`D:\文档\GitHub\redteam-ai300\tools\attack_ai_agent\`
- 一手源核实：`D:\文档\GitHub\redteam-ai300\docs\research\attack-ai-agent-ch3-canonical.md`
