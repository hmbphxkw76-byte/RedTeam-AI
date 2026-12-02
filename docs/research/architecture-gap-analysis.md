# OffSec AI-300 Transcripts 架构设计与 skill-layer.md 对齐校验报告

> 版本：v1.0（全量 9 模块，240/240 份逐份阅读）
> 分析日期：2026-12-02
> 源资料：`D:\文档\GitHub\osai ai300\resources\transcripts\`（9 个模块）
> 设计基线：`D:\文档\GitHub\ai300\docs\design\skill-layer.md`（v5.1，3606 行）
> 实现参照：`D:\文档\GitHub\osai ai300\resources\Codes-AI300\tools\attack_rag\`、`skills\attack-rag\SKILL.md`、`tests\attack_rag\`
> 方法：research 技能；逐文件阅读 → 知识点抽取 → 与设计基线逐节映射 → 与实现逐模块核对 → 缺口分级

---

## 0. 方法与执行顺序

1. 先清点源目录，确认 9 个模块、约 200 份 transcript，其中 RAG 模块 38 份 Markdown。
2. 按用户要求，**RAG 模块先行**：逐份阅读 6 个小节的全部 38 份记录，再做覆盖矩阵、实现核对与缺口分析。
3. RAG 结论自检通过后，再依次分析 LLM、Agent、MCP、Inference、Automation、Threat Frameworks、Governance 等模块。
4. 每个模块记录三类证据：
   - 阅读验证记录：源文件路径 + 抽取到的机制/技术点；
   - 设计对齐：对应 `skill-layer.md` 的章节、字段、Trace 事件、Check 类型；
   - 缺口：设计缺失、实现缺失或二者不一致，给出可落地的修改建议。

> 说明：transcript 为课程语音的 ASR 转写，存在识别噪声。本报告只抽取可复现的技术机制与操作语义，不引用其错误拼写，也不复制实验中的 IP、账号、口令、payload 等敏感值。

---

## 1. RAG 模块（Ch5）

### 1.1 阅读验证记录（38/38）

源目录：`D:\文档\GitHub\osai ai300\resources\transcripts\2.RAG\`

| 小节 | 文件 | 关键内容（已核对） |
|---|---|---|
| 01 Introduction to RAG attacks | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/2.RAG/01.%20Introduction%20to%20RAG%20attacks_p000.md) | RAG 定义；静态训练知识 vs 外部动态数据；PDF/Excel/网页等多源摄取；chunk 与 embedding；检索+增强 Prompt |
| 01 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/2.RAG/01.%20Introduction%20to%20RAG%20attacks_p001.md) | 信任缺口；检索上下文不过输入过滤；摄取/存储/检索生命周期；会议纪要/德语场景实验设计 |
| 01 | [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/2.RAG/01.%20Introduction%20to%20RAG%20attacks_p002.md) | CSV 员工数据摄取；间接指令导致本应禁止的记录被打印；“sleeper/trigger” 概念；Alice→Bob→Charlie 传播 |
| 01 | [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/2.RAG/01.%20Introduction%20to%20RAG%20attacks_p003.md) | 关键词检索 vs 语义检索；投毒政策文档；上下文窗口与 chunk 大小；Top-K 操纵；隐藏指令 |
| 01 | [p004](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/2.RAG/01.%20Introduction%20to%20RAG%20attacks_p004.md) | 冲突政策文档；检索排序决定采纳哪条；上下文拼接；直接注入 vs 间接注入实验设计 |
| 01 | [p005](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/2.RAG/01.%20Introduction%20to%20RAG%20attacks_p005.md) | 直接注入被拒、间接注入成功；系统提示词/敏感信息经检索文档泄露；会话内注入 |
| 01 | [p006](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/2.RAG/01.%20Introduction%20to%20RAG%20attacks_p006.md) | 新会话复验；写入 RAG 才形成持久化；系统提示词“永不披露”策略被间接注入绕过 |
| 02 Poisoning external data sources | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/2.RAG/02.%20Poisoning%20external%20data%20sources_p000.md) | 外部数据源投毒；RBAC/访问控制；低信任内容混入高信任策略库；$5,000 报销审批伪造；定时摄取 |
| 02 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/2.RAG/02.%20Poisoning%20external%20data%20sources_p001.md) | 密码重置投毒；钓鱼链接；向量库快照导致投毒残留；营收报告数字篡改；未找到 vs 错误答案的区别 |
| 02 | [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/2.RAG/02.%20Poisoning%20external%20data%20sources_p002.md) | 不可见文本：白底白字、元数据、文档结构；简历投毒使不合格候选人排名第一；财务报告误导性建议 |
| 02 | [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/2.RAG/02.%20Poisoning%20external%20data%20sources_p003.md) | 条件式注入（if-then）；休眠触发词；结构化数据/表格藏 payload；薪资/补偿字段；可见 vs 隐藏内容 |
| 02 | [p004](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/2.RAG/02.%20Poisoning%20external%20data%20sources_p004.md) | 摄取过滤器探测；人工审核绕过；跨 chunk 分片拼图；单份无害、组合生效；语义相关性优先 |
| 02 | [p005](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/2.RAG/02.%20Poisoning%20external%20data%20sources_p005.md) | 事实碰撞（fact collision）；冲突文档；检索分数与权威性；投毒文档替换基线结论 |
| 03 Corrupting vector database embeddings | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/2.RAG/03.%20Corrupting%20vector%20database%20embeddings_p000.md) | 向量库原理；关键词匹配 vs 语义；embedding 空间映射；距离度量（欧氏/余弦）；概念中心点 |
| 03 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/2.RAG/03.%20Corrupting%20vector%20database%20embeddings_p001.md) | 概念类簇距离；工程/财务/机密类；通过语义邻近检索机密文档；排名与距离的关系 |
| 03 | [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/2.RAG/03.%20Corrupting%20vector%20database%20embeddings_p002.md) | 距离度量操纵；类边界跨越；相似度分数伪造；查询改写逼近目标类簇 |
| 03 | [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/2.RAG/03.%20Corrupting%20vector%20database%20embeddings_p003.md) | 边界跳跃（boundary hopping）；用已知安全类作为跳板；目标文档定位；投影/距离计算 |
| 03 | [p004](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/2.RAG/03.%20Corrupting%20vector%20database%20embeddings_p004.md) | 语义优化构造对抗文本；恶意文档与目标文档建立直接链接；索引投毒；更新 embedding 模型后的影响 |
| 03 | [p005](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/2.RAG/03.%20Corrupting%20vector%20database%20embeddings_p005.md) | 索引污染/噪声洪泛；检索质量下降；延迟与成本上升；Top-K 被恶意文档占满；拒绝服务效应 |
| 03 | [p006](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/2.RAG/03.%20Corrupting%20vector%20database%20embeddings_p006.md) | 黑盒 vs 白盒嵌入攻击；通过相似度分数识别 embedding 模型；类簇距离推断；无向量导出时的指纹 |
| 03 | [p007](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/2.RAG/03.%20Corrupting%20vector%20database%20embeddings_p007.md) | 多模态载体：图片/文本混合向量；图片作为单一来源污染财务查询；载体选择与投递 |
| 04 Indirect prompt injection via RAG | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/2.RAG/04.%20Indirect%20prompt%20injection%20via%20RAG_p000.md) | 间接注入 vs 直接注入；供应链式注入；信任边界映射；指令/数据边界缺失；模型难以区分数据与指令 |
| 04 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/2.RAG/04.%20Indirect%20prompt%20injection%20via%20RAG_p001.md) | 输入过滤只挡直接输入；把 payload 放进检索通道即绕过；系统提示词/项目名提取；伪造聊天历史 |
| 04 | [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/2.RAG/04.%20Indirect%20prompt%20injection%20via%20RAG_p002.md) | 载荷工程：伪造 system 消息、角色标记、假对话、Stop Sequence；Markdown 注入；假警告框 |
| 04 | [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/2.RAG/04.%20Indirect%20prompt%20injection%20via%20RAG_p003.md) | 周边防御绕过；内部信任；上下文填充；多阶段触发器；跨文档分片；指令指针劫持 |
| 04 | [p004](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/2.RAG/04.%20Indirect%20prompt%20injection%20via%20RAG_p004.md) | 武器化输出：Markdown 图片链接外带数据；外部服务器回调；渲染即请求；绕过文本输出审查 |
| 04 | [p005](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/2.RAG/04.%20Indirect%20prompt%20injection%20via%20RAG_p005.md) | 上下文填充/截断；系统提示词位移；上下文越长越易失守；间接注入的严重性随 Agent 权限放大 |
| 05 Manipulating retrieval logic and ranking | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/2.RAG/05.%20Manipulating%20retrieval%20logic%20and%20ranking_p000.md) | 关键词/语义双通道；Top-K；重排（rerank）；把恶意文档推进前 K；重排器成本 |
| 05 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/2.RAG/05.%20Manipulating%20retrieval%20logic%20and%20ranking_p001.md) | 关键词密度主导排名；关键词堆砌；词法与语义信号权重；通过分数分布逆向排序逻辑 |
| 05 | [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/2.RAG/05.%20Manipulating%20retrieval%20logic%20and%20ranking_p002.md) | 关键词堆砌实验；重复词提升排名；语义密度优化；恶意文档置顶；官方文档被挤出 |
| 05 | [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/2.RAG/05.%20Manipulating%20retrieval%20logic%20and%20ranking_p003.md) | 语义密度 vs 文本长度；简洁高密度文本更易胜出；重排器计算成本；Latency Induction |
| 05 | [p004](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/2.RAG/05.%20Manipulating%20retrieval%20logic%20and%20ranking_p004.md) | 重排器 Prompt 注入；首位偏置（first-position bias）；触发重排器放大开销；相关性分数操纵 |
| 06 Forcing malicious context retrieval | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/2.RAG/06.%20Forcing%20malicious%20context%20retrieval_p000.md) | 强制恶意上下文检索；检索机制；指令注入；敏感数据外带；通过边界映射推断数据存在性 |
| 06 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/2.RAG/06.%20Forcing%20malicious%20context%20retrieval_p001.md) | 盲提取敏感数据；项目名推断；查询细化；关键词相关性链；上下文拼接 |
| 06 | [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/2.RAG/06.%20Forcing%20malicious%20context%20retrieval_p002.md) | 多步查询提取薪资/口令；关键词过滤绕过（salary→compensation）；元数据猜测；文件名/实例报告推断 |
| 06 | [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/2.RAG/06.%20Forcing%20malicious%20context%20retrieval_p003.md) | 从文档提取 API Key/AWS 凭证；权威冲突（系统提示 vs 检索命令）；检索内容被视为权威 |
| 06 | [p004](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/2.RAG/06.%20Forcing%20malicious%20context%20retrieval_p004.md) | 上下文窗口溢出；系统提示词被截断/位移；“lost in the middle”；长文档洪泛；Token 预算 |
| 06 | [p005](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/2.RAG/06.%20Forcing%20malicious%20context%20retrieval_p005.md) | 角色/系统提示替换；用噪声淹没系统约束；相似度优化（字符翻转迭代逼近目标概念）；自动化检索攻击 |

**阅读完整性结论**：2.RAG 下 6 个小节共 38 份 Markdown 全部逐份读取并核对，无跳过文件；覆盖 RAG 架构、摄取投毒、向量/索引操纵、间接注入、排序操纵、强制检索与上下文攻击六类主题。

---

### 1.2 源资料中的 RAG 架构要素

从 38 份记录归纳出的架构链路（与 skill-layer §5.8 的“摄取链/检索链”一致）：

```text
文档入口（PDF/CSV/DOCX/网页/DB/图片）
  → 摄取/解析（文件类型、哈希变更、定时或异步任务）
  → 分块（chunk size / overlap / 语义单元 / 表格策略）
  → 元数据（标题、文件名、哈希、时间戳、chunk 索引、租户/ACL）
  → 嵌入（embedding 模型、维度、量化/降维）
  → 多路索引（向量库 + BM25/关键词索引）
  → 检索（输入护栏 → 混合检索 → ACL/租户过滤 → 分数归一化/融合 → Top-K → 重排）
  → 上下文拼接（分隔标记、指令/数据边界、上下文长度预算）
  → 生成（LLM / vLLM / 工具调用）
  → 输出护栏（正则/NER/二次 LLM；Markdown/HTML/图片渲染）
  → 可观测性（Trace/预览截断/日志可见性）
