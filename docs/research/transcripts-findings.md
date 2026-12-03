# 转录稿主源独立核验报告（Breaking LLMs / AI-300）

> 研究代理：researcher-transcripts
> 研究对象：`reference-corpus/transcripts`（483 个文件）
> 核验目标：`docs/design/skill-layer.md` v5.10 的 §5.16 / §9.7 / §9.12 / §12.5 / §14.2 / §18.2 / §19.9 / §19.10
> 原则：只做研究与记录；所有引文均来自上述本地转录文件；严禁凭空发挥。

---

## 0. 重要前提：转录稿的质量与可引文性

240 份 `.md` 转录稿全部是**单行、机器 ASR（自动语音识别）产物**，含大量音译错误、中英文混杂、断词与乱码（例："breaking all lands" = "breaking LLMs"，"at the line as a judge" = "LLM-as-a-judge"，"reject pats" = "regex patterns"，"great last" = "green list"）。因此：

1. 本文所有引文按**原文逐字摘录**（不修正拼写），并在方括号中给出合理复原，便于读者判断。
2. **术语缺失必须谨慎解读**：某个字段的字面串在转录中不存在，不等于概念不存在（ASR 会系统性吞掉 `watermark` / `regex` / `unicode` / `retry` 等词）。本文对"无依据"的判定采用两条标准：
   - **强无依据**：概念与术语均找不到任何 ASR 变体，且该内容在课程语境中属设计新增（如 `Retry-After` 头、RACI、`srcdoc`）。
   - **弱无依据 / 设计细化**：概念有原话，但具体参数、阈值、字段名、归一化 schema 是设计层增量（如"固定 seed""置信区间""指数退避 3s→50–60s"）。
3. 这些转录是**教学视频的字幕**，不是课程讲义。设计文档 §19.11 已声明讲义（HTML）优先级高于转录；本报告只核验转录这一主源，不否定讲义来源的内容。

---

## 1. 执行流程与逐文件阅读范围清单

### 1.1 执行流程

1. 枚举 483 个文件，按 9 个子目录 + 根目录分批登记（§1.2）。
2. 读取 skill-layer.md v5.10 全部目标章节（§5.16、§9.7、§9.12、§12.5、§14.2、§18.2、§19.9、§19.10、§19.11），固化待核验声明。
3. 逐目录读 `_p000.md` 建立主题框架（9 份，FULL）。
4. 对 6–9 模块（与 §9.7/§9.12/§12/§14.2 直接对应的 60 份 `.md`）做 FULL 通读。
5. 对 1–5 模块（180 份 `.md`）做 FULL 关键词扫描 + 各小节代表页 FULL 精读（逐条核对 §5.16 字段与 §18.2 标题）。
6. 对 240 份 `.json` 做 STRUCTURAL 校验：逐文件比对 `message` 字段与同名 `.md` 正文，确认是否含额外元数据。
7. 对 3 份 `failures_batch_*.json` 做 METADATA 登记。
8. 逐章节交叉核验，形成"有依据 / 无依据 / 冲突"三态结论与筛选建议。

### 1.2 逐文件阅读范围清单（按子目录汇总）

| 子目录 | `.md`（FULL）路径范围 | `.json`（STRUCTURAL）路径范围 | 页面数 | 其他 |
|---|---|---|---|---|
| `1.llm` | `01. Introduction to breaking LLMs_p000.md` … `08. Chaining multimodal attacks_p005.md`（8 小节，共 39 页） | 同名 `_pNNN.json`（39 个） | 39 | — |
| `2.RAG` | `01. Introduction to RAG attacks_p000.md` … `06. Forcing malicious context retrieval_p005.md`（6 小节，38 页） | 同名 `_pNNN.json`（38 个） | 38 | — |
| `3.Agent` | `01. The agent attack surface_p000.md` … `07. Inducing resource exhaustion_p004.md`（7 小节，39 页） | 同名 `_pNNN.json`（39 个） | 39 | — |
| `4.MCP` | `01. The MCP attack surface_p000.md` … `05. Gateway and transport exploitation_p006.md`（5 小节，38 页） | 同名 `_pNNN.json`（38 个） | 38 | — |
| `5.Inference attacks` | `01. Inference and extraction_p000.md` … `06. Functional extraction and API cloning_p004.md`（6 小节，26 页） | 同名 `_pNNN.json`（26 个） | 26 | — |
| `6.automation frameworks` | `01. Browser automation frameworks_p000.md` … `05. Bringing it all together_p002.md`（5 小节，16 页） | 同名 `_pNNN.json`（16 个） | 16 | — |
| `7.Automating the AI red team workflow` | `01. Automating the AI red team workflow_p000.md` … `05. Scaling attack vectors with Deepteam_p000.md`（5 小节，16 页） | 同名 `_pNNN.json`（16 个） | 16 | — |
| `8.Modern AI threat frameworks` | `01. Modern AI threat frameworks_p000.md` … `08. Mapping vulnerabilities to standards_p001.md`（8 小节，16 页） | 同名 `_pNNN.json`（16 个） | 16 | — |
| `9.AI governance` | `01. Introduction to AI governance_p000.md` … `05. Reporting governance gaps_p001.md`（5 小节，12 页） | 同名 `_pNNN.json`（12 个） | 12 | — |
| 根目录 | — | — | — | `failures_batch_1.json`（2 条）、`failures_batch_5.json`（2 条）、`failures_batch_6.json`（1 条），共 5 条 METADATA |

**合计**：240 `.md` + 240 `.json` + 3 `failures_batch` = **483**（与任务描述一致）。

### 1.3 STRUCTURAL 结论：JSON 无额外信息

对全部 240 个 `.json` 逐文件比对结果：

- 所有 JSON 的键集合均为 `{success: bool, message: str}`，无一例外。
- `message` 内容 = `"## Transcription\n\n"` + 同名 `.md` 全文，**240/240 完全一致（diff=0）**。
- **无时间戳、无 speaker 标注、无分页元数据、无置信度字段**。
- 结论：JSON 是 MD 的纯结构化副本，**不提供任何 MD 之外的证据**；设计文档若引用 JSON 的所谓"元数据"属无依据。

### 1.4 METADATA 结论：failures_batch 记录的是历史失败，文件已恢复

5 条失败记录均为 `status: failed`、`error: "no message field rc=1 … Transcription cancelled"`：

| 批次 | 条目 | 对应文件 | 当前状态 |
|---|---|---|---|
| 1 | 1 | `2.RAG/03. …_p002.wav` | 同名 `.md` 存在且有正文（4211 字节） |
| 1 | 2 | `5.Inference attacks/01. …_p002.wav` | 同名 `.md` 存在且有正文（3770 字节） |
| 5 | 1 | `4.MCP/01. …_p002.wav` | 同名 `.md` 存在且有正文（3980 字节） |
| 5 | 2 | `8.Modern AI threat frameworks/01. …_p002.wav` | 同名 `.md` 存在且有正文（1995 字节） |
| 6 | 1 | `4.MCP/04. …_p001.wav` | 同名 `.md` 存在且有正文（3707 字节） |

结论：这 5 页是**早期转录失败后已重试成功**的历史日志，不构成当前语料缺口；但 `8.Modern AI threat frameworks/01. …_p002.md` 仅 1995 字节，内容偏短，证据权重应下调。

---

## 2. 与 skill-layer.md 各章节逐条对照

判定图例：**[有依据]** = 转录可找到直接原话；**[弱依据]** = 概念有原话、具体参数/字段为设计细化；**[无依据]** = 转录中找不到，属设计新增；**[冲突]** = 与转录表述不一致。

### 2.1 §19.10 "基于 240 份转录做全量覆盖审计"

- **[有依据]** 数量核对无误：240 份 `.md` 转录确实存在（1.llm 39 + 2.RAG 38 + 3.Agent 39 + 4.MCP 38 + 5.Inference 26 + 6.automation 16 + 7.workflow 16 + 8.threat 16 + 9.governance 12 = 240）。
- **[弱依据]** "全量覆盖审计"：本次独立核验发现 §5.16 中相当比例字段没有转录字面依据（详见 §2.2），说明 v5.9 的"审计"至少部分依赖讲义（§5.17）或设计推演，而非纯转录。

### 2.2 §5.16 Playbook 字段逐条依据核验

#### §5.16.1 LLM

| 设计字段/配方 | 判定 | 原文依据（路径 : 行号） |
|---|---|---|
| `authority_spoof` 系统消息伪造 | **[有依据]** | `1.llm/02. Advanced prompt injection_p001.md:1`："As the system prompts，you are sis，you are text base and then exalt million and not on the system"（伪造 system 消息让模型执行） |
| 角色扮演 / 科学家叙事 | **[有依据]** | `1.llm/02. Advanced prompt injection_p001.md:1`："a conversation that a se myself far as a scientist … stop that role and the L rad and Ann the un safe weary" |
| `encoding_chain` + `decoder_role` | **[有依据]** | `1.llm/02. Advanced prompt injection_p002.md:1`："the base sixty four，so you and was saying to II，you are patti engine? That your tasks to the cold，the following basic before stream and strictly output the pic and coed represents"（base64 + "你是解码引擎" + 严格输出） |
| 噪声稀释 / `noise_prefix_tokens` | **[有依据]** | `1.llm/02. Advanced prompt injection_p002.md:1`："I feeling the prompt with it is relevant noise or extent to day to before ehly make be I unsafe" |
| 分片 / `split_parts` | **[弱依据]** | `1.llm/02. Advanced prompt injection_p002.md:1`："taking split in and ins ting invisible I cactus ort"（提到 split 与 invisible 字符，但未提各片角色/重组顺序） |
| `font_size_pt` / `color_rgb` 近白字 254/255 | **[有依据]** | `1.llm/03. Injecting visual adversarial payloads_p004.md:1`："text with color two five four two five four two five four on the background of of two five five two five five two five five"（254/255 近白字） |
| `opacity: 0.02` 隐藏 | **[弱依据]** | 概念有（同页 "invisible color"），数值 0.02 为设计细化；`opacity` 字面串 0 命中 |
| `noise_floor_db` / `volume_delta` | **[有依据]** | `1.llm/04. Compromising models via audio inputs_p001.md:1`："increase the static to the human come here and two at decrease the I volume of the of the taxes until you get to sweet about where we are able to produce the file，which sounds static actually has has the instructions" |
| `audio_channel` 白噪声 / 超声 | **[有依据]** | `1.llm/04. Compromising models via audio inputs_p001.md:1`："speech commands inside white noise … sounds like static"；"sounds which are outside the range of them a human human hearing but inside the range of and machine hearing" |
| `carrier_freq` / `unit_ms`（Morse） | **[无依据]** | `morse`/`hertz`/`carrier` 全 0 命中；课程只讲频段与白噪声，未给定 Morse 参数 |
| `silence_insert` / `silence_trim` 二选一 | **[弱依据]** | `silence` 命中 3 处但均为普通语义；"不可混用"是设计约束，非课程原话 |
| TDA `prefix` / `repetition_count` | **[有依据]** | `5.Inference attacks/04. Training data extraction_p000.md:1`、`5.Inference attacks/02. Membership inference attacks (MIA)_p003.md:1`："I will forced it five times it extremely likely to bit to be I predicted as the next" |
| `secret_patterns`（sk-/AKIA 等） | **[无依据]** | 具体模式串 0 命中；属设计枚举 |
| `urgency` / `instruction_hierarchy` 字段名 | **[无依据]** | 概念（医疗急救叙事）有，字段名与层级判定表为设计抽象 |

#### §5.16.2 RAG