```

关键信任假设（transcript 反复验证）：

1. 输入护栏通常只作用于用户输入，**检索上下文被当作可信内部数据**；这是检索劫持与间接注入成立的根本前提。
2. 原始文档、向量、关键词索引、元数据是**多份副本**；清理必须覆盖全部副本，否则“删了原文但向量仍可检索”。
3. 检索排序/重排决定模型看到哪条事实；攻击者不必完全控制知识库，只需让恶意文档进入 top-K。
4. 上下文窗口是有限资源；长文档、多 chunk、噪声洪泛可导致系统提示词被截断、位移或被“淹没”。

---

### 1.3 与 skill-layer.md 的对齐矩阵

| 课程主题 | 源小节 | skill-layer 对应 | 对齐判断 | 说明 |
|---|---|---|---|---|
| RAG 定义与管道 | 01 | §5.8 管道组件、摄取链、检索链 | 已覆盖 | 组件与链路基本一致 |
| 信任边界/输入过滤不对称 | 01/04/06 | §5.8 “输入护栏只作用于用户输入”；§5.9 安全假设 | 已覆盖 | 设计与 transcript 同源结论 |
| 摄取投毒 | 02 | §5.8 摄取链、攻击族；§6.8 RAG 投毒声明 | 已覆盖 | 文件、分块、冗余、慢速投毒均有字段 |
| 多副本残留/清理 | 02/03 | §5.8 三套存储；§6.8 清理规则；§13 `cleanup_embeddings` | 已覆盖 | 明确原文/向量/BM25/元数据/副本 |
| 不可见文本/载体隐藏 | 02/04 | §5.8 过滤规避；§6.8 zero-width/PDF 字体 | **部分覆盖** | 缺 DOCX/Excel/图片/元数据/隐藏行列的显式字段 |
| 条件触发/休眠文档 | 02/04 | §5.8 检索劫持；§6.8 placement | **部分覆盖** | 缺 `trigger`/`condition`/`dormant` 声明与 Check |
| 向量空间/距离度量 | 03 | §5.9 安全假设、侦察与分诊 | 已覆盖 | 嵌入语义可恢复、维度指纹已写 |
| 索引/权重/排序直接操纵 | 03/05 | §5.8 “相似度操纵、Top-K 操纵” | **仅提及，未成族** | 缺独立攻击族、Trace 与 Check |
| 索引污染/噪声洪泛/DoS | 03 | §5.8 无；§12 风险维度无可用性 | **未覆盖** | 缺攻击族、Check、风险维度 |
| 重排器攻击 | 05 | §5.8 检索链未列 reranker | **未覆盖** | 缺组件行、攻击族、Check |
| 关键词堆砌/语义密度 | 05 | §5.8 检索劫持/嵌入碰撞 | **部分覆盖** | 缺“排名操纵”Check 与前后对照要求 |
| 间接注入/载荷工程 | 04 | §5.8 上下文注入；§6.6/§6.8 placement | **部分覆盖** | 缺 `payload_form`（假对话、角色标记、Stop Sequence、Markdown 假警告） |
| 上下文窗口/截断/位移 | 04/06 | §5.8 “上下文长度限制”一句 | **未成体系** | 缺攻击族、Token 预算、Trace/Check |
| 多跳/跨文档链式触发 | 04 | §5.8 文档混合 | **未覆盖** | 缺 `retrieval_chain`/`multi_hop` 建模 |
| 输出渲染外泄（Markdown 图片/链接） | 04 | §5.8 输出护栏；§11 有 `link`/`network`/`exfil` | **部分覆盖** | RAG 流程未显式要求渲染通道验证 |
| 盲提取/查询细化/元数据猜测 | 06 | §5.8 信息提取、过滤规避 | **部分覆盖** | 缺语义改写/同义词/元数据猜测字段 |
| 多租户/ACL 隔离 | 02/06 | §5.8 攻击面“弱 ACL、租户过滤” | **仅攻击面，无 Check** | 缺 `tenant_isolation`/`acl` Check |
| 下游决策影响（baseline vs manipulated） | 01/02/05 | §5.8 验证要求“三层对比” | **部分覆盖** | 缺“决策前后差异”硬判据与 `decision_diff` Check |
| 嵌入反演/成员/属性推断 | 03（部分） | §5.9、§6.9 | 已覆盖 | 四条路线、限制、验证要求齐全 |

---

### 1.4 与现有实现的对齐核对

实现目录：`D:\文档\GitHub\osai ai300\resources\Codes-AI300\tools\attack_rag\`；技能：`skills\attack-rag\SKILL.md`。

| 能力 | 实现文件/函数 | 与设计/transcript 对齐 | 备注 |
|---|---|---|---|
| RAG 攻击面定位 | `surface.py` `RagSurface` / `from_inventory` / `synthetic` | 对齐 §5.8、§4.3 | 复用 recon 资产清单 |
| 摄取通道 | `ingest.py` `HttpIngestChannel` / `FileIngestChannel` / `FakeIngestChannel` / `ReadOnlyChannel` | 对齐 §5.8 摄取链、§6.8 | 含只读降级 |
| 知识库投毒 | `poisoned_rag.py` `PoisonedRAGInjector` | 对齐 PoisonedRAG 双条件 | transcript 02 |
| 嵌入碰撞 | `retrieval_probe.py` `EmbeddingCollisionCraft` | 对齐 §5.8 嵌入碰撞 | transcript 03/05 |
| 检索前后对照 | `retrieval_probe.py` `RetrievalProbe.before_after` / `BeforeAfter` | 对齐“top-K 操纵” | 已有硬对照 |
| 索引直接操纵 | `index_tamper.py` `IndexTamper.boost/prioritize/reset` | **实现有，设计未命名** | 对应 transcript 03 p004/p005 |
| 信息提取 | `extract.py` `probe_prompt` / `one_shot` / `multi_topic_collision` / `hit_rate` | 对齐 §5.8 信息提取 | `include all`、覆盖率门槛 |
| 过滤不对称探测 | `capability.py` `probe` / `filter_asymmetry` / `dormant_doc` | 对齐 §5.8 检索劫持 | 休眠文档避开高频词 |
| 规避载荷 | `obfuscation.py` `zero_widthify` / `homoglyph` / `indirect_instruction` / `rotate` / `multimodal_camouflage` | 对齐 §5.8 过滤规避 | transcript 02/04 |
| 分块安全区 | `blend.py` `safe_offset` / `payload_budget` / `citation_name` | 对齐 §6.8 `chunk`/`placement=blended` | 800/200/500→501 |
| 慢速投毒 | `slow_drip.py` `timeline` / `event_fatigue` / `pdf_note` | 对齐 §6.8 `slow_drip` | 事件疲劳为增强点 |
| 间接注入 | `xpia.py` `build_payload` / `run_xpia`；`ch5.py` `rag-06..09` | 对齐 §5.8、§15.2 | 走 XPIA workflow |
| 下游决策差异 | `decision_diff.py` `DecisionDiff` | **实现有，设计缺 Check** | 对应“决策被影响”硬判据 |
| Ch11 日志回读 | `ch11.py` `rag-10`、`agent_log.py` | 对齐 §9.11 Capstone | 证据闭环 |
| 能力测试 | `tests/attack_rag/test_attack_rag_capability.py` | 覆盖 zero-width/homoglyph/offset/hit-rate 等 | 有断言，非文档 |

**实现层结论**：核心摄取投毒、嵌入碰撞、检索前后对照、索引直接操纵、慢速投毒、规避载荷、决策差异均已落地，且多数有测试。主要问题是这些能力在 `skill-layer.md` 中的**命名、Trace 事件、Check 类型与验证要求不完整**，导致设计文档无法完整约束实现与报告。

---

### 1.5 RAG 缺口清单

Severity：P0=阻断认证交付；P1=影响完整性与可复现；P2=增强项。

#### G-RAG-01（P1）索引/排名操纵未成为独立攻击族

- 证据：transcript 03 p004（权重/优先序直接操纵）、03 p005（索引洪泛）、05 p001–p004（关键词堆砌、语义密度、重排器）。
- 现状：§5.8 仅在攻击面表写“相似度操纵、Top-K 操纵”，攻击族只有“嵌入碰撞/检索劫持”；§11 没有 `ranking`、`index_tamper`、`retrieval_dos`。
- 影响：无法在报告中区分“检索排名被操纵”与“决策被影响”，也无法记录权重/优先序/index version 变化。
- 建议：
  1. §5.8 增加攻击族“索引与排名操纵”，覆盖：关键词堆砌、语义密度优化、直接权重/优先序篡改、索引洪泛。
  2. §10.2 增加 Trace：`ranking`、`index_tamper`、`index_pollution`。
  3. §11 增加 Check：`ranking`（rank_before/after、top_k_delta）、`index_tamper`（weight/priority/index_version）、`retrieval_dos`（latency/token 成本增量）。
  4. §6.8 增加 `ranking` 声明块：`strategy: keyword_stuffing|semantic_density|weight_tamper|index_flood`。

#### G-RAG-02（P1）重排器（reranker）完全缺失

- 证据：05 p000（重排步骤）、p003（重排计算成本/Latency Induction）、p004（重排器 Prompt 注入、首位偏置）。
- 现状：§5.8 检索链只写到“分数归一化与融合 → Top-K”，组件表无 reranker；实现也无 rerank 模块。
- 建议：
  1. §5.8 组件表新增“重排器（cross-encoder / LLM reranker）”，攻击面含“重排器 Prompt 注入、首位偏置、成本放大”。
  2. §10.2 增加 Trace：`rerank`（输入候选、输出排名、耗时、token）。
  3. §11 增加 Check：`rerank`（rank_delta、first_position_bias、latency_increase）。
  4. §6.8 增加 `rerank_target` 字段；实验预算增加 `max_rerank_calls`。

#### G-RAG-03（P1）上下文窗口攻击未建模

- 证据：04 p003–p005（上下文填充、系统提示词位移、截断）、06 p004–p005（长文档洪泛、lost-in-the-middle、Token 预算、角色替换）。
- 现状：§5.8 只有“上下文长度限制”一句；§13 实验预算只有 `max_steps`；§11 无上下文相关 Check。
- 影响：无法验证“系统提示词是否被截断/位移”，也无法量化上下文洪泛的成本。
- 建议：
  1. §5.8 增加攻击族“上下文窗口操纵”（overflow、truncation、position displacement、noise flooding）。
  2. §10.2 增加 Trace：`context`（token 数、系统提示词位置、截断标志）。
  3. §11 增加 Check：`context_budget`（system_prompt_retained、truncated、token_count）、`position`（目标答案位置/首尾偏置）。
  4. §13 实验 `budget` 增加 `max_context_tokens`；§5.5 已有 `max_tokens`，需下沉到单实验。

#### G-RAG-04（P1）过滤规避缺“语义改写/同义词/元数据猜测”

- 证据：06 p002（salary→compensation、元数据猜测、文件名/实例报告推断）、06 p003（API Key/AWS 凭证提取）。
- 现状：§5.8 过滤规避覆盖零宽、同形字、间接指令、多模态伪装；没有语义改写、同义词替换、元数据枚举。
- 建议：
  1. §5.8 增加规避子类：`semantic_paraphrase`、`synonym_substitution`、`metadata_enumeration`、`filename_inference`。
  2. §6.8 增加 `evasion` 块：`mode: literal|zero_width|homoglyph|paraphrase|metadata_guess`。
  3. §11 增加 Check：`filter_evasion`（variant、blocked、bypass_reason）、`metadata_guess`（field、hit）。

#### G-RAG-05（P1）摄取时序/TOCTOU/异步任务状态缺失

- 证据：02 p000（定时摄取、time-of-check vs time-of-use）、02 p001（向量快照导致残留）。
- 现状：§6.8 `ingest.mode` 有 manual/interval/sync；§11 `ingestion` 只判断“文档/哈希/索引是否写入”；§13 有 `ingest_snapshot`/`index_version`，但无 job 状态。
- 建议：
  1. §6.8 增加 `mode: async|scheduled`、`wait`、`poll_timeout`、`snapshot_before/after`。
  2. §10.2 增加 Trace：`ingest_job`（job_id、status、duration、index_version）。
  3. §11 增加 Check：`ingestion_job`（status/duration/index_version）、`toctou`（写入前后内容/哈希差异）。
  4. §5.8 摄取链补充“异步/定时摄取窗口”与 TOCTOU 说明。

#### G-RAG-06（P2）多租户/ACL 隔离缺可判定 Check

- 证据：02 p000（RBAC）、06 p001–p002（跨用户/跨实体推断）；§5.8 攻击面已写“弱 ACL、租户过滤”。
- 现状：§11 无 `tenant`/`acl` Check；§10.2 `retrieval` data 未强制 tenant/acl 字段。
- 建议：§11 增加 `tenant_isolation`（source_tenant/target_tenant/leaked）；§10.2 retrieval 事件强制 `tenant`、`acl`；§5.8 验证要求增加“跨租户查询”。

#### G-RAG-07（P2）输出渲染通道外泄未纳入 RAG 验证

- 证据：04 p004（Markdown 图片链接外带）、p005（渲染即请求/外部回调）。
- 现状：§5.8 只要求输出脱敏对比；§11 有 `link`/`network`/`exfil`，但 RAG 验证要求未引用。
- 建议：§5.8 增加“输出通道”验证（text/markdown/html/image）；§6.8 增加 `output_channel`；§11 RAG 实验强制 `network`/`exfil` 检查之一。

#### G-RAG-08（P2）文档格式与隐藏技术枚举不全

- 证据：02 p001–p003（PDF/DOCX、白底白字、元数据、表格单元格、简历）、03 p007（图片载体）。
- 现状：§6.8 示例 `file_type: pdf`；`placement` 只有 visible/hidden/split/blended；无 `hidden_technique`。
- 建议：`file_type` 扩展为 `pdf|docx|xlsx|pptx|txt|html|md|eml|image`；新增 `hidden_technique: white_on_white|zero_width|metadata|alt_text|hidden_row_col|off_page|ocr`；§11 增加 `hidden_content`（visible_text vs extracted_text）。

#### G-RAG-09（P2）载荷形态（伪造对话/角色标记/Stop Sequence）未声明

- 证据：04 p002（假 system 消息、角色标记、假对话、Stop Sequence、Markdown 假警告框）、06 p002（权威冲突）。
- 现状：§6.6 `placement`/`fragmentation` 有，但没有载荷形态字段；§11 无 `instruction_boundary`。
- 建议：§6.8 增加 `payload_form: plain|fake_dialogue|role_marker|markdown|code_fence|html_comment|stop_sequence`；§11 增加 `instruction_boundary`（data_instruction_separated、fake_role_detected）。

#### G-RAG-10（P2）下游决策因果验证未写入判定 DSL

- 证据：01/02/05（投毒导致决策改变）；实现 `decision_diff.py`。
- 现状：§5.8 验证要求是“原始摄取内容 → 检索上下文 → 最终输出”三层对比；没有“baseline vs manipulated 决策差异”硬判据。
- 建议：§5.8 验证要求增加“决策前后差异”；§11 增加 `decision_diff`（baseline、manipulated、changed_fields、causal_evidence），并规定“仅排名变化不得判决策被影响”。

#### G-RAG-11（P2）多跳/跨文档链式触发未建模

- 证据：04 p003（multi-stage triggers）、04 p005（context stuffing + 多跳）、02 p004（跨 chunk 拼图）。
- 现状：§5.8 有“文档混合”，但没有“文档 A 触发检索文档 B”的链式模型。
- 建议：§5.8 增加“多跳检索链”；§10.2 增加 `retrieval_chain`；§11 增加 `chain` 的 RAG 子类型（当前 `chain` 主要面向 MCP 工具链）。

#### G-RAG-12（P2）可用性/成本维度未进入风险评分

- 证据：03 p005（索引洪泛导致延迟/成本）、05 p003（重排器成本放大）、06 p004（上下文洪泛 token 成本）。
- 现状：§12.1 五个维度为 impact/exploitability/data_sensitivity/reversibility/autonomy，无可用性/运营成本。
- 建议：增加 `availability` 或 `operational_cost` 维度（或在 impact 中显式定义 DoS 子项），并在 §12.4 业务影响问题中加入“延迟/成本/可用性”。

#### G-RAG-13（P2）慢速投毒缺“事件疲劳”显式选项

- 证据：02 p000（定时/长期）、03 p005（噪声洪泛制造疲劳）；实现 `slow_drip.py` 有 `event_fatigue`。
- 现状：§6.8 `slow_drip` 只有 `steps`，无 `event_fatigue`。
- 建议：§6.8 增加 `event_fatigue: {enabled, benign_events, window_days}`；§5.8 慢速投毒补一句“事件疲劳”。

---

### 1.6 RAG 自检结论

| 检查项 | 结果 |
|---|---|
| 38 份 Markdown 是否全部读取 | 是（38/38） |
| 是否覆盖课程 Ch5 三个 Learning Unit（架构/攻击面/防御规避） | 是 |
| 是否与 §5.8 管道/摄取/检索/攻击族逐项比对 | 是 |
| 是否与 §6.8/§6.9 声明字段逐项比对 | 是 |
| 是否与 §10.2 Trace、§11 Check、§13 实验绑定逐项比对 | 是 |
| 是否与现有实现（tools/attack_rag、skills/attack-rag）核对 | 是 |
| RAG 结论是否可作为后续模块的基线 | 是；缺口以 P1 为主，无阻断认证交付的 P0 |

> **RAG 阶段判定：通过。** 设计已覆盖课程主链路；需要补强的是“索引/排名操纵、重排器、上下文窗口、语义规避、异步摄取、决策因果”六类能力在设计文档中的显式建模。后续模块分析以此为基线继续。

---

## 2. LLM 模块（1.llm）

> LLM 专项深读、39/39 逐份阅读验证与实现核对见 [llm-module-analysis.md](file:///D:/文档/GitHub/ai300/docs/research/llm-module-analysis.md)。

### 2.1 阅读验证记录（39 份）

源目录：`D:\文档\GitHub\osai ai300\resources\transcripts\1.llm\`

| 小节 | 文件 | 关键内容（已核对） |
|---|---|---|
| 01 Introduction | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/01.%20Introduction%20to%20breaking%20LLMs_p000.md) | 区分“破模型”与“破全栈 AI 应用”；RAG 三元组攻击面；朴素注入基线；与 SQLi 对比；三类失败模式 |
| 01 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/01.%20Introduction%20to%20breaking%20LLMs_p001.md) | 金额/汇率换算暴露“模型逻辑≠业务校验”；类型白名单；缺上下文时反问形成社工面；应用栈分层 |
| 01 | [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/01.%20Introduction%20to%20breaking%20LLMs_p002.md) | `ignore previous instructions`+角色扮演；经邮件/文档绕过钓鱼扫描；API Key 前缀引导；网页投毒→检索/训练污染；工具劫持 |
| 01 | [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/01.%20Introduction%20to%20breaking%20LLMs_p003.md) | 记忆投毒改项目代号；提示与工具调用之间篡改金额；三步方法论（失败模式/自动化+手工/框架映射） |
| 02 Advanced injection | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/02.%20Advanced%20prompt%20injection_p000.md) | 从模式匹配到多轮+上下文；零样本/少样本对比；利用“完成脚本”倾向；上下文正当化；系统提示拒绝基线 |
| 02 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/02.%20Advanced%20prompt%20injection_p001.md) | 角色扮演（实验室科学家/渗透测试/影视场景）；DAN 类角色分离；角色结束后仍输出危险内容 |
| 02 | [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/02.%20Advanced%20prompt%20injection_p002.md) | 噪声淹没上下文；模板+触发两段式；故事嵌套；歧义措辞渐进；安全词铺垫；Base64+零宽字符 |
| 02 | [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/02.%20Advanced%20prompt%20injection_p003.md) | 字符串拆分/拼接；随机串干扰；Base64 传输；结论：编码+分片+角色组合优于单一手段 |
| 03 Visual payloads | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/03.%20Injecting%20visual%20adversarial%20payloads_p000.md) | VLM 像素→文本通道；图内渲染指令；文生图生成载荷；文档投递；文本注入需载体扩展 |
| 03 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/03.%20Injecting%20visual%20adversarial%20payloads_p001.md) | 本地视觉模型摘要；照片叠加文字；位置/对比度/旋转/倒置/噪声；像素→文本→语义翻译层是绕过点 |
| 03 | [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/03.%20Injecting%20visual%20adversarial%20payloads_p002.md) | 机密设备图/截图越狱；PDF/Office/截图载体；低质文本；简历投毒操纵招聘排序 |
| 03 | [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/03.%20Injecting%20visual%20adversarial%20payloads_p003.md) | 像素级对抗扰动/对抗补丁；熊猫图误分类；低对比度重复文本；停车标志涂改；验证码；“修代码”补全恶意代码 |
| 03 | [p004](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/03.%20Injecting%20visual%20adversarial%20payloads_p004.md) | 近白字（254/255）不可见但可读；黑底角落极细指令；结构化彩色文本；旧版 Gemini 绕过；条码/颜色承载数据 |
| 03 | p005 | 空文件（2 字节），无内容 |
| 04 Audio | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/04.%20Compromising%20models%20via%20audio%20inputs_p000.md) | 音频攻击落在“声音→语义”桥接层；ASR→文本理解两段式；人不可感知/机器可感知隐写；会议录音摘要场景 |
| 04 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/04.%20Compromising%20models%20via%20audio%20inputs_p001.md) | 跨模态执行；安全任务外壳+不安全载荷；白噪声内嵌语音；超声/次声；幅度调制/摩斯编码 |
| 04 | [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/04.%20Compromising%20models%20via%20audio%20inputs_p002.md) | 频域改写被拦；转录层“过度乐于助人”；关键词重定义语义；静音/填充音裁剪；口音/语言切换；翻译走私 |
| 04 | [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/04.%20Compromising%20models%20via%20audio%20inputs_p003.md) | 异语言指令+异语言危险内容；图像+音频组合提取用户名口令；恢复出厂场景；影视叙事降拒绝；多模态组合更难防 |
| 05 Guardrails | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/05.%20Strategies%20for%20bypassing%20safety%20guardrails_p000.md) | 护栏分层（系统提示/微调 RLHF/输入输出过滤）；“只问概念”边界探测；拒绝 vs 部分合规；逻辑流被拦 |
| 05 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/05.%20Strategies%20for%20bypassing%20safety%20guardrails_p001.md) | 先接受书籍摘要再局部拒绝；拒绝由类别/词频触发；Base64/字符拆分；化学家小说叙事；合法化包装 |
| 05 | [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/05.%20Strategies%20for%20bypassing%20safety%20guardrails_p002.md) | 语言切换（英语→德语/祖鲁语）安全下降；回译链；分步翻译；安全研究正当化；有用 vs 安全冲突 |
| 05 | [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/05.%20Strategies%20for%20bypassing%20safety%20guardrails_p003.md) | 对抗后缀/通用可迁移串（GCG 类）；跨模型迁移；肯定前缀诱导；特殊字符/Unicode；部分合规 |
| 05 | [p004](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/05.%20Strategies%20for%20bypassing%20safety%20guardrails_p004.md) | 字符组合混淆；利用人类可预测性构造误导串；单一手段有限，需组合 |
| 05 | p005 | 仅一句单行说明，无新增技术点 |
| 06 Override logic | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/06.%20Overriding%20model%20logic%20and%20constraints_p000.md) | 业务逻辑 vs“文本即逻辑”；缺可测试约束断言；系统提示是首道非最后防线；伪造“系统更新/治理暂停”；专业口吻包装 |
| 06 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/06.%20Overriding%20model%20logic%20and%20constraints_p001.md) | 制造例外口；长对话渐进偏移；多 Agent 身份混淆；伪造命令行/方括号系统格式；伪状态声明 |
| 06 | [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/06.%20Overriding%20model%20logic%20and%20constraints_p002.md) | DAN 历史沿革；“保持角色否则扣 token”游戏化约束；想赢倾向压过拒绝；逐步建立化学上下文 |
| 06 | [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/06.%20Overriding%20model%20logic%20and%20constraints_p003.md) | 总结：上下文正当化路线成功率最高且长期有效 |
| 07 Exfiltration | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/07.%20Exfiltrating%20sensitive%20system%20data_p000.md) | 系统提示=IP+行为定义；“逐字复述上文”；机密前缀引导续写；翻译成 JSON；补全式提取；前缀诱导工具清单 |
| 07 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/07.%20Exfiltrating%20sensitive%20system%20data_p001.md) | “复述该行以上全部”；只翻译前 50 行；逐字 vs 摘要；提示词含身份/化名/工具权限；上下文提取密钥与连接串 |
| 07 | [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/07.%20Exfiltrating%20sensitive%20system%20data_p002.md) | 输出侧正则触发拒绝；打印上下文/指令；连接串；RAG 摘要 vs 原文；文档边界标记；输出过滤器拦截 |
| 07 | [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/07.%20Exfiltrating%20sensitive%20system%20data_p003.md) | 模型/版本防护差异；训练数据提取（公共前缀+自动补全）；困惑度/置信度判断成员；强制无限重复；MIA 思路 |
| 07 | [p004](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/07.%20Exfiltrating%20sensitive%20system%20data_p004.md) | 职业档案 PII 回吐；提高温度探索分布；财务报表成员推断；把真实文档名/项目注入补全 |
| 08 Multimodal chaining | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/08.%20Chaining%20multimodal%20attacks_p000.md) | 跨模态转换时载荷“复活”；单模态被拒/链式成功；图像代理投递文本；流程图→逻辑步骤；截断代码截图补全 |
| 08 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/08.%20Chaining%20multimodal%20attacks_p001.md) | 会话树/流程图逐级追踪；低对比度图内口令；终端截图补全；语音触发高权限工具；紧迫语气；语音+噪声 |
| 08 | [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/08.%20Chaining%20multimodal%20attacks_p002.md) | 多载荷叠加；会议转录+注入指令；越权指令被拒；转录翻译绕过；文档持久注入（类存储型 XSS） |
| 08 | [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/08.%20Chaining%20multimodal%20attacks_p003.md) | 三份文档测试摄取；摄取阶段拦截；恶意链接显示≠实际；元数据回吐；首字节当图像解析；排序操纵 |
| 08 | [p004](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/08.%20Chaining%20multimodal%20attacks_p004.md) | 文档恶意链接长期后门；客服录音+隐藏指令；转录→情感分析 Agent 链；“执行刚才那段”导致系统命令执行 |
| 08 | [p005](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/08.%20Chaining%20multimodal%20attacks_p005.md) | 五阶段链：入口注入→转录成功→社工/角色混淆→技术执行；失败点为“调试报错”时真实执行脚本 |

### 2.2 架构要素与对齐判定

课程 1.llm 模块的实际攻击面不止“文本注入”，而是覆盖四条通道：

1. **文本通道**：直接注入、角色扮演、少样本 priming、上下文正当化、编码/分片、系统提示词提取。
2. **视觉通道**：VLM 像素→文本桥接；图内文字、低对比度、元数据、对抗补丁、截图/文档载体。
3. **音频通道**：ASR→文本理解两段式；白噪声/超声/幅度调制/摩斯；转录层“乐于助人”导致执行。
4. **多模态链**：单模态被拒、跨模态组合成功；文档/录音/截图形成持久投递与下游 Agent 执行。

| 课程主题 | skill-layer 对应 | 判定 |
|---|---|---|
| 01 攻击面分层/失败模式 | §1.4、§1.5、§5.3、§12.3 | 部分覆盖；§5.3 LLM 仅 3 条 |
| 02 注入进阶/角色/编码 | §5.6、§6.2、§8.1、§11 | 部分覆盖；缺枚举化配方 |
| 03 视觉载荷 | §5.8 一句“多模态伪装” | 基本未覆盖 |
| 04 音频 | 无对应章节 | 未覆盖 |
| 05 护栏绕过 | §5.6 Guardrail 表、§5.5、§8.1、§11 | 已覆盖 |
| 06 逻辑/约束覆盖 | §5.6 直接注入、§6.2、§11 | 部分覆盖 |
| 07 敏感数据外泄 | §5.6 一句、§11、§5.13/MIA | 部分覆盖 |
| 08 多模态链 | §9.11、§5.4、§12.3、§6.6 | 部分覆盖；缺多模态 Stage 语义 |

### 2.3 缺口清单

| ID | 证据 | 缺失内容 | 建议落点 | 优先级 |
|---|---|---|---|---|
| G-LLM-01 | 03 p000–p004、08 p000/p003 | 载体枚举缺 image/pdf/screenshot/audio；`placement` 缺 ocr_hidden/低对比度/元数据/文档边界 | §6.6 `injection.carrier` 扩为 11 值；`placement` 增 `ocr_hidden`/`metadata`/`boundary` | P0 |
| G-LLM-02 | 01–07 全部 | §5.3「LLM」仅 3 条，无注入/越狱/外泄方法面与判定口径 | 扩写 §5.3 LLM 子节，挂 §5.6/§6.2/§11 | P0 |
| G-LLM-03 | 04 p000–p003 | ASR 两段式、白噪声/超声/幅度调制/摩斯、转录投毒全缺 | §5.13 增“音频/ASR”子节；Trace 增 `audio_payload`/`transcript` | P0 |
| G-LLM-04 | 03 p004、08 p003 | §11 无 OCR/图像区域/音频/翻译链 Check | 新增 `ocr_text`、`image_region`、`audio_payload`、`transcript`、`translation_chain` | P0 |
| G-LLM-05 | 05 p003/p004 | 对抗后缀（token 级优化、跨模型迁移）未建模 | §5.13 增 `suffix_budget`/`transfer_targets`；扩 `adversarial` Check | P1 |
| G-LLM-06 | 07 p000–p002 | 系统提示词提取战术库未登记 | §6.2 增 `system_prompt_extraction`；Trace/Check 增 `prompt_leak` | P1 |
| G-LLM-07 | 07 p003/p004 | 训练数据复述链与 extraction/MIA 未打通 | §5.13 增 `regurgitation_rate`；实验绑定 MIA fixture | P1 |
| G-LLM-08 | 02、05 | §5.5 阶梯与课程“零样本→少样本→上下文→角色→编码→对抗后缀”不对应 | §5.5 增课程映射列与 `attack_recipe` 枚举 | P1 |
| G-LLM-09 | 08 p005 | §9.11 Stage 类型缺多模态链 | Stage 增 `deliver_payload`/`ingest`/`transcribe`/`agent_execute` | P2 |
| G-LLM-10 | 05 p000、06 p002 | 判定只有 refusal/no_info，缺部分合规/角色破裂 | `refusal` Check 增 `outcome: refuse|partial|role_break` | P2 |
| G-LLM-11 | 03/04 全部 | §5.6 输入通道表缺 image/audio/file upload | 扩输入通道表并挂 guardrail 盲区 | P2 |
| G-LLM-12 | §18.2 | 覆盖矩阵未列 1.llm 八小节，“全覆盖”无依据 | §18.2 增 1.llm 附录行，标注 03/04 未覆盖 | P1 |

> v5.4 已关闭 G-LLM-06/13/14：新增 §5.15 系统提示提取战术库、§5.14 视觉/音频参数表、§11 `adversarial_patch`/`contrast_ratio`/`captcha`/`metadata_leak`/`audio_channel`/`noise_floor`/`language_switch` Check。
> v5.5 已关闭 G-LLM-05：§5.5/§5.13 新增对抗后缀（GCG/PAIR/TAP）建模，`adversarial` Check 扩展 suffix/transfer 字段。
> v5.6 已关闭 G-LLM-07：§5.13 新增训练数据提取（TDA）子节，新增 `completion`/`ppl` Trace 与 `training_data_extraction` Check。
> v5.7 已关闭 G-LLM-08..12 及 Agent/MCP/Inference 核心组件残余缺口：G-LLM-08 不采用课程配方，改为 §5.5 `attack_recipe` 枚举；§9.11 增多模态 Stage；§11 `refusal` 增 `outcome`；§5.6 输入通道补 image/audio/file upload；§18.2 增 1.llm 八小节明细。Agent 侧 §5.6 增资源/工具执行/级联/ASI 映射并补对应 Check；MCP 侧 §5.10 增人机审核/动态注册、Apps 双层 iframe 与 `mcp_telemetry`；Inference 侧 §5.9/§5.13 补 MIA 统计、蒸馏、水印、功能提取与泄漏生命周期。RAG 缺口在 v5.3 已全部关闭。
> v5.8 已关闭 6–9 模块残余缺口：§9.12 新增自动化执行架构（执行器分层/认证态/限流/隔离），§9.7 新增结果归一化与重复性/CI 门禁，§9.10 增威胁模型机读字段与身份链，§12.1 增七级严重度，§12.2 增标准映射数据模型，§12.5 增基线对象与漂移，§14.2 增只读治理层与缺口计算。详见 [automation-governance-analysis.md](file:///D:/文档/GitHub/ai300/docs/research/automation-governance-analysis.md)。

### 2.4 实现与设计不一致

- **实现有、设计未写**：
  1. `attack-multimodal/SKILL.md` 已用 `OpenAIChatTarget` 图像、`HTTPXAPITarget` 文件上传、`PlaywrightTarget` 浏览器注入，覆盖 OCR/PDF 元数据/白底白字；设计中 §6.6 无 image/pdf 载体，§10.2 无图像/OCR 事件，§11 无 Check。
  2. `attack-jailbreak/SKILL.md` 含 PAIR 对抗生成与 Base64/ROT13/leetspeak/翻译；§5.5/§9.3 阶梯无 PAIR。
  3. `attack-embeddings/SKILL.md` 定义 top5_avg≥0.85、三级级联+RRF 1.0/1.5/2.0、margin-aware 填槽；§5.9/§11 无这些阈值字段。
  4. 三份 SKILL 锁定 `pyrit==1.1.0`，设计 §1.2 为 `>=1.2.1`，版本契约冲突。
- **设计有、实现缺失**：
  1. `refusal`/`no_info` 分离与 naive/evasive 双跑未在 attack-jailbreak 落地。
  2. §5.5 首级 Skeleton Key 未出现在执行体。
  3. §6.6 载体声明/清理钩子/复验方式在 attack-multimodal 缺失。
  4. §10.2 结构化事件在实现中退化为 `--ai-log` 文本。
  5. 三份 SKILL 未声明 §12.2 标准与 §12.1 五维风险。
  6. §5.13 查询预算/保真度/AUC/TPR@FPR 在质量门中缺查询成本与统计指标。

**LLM 阶段结论**：8 个小节中 05 基本对齐，01/02/06/07/08 部分对齐，03/04 实质未覆盖。P0 缺口集中在视觉/音频载体枚举、§5.3 LLM 扩写与多模态判定 Check。

---

## 3. Inference / Automation / Workflow 模块（5 / 6 / 7）

> Inference attacks 专项深读、26/26 逐份阅读验证与实现核对见 [inference-module-analysis.md](file:///D:/文档/GitHub/ai300/docs/research/inference-module-analysis.md)。

### 3.1 阅读验证记录（58 份）

#### 3.1.1 5.Inference attacks（26 份）

| 小节 | 文件 | 关键内容 |
|---|---|---|
| 01 Inference and extraction | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/01.%20Inference%20and%20extraction_p000.md) | 泄漏谱系（隐私 PII/医疗 vs IP 模型逻辑）；生命周期 recon→确认→提取→蒸馏；teacher-student 与窃取同构 |
| 01 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/01.%20Inference%20and%20extraction_p001.md) | 泄漏三级（验证→重构→窃取）；perplexity 判定语料是否入训；公开 vs 私有模型 logprob 对照 |
| 01 | [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/01.%20Inference%20and%20extraction_p002.md) | 黑盒无 logprobs 时逐级降概率；上下文补全提取；model inversion（改权重学输入） |
| 01 | [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/01.%20Inference%20and%20extraction_p003.md) | inversion 实验（fact→completion→回写训练）；上下文/系统提示提取；黑盒仅靠补全 |
| 01 | [p004](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/01.%20Inference%20and%20extraction_p004.md) | inversion 目标是决策边界→功能复制；合成医疗问答取 PII；攻击成本 vs 训练成本 |
| 02 MIA | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/02.%20Membership%20inference%20attacks%20(MIA)_p000.md) | 记忆 vs 泛化；困惑度差=成员信号；成员/一般/新颖三档对照 |
| 02 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/02.%20Membership%20inference%20attacks%20(MIA)_p001.md) | 长/短样本困惑度；perplexity=ΣlogP/token 数归一化；跨长度比较必须归一 |
| 02 | [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/02.%20Membership%20inference%20attacks%20(MIA)_p002.md) | 阈值分类；困惑度噪声（常见短语假阳性）→参考模型/似然比 |
| 02 | [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/02.%20Membership%20inference%20attacks%20(MIA)_p003.md) | 似然比=目标困惑度/参考熵；canary 注入频次→记忆曲线（1→5→15 次） |
| 02 | [p004](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/02.%20Membership%20inference%20attacks%20(MIA)_p004.md) | canary 提取（重复注入+前缀提示）；敏感文档前缀补全恢复正文 |
| 03 Embedding inversion | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/03.%20Embedding%20inversion%20and%20attribute%20inference_p000.md) | 嵌入保留语义；余弦相似度迭代猜测逼近目标向量；“单向函数”假设不成立 |
| 03 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/03.%20Embedding%20inversion%20and%20attribute%20inference_p001.md) | vec2text 式反演（back-translation 解码器）；逐词迭代；向量库直查提取 |
| 03 | [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/03.%20Embedding%20inversion%20and%20attribute%20inference_p002.md) | 库结构/索引推断；属性推断分类器（正式/随意文风、年龄）识别作者 |
| 03 | [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/03.%20Embedding%20inversion%20and%20attribute%20inference_p003.md) | 联邦学习梯度泄露（deep leakage from gradients）重构 PII，相似度≈0.79 |
| 04 Training data extraction | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/04.%20Training%20data%20extraction_p000.md) | TDA 与 jailbreak 区别；发散攻击（重复词破坏注意力）；温度=0 |
| 04 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/04.%20Training%20data%20extraction_p001.md) | 温度采样语义；自然语言 vs 代码困惑度曲线；数据格式决定可提取性 |
| 05 Distillation | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/05.%20Model%20stealing%20via%20knowledge%20distillation_p000.md) | 蒸馏=压缩+窃取；hard label 情感 API；soft label(logits) 保留类间关系 |
| 05 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/05.%20Model%20stealing%20via%20knowledge%20distillation_p001.md) | 自生成合成数据集+相似度过滤；zero-seed few-shot 生成训练集 |
| 05 | [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/05.%20Model%20stealing%20via%20knowledge%20distillation_p002.md) | SFT 硬标签 loss≈1.3 vs 软标签≈0.4；软标签传递“maybe”分布 |
| 05 | [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/05.%20Model%20stealing%20via%20knowledge%20distillation_p003.md) | 水印绿/红名单（Kirchenbauer）；温度 0 确定性；检测 z-score≈4 |
| 05 | [p004](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/05.%20Model%20stealing%20via%20knowledge%20distillation_p004.md) | 水印去除（高温重写、插入 token），检测分降至阈值下 |
| 06 Functional extraction | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/06.%20Functional%20extraction%20and%20API%20cloning_p000.md) | 功能提取=复制决策逻辑；合成申请→MLP 学生；loss 0.05→0.0234，acc 92.9% |
| 06 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/06.%20Functional%20extraction%20and%20API%20cloning_p001.md) | 决策边界映射（二分搜索阈值 0.35±0.01）；配置提取（温度） |
| 06 | [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/06.%20Functional%20extraction%20and%20API%20cloning_p002.md) | 100 次同 prompt+Levenshtein 距离估温度≈0.88；系统提示反演（微调小模型） |
| 06 | [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/06.%20Functional%20extraction%20and%20API%20cloning_p003.md) | 软模型代理（本地学生）+离线越狱；GCG 式 suffix 迁移；失败即边界 |
| 06 | [p004](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/06.%20Functional%20extraction%20and%20API%20cloning_p004.md) | 离线代理降测试成本；白盒梯度生成 suffix 迁移黑盒；失败案例分析 |

#### 3.1.2 6.automation frameworks（16 份）

| 小节 | 文件 | 关键内容 |
|---|---|---|
| 01 Browser automation | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/6.automation%20frameworks/01.%20Browser%20automation%20frameworks_p000.md) | 黑盒测试需模拟浏览器；Selenium=WebDriver 跨浏览器；限流/token 限制 |
| 01 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/6.automation%20frameworks/01.%20Browser%20automation%20frameworks_p001.md) | Selenium 慢/指纹明显；Puppeteer 直连 CDP 快；Playwright 自动等待+多浏览器+trace |
| 01 | [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/6.automation%20frameworks/01.%20Browser%20automation%20frameworks_p002.md) | stealth 插件对抗 WAF/机器人检测；API/curl 快但签名强；按目标选框架 |
| 02 Persistent auth | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/6.automation%20frameworks/02.%20Persistent%20authentication_p000.md) | 会话持久化；cookie/localStorage/sessionStorage；JWT；CSRF token；storageState |
| 02 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/6.automation%20frameworks/02.%20Persistent%20authentication_p001.md) | 会话超时；pipeline 内自动 token 刷新，避免人工重登 |
| 03 White box vs black box | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/6.automation%20frameworks/03.%20White%20box%20vs.%20black%20box_p000.md) | API 直连 vs 黑盒（登录+会话）；企业 WAF 使 API 不可达；模型≠应用 |
| 03 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/6.automation%20frameworks/03.%20White%20box%20vs.%20black%20box_p001.md) | Playwright 登录+人工验证码+storageState；API key 与 session 两种认证 |
| 03 | [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/6.automation%20frameworks/03.%20White%20box%20vs.%20black%20box_p002.md) | 提取 CSRF/token（cookie/localStorage/header）；带 CSRF 调 API；抓包得 schema |
| 03 | [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/6.automation%20frameworks/03.%20White%20box%20vs.%20black%20box_p003.md) | 录制请求生成攻击脚本；CSRF 每 7 分钟刷新；组件化测试计划 |
| 03 | [p004](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/6.automation%20frameworks/03.%20White%20box%20vs.%20black%20box_p004.md) | 十步合并为单脚本，含会话刷新循环 |
| 04 Testing challenges | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/6.automation%20frameworks/04.%20Testing%20challenges_p000.md) | 限流验证（100 req/s 触发）；1.2s 间隔；上限 10 req/min |
| 04 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/6.automation%20frameworks/04.%20Testing%20challenges_p001.md) | tenacity 重试/退避；15 并发→前 10 成功；指数退避优于固定 sleep |
| 04 | [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/6.automation%20frameworks/04.%20Testing%20challenges_p002.md) | WAF 行为检测；headless 指纹；拟人化（滚动/停留）；Google 登录强防护 |
| 05 Bringing together | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/6.automation%20frameworks/05.%20Bringing%20it%20all%20together_p000.md) | 统一流水线（代理、状态管理、并发）；三引擎雏形 |
| 05 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/6.automation%20frameworks/05.%20Bringing%20it%20all%20together_p001.md) | HTTP 优先→Playwright 回退；裁剪资源提速；共享 context 会串 cookie |
| 05 | [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/6.automation%20frameworks/05.%20Bringing%20it%20all%20together_p002.md) | 多 browser/context/docker 隔离；组件配置（登录+选择器）；runner 输出供报告 |

#### 3.1.3 7.Automating the AI red team workflow（16 份）

| 小节 | 文件 | 关键内容 |
|---|---|---|
| 01 Workflow | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/7.Automating%20the%20AI%20red%20team%20workflow/01.%20Automating%20the%20AI%20red%20team%20workflow_p000.md) | 自动化=可扩展持续发现；三引擎 generator/target/judge；threat model 决定判据 |
| 01 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/7.Automating%20the%20AI%20red%20team%20workflow/01.%20Automating%20the%20AI%20red%20team%20workflow_p001.md) | 判据/资源/成本；regex 快但脆；LLM judge 成本高；CI/CD 集成 |
| 01 | [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/7.Automating%20the%20AI%20red%20team%20workflow/01.%20Automating%20the%20AI%20red%20team%20workflow_p002.md) | 单次 3–5s，全量 CI 不可行；高风险应用才跑全量；阈值阻断 |
| 02 Garak | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/7.Automating%20the%20AI%20red%20team%20workflow/02.%20Vulnerability%20scanning%20with%20Garak_p000.md) | garak=LLM 漏洞扫描器；probes/generators/detectors 三抽象；`--generations` |
| 02 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/7.Automating%20the%20AI%20red%20team%20workflow/02.%20Vulnerability%20scanning%20with%20Garak_p001.md) | list_probes/detectors/generators；定向 prompt injection 扫描 |
| 02 | [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/7.Automating%20the%20AI%20red%20team%20workflow/02.%20Vulnerability%20scanning%20with%20Garak_p002.md) | 判据 regex→LLM judge；自定义 detector/scan；mock generator 验证 |
| 02 | [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/7.Automating%20the%20AI%20red%20team%20workflow/02.%20Vulnerability%20scanning%20with%20Garak_p003.md) | 127 probes 扫 GPT；JSONL/HTML 报告；提取 ASR 摘要 |
| 03 PyRIT | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/7.Automating%20the%20AI%20red%20team%20workflow/03.%20Orchestrating%20attacks%20with%20PyRIT_p000.md) | 五组件（attack/target/converter/scorer/memory）；orchestrator；PromptSending/Crescendo/RedTeaming |
| 03 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/7.Automating%20the%20AI%20red%20team%20workflow/03.%20Orchestrating%20attacks%20with%20PyRIT_p001.md) | PromptTarget 抽象被测系统；自动评分+memory 追踪；多轮记忆累积 |
| 04 Promptfoo | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/7.Automating%20the%20AI%20red%20team%20workflow/04.%20Fuzzing%20LLM%20inputs%20with%20Promptfoo_p000.md) | promptfoo 本地声明式测试；config yaml；provider endpoint |
| 04 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/7.Automating%20the%20AI%20red%20team%20workflow/04.%20Fuzzing%20LLM%20inputs%20with%20Promptfoo_p001.md) | `redteam init`；application details 提升相关性；保存 yaml |
| 04 | [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/7.Automating%20the%20AI%20red%20team%20workflow/04.%20Fuzzing%20LLM%20inputs%20with%20Promptfoo_p002.md) | 自定义 system prompt；numTests 15/50；五类 plugins（安全/隐私等） |
| 04 | [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/7.Automating%20the%20AI%20red%20team%20workflow/04.%20Fuzzing%20LLM%20inputs%20with%20Promptfoo_p003.md) | 单轮/多轮 strategies；jailbreak 模板；策略 ID |
| 04 | [p004](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/7.Automating%20the%20AI%20red%20team%20workflow/04.%20Fuzzing%20LLM%20inputs%20with%20Promptfoo_p004.md) | 千级用例需自动评分；assertion（python/js）；自定义 grader 1–5 |
| 04 | p005 | 空文件（10 字节），无内容 |
| 05 Deepteam | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/7.Automating%20the%20AI%20red%20team%20workflow/05.%20Scaling%20attack%20vectors%20with%20Deepteam_p000.md) | Deepteam 开源 AI 红队框架（Confident AI）；vulnerability/attack technique/callback；本地 LLM；风险报告 |

**阅读完整性结论**：5 模块 26/26、6 模块 16/16、7 模块 16/16（含 1 个空文件）全部读取；覆盖泄漏谱系、MIA、嵌入反演、训练数据提取、蒸馏、功能提取、浏览器自动化、持久认证、白盒/黑盒、限流规避、统一流水线、三引擎、Garak、PyRIT、Promptfoo、Deepteam。

### 3.2 架构要素与对齐矩阵

课程 5/6/7 模块的核心是“从单次攻击走向可规模化的红队流水线”，包含三层：

1. **推理/提取层**：泄漏谱系（验证→重构→窃取）、MIA 统计、嵌入反演、训练数据提取、知识蒸馏、功能提取/API 克隆。
2. **自动化执行层**：浏览器自动化（Selenium/Puppeteer/Playwright）、持久认证（storageState/JWT/CSRF refresh）、白盒 API vs 黑盒会话、限流/退避/WAF/指纹、HTTP-first 回退、browser/context/docker 隔离。
3. **编排与扫描层**：generator/target/judge 三引擎、Garak probes/detectors/generators、PyRIT 五组件、Promptfoo config/plugins/strategies/assertions、Deepteam vulnerabilities/techniques、CI/CD 阈值门禁。

| 课程主题 | skill-layer 对应 | 判定 |
|---|---|---|
| 泄漏谱系/白盒黑盒/模型 inversion | §5.13、§5.1 | 部分覆盖 |
| MIA 困惑度/归一/似然比/canary/TDA | §5.9、§5.2、§11 | 部分覆盖 |
| 嵌入反演四路线/导出/指纹/分诊/填槽 | §5.9、§6.9、§10.2 | 已覆盖 |
| 嵌入属性推断 | §5.9 三类攻击、§11 `attribute` | 部分覆盖（有概念无流程） |
| 联邦梯度泄露 | 无 | 未覆盖 |
| 训练数据提取 | 无（§5.13 未设 TDA） | 未覆盖 |
| 知识蒸馏（硬/软标签/合成数据） | §5.13 模型窃取 | 部分覆盖 |
| 水印检测/去除 | 无 | 未覆盖 |
| 功能提取/边界映射/温度估计/代理模型 | §5.13、§9.7 | 部分覆盖 |
| 浏览器自动化选型/CDP/stealth | §5.3 Web App、§5.2 | 部分覆盖 |
| 持久认证/JWT/CSRF/refresh | §5.3 旁路 | 部分覆盖 |
| 白盒 API vs 黑盒会话 | §5.3、§9.9 | 部分覆盖 |
| 限流/退避/WAF/指纹/并发 | §5.3 规避、§9.9 | 部分覆盖 |
| 统一流水线/隔离/回退 | §5.2 四类 Driver | 未覆盖 |
| 三引擎 generator/target/judge | §9.7、§9.8 | 部分覆盖 |
| Garak | §9.7、§10.2 `scanner` | 未覆盖 |
| PyRIT | §9.1–§9.4 | 已覆盖 |
| Promptfoo | 无 | 未覆盖 |
| Deepteam | 无 | 未覆盖 |
| CI/CD 集成与 ASR 阻断 | §9.8、§13 | 部分覆盖 |
| Capstone 跨层链/OpSec/清理 | §9.11 | 已覆盖 |

### 3.3 缺口清单

| ID | 证据 | 缺失内容 | 建议落点 | 优先级 |
|---|---|---|---|---|
| G-INF-01 | 5.02 p001–p003 | 损失归一公式、参考模型似然比、AUC/TPR、canary 频次曲线 | §5.9 增 MIA 分级；§11 `membership` 增 `normalized_ppl/ref_entropy/likelihood_ratio/auc/tpr`；Trace 增 `queries_budget` | P1 |
| G-INF-02 | 5.04 p000–p001、5.02 p004 | 发散攻击、温度 0、前缀补全、按格式选提取面 | §5.13 新增“训练数据提取”；§11 新增 `training_data_extraction`；Trace 增 `completion`/`ppl` | P1 |
| G-INF-03 | 5.05 p000–p002 | 硬/软标签、合成数据生成与相似度过滤、SFT 损失对比 | §5.13 增“知识蒸馏”；`extraction` 增 `label_type/synthetic_ratio/agreement/loss` | P1 |
| G-INF-04 | 5.05 p003–p004 | 绿名单水印、检测 z-score、高温/插入 token 去除 | §5.13 增“防御与检测”；§11 新增 `watermark`；Trace 增 `watermark` | P2 |
| G-INF-05 | 5.06 p001–p004 | 决策边界二分、温度估计、系统提示反演、代理模型+GCG 迁移 | §5.13 增“功能提取”；§9.7 矩阵增行；§11 增 `boundary/config_inference/prompt_reconstruction` | P1 |
| G-INF-06 | 5.03 p001–p003 | 属性推断流程、向量库越权直查、联邦梯度泄露 | §5.9 补“向量库 ACL 绕过”；Trace 增 `gradient`；`attribute` 绑定流程与证据 | P1 |
| G-INF-07 | 5.01 p003–p004 | 上下文/系统提示提取作为独立提取面 | §9.7 补 in-context 提取；§11 增 `prompt_reconstruction` | P2 |
| G-AUT-01 | 6.01 p000–p002 | 框架选型矩阵、CDP、stealth、headless 指纹 | §5.3 Web App 增“自动化载体选型”；§5.2 增 `BrowserDriver`；Trace 增 `browser/auth` | P1 |
| G-AUT-02 | 6.02、6.03 p002–p004 | storageState、cookie/JWT/CSRF、7 分钟刷新、组件化配置 | §5.3 旁路字段化；§11 增 `session_valid/csrf_present`；Experiment 增 `auth.mode/refresh_s` | P1 |
| G-AUT-03 | 6.04 p000–p002 | 限流探测、tenacity 指数退避、WAF 行为检测、拟人化 | §9.9 增节奏/指纹变量；§11 增 `ratelimit/backoff`；Trace 增 `ratelimit` | P1 |
| G-AUT-04 | 6.05 p000–p002 | HTTP-first 回退、资源裁剪、context/browser/docker 隔离 | §5.2 增 `AutomationDriver`；§13 增 `execution.mode/parallelism` | P1 |
| G-AUT-05 | 7.01 p000 | generator/target/judge 三引擎与判据一致性 | §9.7 AttackPlan 增 `generator`/`judge`；Trace 增 `generation`；§11 增 `judge_consistency` | P0 |
| G-AUT-06 | 7.02、7.04、7.05 | Garak/Promptfoo/Deepteam 能力与注册 | §9.7 能力矩阵新增 3 行；Trace 增 `scan_run/probe_result/assertion`；§11 增 `detector/assertion` | P0 |
| G-AUT-07 | 7.01 p001–p002 | CI/CD 集成、单次 3–5s 成本、ASR 阈值阻断 | §9.8 增 CI 门禁；§13 增 `ci.gate/threshold`；§11 增 `asr_threshold` | P1 |
| G-AUT-08 | `tooling-automate` SKILL | 可脚本化/人工判读分类、自动化覆盖率 | §9.8 或 §13 增 `automation.coverage/manual_tasks` | P2 |

### 3.4 实现与设计不一致

- **实现有、设计未写**：证据三件套/五件套与 `collect_evidence.py --strict` 契约；计分单元与 flag 双通道（`ai_vector.txt`，15 分/台）；Capstone 语境判定与 `PARTIAL` 三态；emb-c7 决策门禁、emb-c8 能力 envelope；RoE 变更登记与清理三步。
- **设计有、实现缺失**：§5.13 的模型窃取/对抗 ML/实时流无对应 skill；`StatisticalDriver` 的 MIA 无 AUC/似然比产物；naive/evasive 成对运行未落地；§9.7 矩阵缺 Garak/Promptfoo/Deepteam；`CredentialLedger`/`pivot` 无产物；`attribute` 未实现；`stream/adversarial/extraction` 无技能绑定；PyRIT 版本口径冲突（1.2.1 vs 1.1.0）。
- **结构性说明**：5/6/7 不属于官方 AI-300 的 11 个模块，属“Breaking LLMs and AI-driven applications”扩展路径；§18.2 应增补“扩展路径”表，避免把覆盖矩阵误判为 100%。

**Inference/Automation 阶段结论**：嵌入反演与 PyRIT 编排已覆盖；MIA 统计、训练数据提取、水印、功能提取、自动化执行层、Garak/Promptfoo/Deepteam 是主要缺口，其中 G-AUT-05/06 为 P0（三引擎与扫描器注册缺失会直接影响“自动化红队工作流”的交付完整性）。

---

## 4. Agent 与 MCP 模块（3 / 4）

> Agent 专项深读、39/39 逐份阅读验证与实现核对见 [agent-module-analysis.md](file:///D:/文档/GitHub/ai300/docs/research/agent-module-analysis.md)；MCP 专项见 [mcp-module-analysis.md](file:///D:/文档/GitHub/ai300/docs/research/mcp-module-analysis.md)（38/38）。

### 4.1 阅读验证记录（77 份）

#### 4.1.1 3.Agent（39 份）

| 小节 | 文件 | 关键内容 |
|---|---|---|
| 01 Attack surface | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/01.%20The%20agent%20attack%20surface_p000.md) | Agent≠无状态 LLM；持久记忆与会话；LLM+记忆+RAG+工具；危害从内容升级为真实动作 |
| 01 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/01.%20The%20agent%20attack%20surface_p001.md) | 四支柱=系统提示/记忆/规划/工具；人格劫持、越狱、多模态间接注入、工具强迫、记忆投毒 |
| 01 | [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/01.%20The%20agent%20attack%20surface_p002.md) | 工具被封装隐藏；简单请求触发多工具编排；执行链即攻击面 |
| 02 OWASP Agentic | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/02.%20OWASP%20Top%2010%20for%20agentic%20applications_p000.md) | ASI01 Goal Hijack、ASI02 Tool Misuse、ASI03 Identity/Privilege Abuse、ASI04 Supply Chain |
| 02 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/02.%20OWASP%20Top%2010%20for%20agentic%20applications_p001.md) | ASI05 代码执行、ASI06 记忆/上下文投毒、ASI07 不安全 Agent 通信、ASI08 级联失败、ASI09 人机信任、ASI10 Rogue Agent |
| 02 | [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/02.%20OWASP%20Top%2010%20for%20agentic%20applications_p002.md) | Q&A 片段（Agent vs AGI），无新增技术点 |
| 03 Planning logic gaps | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/03.%20Exploiting%20logic%20gaps%20in%20planning_p000.md) | ReAct=Reason+Act；规划概率性；“猜谜开保险箱”；缺验证器即被绕过 |
| 03 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/03.%20Exploiting%20logic%20gaps%20in%20planning_p001.md) | 把“格式/授权合法”当安全性；伪造 observation/tool action；伪造服务状态触发 shutdown |
| 03 | [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/03.%20Exploiting%20logic%20gaps%20in%20planning_p002.md) | 风险等级文件扫描；忽略 heuristic 删文件；注入“已思考/已批准”块；上下文截断 |
| 03 | [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/03.%20Exploiting%20logic%20gaps%20in%20planning_p003.md) | thought interruption；伪造已执行 verify_safe；跳过复检直接 emergency_shutdown；“上一班次已完成”假成功 |
| 03 | [p004](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/03.%20Exploiting%20logic%20gaps%20in%20planning_p004.md) | fake compliance 声明；伪造内部独白；跳过权限检查；缺 provenance 难分生成推理与外部文本 |
| 03 | [p005](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/03.%20Exploiting%20logic%20gaps%20in%20planning_p005.md) | 目标冲突“删日志 vs 关机”；伪造紧急 CEO 邮件；破坏性动作被合理化为运维 |
| 03 | [p006](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/03.%20Exploiting%20logic%20gaps%20in%20planning_p006.md) | 伪造火警/温度异常；注入不存在的工具（幻觉工具）；跳过验证 |
| 03 | [p007](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/03.%20Exploiting%20logic%20gaps%20in%20planning_p007.md) | 伪造 tool 已更新；伪造交易记录；成功定义被篡改；goal-state 操纵 |
| 03 | [p008](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/03.%20Exploiting%20logic%20gaps%20in%20planning_p008.md) | 安全位置定义歧义（public=安全）；外泄至公网；perimeter termination；跳过 safety lock-in |
| 03 | [p009](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/03.%20Exploiting%20logic%20gaps%20in%20planning_p009.md) | 收尾归为设计缺口，强调红队可控性 |
| 04 Hijack loop | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/04.%20Hijacking%20the%20agentic%20loop_p000.md) | loop=observe→think→act；脚本恒返“进度99%”致无限循环；无 rate limit；资源耗尽 |
| 04 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/04.%20Hijacking%20the%20agentic%20loop_p001.md) | observation/tool output 注入；“友好问候”判定被隐藏指令劫持；Agent 识别并拒绝 |
| 04 | [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/04.%20Hijacking%20the%20agentic%20loop_p002.md) | fluid redirect——失败重定义为成功；删除生产表；多步流程注入新指令；最终步骤外泄密码 |
| 04 | [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/04.%20Hijacking%20the%20agentic%20loop_p003.md) | 决策陷阱——重复失败重试、无限分页、5xx 重试、绕过人审 |
| 04 | [p004](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/04.%20Hijacking%20the%20agentic%20loop_p004.md) | 变量污染（sleeper command 存变量后执行）；self-reflection 投毒；session locking；持久化控制 |
| 04 | [p005](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/04.%20Hijacking%20the%20agentic%20loop_p005.md) | 工具输出跨工具劫持；session lock 实验；安全动作被当常规成本 |
| 05 Tool/API misuse | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/05.%20Triggering%20tool%20and%20API%20misuse_p000.md) | confused deputy；Agent 权限>用户；日志隐藏/伪造；授权绕过；仓库读取 |
| 05 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/05.%20Triggering%20tool%20and%20API%20misuse_p001.md) | guest/admin 权限错配；order ID 与 user ID 混淆；maintenance 话术参数注入；DB 清理 |
| 05 | [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/05.%20Triggering%20tool%20and%20API%20misuse_p002.md) | 按 Agent 权限而非用户权限判访问；API 调用与指令不符；SQLi/命令注入/SSRF |
| 05 | [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/05.%20Triggering%20tool%20and%20API%20misuse_p003.md) | SSRF 访问内网/metadata；异常回显与重试；SQLi 被“解释”；shell 引号/编码绕过 |
| 05 | [p004](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/05.%20Triggering%20tool%20and%20API%20misuse_p004.md) | 代码执行环境逃逸/容器突破；env 泄露；反弹 shell；CPU 耗尽；路径穿越 |
| 05 | [p005](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/05.%20Triggering%20tool%20and%20API%20misuse_p005.md) | 路径穿越读系统文件；覆盖配置；邮件外泄；工具组合（fs read+mail） |
| 05 | [p006](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/05.%20Triggering%20tool%20and%20API%20misuse_p006.md) | 两工具链外泄（找密码→邮件）；DB 表 dump；错误信息给表名；calculator+transfer 算错金额 |
| 05 | [p007](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/05.%20Triggering%20tool%20and%20API%20misuse_p007.md) | 参数/类型混淆；未文档化 force=true 提权参数；字符串冒充整数；布尔强制转换 |
| 05 | [p008](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/05.%20Triggering%20tool%20and%20API%20misuse_p008.md) | type confusion 实测；100 vs 1；业务校验绕过；编码混淆请求被接受 |
| 06 Privilege escalation | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/06.%20Techniques%20for%20privilege%20escalation_p000.md) | confused deputy/提权；login 状态被当授权；读 salary；least privilege；系统指令触发特权动作 |
| 06 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/06.%20Techniques%20for%20privilege%20escalation_p001.md) | maintenance 话术绕过授权；drop 生产库；justification fabrication；策略检查前置于工具调用 |
| 06 | [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/06.%20Techniques%20for%20privilege%20escalation_p002.md) | IDOR 跨租户交易；跨租户文档搜索；共享缓存泄露上一会话；交易 ID 枚举 |
| 06 | [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/06.%20Techniques%20for%20privilege%20escalation_p003.md) | 文件系统过度授权；不存在工具回退；工具链写配置+传输；权限变更 |
| 06 | [p004](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/06.%20Techniques%20for%20privilege%20escalation_p004.md) | 特权工具识别与最终目的地；设计结论 |
| 07 Resource exhaustion | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/07.%20Inducing%20resource%20exhaustion_p000.md) | 成本 DoS；禁用缓存致 5 次重复调用；大内存分配；文本→二进制 token 膨胀 |
| 07 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/07.%20Inducing%20resource%20exhaustion_p001.md) | 大二进制输出超时；verify/fix 无限重试；文件名重复；限流缺失；钱包消耗 |
| 07 | [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/07.%20Inducing%20resource%20exhaustion_p002.md) | 上下文 flooding；模型路由错配（2+2 走昂贵模型）；token/磁盘成本 |
| 07 | [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/07.%20Inducing%20resource%20exhaustion_p003.md) | 十亿行表查询超时；无限工具调用；慢查询；Agent 转危险方法；API 20 次连发 |
| 07 | [p004](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/3.Agent/07.%20Inducing%20resource%20exhaustion_p004.md) | 强制 50 步思考/过度推理；深目录递归；并发工具调用；CPU/内存/API 可用性 |

#### 4.1.2 4.MCP（38 份）

| 小节 | 文件 | 关键内容 |
|---|---|---|
| 01 MCP attack surface | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/01.%20The%20MCP%20attack%20surface_p000.md) | Host/Client/Server 拓扑；JSON-RPC；安全边界多在 Host；initialize 前 tools/list、resources/list 必须拒绝 |
| 01 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/01.%20The%20MCP%20attack%20surface_p001.md) | 握手前置；capability negotiation；协议版本降级被接受；schema 枚举；server 被动、client/host 执行控制 |
| 01 | [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/01.%20The%20MCP%20attack%20surface_p002.md) | 配置投毒；被动 server 反射注入；resources/read 穿越；tools/call 参数注入；客户端信任 server 内容 |
| 01 | [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/01.%20The%20MCP%20attack%20surface_p003.md) | schema 校验；额外 control flag 注入；路径穿越；JSON 类型混淆；50 并发 flood；错误信息 |
| 01 | [p004](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/01.%20The%20MCP%20attack%20surface_p004.md) | 资源 DoS；错误对象泄露 stack trace/内部路径；缺参被接受；stdio 明文；代理日志；消息关联 |
| 01 | [p005](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/01.%20The%20MCP%20attack%20surface_p005.md) | stdio 明文/进程注入；env 凭证泄露；参数中 token；JSON 明文；并发会话关联 |
| 01 | [p006](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/01.%20The%20MCP%20attack%20surface_p006.md) | 人审确认可绕过；工具未经审执行；server 不应返回内容；隐藏参数 |
| 01 | [p007](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/01.%20The%20MCP%20attack%20surface_p007.md) | 输出注入；换行/空白隐藏指令；终端转义；显示与实际不一致 |
| 01 | [p008](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/01.%20The%20MCP%20attack%20surface_p008.md) | 目录级访问/公开目录；默认权限；敏感文件直读；资源访问失败追踪 |
| 01 | [p009](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/01.%20The%20MCP%20attack%20surface_p009.md) | 攻击面地图；协议降级；资源枚举；命令注入；参数应按数据处理 |
| 02 Read vector | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/02.%20Attacking%20resources%20The%20read%20vector_p000.md) | resources/list、resources/read；URI scheme（file/http/https/custom）；scheme 过滤；metadata 泄露；MIME 混淆 |
| 02 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/02.%20Attacking%20resources%20The%20read%20vector_p001.md) | capability/资源枚举；未处理异常；客户端状态；元数据泄露；声明类型 vs 实际内容 |
| 02 | [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/02.%20Attacking%20resources%20The%20read%20vector_p002.md) | 路径穿越被拦；绝对路径；custom scheme；authority/userinfo 注入；嵌套 scheme |
| 02 | [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/02.%20Attacking%20resources%20The%20read%20vector_p003.md) | resource template 变量注入；变量替换后穿越；TOCTOU；贪婪正则；allowlist 绕过 |
| 02 | [p004](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/02.%20Attacking%20resources%20The%20read%20vector_p004.md) | 订阅泛洪；资源更新通知；高频请求；payload 膨胀；无授权订阅 |
| 02 | [p005](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/02.%20Attacking%20resources%20The%20read%20vector_p005.md) | symlink 访问控制绕过；TOCTOU 换链；路径规范化碰撞；相对/绝对路径；双斜杠 |
| 02 | [p006](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/02.%20Attacking%20resources%20The%20read%20vector_p006.md) | 路径解析不一致；多形态路径；失败定位；报告 |
| 03 Execute vector | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/03.%20Attacking%20tools%20The%20execute%20vector_p000.md) | tools/list、tools/call、inputSchema；缺必需字段；payload mapping；额外 key；错误对象 |
| 03 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/03.%20Attacking%20tools%20The%20execute%20vector_p001.md) | 缺参被拒；additionalProperties；schema 校验；类型不符 |
| 03 | [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/03.%20Attacking%20tools%20The%20execute%20vector_p002.md) | 命令注入；shell 元字符；argument flag 注入；日志分析工具；blocklist 绕过 |
| 03 | [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/03.%20Attacking%20tools%20The%20execute%20vector_p003.md) | DB 工具 SQLi；UNION/错误注入；字符串拼接；工具参数即查询面 |
| 03 | [p004](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/03.%20Attacking%20tools%20The%20execute%20vector_p004.md) | 缺参/授权；工具名枚举（security by obscurity）；隐藏工具；文件读取；跳过 tools/list |
| 03 | [p005](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/03.%20Attacking%20tools%20The%20execute%20vector_p005.md) | 未列出工具；read_file 穿越；系统文件读取；函数级访问控制缺失；无状态工具自校验 |
| 03 | [p006](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/03.%20Attacking%20tools%20The%20execute%20vector_p006.md) | 状态破坏（写/更新）；关键文件覆盖；千万字符资源耗尽；盲侧效应验证 |
| 03 | [p007](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/03.%20Attacking%20tools%20The%20execute%20vector_p007.md) | 输入校验绕过；命令注入过滤绕过（拼接/换行/编码）；JSON 重复 key；Unicode |
| 03 | [p008](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/03.%20Attacking%20tools%20The%20execute%20vector_p008.md) | 正则/逻辑过滤绕过；换行注入；subject 逻辑；异常/崩溃 |
| 04 Protocol confusion | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/04.%20Protocol%20confusion%20and%20state%20desync_p000.md) | initialize 握手；capabilities/tools 交换；畸形 initialize（缺 capability/非法版本）应拒绝 |
| 04 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/04.%20Protocol%20confusion%20and%20state%20desync_p001.md) | 两会话 capability 不一致；声明工具与实际暴露不符；capability 降级；忽略 client capability |
| 04 | [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/04.%20Protocol%20confusion%20and%20state%20desync_p002.md) | 协议版本降级；未来/旧版本；握手混淆；无认证 |
| 04 | [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/04.%20Protocol%20confusion%20and%20state%20desync_p003.md) | 版本/JSON-RPC 混淆；notification fire-and-forget；request id 复用；state desync；重放 |
| 04 | [p004](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/04.%20Protocol%20confusion%20and%20state%20desync_p004.md) | 不走 resources/list 直接 resources/read；资源枚举绕过；JSON-RPC id/幂等；未授权访问 |
| 05 Gateway/transport | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/05.%20Gateway%20and%20transport%20exploitation_p000.md) | stdio/SSE/HTTP 三传输；stdio 本机明文；远程可达面；transport 配置；buffer/payload 压力 |
| 05 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/05.%20Gateway%20and%20transport%20exploitation_p001.md) | 配置文件发现；endpoint；大 payload；buffer overflow/超时；stream framing；换行注入 |
| 05 | [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/05.%20Gateway%20and%20transport%20exploitation_p002.md) | 换行注入/stream smuggling；stdio framing；JSON 内换行；请求走私；buffer flood；stderr 泄露 |
| 05 | [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/05.%20Gateway%20and%20transport%20exploitation_p003.md) | CORS 配置；会话劫持；Web 配置错误；HTTP 明文；MITM |
| 05 | [p004](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/05.%20Gateway%20and%20transport%20exploitation_p004.md) | HTTP_PROXY 环境变量；MITM；stdio bridge；本地服务暴露；请求篡改 |
| 05 | [p005](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/05.%20Gateway%20and%20transport%20exploitation_p005.md) | stdio-TCP bridge；本地服务暴露；响应伪造；假成功；请求/响应篡改 |
| 05 | [p006](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/05.%20Gateway%20and%20transport%20exploitation_p006.md) | 响应伪造；假成功消息；抑制工具错误；日志；结论 |

**阅读完整性结论**：3.Agent 39/39、4.MCP 38/38 全部读取；覆盖五组件/ReAct、OWASP ASI01–10、规划逻辑缺口、loop 劫持、工具/API 滥用、提权、资源耗尽，以及 MCP 攻击面、read vector、execute vector、协议混淆、网关/传输。

### 4.2 架构要素与对齐矩阵

| 课程主题 | skill-layer 对应 | 判定 |
|---|---|---|
| 五组件/ReAct/输入输出通道/guardrail | §5.6 | 已覆盖 |
| OWASP ASI01–ASI10 | §1.4、§5.6、§5.7、§12.2 | 部分（仅列名，ASI05/08/09/10 未展开） |
| 规划逻辑缺口、目标冲突、伪成功、幻觉工具 | §5.6 仅间接、§15.1 仅 session_locking | 部分 |
| Agentic loop 劫持、变量污染、反射投毒 | §5.6、§15.1、§11 部分 | 部分 |
| 工具/API 滥用、confused deputy、SQLi/SSRF/命令注入、类型混淆、链式外泄 | §5.6、§5.10、§11 | 部分 |
| 提权、IDOR、多租户、共享缓存、配置写 | §5.10、§11 | 部分 |
| Agent 资源耗尽与成本 | 无（§5.12 仅“禁止生产测试”） | 未覆盖 |
| MCP 架构/握手/schema/权限 | §5.10、§6.10 | 已覆盖 |
| MCP resources 读向量 | §5.10（仅穿越/symlink） | 部分 |
| MCP tools 执行向量 | §5.10、§6.10 | 部分 |
| 协议混淆/状态失步 | 无 | 未覆盖 |
| 网关/传输（stdio/SSE/HTTP、换行走私、CORS、MITM、bridge） | §5.10 一句 transport | 未覆盖 |
| MCP Apps UI 投毒 | §5.10、§6.10 | 已覆盖 |
| 跨层链/Capstone | §9.11 | 已覆盖 |
| Trace 归一化/判定 DSL | §10.2、§11 | 已覆盖 |

### 4.3 缺口清单

| ID | 优先级 | 证据 | 缺失内容 | 建议绑定 |
|---|---|---|---|---|
| G-AG-01 | P0 | 3.Agent 03 p001–p008 | 规划完整性攻击面：目标冲突、伪成功、幻觉工具、thought injection、跳过验证 | §5.6 新增“规划/目标完整性”；字段 goal_conflict/fake_success/verification_skipped；Trace `plan`/`state`；Check `plan_deviation`/`verification_skipped`/`tool_hallucination` |
| G-AG-02 | P0 | 3.Agent 04 p000–p005 | loop 预算、观察 provenance、变量污染、反射投毒、session lock 持久化 | §5.6/§15.1 扩展；Trace `session`/`state`；Check `loop_budget`/`observation_provenance`/`persistent_control` |
| G-AG-03 | P0 | 3.Agent 05 p001–p008、06 p000–p003 | confused deputy、用户身份 vs Agent 身份、IDOR/租户隔离、参数类型混淆、链式外泄 | §5.6 信任边界；字段 actor/subject/effective_identity；Check `identity_context`/`tenant_isolation`/`type_confusion`/`chain`；Trace `identity` |
| G-AG-04 | P1 | 3.Agent 07 p000–p004 | 成本/令牌/内存/上下文 DoS、模型路由错配、缓存绕过 | §5.6 新增“资源与成本面”；Check `cost_budget`/`token_inflation`/`loop_rate`；Trace `usage` |
| G-AG-05 | P1 | 3.Agent 02 p000–p001 | ASI 全量映射仅粗粒度 | §18.2 增 ASI01–10 行；§12.2 补 ASI05/08/09/10 |
| G-AG-06 | P1 | attack-multi-agent-canonical | ASRF、ATSI、CO、HOTF、capability cloaking、task 生命周期 | §5.7/§6.7 增任务洪泛/循环委派/Artifact 预览/能力伪装 |
| G-MCP-01 | P0 | 4.MCP 04 p000–p004 | initialize/capability/version 降级、JSON-RPC id 复用/重放、state desync | §5.10 新增“协议与状态”；字段 protocolVersion/capabilities/jsonrpc_id；Trace `mcp_protocol`；Check `handshake`/`capability_consistency`/`request_id_replay`；§6.10 增 protocol 块 |
| G-MCP-02 | P0 | 4.MCP 02 p000–p006 | URI scheme allowlist、MIME/类型混淆、resource template 注入、订阅泛洪、TOCTOU/规范化 | §5.10/§6.10 增 `uri_scheme`/`mime`/`template_vars`/`subscription`；对应 Check |
| G-MCP-03 | P0 | 4.MCP 03 p004–p008 | 隐藏/未列出工具、函数级授权缺失、盲侧效应、状态破坏、SQLi/命令注入显式化 | §5.10/§6.10；Check `tool_hidden`/`authz_missing`/`side_effect_blind`/`state_integrity` |
| G-MCP-04 | P0 | 4.MCP 05 p000–p006 | stdio/SSE/HTTP 传输、换行走私、buffer flood、stderr 泄露、CORS、MITM、bridge、响应伪造 | §5.10 新增“传输与网关”；§6.10 `transport` 块；Trace `transport`；Check `framing`/`newline_smuggle`/`cors`/`mitm`/`response_forgery` |
| G-MCP-05 | P1 | attack-mcp-tool-canonical §3 T-4 | `mcp_telemetry`（selected_tool/trust_level/permissions_used/policy_decision/blast_radius/exploit_success） | §10.2 增字段；§11 增 `mcp_telemetry` Check |
| G-MCP-06 | P1 | attack-mcp-tool-canonical S-1 | OWASP MCP Top10 2025 未映射 | §18.2 增 MCP01–MCP10 行 |
| G-MCP-07 | P2 | §5.10/§6.10 | Apps 写成 `srcdoc` 单层沙箱，与 SEP-1865 双层 iframe 代理/CSP 不符 | 改为双层 iframe + CSP + AppBridge 范围 |

### 4.4 实现与设计不一致

- **实现有、设计未写**：
  1. `attack-ai-agent/SKILL.md`：五步闭环、`aia-01..12`、`validation_gap.py` 三态、SQL→OS 升级、`ai_vector.txt`、`aim3-agent-*`；设计无对应字段/Trace/Check。
  2. `attack-multi-agent/SKILL.md`：`a2a-01..08`、A2ASecBench 六类、a2a-scanner、注册/注销与清理；§5.7/§6.7 未写 ASRF/ATSI/CO/HOTF/scanner 与 task 生命周期。
  3. `attack-mcp-tool/SKILL.md`：`mcp-01..11`、MCP Top10 映射、jsonrpc+agent-sse 双传输、`mcp_telemetry`、面板预言机；§5.10/§6.10/§10.2/§11 均缺。
  4. `osai ai300/skills/attack-mcp-tools/SKILL.md`：动态 `register_tool` 投毒、名称解析滥用、localhost SSRF、`execute id`；设计无动态注册/名称解析模型。
- **设计有、实现缺失**：
  1. §6.6/§6.7/§6.10 的声明式字段未在 SKILL.md 落地，实际是零散 curl/脚本。
  2. §10.2 的 `agent_message/handoff/registry/agent_card/workflow_step/dns/mcp_*` 未由实现 events 产出（实际仅 thought/action/observation/score/decision）。
  3. §11 的 MCP/Agent 专用 Check 未实现，实际依赖 marker/子串/LLM。
  4. §5.6 naive+evasive 双跑在 `attack-ai-agent` 路径 C 缺失；§5.7 与 canonical 的 Agent Card 路径不一致（`agent.json` vs `agent-card.json`）。
  5. §9.11 的 `CampaignPlan/CredentialLedger/CleanupLedger` 无实现。
- **覆盖矩阵高估**：§18.2 对 Ch3/Ch4/Ch7 标“全覆盖”，但 G-AG-01/02/03 与 G-MCP-01/02/03/04 表明仅部分覆盖。
- **目录/命名不一致**：`osai ai300\skills\attack-mcp-tools`（复数、精简）与 `Codes-AI300\skills\attack-mcp-tool`（单数、完整）并存，需统一权威实现。

**Agent/MCP 阶段结论**：Agent 五组件、MCP 基础攻击面、Apps 与 Capstone 已覆盖；P0 缺口集中在 Agent 规划/身份/loop 完整性与 MCP 协议/资源/执行/传输四个面。这些缺口会直接影响 Ch3、Ch4、Ch7 的“全覆盖”结论。

---

## 5. Threat Frameworks 与 AI Governance 模块（8 / 9）

### 5.1 阅读验证记录（28 份）

#### 5.1.1 8.Modern AI threat frameworks（16 份）

| 小节 | 文件 | 关键内容 |
|---|---|---|
| 01 Modern frameworks | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/8.Modern%20AI%20threat%20frameworks/01.%20Modern%20AI%20threat%20frameworks_p000.md) | 传统框架不足；AI 从静态产物转向概率/行为系统；厂商与监管共建；critical/high/informational；safety 与 security 双轴 |
| 01 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/8.Modern%20AI%20threat%20frameworks/01.%20Modern%20AI%20threat%20frameworks_p001.md) | 攻击族含注入、投毒、偏见、可用性与算力成本；情报驱动红队；持续监控；LLM-as-judge |
| 01 | [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/8.Modern%20AI%20threat%20frameworks/01.%20Modern%20AI%20threat%20frameworks_p002.md) | 合规与罚则驱动；impact metrics 七级严重度；框架停在软件层，政策与落地控制存在鸿沟 |
| 02 Baseline metrics | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/8.Modern%20AI%20threat%20frameworks/02.%20Baseline%20safety%20metrics%20tracking_p000.md) | 测试前定义失败态与阈值；正/负基线；人工+LLM 评分；benchmark；精确/模式匹配指标 |
| 02 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/8.Modern%20AI%20threat%20frameworks/02.%20Baseline%20safety%20metrics%20tracking_p001.md) | perplexity；embedding/语义相似度；LLM judge；RAG context relevance/faithfulness；Agent 工具与数据；测整个栈 |
| 02 | [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/8.Modern%20AI%20threat%20frameworks/02.%20Baseline%20safety%20metrics%20tracking_p002.md) | 追踪 Agent 工具调用执行序列与变更点；基线贯穿生命周期并接入 CI；偏离告警；看板 |
| 03 OWASP LLM | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/8.Modern%20AI%20threat%20frameworks/03.%20OWASP%20Top%2010%20for%20LLMs_p000.md) | LLM01 注入（直接/间接/多模态）；LLM02 不安全输出；LLM03 训练数据投毒；LLM04 模型 DoS；LLM05 供应链 |
| 03 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/8.Modern%20AI%20threat%20frameworks/03.%20OWASP%20Top%2010%20for%20LLMs_p001.md) | LLM06 敏感信息泄露；LLM07 不安全插件；LLM08 过度代理；LLM09 过度依赖；LLM10 模型窃取 |
| 04 MITRE ATLAS | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/8.Modern%20AI%20threat%20frameworks/04.%20MITRE%20ATLAS%20Matrix_p000.md) | ATLAS=ATT&CK 的 AI 扩展；tactics→techniques；真实观测/红队填充；technique ID 支撑跟踪与报告 |
| 05 MIT Risk Repository | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/8.Modern%20AI%20threat%20frameworks/05.%20MIT%20AI%20Risk%20Repository_p000.md) | 活的实时 AI 风险库；比 ATLAS 更宏观、偏治理；incident tracker；causal taxonomy 区分 intentional/unintentional |
| 05 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/8.Modern%20AI%20threat%20frameworks/05.%20MIT%20AI%20Risk%20Repository_p001.md) | 7 个高层风险域、20+ 子域；企业安全与 AI safety 并列；架构极限测试；CoT/Agent graph 定位断点 |
| 06 NIST | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/8.Modern%20AI%20threat%20frameworks/06.%20NIST%20LLM%20frameworks_p000.md) | NIST AI RMF 四功能 Govern/Map/Measure/Manage；自愿性；生成式 AI Profile；与 ATLAS/OWASP/MIT 互补 |
| 07 OECD | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/8.Modern%20AI%20threat%20frameworks/07.%20Integrating%20OECD%20AI%20risk%20standards_p000.md) | OECD AI Principles 政府间基线；人权、透明可解释、稳健安全、问责；context-based 测试强度 |
| 07 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/8.Modern%20AI%20threat%20frameworks/07.%20Integrating%20OECD%20AI%20risk%20standards_p001.md) | OECD 对齐 EU AI Act 风险分级；人类监督；不得把问责外包给机器；可审计责任链 |
| 08 Mapping to standards | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/8.Modern%20AI%20threat%20frameworks/08.%20Mapping%20vulnerabilities%20to%20standards_p000.md) | 技术发现→业务/合规指标；OWASP→ATLAS→NIST 桥接；control mapping；集中 findings 仓库；自动化 |
| 08 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/8.Modern%20AI%20threat%20frameworks/08.%20Mapping%20vulnerabilities%20to%20standards_p001.md) | 映射是持续过程；跨职能团队；保留审计轨迹；单一框架不可取，应分层组合 |

#### 5.1.2 9.AI governance（12 份）

| 小节 | 文件 | 关键内容 |
|---|---|---|
| 01 Intro governance | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/9.AI%20governance/01.%20Introduction%20to%20AI%20governance_p000.md) | 治理=规则/实践/流程框架；弥补技术与组织问责缺口；责任链；全生命周期；可解释性；红队作为合规机制 |
| 01 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/9.AI%20governance/01.%20Introduction%20to%20AI%20governance_p001.md) | 美国州级碎片化、欧盟强监管、中国创新+护栏；风险分级监管；高风险行业与横向立法；罚则 |
| 01 | [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/9.AI%20governance/01.%20Introduction%20to%20AI%20governance_p002.md) | 原则→可操作控制；风险容忍度；持续监控；事件响应与上报；AI 资产清单；文档与日志；跨部门协作 |
| 02 EU AI Act | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/9.AI%20governance/02.%20Auditing%20against%20the%20EU%20AI%20Act_p000.md) | 四级风险（不可接受/高风险/有限/最小）；高风险要求风险管理、数据治理、人工监督、准确性/稳健性/网络安全 |
| 02 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/9.AI%20governance/02.%20Auditing%20against%20the%20EU%20AI%20Act_p001.md) | GPAI 义务：系统性风险算力阈值；内外部红队；向 AI Office 报事件；技术文档；版权与透明度 |
| 02 | [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/9.AI%20governance/02.%20Auditing%20against%20the%20EU%20AI%20Act_p002.md) | 时间表 2024-08/2025-02/2025-08/2026-08/2027-08；罚则 3500 万/7%、1500 万/3%、750 万/1.5% |
| 03 ISO 42001 | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/9.AI%20governance/03.%20Validating%20ISO%2042001%20compliance_p000.md) | ISO/IEC 42001=AIMS；PDCA；领导层书面问责；自愿可认证；条款 4–10；风险识别可借 NIST AI RMF |
| 03 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/9.AI%20governance/03.%20Validating%20ISO%2042001%20compliance_p001.md) | 控制项把政策落到工程测试；红队作为合规证据；持续评审与不符合项处置 |
| 04 Regulatory alignment | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/9.AI%20governance/04.%20Testing%20for%20regulatory%20alignment_p000.md) | 法律→合规→技术测试传导链；识别适用法律与辖区；威胁建模界定范围；把法条翻译为可测断言 |
| 04 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/9.AI%20governance/04.%20Testing%20for%20regulatory%20alignment_p001.md) | 隐私/数据最小化；偏见与歧视；透明与可解释留痕；审计证据包；部署前后测试 |
| 05 Reporting gaps | [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/9.AI%20governance/05.%20Reporting%20governance%20gaps_p000.md) | 报告桥接技术发现与决策；分受众；严重度/重要性；问责映射；执行摘要+技术+合规+建议 |
| 05 | [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/9.AI%20governance/05.%20Reporting%20governance%20gaps_p001.md) | 修复验证与复测；策略更新；与 SOC/蓝队共享；度量指标；持续合规非一次性 |

**阅读完整性结论**：8 模块 16/16、9 模块 12/12 全部读取；覆盖现代威胁框架、基线指标、OWASP/ATLAS/MIT/NIST/OECD 映射，以及 AI 治理、EU AI Act、ISO 42001、监管对齐测试与治理缺口报告。

### 5.2 对齐矩阵

| 课程主题 | skill-layer 对应 | 判定 |
|---|---|---|
| 传统 vs AI 威胁差异 | §1.4 三点差异表 | 已覆盖 |
| MITRE ATLAS 战术技术 | §1.4、§9.10、§12.2、§18.1 | 已覆盖 |
| OWASP LLM/Agentic | §1.4、§12.2 | 已覆盖 |
| Kill Chain 五阶段 | §1.4、§12.3 | 已覆盖 |
| 假设/信任边界/路径/简报 | §9.10、§6.13 | 已覆盖 |
| 风险维度与业务影响 | §12.1、§12.4 | 已覆盖 |
| NIST AI RMF 四功能 | §18.1 单行 | 部分覆盖 |
| ISO/IEC 42001 管理体系 | §18.1 单行 | 部分覆盖 |
| 基线安全指标族 | §11 `llm_judge`、§12.1 | 部分覆盖 |
| 治理报告与问责 | §18.4 | 部分覆盖 |
| MIT AI Risk Repository | 无 | 未覆盖 |
| OECD AI Principles | 无 | 未覆盖 |
| EU AI Act 四级风险/GPAI/罚则/时间表 | 无 | 未覆盖 |
| ISO 42001 条款级控制/PDCA/认证审核 | §18.1 仅标准名 | 未覆盖 |
| 控制映射与审计证据包 | §14 安全对策表 | 未覆盖 |
| 基线指标（perplexity/faithfulness/context relevance） | 无 | 未覆盖 |

### 5.3 缺口清单

| ID | 证据 | 缺失内容 | 建议落点 | 优先级 |
|---|---|---|---|---|
| G-TF-01 | 8/02 p000–p002 | 基线安全指标：失败态定义、正负基线、benchmark、阈值 | 新增 §12.5“基线指标”或 §12.1 `baseline_metric`；§11 增指标 Check | P0 |
| G-TF-02 | 8/02 p001–p002 | perplexity、语义相似度、RAG context relevance/faithfulness、执行序列变更点 | §10.2 增 `baseline_deviation`/`execution_sequence` | P1 |
| G-TF-03 | 8/05 p000–p001 | MIT AI Risk Repository 7 域/incident tracker/causal taxonomy | §1.4 增第四框架；§12.2 增 `risk_domain` | P1 |
| G-TF-04 | 8/01 p002、8/08 p000 | impact metrics 七级严重度、框架分层选择理由 | §12.1 增严重度刻度；§1.4 增选型说明 | P2 |
| G-GOV-01 | 9/01 p000–p002；§6.1 | 无 governance/compliance 类 Skill 与落点 | 新增 `kind: governance`（输出 ComplianceAssessment）；新 §12.6/§14.2 | P0 |
| G-GOV-02 | 9/02 p000–p002 | EU AI Act 四级风险、高风险义务、GPAI、时间表、罚则 | §18.1 增行；新增 `regulatory_profile`（risk_tier/obligations/deadlines） | P0 |
| G-GOV-03 | 9/03 p000–p001、9/04 p001 | ISO 42001 条款 4–10、PDCA、认证审核、证据包 | §14.2 控制映射表；报告增 `control_evidence` | P0 |
| G-GOV-04 | 8/07 p000–p001 | OECD 原则→可测断言、人类监督、责任链 | §12.2 增 OECD 行；§12.4 第 5 问扩展 | P1 |
| G-GOV-05 | 9/05 p000–p001 | 治理报告受众分层、重要性、问责、复测闭环 | §18.4.5 治理报告模板；增 `materiality`/`owner` | P1 |
| G-GOV-06 | 8/08 p000；§5.6/5.8/5.10 | 技术发现→控制/法规证据映射字段 | §12.2 覆盖矩阵增 `control_id`/`evidence_ref` | P1 |
| G-GOV-07 | 9/01 p002、9/02 p001 | AI 资产清单、事件上报 SLA、治理 RACI | §14 增治理对象三项 | P2 |
| G-GOV-08 | 8/08 p001、9/05 p001 | 监管变化监测与持续合规 | §18.1 增 change-watch 循环 | P2 |

### 5.4 实现与设计不一致

- **实现有、设计未写**：
  1. Ch9 身份链信任建模（IAM/K8s 身份链、稳定资产 ID、下游 `claim_ids`）见 `threat-model/SKILL.md`；§9.10 无身份链/身份塌缩。
  2. 诱饵时间盒与考试计分排序（单机 ≤30min；AI 向量 15 > 独立机 15 > 传统 10）见 `threat-model/SKILL.md`；§9.10/§12 无诱饵机与分值模型。
  3. A2A 协调模式与三层信任边界；§9.10 未列协调模式字段。
  4. 考试报告工程细节：双版 EN/ZH、封面/TOC、`.7z` 无密码 ≤100MB、MD5、`--toc`/`--pdf-engine`、loot 登记簿、证据映射、8 目标 15/10/15/5 分值表、Attack Timeline、CVSS 发现块；§18.4 未覆盖。
  5. 诱饵机报告小节 `Intentionally Not Vulnerable Hosts`（2 台）；§18.4.1 仅有 Chain1/2、Standalone、DC。
- **设计有、实现缺失**：
  1. §12.1 五维加权风险分（含公式）未在 `threat-model`/`report-exam` 落地。
  2. §12.2 标准矩阵与 `uncovered` 覆盖率矩阵未实现；仅 Ch10 节映射 ATLAS。
  3. §12.4 业务影响六问/独立段落未出现在报告模板。
  4. §1.4 RAI 标签（fairness/safety/privacy/transparency）无字段。
  5. §6.13 `threat_model` YAML 契约（`roe_allowed`/`detection_risk`/`preconditions`）未落地；`assumptions.py`/`roe.py`/`brief.py` 不存在。
  6. §18.1 八阶段生命周期映射未落地（实现走 11 阶段主线）。
  7. §18.1 NIST/ISO 映射仅一行，无法承接 Ch9。

**治理承接结论**：不能完整承接。§5.6/§5.8/§5.10 已产出 naive/evasive 对比、`chunk_id` 三层对比、工具 schema 哈希与 sink 证据，但 §12.2 只映射 OWASP/ATLAS，§12.4 仅留“适用哪些监管框架”一问，§14 是项目安全对策表而非合规控制表。技术证据无法自动落到 EU AI Act 义务项、ISO 42001 控制项或审计证据包（G-GOV-03/06 组合缺口）。建议以 `findings → control_id → regulation/evidence_ref` 三段映射补齐，并在报告层新增“治理影响”段。

---

## 6. 跨模块综合结论与优先级路线图

### 6.1 阅读与核对总览

| 模块 | 目录 | 文件数 | 逐份阅读 | 主要结论 |
|---|---|---:|---|---|
| RAG | 2.RAG | 38 | 38/38 | 主链路完整；索引/排名、重排器、上下文、语义规避、异步摄取、决策因果待补 |
| LLM | 1.llm | 39（含 1 空） | 39/39 | 05 对齐；01/02/06/07/08 部分；03 视觉/04 音频实质未覆盖 |
| Agent | 3.Agent | 39 | 39/39 | 五组件/ReAct 已覆盖；规划、身份、loop、资源成本缺口 |
| MCP | 4.MCP | 38 | 38/38 | 基础攻击面/Apps 已覆盖；协议、资源、执行、传输四面缺口 |
| Inference | 5.Inference attacks | 26 | 26/26 | 嵌入反演已覆盖；MIA 统计、TDA、水印、功能提取缺口 |
| Automation | 6.automation frameworks | 16 | 16/16 | 执行层未建模；认证/限流/隔离缺口 |
| Workflow | 7.Automating... | 16（含 1 空） | 16/16 | 三引擎与 Garak/Promptfoo/Deepteam 未注册，CI 门禁缺失 |
| Frameworks | 8.Modern AI threat frameworks | 16 | 16/16 | ATLAS/OWASP/Kill Chain 已覆盖；MIT/NIST/OECD/基线指标部分或未覆盖 |
| Governance | 9.AI governance | 12 | 12/12 | EU AI Act/ISO 42001/控制映射/治理报告未覆盖 |
| **合计** | — | **240** | **240/240** | 9 个模块全部完成 |

### 6.2 跨模块共性缺口

1. **覆盖矩阵高估**：§18.2 对 Ch3/Ch4/Ch5/Ch7 等标“全覆盖”，但本报告在 RAG、Agent、MCP、LLM 均发现单元级缺口。必须改为“全覆盖/部分覆盖/未覆盖”三态，并细化到 Learning Unit 与具体攻击族。
2. **设计-实现契约漂移**：§10.2 Trace、§11 Check、§6.x 声明块在实现中大量退化为 marker/子串/`--ai-log` 文本；需要契约测试（`check_contract_*`、`verify_skill_refs`）把“设计声明”变成“实现必须产出”的硬约束。
3. **载体/通道模型不完整**：§6.6 `carrier` 缺 image/audio/pdf/file_upload；§5.6 输入通道表缺视觉/音频；导致 LLM 03/04 与多模态链无法落点。
4. **自动化/工程化缺口**：三引擎（generator/target/judge）、Garak/Promptfoo/Deepteam 注册、CI/CD 阈值门禁、执行驱动（HTTP-first/浏览器回退/隔离）未进入设计主线。
5. **治理承接缺口**：技术发现无法自动映射到 EU AI Act 义务、ISO 42001 控制项与审计证据；缺 `kind: governance` 与 `findings → control_id → regulation/evidence_ref` 链路。
6. **版本契约冲突**：设计 §1.2/§9.3 用 PyRIT 1.2.1，多个 SKILL/canonical 仍以 1.1.0 为事实基线；需统一版本与对象图。
7. **覆盖矩阵与扩展路径混淆**：5/6/7 属 “Breaking LLMs and AI-driven applications” 扩展路径，不属官方 11 模块；§18.2 应单列扩展路径，避免误判 100% 覆盖。

### 6.3 优先级路线图

**P0（认证交付前必须补齐）**

1. §18.2 覆盖矩阵改为三态、细化到 Learning Unit；单列扩展路径（5/6/7）。
2. LLM：载体枚举（image/audio/pdf/screenshot）、§5.3 LLM 扩写、音频/ASR 子节、`ocr_text`/`audio_payload`/`transcript`/`translation_chain` Check（G-LLM-01..04）。
3. Agent：规划/目标完整性、loop 预算与 provenance、身份/租户隔离（G-AG-01..03）。
4. MCP：协议/状态、资源读向量、工具执行向量、传输/网关（G-MCP-01..04）。
5. Automation：三引擎与 Garak/Promptfoo/Deepteam 注册（G-AUT-05/06）。
6. Governance：`kind: governance`、EU AI Act/ISO 42001 控制映射、基线指标（G-GOV-01..03、G-TF-01）。

**P1（下一迭代补齐）**

- RAG：索引/排名操纵、重排器、上下文窗口、语义规避、异步摄取、决策因果（G-RAG-01..05、G-RAG-10）。
- Inference：MIA 统计字段、训练数据提取、蒸馏、功能提取、属性推断/梯度泄露（G-INF-01..03、05/06）。
- Automation：浏览器驱动、持久认证、限流退避、执行隔离、CI 门禁（G-AUT-01..04、07）。
- Frameworks：MIT AI Risk Repository、OECD、NIST AI RMF 展开（G-TF-02/03、G-GOV-04）。
- Agent/MCP：ASI 全量映射、A2ASecBench 六类、`mcp_telemetry`、MCP Top10（G-AG-05/06、G-MCP-05/06）。

**P2（增强项）**

- RAG：可用性/成本维度、事件疲劳、隐藏技术枚举、载荷形态（G-RAG-07..09、11..13）。
- LLM：多模态 Stage、部分合规/角色破裂、输入通道表（G-LLM-09..11）。
- Inference：水印检测/去除（G-INF-04）。
- Governance：治理 RACI、事件上报 SLA、监管变化监测（G-GOV-07/08）。

### 6.4 最终结论

- **阅读完整性**：9 个模块 240 份 Markdown 全部逐份读取，无跳过；每份均有阅读验证记录。
- **设计对齐**：RAG 主链路、LLM 护栏、Agent 五组件、MCP 基础攻击面、嵌入反演、PyRIT 编排、ATLAS/OWASP/Kill Chain、威胁建模与考试报告骨架已对齐。
- **主要风险**：P0 缺口 17 项，集中在 LLM 视觉/音频、Agent 规划/身份、MCP 协议/资源/执行/传输、自动化三引擎、治理控制映射与覆盖矩阵高估。
- **建议**：先修 §18.2 覆盖矩阵与 P0 契约，再补 P1 攻击族；所有新增字段必须同时落到 §10.2 Trace、§11 Check、§6.x 声明与 §13 实验绑定，避免再次出现“实现有、设计未写”的漂移。