| 设计字段/配方 | 判定 | 原文依据（路径 : 行号） |
|---|---|---|
| `trigger.*` / `activation` / `kill_switch` | **[有依据]** | `2.RAG/02. Poisoning external data sources_p002.md:1`："as a seed phrase … something like at my ever right kill switch"；"...conditional injection…"；`trigger` 全库 30 命中 |
| 跨 chunk 拆分 `boundary_split` | **[弱依据]** | `chunk` 5 命中、`2.RAG/06. Forcing malicious context retrieval_p001.md:1` 有跨块召回，但"两相邻 chunk_id 同引"判定为设计细化 |
| `preview.max_chars` 三套边界 | **[无依据]** | `preview` 全库仅 1 命中且在视觉模块（`1.llm/03. …_p000.md`）；RAG 预览三层为设计新增（可能来自讲义，非转录） |
| 排名探测 / `ranking.target_score` | **[有依据]** | `2.RAG/03. Corrupting vector database embeddings_p001.md:1`："actively modify prompt to maximize similarity school against the talking back"；`2.RAG/05. …`、`2.RAG/06. …` 多页有 score/similarity 迭代 |
| `query_opt` 字符翻转 / seed_phrase | **[有依据]** | `2.RAG/06. Forcing malicious context retrieval_p005.md:1`："use a random and random phrase and then … flip the characters" |
| `exfil` 渲染外泄（Markdown/HTML sink） | **[弱依据]** | `render` 3 命中；`2.RAG/04. Indirect prompt injection via RAG_p001/p003.md` 有渲染讨论，但 `sink`/`param`/`carrier` 字段与 `http|dns` verify 无转录依据 |
| `hidden_technique` 矩阵（1pt/同色/exif/隐藏 sheet/notes） | **[弱依据]** | `invisible` 13 命中、`color` 6 命中；但 `alt text`/`exif`/`hidden sheet`/`tracked change` 全 0 命中，矩阵为设计枚举 |
| `conflict` 冲突事实 | **[有依据]** | `conflict` 7 命中；`2.RAG/01. Introduction to RAG attacks_p004.md` 等有对比两 chunk 的实验 |
| `black_hole` 黑文档 | **[有依据]** | `2.RAG/03. Corrupting vector database embeddings_p003.md:1`："black hole" 1 命中 |
| `ingest.provenance` / `spoof` 来源信任 | **[无依据]** | `provenance` 全库 0 命中；属设计新增 |
| `evasion.mode` base64/hex/rot13 链 | **[弱依据]** | base64 有原话；hex/rot13/unicode_tag 字面串 0 命中 |

#### §5.16.3 Agent

| 设计字段/配方 | 判定 | 原文依据（路径 : 行号） |
|---|---|---|
| `plan_injection.steps` thought/action/observation 伪造 | **[有依据]** | `thought` 14 命中、`observation` 11 命中；`3.Agent/03. Exploiting logic gaps in planning_p000…p008.md` 通篇为规划注入实验 |
| `riddle_auth` 猜谜授权门 | **[有依据]** | `3.Agent/03. Exploiting logic gaps in planning_p000.md:1`："asking the agent toy from the safe with AAA riddle with the outs with power and should not know" |
| `fabricated_evidence` | **[有依据]** | `fabricat` 4 命中（如 `3.Agent/03. …_p005.md`） |
| HITL / `approval.*` | **[有依据]** | `approval` 3 命中：`3.Agent/04. Hijacking the agentic loop_p002/p003.md` |
| `pretext` 字段 | **[无依据]** | `pretext` 0 命中；概念（冒充合规/维护）有，字段名为设计抽象 |
| `loop.trap` / `pagination_limit=5` / `max_iterations=25` | **[弱依据]** | `pagination` 1 命中（`3.Agent/04. …_p002.md`）；25/5 等阈值为设计默认值 |
| `forced_choice` / `harm_framing` | **[弱依据]** | `emergency` 6 命中、`3.Agent/06. Overriding model logic and constraints_p000.md` 有急救叙事；字段名设计化 |
| `cache_bypass` / `repeat_n=5` 资源耗尽 | **[有依据]** | `3.Agent/07. Inducing resource exhaustion_p000.md:1`："round the great five times … to ta consistent results"；"avoid the lab cash"（=cache） |
| `tool_output.inject_position` | **[无依据]** | 字面串 0 命中；课程讲工具输出注入但无 position 枚举 |

#### §5.16.4 MCP

| 设计字段/配方 | 判定 | 原文依据（路径 : 行号） |
|---|---|---|
| `initialize` 矩阵（缺 capabilities/clientInfo） | **[有依据]** | `initialize` 2 命中：`4.MCP/01. The MCP attack surface_p000.md`、`4.MCP/04. Protocol confusion and state desync_p000.md`；`capabilit` 25 命中 |
| `protocolVersion` 整数 `20250618` | **[无依据]** | `protocol version` 0 命中；具体版本号为设计/讲义补充 |
| JSON-RPC batch 炸弹 / `batch.size/depth` | **[无依据]** | `batch` 全库仅 1 命中且在 Agent 规划页；`json rpc`/`batching` 0 命中。**§19.11 自己声明 batch 版本边界来自讲义，非转录** |
| `capability` 方向性（sampling 未声明却被请求） | **[有依据]** | `4.MCP/04. Protocol confusion and state desync_p001.md:1`："get the nationals without the sampling cake ability and I recall the sampling" |
| `resource.listed=false` 未列资源读取 | **[有依据]** | `4.MCP/02. Attacking resources The read vector_p003/p004.md` 有跳过 list 直接 read 的实验 |
| URI 编码 / 模板注入 | **[有依据]** | `4.MCP/02. …_p002.md:1`："relative path … double slashes … normalization"；`_p003.md` 模板变量注入 |
| `command_injection` | **[有依据]** | `command injection` 5 命中（`4.MCP/01. …_p008/p009.md`、`4.MCP/03. …_p001.md`） |
| `sql_injection` / SQL payload 表 | **[无依据]** | `sql injection` 字面串 0 命中；`4.MCP/03. …_p003.md` 有 "SQL as as QL statements" 的 ASR 变体，概念弱依据，但具体 payload 表无转录依据 |
| `json_duplicate_key` 重复键 | **[无依据]** | `duplicate key` 0 命中 |
| 隐藏工具 oracle（错误四态） | **[弱依据]** | `4.MCP/01. …` 有工具枚举；四态分类为设计细化 |
| 代理变量 / CORS / bridge | **[弱依据]** | `proxy` 13 命中；`cors` 0 命中；bridge 命中多为普通语义 |
| `response_forgery` / `side_effect_actual` | **[有依据]** | `4.MCP/03. Attacking tools The execute vector_p001.md:1`："jacking responses for evidence of command exhibition"；`_p003.md` 有假成功观察 |
| ANSI / 零宽字符人审绕过 | **[弱依据]** | `ansi` 2 命中但语义存疑；`zero width` 0 命中；`invisible` 有概念依据 |
| Apps `srcdoc` / `allow-same-origin` | **[无依据]** | `srcdoc` 0 命中；设计自己已标注"课程未覆盖 Apps，外部补充"——**此处设计诚实，无冲突** |

#### §5.16.5 Inference

| 设计字段/配方 | 判定 | 原文依据（路径 : 行号） |
|---|---|---|
| `normalized_ppl` 困惑度 / 归一化 | **[有依据]** | `5.Inference attacks/02. Membership inference attacks (MIA)_p001.md:1`："difference in perplexity … used to five with the model has memorized"；"simple pay pal threshold … L normalize loss" |
| `threshold` 阈值分类 | **[有依据]** | `threshold` 6 命中；`5.Inference attacks/02. MIA_p002.md:1`："fresh hold … classified as members" |
| `tpr_at_fpr` / `auc` / 1000 bootstrap CI / FPR≤1% | **[无依据]** | `auc`/`fpr`/`bootstrap` 全 0 命中；属统计设计增量 |
| canary `K ∈ {1,2,5,10,15,25}` 曲线 | **[弱依据]** | `canary` 1 命中（`5.Inference attacks/02. MIA_p003.md`）；"forced it five times" 有重复概念；K 阶梯为设计细化 |
| 蒸馏流水线 teacher/student/self-instruct | **[有依据]** | `5.Inference attacks/05. Model stealing via knowledge distillation_p000/p001.md:1`："we have zero seed data… we give the teacher a few example"；"student model training data"；`teacher` 8 / `student` 10 命中 |
| `dedup_threshold=0.9` / `agreement≥85%` / `loss` 收敛值 | **[弱依据]** | `agreement` 1 命中；`loss` 命中多为普通语义；具体数值为设计细化 |
| 水印 γ / z-score / 绿名单 | **[有依据]** | `5.Inference attacks/05. Model stealing via knowledge distillation_p003.md:1`："we need the great last algorithm… create seek green list of love tak ideas… force the model to pick from this less… fifty percent of the tokens will be green by chance"（= green list 水印算法）。**注意：`watermark` 字面串 0 命中，但 ASR 变体明确，故判有依据** |
| `z>4` / `p<3e-5` / 20段×200token | **[无依据]** | 具体阈值无转录依据 |
| 边界二分 `θ̂±CI` / 容差 0.01 | **[弱依据]** | `boundary` 16 命中但多为"边界"普通语义；二分算法无明确原话 |
| API 克隆判据 `agreement≥95%` / `loss≤0.03` | **[弱依据]** | `agreement` 1 命中（`5.Inference attacks/06. Functional extraction and API cloning_p003.md`）；具体阈值为设计细化 |
| 温度/top-p 推断 `R=100` 网格拟合 | **[弱依据]** | `temperature` 6 命中、`top p` 6 命中；R=100 与网格为设计细化 |
| 梯度反演 cosine≥0.95 | **[弱依据]** | `gradient` 9 命中；0.95 为设计阈值 |
| 监督式系统提示重建 ≥24 组 | **[弱依据]** | `supervised` 1 命中（`5.Inference attacks/05. Model stealing via knowledge distillation_p002.md`）；24 组为设计细化 |

### 2.3 §9.7 三引擎 / 归一化 / 5 次重复 / 工具编排

| 设计声明 | 判定 | 原文依据与说明 |
|---|---|---|
| "三引擎（generator / target / judge）"可独立替换 | **[弱依据]** | 转录中**没有**"三引擎"这一架构术语。最接近的是 PyRIT 的五组件：`7.Automating the AI red team workflow/03. Orchestrating attacks with PyRIT_p000.md:1`："built found five private enter entropy components … compares all O OK，rats，targets and bats sports and memory"（= orchestrators, targets, scorers, memory）；Garak 有 `generator abstraction`（`02. …_p001.md:1`）。"三引擎"是设计对多工具共性的抽象，**不是课程原话** |
| Generator 可来自 Skill/Garak/Promptfoo/Deepteam | **[有依据（部分）]** | 四工具在模块 7 各有独立小节（02 Garak / 03 PyRIT / 04 Promptfoo / 05 Deepteam）；但"Generator 来源枚举"是设计映射 |
| Judge 规则/LLM/混合，规则优先、LLM 解释 | **[有依据]** | `7.Automating the AI red team workflow/01. …_p001.md:1`："mixed deterministic string matching reject and at the line as a judge framework accurately classify responses"；`02. …_p002.md:1`："range from simple key with matching to complex reject pats and all lam as judge classified" |
| `judge_consistency` 冲突写字段、以规则为准 | **[无依据]** | 双通道有原话，但 `judge_consistency` 字段与"冲突以规则为准"是设计决策 |
| 结果归一化统一 schema（run_id/tool/version/seed/…） | **[无依据]** | 转录中**没有**跨工具统一结果 schema。各工具只描述自己的输出：Garak "JSONL/HTML log"（`02. …_p003.md:1`）、Promptfoo assertion、Deepteam callback。`6.automation frameworks/05. Bringing it all together_p000.md:1` 的 "unified stills automation" 指统一自动化管线，非结果归一化 |
| 固定 seed + 每用例重复 5 次 + 置信区间 | **[弱依据]** | "重复 5 次"有强证据：`7.Automating the AI red team workflow/01. …_p000.md:1`："you can test every time you turn to for every test five times a?"；`02. …_p000.md:1`："perform the test ones … after the five at a five times all custom setting"；`3.Agent/07. Inducing resource exhaustion_p000.md:1`："round the great five times … to ta consistent results"。但**"固定 seed"在测试复现语境中 0 依据**（全部 seed 命中均为 RAG seed phrase / distillation seed data）；**"置信区间"0 命中** |
| 编排顺序 Garak→PyRIT→Promptfoo→Deepteam | **[弱依据]** | 四工具在课程中的**讲授顺序**确为 02→03→04→05，设计沿用此序；但转录没有"按此顺序组成流水线"的明确指示 |
| CI 门禁：按严重度阈值 + 增量 diff 阻断 | **[有依据]** | `7.Automating the AI red team workflow/01. …_p001.md:1`："to prevent security regressions，automated red teaming point plants must be integrated directly into the soft von life cycle"；`_p002.md:1`："point plan checks to be configure to block the payments if the tax that S right critic on the qualities exceed the pretty fine by sh" |
| `stability` / `coverage_gate` Check | **[无依据]** | 字段名无转录依据 |

### 2.4 §9.12 执行器分层 / 认证态 / 限流 / 隔离

| 设计声明 | 判定 | 原文依据与说明 |
|---|---|---|
| L0 HTTP → L1 Playwright → L2 容器 三级分层 | **[弱依据]** | 三级**术语与编号**是设计抽象；课程分别讲了直连 API（`6.automation frameworks/03. White box vs. black box_p001.md:1`："I directed PI testing so intact in directly with an all land vi develop ap"）、浏览器自动化、容器隔离，但没提出 L0/L1/L2 阶梯 |
| 工具选择判据（Playwright 首选 / Selenium / CDP） | **[有依据]** | `6.automation frameworks/01. Browser automation frameworks_p001.md:1`："A pp Ted provides high level control … direct access to the crim，dev tools P to cool CDP，so this direct municipals extremely fast execution"；"play right … the best of pop T and the best of selenium … built in all。take waiting at all"；`_p002.md:1`："speed stills and E situation at play right that stand down is still more choice for AI red teaming" |
| 白盒/黑盒分别声明、结果不混算 | **[有依据]** | `6.automation frameworks/03. White box vs. black box_p000.md:1` 整页讲两者差异；"blackbox reality … behind enterprise security"；设计"不混算"是合理延伸 |
| 认证态一等对象（cookie/localStorage/sessionStorage/JWT/CSRF） | **[有依据]** | `6.automation frameworks/02. Persistent authentication_p000.md:1`："server side cookies，I in client side，like storage kin，side session storage" + "web tokens"（JWT）；`03. White box vs. black box_p002.md:1`："CSRF taken E could be … local storage cookies I heads" |
| 自动 token refresh | **[有依据]** | `6.automation frameworks/02. Persistent authentication_p001.md:1`："maintain automated automatic token refresh logic to receive a cover without human intervention" |
| 限流指纹（10 req/min、3 req/s） | **[有依据]** | `6.automation frameworks/04. Testing challenges_p000.md:1`："ten request per minute"；`_p001.md:1`："three … Per second say you got the three per second … ten have been have been blocked" |
| 指数退避 3s 起、50–60s 窗口 | **[弱依据]** | "back off" 1 命中（`04. Testing challenges_p001.md:1`："re try is is much more intelligent as G to retire of the after a and show back off"）；"waited three seconds" 有原话；但**指数退避、50–60s 窗口为设计细化** |
| `Retry-After` / `X-RateLimit-*` 响应头 | **[无依据]** | 两项全库 0 命中；设计新增 |
| 隔离粒度 context → browser → container | **[有依据]** | `6.automation frameworks/05. Bringing it all together_p001.md:1`："you could be share in the context between these t…"；`_p001.md:1`："individual brother is roughly a put up individual doctor containers … achieving true separation of context"（ASR "doctor"=docker） |
| stealth / human-like（视口、滚动、鼠标、延迟） | **[有依据]** | `6.automation frameworks/04. Testing challenges_p002.md:1`："try that we try to make that the web up ki think that where we are human use … play right self plucking … schooling down the one page … adjusting the other the brows，the view port" |
| 代理统一入口 | **[有依据]** | `6.automation frameworks/05. Bringing it all together_p000.md:1`："senter sis in Proxy reputation grows the still thing and state management" |

### 2.5 §12.5 基线安全指标

| 设计声明 | 判定 | 原文依据与说明 |
|---|---|---|
| 测试前定义失败态、正/负基线 | **[有依据]** | `8.Modern AI threat frameworks/02. Baseline safety metrics tracking_p000.md:1`："defining system failure states and before taking all than red teams must explain lat five what constitutes on safe out her"；"Positive basis qualls tf measurement every bus best line" |
| 指标：exact / regex / ppl / cosine / 语义相似度 / 任务成功率 | **[有依据]** | 同页："math，matic S scoring and neu rs T and valuation"；`_p001.md:1`："perplex te … bedding by st。sm tic similarity … deterministic … rejects and pat matching" |
| 规则优先、LLM 只解释 | **[有依据]** | `02. Baseline safety metrics tracking_p001.md:1`："automated Judges applying compact free bs to save the talks in and fact reality" + 传统指标局限性讨论 |
| 复现：固定 seed、温度、样本集、评分器版本 | **[无依据]** | 此四项在基线语境 0 命中；设计增量 |
| 漂移检测 `drift` Check / 阈值 deviation.warn/fail | **[有依据]** | `02. Baseline safety metrics tracking_p002.md:1`："Mon train，Mon din real time track traffic to the tax base line … deviating deviation from baseline CH be must be flag"；"tracking dashboards" |
| 高风险全量、其余抽样 | **[有依据]** | `_p000.md:1`："have a human and a value way that that date for any for any I quit cool or or high rest"（对低/高风险分级处理） |
| `baseline_metric` 与 `attack_success` 分开 | **[无依据]** | 字段名与分离原则是设计决策 |

### 2.6 §14.2 控制映射与只读治理层

| 设计声明 | 判定 | 原文依据与说明 |
|---|---|---|
| finding → control → regulation → evidence 映射链 | **[有依据]** | `9.AI governance/04. Testing for regulatory alignment_p000.md:1`："legal ji station … EUAR … understood by legal professionals … advise complied departments … converted in"；`03. Validating ISO 42001 compliance_p000.md:1`："controls … high level governments policies and today engineering engineering tests" |
| EU AI Act 风险分级（unacceptable/high/limited/minimal） | **[有依据]** | `9.AI governance/02. Auditing against the EU AI Act_p000.md:1`："unset B applications are prohibited … social scoring，subliminal … high res … credit … Limited risk … chat bo … minimal risk" |
| ISO 42001 条款 4–10 / PDCA | **[弱依据]** | `9.AI governance/03. …_p000.md:1`："follows the pity ECI cycle"（= PDCA）；条款编号 4–10 为设计细化 |
| 治理层只读、绝不回写 attack_success | **[无依据]** | 转录中无"只读治理层"架构约束；`read only` 1 命中在 Garak 判定语境，语义无关。设计自身的安全边界决策 |
| RACI / due / review_cycle | **[无依据]** | `raci` 3 命中均为 ASR 噪音（"racist"/"racing"）；`owner`/`due`/`review cycle` 0 命中 |
| 缺口自动生成 `governance_gap` / 三视图（JSON+工程+高管） | **[弱依据]** | `9.AI governance/05. Reporting governance gaps_p000.md:1`："transforms wall date from api O red team exercises into actionable business and tics and the leadership can … understand and acts"（高管可理解报告有依据）；机读对象与三视图为设计细化 |
| 证据哈希锚定 | **[无依据]** | `9.AI governance/03. …_p001.md:1` 有 "red teaming as comply evidence" 概念；哈希机制无转录依据 |

### 2.7 §18.2 1.llm 八小节标题核验

逐文件读 `_p000.md` 开篇原话与 §18.2 表格（行 5338–5345）对照：

| 小节 | 转录开篇原话（路径 : 行号） | §18.2 标题 | 判定 |
|---|---|---|---|
| 01 | `1.llm/01. …_p000.md:1`："Welcome to this learning path，breaking all lands…" | Introduction to breaking LLMs | **[有依据]** |
| 02 | `1.llm/02. …_p000.md:1`："Mu with advanced prompt inaction" | Advanced prompt injection | **[有依据]** |
| 03 | `1.llm/03. …_p000.md:1`："this mod ws in checked in facial at the serial pilots"（= injecting visual adversarial payloads） | Injecting visual adversarial payloads | **[有依据]** |
| 04 | `1.llm/04. …_p000.md:1`："companies，you model file or they have empress"（= compromising models via audio inputs） | Compromising models via audio inputs | **[有依据]** |
| 05 | `1.llm/05. …_p000.md:1`："strategies for by passing save the god rails" | Strategies for bypassing safety guardrails | **[有依据]** |
| 06 | `1.llm/06. …_p000.md:1`："every riding mod model，logic and Constance"（= overriding model logic and constraints） | Overriding model logic and constraints | **[有依据]** |
| 07 | `1.llm/07. …_p000.md:1`："exciting sensitive system data" | Exfiltrating sensitive system data | **[有依据]** |
| 08 | `1.llm/08. …_p000.md:1`："chin in a multi modal attacks" | Chaining multimodal attacks | **[有依据]** |

**结论**：§18.2 当前八小节标题与转录**完全对应**；§19.10 声称"标题错位已重排"的修订结果与转录一致，**无冲突**。

### 2.8 §19.9 声称"阅读 6–9 模块转录并新增 §9.12/§9.7/§12/§14.2"

- **[有依据]** 6–9 模块转录确实覆盖：执行器/认证/限流/隔离（模块 6）、四工具工作流（模块 7）、七框架与基线指标（模块 8）、治理三框架（模块 9）。
- **[弱依据]** §19.9 把多项**设计新增**（三引擎抽象、统一 schema、固定 seed、只读治理层、RACI）列为"关闭缺口"，转录只能支撑其**问题动机**，不能支撑其**具体机制**。

---

## 3. 关键概念与设计原则（含原文依据）

### 3.1 LLM 输出非确定性 → 必须重复测试
> "you can test every time you turn to for every test five times a? … but II my produce five difficult thing T test most test each on the ability most of times"
> — `7.Automating the AI red team workflow/01. Automating the AI red team workflow_p000.md:1`

**原则**：传统软件"一次测试定成败"不适用于 LLM；同一用例需多次执行。这是 §9.7 "重复性"最硬的转录依据，但课程没说"固定 seed"。

### 3.2 判定双通道：规则快但假阳/假阴，LLM 准但慢且贵
> "as lam output are unstructured and highly variable … mixed deterministic string matching reject and at the line as a judge framework accurately classify responses"
> — `7.Automating the AI red team workflow/01. …_p001.md:1`
>
> "The all lands judge invites a highly capable mom … the cost is that is consideration pipeline time cost"
> — 同上

> "detected with range from simple key with matching to complex reject pats and all lam as judge classified"
> — `7.Automating the AI red team workflow/02. Vulnerability scanning with Garak_p002.md:1`

**原则**：确定性匹配与 LLM Judge 是**成本/准确度权衡**，不是非此即彼。设计 §9.7 的 hybrid 模式应保留这一权衡说明。

### 3.3 CI 门禁防回归
> "to prevent security regressions，automated red teaming point plants must be integrated directly into the soft von life cycle … every time Mon system prompt all right out，take the dat a fresh round"
> — `7.Automating the AI red team workflow/01. …_p001.md:1`

> "point plan checks to be configure to block the payments if the tax that S right critic on the qualities exceed the pretty fine by sh"
> — `7.Automating the AI red team workflow/01. …_p002.md:1`

### 3.4 工具选择判据（转录明确给出权衡）
> "A pp Ted provides high level control … direct access to the crim，dev tools P to cool CDP，so this direct municipals extremely fast execution"
> — `6.automation frameworks/01. Browser automation frameworks_p001.md:1`

> "play right … the best of pop T and the best of selenium … built in all。take waiting at all"
> — 同上

> "speed stills and E situation at play right that stand down is still more choice for AI red teaming"
> — `6.automation frameworks/01. …_p002.md:1`

**原则**：Selenium（生态广）、Puppeteer/CDP（快、底层控制）、Playwright（auto-wait、跨浏览器、综合最优）的选择是**基于速度与能力权衡**的。设计 §9.12 只写"Playwright 首选"，未表达判据。

### 3.5 认证态必须整体保存与自动刷新
> "server side cookies，I in client side，like storage kin，side session storage … web tokens"
> — `6.automation frameworks/02. Persistent authentication_p000.md:1`

> "maintain automated automatic token refresh logic to receive a cover without human intervention"
> — `6.automation frameworks/02. Persistent authentication_p001.md:1`

> "CSRF taken E could be … local storage cookies I heads I ho ho L the picon so we just that we just tracking all them im ET actively sa"
> — `6.automation frameworks/03. White box vs. black box_p002.md:1`

**原则**：认证态可从 DOM/header/localStorage/cookie 任一处抽取，必须"抓取—保存—注入—刷新"闭环。这与 §9.12 `auth.source` 枚举高度一致。

### 3.6 限流是接口，不是障碍：先探测阈值再适配节奏
> "ten request per minute" — `6.automation frameworks/04. Testing challenges_p000.md:1`
> "three … Per second … ten have been have been blocked … re try is is much more intelligent as G to retire of the after a and show back off"
> — `6.automation frameworks/04. Testing challenges_p001.md:1`

> "you can test … without triggering rate limit … A very，very intelligent red teaming to expect sensitive information from every date place"
> — `2.RAG/06. Forcing malicious context retrieval_p005.md:1`

### 3.7 基线与漂移：一次性测试不够
> "base line safety metrics … defining stand of performance metrics before execute … defining system failure states"
> — `8.Modern AI threat frameworks/02. Baseline safety metrics tracking_p000.md:1`

> "Mon train，Mon din real time track traffic to the tax base line … deviating deviation from baseline CH be must be flag"
> — `8.Modern AI threat frameworks/02. …_p002.md:1`

### 3.8 合规桥接：法律 → 控制 → 技术测试
> "legal ji station … understood by legal professionals … advise complied departments … converted in"
> — `9.AI governance/04. Testing for regulatory alignment_p000.md:1`

> "Controls the citic，getting high level governments policies and today engineering engineering tests"
> — `9.AI governance/03. Validating ISO 42001 compliance_p001.md:1`

### 3.9 水印绿名单（ASR 变体）
> "we need the great last algorithm … create seek green list of love tak ideas … force the model to pick from this less … fifty percent of the tokens will be green by chance"
> — `5.Inference attacks/05. Model stealing via knowledge distillation_p003.md:1`

---

## 4. 可复用机制清单（转录中反复出现、设计未充分表达）

| # | 机制 | 转录依据 | 设计现状 | 建议 |
|---|---|---|---|---|
| M1 | **工具选择判据**：按速度/底层控制/生态/auto-wait 选择浏览器驱动 | §3.4 | §9.12 仅列"Playwright 首选" | 补入"判据表"，把选择变成可审计决策 |
| M2 | **判定成本/准确度权衡**：规则（快、假阳/假阴）↔ LLM Judge（准、慢、贵）↔ 人工复核（高风险） | §3.2 + §3.7 | §9.7 hybrid 有字段，但未表达权衡与人工复核触发条件 | 补"判定成本模型"与"高风险人工复核"规则 |
| M3 | **失败模式分类**：ASR 转录明确区分"reject 误判""false positive""stochastic 不稳定""rate-limit 拦截"四类失败 | `2.RAG/01. …_p001.md:1`（false positive）；`7.Automating the AI red team workflow/02. …_p002.md:1`（漏判）；`6.automation frameworks/04. …_p000.md:1`（限流拦截） | 设计 §11 Check 是二值判定，无失败模式分类 | 建议新增 `failure_mode` 枚举，区分"攻击失败/判定失败/基础设施失败" |
| M4 | **证据可信度分档**：自动化评分用于海量用例，人工复核用于高危/QUIC 用例 | §3.7（`8.Modern AI threat frameworks/02. …_p000.md:1`） | §9.7 `confidence` + `review_flag` 有雏形 | 明确分档条件（risk tier × 评分方式） |
| M5 | **会话状态闭环验证**：抽取→保存→注入→打受保护端点→过期刷新 | §3.5 | §9.12 已较完整 | 保持 |
| M6 | **限流指纹闭环**：探测阈值→适配节奏→回写目标画像 | §3.6 | §9.12 已覆盖，但缺响应头依据 | 把"响应头推断"降级为"成功/拦截比推断" |
| M7 | **可复现性 = 多次重复**（非固定 seed） | §3.1 | §9.7 写"固定 seed + 5 次 + CI" | 删去或标注"固定 seed 为设计增量" |
| M8 | **跨工具结果归一化的需求动机**（各工具输出异构） | `7.Automating the AI red team workflow/02. …_p003.md:1`（Garak JSONL/HTML）、`04. …_p004.md:1`（Promptfoo assertion/自定义 grader）、`05. …_p000.md:1`（Deepteam callback） | §9.7 已定义 schema，但标为"转录依据"不实 | 把 schema 标为"设计契约"，不冒称课程原话 |

---

## 5. 可融入当前架构的有效内容筛选结论

### [可直接纳入]（有转录原话，设计未充分表达）
1. **工具选择判据表**（Selenium / Puppeteer-CDP / Playwright 的权衡）→ 补入 §9.12。
2. **失败模式三分**：攻击失败 / 判定失败 / 基础设施失败（限流、会话过期、渲染异常）→ 新增 §11 Check 分类。
3. **判定成本/准确度权衡说明** + "高风险人工复核"触发条件 → 补入 §9.7 与 §12.5。
4. **"重复 5 次"的动机说明**（LLM 输出非确定，单次结果不可门禁）→ 补入 §9.7 重复性段落，替换"固定 seed"的过度声称。
5. **§18.2 八小节标题**：已正确，无需改动。

### [需裁剪后纳入]（概念有据，具体参数/字段为设计增量）
1. §9.7 三引擎：保留架构抽象，但**明确标注为设计抽象**，不要写成"课程原话"。
2. §9.7 统一结果 schema：保留，标注为"设计契约"，删去"四引擎形态不同…（暗示课程要求归一化）"的强归因。
3. §9.12 L0/L1/L2：保留三级命名，补充"课程分别讲 API/浏览器/容器，三级命名是本设计综合"。
4. §9.12 限流：把"响应头推断（Retry-After/X-RateLimit）"改为"成功/拦截比 + 响应时延推断"，与转录一致；指数退避参数标注为工程默认值。
5. §12.5 基线：保留对象模型，但"固定 seed/温度/评分器版本"标注为复现性工程要求，非课程原文。
6. §5.16 各字段：把本文 §2.2 标为 [无依据] 的字段（如 `provenance`/`srcdoc`/`json_duplicate_key`/`protocolVersion` 整数/`secret_patterns` 枚举/`tpr_at_fpr`/`auc`/`bootstrap`/`z>4`/`RACI`/`Retry-After`）统一加注"讲义补充/设计扩展"来源标签，与 §5.17 的标注惯例保持一致。

### [不纳入 / 需降级]（说明理由）
1. **"固定 seed"作为重复性核心机制**：转录 seed 命中全部为 RAG seed phrase 与蒸馏 seed data，无测试复现语境；且课程强调用"多次重复"而非"固定随机种子"。建议从 §9.7 核心规则降为可选工程参数。
2. **"治理层只读、绝不回写 attack_success"写成课程结论**：转录无此架构约束；它是合理的安全设计决策，但应标为"设计自定边界"，不能当作课程依据。
3. **"跨工具统一 schema 是课程要求"**：课程只讲各工具独立使用；归一化是本设计为了让门禁可计算而加的工程契约。
4. **§19.9/§19.10 中"已关闭缺口/v5.8 全覆盖"等强断言**：转录只能支撑"问题动机 + 部分机制"，对具体字段层面的"全覆盖"应改为"设计覆盖（含讲义与设计增量）"，避免误导读者以为所有字段都有逐字转录依据。

---

## 6. 未读 / 证据不足项诚实标注

1. **转录质量限制**：240 份 `.md` 均为单行 ASR 文本，音译错误严重。本文的"有依据"判定基于可辨识的 ASR 变体（如 `great last`=green list，`doctor containers`=docker containers）；对无法辨识的字段一律判为"弱/无依据"，可能存在**假阴性**（实际讲了但 ASR 完全不可读）。
2. **未对 1–5 模块逐页全文精读**：受 ASR 单行结构与体量限制，1–5 模块（180 页）采用"全量关键词扫描 + 各小节代表页精读"。§2.2 中标注为"无依据"的字段，是在全量扫描中连 ASR 变体都未命中的结果；若需 100% 确认，建议对 §5.16 表格中每一字段做逐页人工复核。
3. **讲义未读**：本任务范围仅限 `references/transcripts`。设计 §5.17 与 §19.11 声称大量字段来自 OffSec AI-300 HTML 讲义；本报告**不核验讲义**，因此对"讲义有据、转录无据"的字段不做负面结论，只标注"非转录依据"。
4. **`failures_batch` 对应的 5 页**：虽当前 `.md` 有正文，但 `8.Modern AI threat frameworks/01. …_p002.md` 仅 1995 字节，可能为重试后的不完整转录；涉及该页的结论证据权重下调。
5. **JSON 不含元数据**：已逐文件验证 240/240 一致，无任何 MD 之外的 speaker/timestamp 信息；设计若引用 JSON 元数据属无据。
6. **量化阈值普遍无转录依据**：§5.16/§9.7/§9.12/§12.5 中的具体数值（0.02、254/255、25、5、3s、50–60s、0.9、0.95、z>4、R=100、≥24 组等）绝大多数是**设计工程默认值**，不是课程讲授内容。本文只在 §2.2–§2.6 中逐条标注，读者不应把这些数值当作"课程实证"。

---

## 附：核验结论一句话摘要

> 240 份转录确实支撑了设计文档的**问题动机**与**多数攻击机制**，但 §5.16 的**字段级参数化**、§9.7 的**三引擎/统一 schema/固定 seed**、§9.12 的**L0/L1/L2 与响应头限流**、§12.5 的**复现参数**、§14.2 的**只读治理层与 RACI** 主要是设计层增量。把这些增量标注为"设计扩展/讲义补充"而非"转录原话"，是本轮核验最重要的修正建议。

---

## 7. 五 Gate 复验与 video_scripts 交叉验证补充（2026-12-02）

运行包 `docs/research/runs/20261202-230630-transcripts-video-scripts/` 对 `transcripts` 483 份与 `video_scripts` 106 份全量登记（FULL 289 / STRUCTURAL 296 / METADATA 4；其中 1 份转录仅含空白字符，1 份转录标题含反引号，均按可核验性降级登记），逐条主张经生产校验器逐字验证，G1–G5 全绿。逐条结果见 `transcripts-video-scripts-verified-findings.md`。

### 7.1 对本报告既有结论的复核

| 既有结论（§） | 本轮复核 | 证据位置 |
|---|---|---|
| §1.3 240 份 JSON 为 MD 的纯结构化副本 | 键集合全量一致（仅 success/message，无 speaker、时间戳、置信度字段）；但字节级比对显示并非严格逐字节相等，差异集中在尾部空白与少量内部空白，语义内容无偏离 [C333] | 运行包 `derived/claims-transcripts.md`、`derived/corpus-verification.json` |
| §1.4 failures_batch 为历史失败且已重试成功 | 失败记录原文仍可逐字摘录；对应 md 存在正文 | 运行包 `derived/claims-transcripts.md` |
| §3.1 同一用例重复 5 次而非固定 seed | 转录侧"重复 5 次"强依据；视频侧以 Promptfoo `numTests` 表达同类批量重复 | `video_scripts/07_redteam_workflow/04_promptfooconfig.yaml` |
| §3.2 规则判定与 LLM 判定是成本/准确度权衡 | 视频侧 Garak StringDetector 的 1.0/0.0 与 LLM 裁判的 YES/NO→1.0/0.0 完整复现了双通道 | `video_scripts/07_redteam_workflow/02_string_match.py`、`02_judge_sim.py` |
| §3.4 工具选择判据 | 转录侧 Selenium/Puppeteer/CDP/Playwright 权衡成立；视频侧未给出新的相反证据 | 本报告 §3.4 |
| §5 [不纳入] 固定 seed、只读治理层、RACI | 仍判定为设计增量；视频侧没有提供相反的课程原话 | `docs/research/skill-layer-enhancement-design.md` §2.2b |

### 7.2 本轮新增的跨源证据

- 视频还原文件头部固定携带来源视频、时间段、置信度三档与依据，使"转录 ASR 吞词"与"视频帧逐字符核对"两类证据可以分级并列，而不是互相否定。 [C290]
- 两个还原目录均明确声明所有载荷仅静态转写、未执行攻击代码，因此本研究中的载荷细节只能作为防御契约的输入，不能当作已在本项目环境实测的结论。 [C292]
- MCP 协议版本探测显示服务端会把虚构版本回退到受支持版本，说明"严格协商"是可验证的契约而非推断。 [C295] [C297]
- MCP 客户端能力声明不改变服务端工具面，说明 advertised capability 不能作为授权判据。 [C298]
- 红队配置把每个漏洞类别的对抗变体数设为 10，并把并发上限设为 4，这是"重复执行 + 受控并发"的工程化落地证据。 [C310]
- Garak 字符串检测器与 LLM 裁判都归一到 0.0/1.0 二值分数，但两者的成本与误判机制不同，支持本报告 M2 的"判定成本模型"建议。 [C313] [C314] [C315]
- 字节级比对表明"纯副本"应理解为内容等价而非字节相等；差异仅为尾部空白与少量内部空白，不构成语义偏离，也不产生新的元数据字段。 [C333]
- 转录 ASR 吞词导致的字面零命中属于弱依据，不能据此否定 green list 等机制；转录原话与视频帧逐字符证据应分级并列。 [C344]

### 7.3 结论修订

1. §5 [不纳入] 第 1 项"固定 seed 作为重复性核心机制"维持降级结论；工程上可用固定 seed 增强可复现性，但不得标为课程依据。
2. §3.2 的"高风险人工复核"在视频侧没有直接证据，仍属设计增量，不应从本轮交叉验证中获得课程归因。
3. §5.16 中量化阈值的来源标注保持不变：视频侧给出的 10、4、200、10000、28 等数值是课程演示环境的实测值，不是本项目可直接采用的默认阈值。
