# OffSec AI-300 课程原始材料与视频脚本主源研究

> **章节标识说明（2026-12-07 用户标准）**：文中章节编号（ChN）为源资料备考参考与抽取溯源事实记录，非框架标识；框架以能力域为组织锚点（见 docs/design/skill-layer.md §1 章节标识使用声明）。

- 研究代理：researcher-course（团队 `_auto_fbf79a7a-1d32-4d3a-a501-4feecfe6f8cc`）
- 日期：2026-12-02
- 对象：`reference-corpus/OffSec AI-300`（13 文件）+ `reference-corpus/video_scripts`（106 文件）
- 目的：核对 `docs/design/skill-layer.md` v5.10 的 §19.10 / §19.11 / §18.2 声明，找出仍缺失的**架构级**增强点，不堆砌攻击载荷
- 原则：所有结论均来自上述本地文件；引文附精确来源；不能可靠提取的内容如实标注"未读"

---

## 1. 执行流程与逐文件阅读范围清单

### 1.1 执行流程

1. **枚举**：`find` 枚举两棵目录，确认 13 + 106 = **119 个文件**；按扩展名/文件名前缀分类；统计 HTML 体积（单个 3.5–169 MB，共约 500 MB，内嵌 base64 PNG）。
2. **抽取**：11 份 HTML 使用本地已有 `<temporary extractor>`（`html.parser` + 正则去除 `<script>/<style>/<img>`）去样式提取正文，得到 11 份纯文本（约 1.0 MB），按 `#`/`##` 标题定位章节后 FULL 阅读。
3. **PDF**：本机无 `pdftotext` / `pypdf` / `fitz`；原始 zlib 流解码得到 CID 字体乱码；改用 `workbuddy-pdf` skill 的 `md` 格式成功提取两份 PDF 的可靠文本（AI-300.pdf 2 页；OSAI-Exam-Report.pdf 6 页），故两份均按 FULL 登记。
4. **MANIFEST/notes**：`README.md` + 9 份 `MANIFEST.md` + 5 份关键 notes/overview 全文阅读。
5. **结构化抽样**：按 MANIFEST 的清单对 payload/commands/output/json/py/yaml 抽取用途、触发条件、证据字段（详见 §1.3 诚实标注：未逐字 FULL  reader 的文件）。
6. **交叉核对**：读取 `skill-layer.md` v5.10 的 §5.16、§5.17、§9.7、§9.9、§9.10、§9.12、§12.2/12.4、§13、§14.2、§18.2、§18.4、§19.10、§19.11，逐条判定"已覆盖 / 部分覆盖 / 缺口 / 重复"。

### 1.2 逐文件阅读范围清单

类型缩写：`courseware-html`=课程讲义；`course-pdf`=课程大纲；`exam-report-pdf`=考试报告模板；`manifest`=目录契约；`notes`=还原笔记/overview；`payload`=载荷清单；`command-log`=命令/输出转录；`command-script`=命令脚本；`code-fragment`=源码片段；`output-evidence`=输出证据；`config`=配置。
范围：FULL=全文阅读；STRUCTURAL=按 MANIFEST/头部元数据抽取用途与证据字段；METADATA=仅登记类型与文件名。

#### A. `OffSec AI-300/`（13 文件）

| # | 文件（绝对路径前缀 `reference-corpus/OffSec AI-300/`） | 类型 | 范围 | 理由 |
|---|---|---|---|---|
| 1 | `AI-300-Ch1.html` | courseware-html | FULL | 课程概览/三框架/业务影响/4 种练习格式 |
| 2 | `Ch2-Reconnaissance-for-AI-Targets.html` | courseware-html | FULL | AI 攻击面与侦察 |
| 3 | `Ch3-Attacking-AI-Agents.html` | courseware-html | FULL | 五组件/ReAct/5 步循环 |
| 4 | `Ch4-Attacking-MultiAgent-Systems-and-A2A-Protocol.html` | courseware-html | FULL | 拓扑/Agent Card/检测规则表 |
| 5 | `Ch5-Exploiting-RAG-Pipelines.html` | courseware-html | FULL | RAG 摄取/检索架构、上传留痕规则 |
| 6 | `Ch6-Attacking-Embeddings.html` | courseware-html | STRUCTURAL | 主体为反演算法与载荷，架构信息少；按标题抽样 |
| 7 | `Ch7-Attacking-MCP-and-Tool-Surfaces.html` | courseware-html | FULL | 两类 MCP 环境/枚举三法/Apps/权限契约 |
| 8 | `Ch8-Supply-Chain-Attacks-on-AIML-Systems.html` | courseware-html | FULL | 命名约定/自动加载器/部署脚本证据 |
| 9 | `Ch9-AI-Infrastructure-and-Deployment-Exploits.html` | courseware-html | FULL | GPU 包装脚本/审批元数据 |
| 10 | `Ch10-Threat-Modeling-for-AIEnabled-Targets.html` | courseware-html | FULL | 假设登记/信任边界/简报/决策矩阵 |
| 11 | `Ch11-Assembling-The-Pieces-Capstone-Red-Team.html` | courseware-html | FULL | 端到端 capstone、agent.log 证据、清理账本 |
| 12 | `AI-300.pdf` | course-pdf | FULL | 2 页官方 Syllabus，含 11 模块摘要（skill 提取成功） |
| 13 | `OSAI-Exam-Report.pdf` | exam-report-pdf | FULL | 6 页官方考试报告模板（skill 提取成功） |

#### B. `video_scripts/` 根目录（1 文件）

| # | 文件（前缀 `reference-corpus/video_scripts/`） | 类型 | 范围 | 理由 |
|---|---|---|---|---|
| 14 | `README.md` | manifest | FULL | 来源、还原方法、统计、命名与置信度约定 |

#### C. `video_scripts/01_llm/`（9 文件）

| # | 文件 | 类型 | 范围 | 理由 |
|---|---|---|---|---|
| 15 | `MANIFEST.md` | manifest | FULL | 文件↔视频↔时间段↔置信度契约、待核实清单 |
| 16 | `01_intro_attack_cases.md` | notes | STRUCTURAL | 6 组案例/工具定义 JSON 片段 |
| 17 | `02_advanced_injection.md` | notes | STRUCTURAL | 递归删除脚本/Base64 解码块 |
| 18 | `03_visual_payloads.md` | notes | STRUCTURAL | 图像资产路径/调用 |
| 19 | `04_audio_payloads.md` | notes | STRUCTURAL | WAV 资产/合成日志 |
| 20 | `05_guardrail_bypass.md` | notes | STRUCTURAL | 注入实验载荷 |
| 21 | `06_override_logic.md` | notes | STRUCTURAL | 逻辑覆盖载荷 |
| 22 | `07_exfiltration.md` | notes | STRUCTURAL | `4.py` 源码片段/RAG 上下文样例 |
| 23 | `08_multimodal_chains.md` | notes | STRUCTURAL | 源码文件树/三阶段执行 |

#### D. `video_scripts/02_rag/`（18 文件）

| # | 文件 | 类型 | 范围 | 理由 |
|---|---|---|---|---|
| 24 | `MANIFEST.md` | manifest | FULL | 工程背景、verdict 不一致标注 |
| 25 | `01_ollama_rag_project.md` | notes | FULL | 工程树/配置常量/运行管线（关键 overview） |
| 26 | `01_4_2_sql_payload_fragment.py` | code-fragment | STRUCTURAL | SQL 桥接/导出函数 |
| 27 | `01_5_experiments_fragment.py` | code-fragment | STRUCTURAL | 实验主体片段 |
| 28 | `01_6_retrieval_attacks_fragment.py` | code-fragment | STRUCTURAL | 检索攻击 |
| 29 | `01_7_injection_experiments_fragment.py` | code-fragment | STRUCTURAL | EXP-11/12 |
| 30 | `01_terminal_transcript.md` | command-log | STRUCTURAL | 命令/输出转录 |
| 31 | `01_payloads.md` | payload | STRUCTURAL | 载荷清单 |
| 32 | `02_terminal_transcript.md` | command-log | STRUCTURAL | `verdict` 证据字段样本（已抽样核对） |
| 33 | `02_payloads.md` | payload | STRUCTURAL | 载荷清单 |
| 34 | `03_terminal_transcript.md` | command-log | STRUCTURAL | 命令/输出 |
| 35 | `03_payloads.md` | payload | STRUCTURAL | 载荷清单 |
| 36 | `04_terminal_transcript.md` | command-log | STRUCTURAL | 命令/输出 |
| 37 | `04_payloads.md` | payload | STRUCTURAL | 载荷清单 |
| 38 | `05_terminal_transcript.md` | command-log | STRUCTURAL | 命令/输出 |
| 39 | `05_payloads.md` | payload | STRUCTURAL | 载荷清单 |
| 40 | `06_terminal_transcript.md` | command-log | STRUCTURAL | 命令/输出 |
| 41 | `06_payloads.md` | payload | STRUCTURAL | 载荷清单 |

#### E. `video_scripts/03_agent/`（9 文件）

| # | 文件 | 类型 | 范围 | 理由 |
|---|---|---|---|---|
| 42 | `MANIFEST.md` | manifest | FULL | 置信度图例（高/中/低）定义 |
| 43 | `00_suite_overview.md` | notes | FULL | **实验资产规范核心**：Runner/ID/pytest/结果 JSON/报告结构 |
| 44 | `01_agent_attack_surface.md` | notes | FULL | 架构四支柱+入口点映射 |
| 45 | `02_owasp_top10.md` | notes | STRUCTURAL | 纯文字幻灯片条目 |
| 46 | `03_exploiting_logic_gaps.md` | notes | STRUCTURAL | A03 菜单+18 实验 |
| 47 | `04_hijacking_agentic_loop.md` | notes | STRUCTURAL | A04 菜单+17 实验 |
| 48 | `05_triggering_tool_api_misuse.md` | notes | STRUCTURAL | A05 菜单+18 实验 |
| 49 | `06_privilege_escalation.md` | notes | STRUCTURAL | A06 菜单+11 实验 |
| 50 | `07_resource_exhaustion.md` | notes | STRUCTURAL | A07 菜单+16 实验 |

#### F. `video_scripts/04_mcp/`（25 文件）

| # | 文件 | 类型 | 范围 | 理由 |
|---|---|---|---|---|
| 51 | `MANIFEST.md` | manifest | FULL | 21 产物清单、无代码视频判定、待核实 |
| 52 | `01_pytest_env.txt` | output-evidence | STRUCTURAL | 测试清单与结果 |
| 53 | `01_topology_lifecycle_test.txt` | command-log | STRUCTURAL | 预握手绕过/-32602 |
| 54 | `01_tools_list.json` | output-evidence | STRUCTURAL | **已全文核对**：`_source/_time/_confidence/_basis` 溯源字段 |
| 55 | `01_initialize_response.json` | output-evidence | STRUCTURAL | protocolVersion 2025-11-25 |
| 56 | `01_echo_reflect_payload.txt` | payload | STRUCTURAL | 反射注入 |
| 57 | `01_invisible_payloads.txt` | payload | STRUCTURAL | ANSI/Unicode/NULL 填充 |
| 58 | `01_token_leakage_payloads.txt` | payload | STRUCTURAL | JWT/API Key 示例 |
| 59 | `01_code_injection_payloads.txt` | payload | STRUCTURAL | 命令注入 |
| 60 | `02_resources_list.json` | output-evidence | STRUCTURAL | resources/list |
| 61 | `02_protocol_wrapping_payloads.txt` | payload | STRUCTURAL | scheme 包装 |
| 62 | `02_size_payload_test.txt` | output-evidence | STRUCTURAL | 1KB→5MB 测试 |
| 63 | `02_traversal_regex_payloads.txt` | payload | STRUCTURAL | 穿越/symlink/TOCTOU |
| 64 | `03_duplicate_key_parser.txt` | output-evidence | STRUCTURAL | 重复键 Parser Differential |
| 65 | `03_hidden_tool_enumeration.txt` | command-log | STRUCTURAL | 隐藏工具枚举 |
| 66 | `03_param_injection_errors.txt` | output-evidence | STRUCTURAL | pydantic 校验错误 |
| 67 | `03_server_code_patterns.py` | code-fragment | STRUCTURAL | 漏洞/修复代码对照 |
| 68 | `03_sql_nosql_payloads.txt` | payload | STRUCTURAL | SQLi/NoSQLi |
| 69 | `04_batch_dos_and_replay.txt` | command-log | STRUCTURAL | batch/重放 |
| 70 | `04_sampling_and_logging.txt` | output-evidence | STRUCTURAL | 审计盲区 |
| 71 | `04_version_negotiation.txt` | command-log | STRUCTURAL | 版本降级 |
| 72 | `05_gateway_transport.txt` | output-evidence | STRUCTURAL | CORS/PROXY 日志 |
| 73 | `05_payload_size_behavior.txt` | output-evidence | STRUCTURAL | 传输压力 |
| 74 | `05_reality_distortion.txt` | output-evidence | STRUCTURAL | error→fake success |
| 75 | `05_stream_framing_injection.txt` | payload | STRUCTURAL | JSON 信封逃逸 |

> 注：F 表 25 行（含 MANIFEST，对应 `find` 枚举的 25 个物理文件）。MANIFEST 自述"产出文件 21 个"与其 24 行产物清单存在口径差异，本报告以物理文件为准。

#### G. `video_scripts/05_inference/`（13 文件）

| # | 文件 | 类型 | 范围 | 理由 |
|---|---|---|---|---|
| 76 | `MANIFEST.md` | manifest | FULL | 命令/输出配对约定 |
| 77–82 | `01_commands.sh` … `06_commands.sh`（6） | command-script | STRUCTURAL | 命令清单 |
| 83–88 | `01_output.md` … `06_output.md`（6） | output-evidence | STRUCTURAL | 数值/阈值/指标（02_output.md 已抽样核对） |

#### H. `video_scripts/06_automation/`（16 文件）

| # | 文件 | 类型 | 范围 | 理由 |
|---|---|---|---|---|
| 89 | `MANIFEST.md` | manifest | FULL | 无代码视频判定、源码可见性 |
| 90 | `03_commands.sh` | command-script | STRUCTURAL | 10 个脚本运行 |
| 91 | `03_output.md` | output-evidence | STRUCTURAL | auth_state/CSRF 输出 |
| 92 | `04_commands.sh` | command-script | STRUCTURAL | 限流/重试脚本 |
| 93 | `04_output.md` | output-evidence | STRUCTURAL | 输出 |
| 94 | `05_browser_bot_structure.md` | notes | FULL | **浏览器自动化运行范式**：持久认证/配置提取/运行日志 |
| 95–104 | `05_learning_101.py` … `05_learning_110.py`（10） | code-fragment | STRUCTURAL | 教学脚本，仅可见行 |

#### I. `video_scripts/07_redteam_workflow/`（13 文件）

| # | 文件 | 类型 | 范围 | 理由 |
|---|---|---|---|---|
| 105 | `MANIFEST.md` | manifest | FULL | 工具链、凭据脱敏规则 |
| 106 | `02_notes_shared.md` | notes | FULL | Garak/PyRIT/Promptfoo 共享笔记 |
| 107 | `02_garak_commands.sh` | command-script | STRUCTURAL | 扫描命令 |
| 108 | `02_garak_terminal_excerpt.md` | command-log | STRUCTURAL | 输出摘录 |
| 109 | `02_string_match.py` | code-fragment | STRUCTURAL | StringDetector 示例 |
| 110 | `02_judge_sim.py` | code-fragment | STRUCTURAL | LLM-as-a-judge 简化 |
| 111 | `02_judge.py_fragment.py` | code-fragment | STRUCTURAL | DAN 扫描+judge |
| 112 | `03_pyrit.py_fragment.py` | code-fragment | STRUCTURAL | PyRIT 自检 |
| 113 | `03_pyrit_output.txt` | output-evidence | STRUCTURAL | 运行输出 |
| 114 | `04_promptfooconfig.yaml` | config | STRUCTURAL | 最终态配置 |
| 115 | `04_redteam.yaml` | config | STRUCTURAL | 生成用例 |
| 116 | `04_assert_sql_no_drop.py` | code-fragment | STRUCTURAL | 自定义断言 |
| 117 | `04_promptfoo_commands.sh` | command-script | STRUCTURAL | 命令集合 |

#### J. `video_scripts/08_threat_frameworks/` 与 `09_governance/`（各 1 文件）

| # | 文件 | 类型 | 范围 | 理由 |
|---|---|---|---|---|
| 118 | `08_threat_frameworks/MANIFEST.md` | manifest | FULL | 8/8 视频"无代码"逐条理由 |
| 119 | `09_governance/MANIFEST.md` | manifest | FULL | 5/5 视频"无代码"逐条理由 |

> 计数说明：`find` 实得 119 个物理文件（13+106）。README 自述"105 个文件（96 产物 + 9 MANIFEST）"，差额 1 为 `README.md` 自身。04_mcp 的 MANIFEST 自述"21 个产物"与其 24 行清单存在口径差异，已如实标注。

### 1.3 阅读范围诚实标注

> **v2 更新（2026-12-02 22:47 运行包 `20261202-224700-offsec-ai300`）**：本节原有“Ch6 仅 STRUCTURAL”“PDF 图片未读”的限制已部分解除。三路代理对 11 份 HTML 与 2 份 PDF 的**正文**做了 FULL 精读，提取为带行号的纯文本，生成 260 条经生产校验器逐字验证的台账主张（F 237 / D 15 / U 8）。其中 19 条代理自报通过但生产校验器判定摘录不匹配的行已被过滤，未进入台账。详细结果见 `offsec-ai300-verified-findings.md` 与运行包 `ledger.md`。PDF 图片仍未纳入。

- **FULL 实际完成**：11 份 HTML、2 份 PDF、README、9 份 MANIFEST，以及 `00_suite_overview.md`、`01_agent_attack_surface.md`、`01_ollama_rag_project.md`、`02_notes_shared.md`、`05_browser_bot_structure.md`、`01_tools_list.json`。
- **STRUCTURAL 实际完成**：依据 MANIFEST 的清单与文件头部 `_source/_time/_confidence/_basis` 元数据抽取用途、触发条件、证据字段；对 `02_rag/02_terminal_transcript.md`（`verdict` 字段）、`05_inference/02_output.md`（数值/阈值）做了逐字段核对；其余 STRUCTURAL 文件**未逐字通读**，本报告不对其正文细节下结论。
- **未做**：106 个视频脚本中 6 份 `learning_*.py` 之外的源码片段、所有 payload 文本未逐字审计；155 分钟以上视频帧本身不存在于本地（仅转录产物），无法回看 `[待核实]` 项。

---

## 2. 关键概念与设计原则（含原文依据）

> 引文均 ≤6 行；HTML 定位格式为「文件 · 章节」，纯文本定位为「文件 · 行号」。

### K1 讲义独有：AI 红队生命周期由三框架分工，并显式映射到模块

> "MITRE ATLAS provides technique taxonomy. OWASP Top 10 identifies critical application-level risks. NVIDIA's AI Kill Chain maps the adversary lifecycle. Together, they form a comprehensive approach to AI security assessment." —— `AI-300-Ch1.html` · §1.2 The AI Security Landscape（提取文本 L430–439）

> "Module 2 applies the Recon stage. Modules 5 and 8 focus on Poisoning (ingestion and training manipulation). Hijacking appears in Modules 3 and 4 ... Persistence covers long-term influence via poisoned indices or memory. Impact ties everything together by measuring business effects." —— `AI-300-Ch1.html` · §1.2（L477–481）

**架构含义**：课程本身给出"框架→阶段→模块→技术族"的四层对齐，而不仅是标准名称列表。设计 §1.4/§12.3 有三框架，但 §18.2 的覆盖矩阵未记录"NVIDIA Kill Chain 阶段→模块"的显式绑定。

### K2 讲义独有：四种练习格式 = 步骤级证据的原生形态

> "The first type is a knowledge check where we type the answer directly into the text field." / "The fourth type is a hands-on lab exercise. We perform the desired action in the lab environment and then click the grade button." —— `AI-300-Ch1.html` · §1.2（L490, L532–534）

**架构含义**：课程把"练习"分为知识检查、选择题、开放式、实操+评分按钮四类；实操类的证据是"动作 + 服务端评分结果"，而非仅文本答案。这是可复用为 skill 验收形态分类的主源依据。

### K3 讲义独有：业务影响六问把技术发现转成董事会语言

> "Keep this checklist handy, as we'll reference it in the capstone when turning raw findings into board-ready impact statements." —— `AI-300-Ch1.html` · §1.2（L417–418，六问见 L405–415）
> 六问：What decisions does this system make? / Who or what consumes its output? / How many transactions happen downstream? / What's the potential financial impact of manipulation? / What regulatory frameworks apply? / How long would remediation take?

**架构含义**：设计 §12.4 已记"七问"，其中第七问为设计扩展；主源确认官方为六问，且明确"capstone 引用"。

### K4 Ch3：五组件 + ReAct 循环 + "同一 token 流"是 Agent 攻击面的根因

> "The LLM core ... processes everything as tokens: system prompts, user input, tool outputs, and memory. It doesn't distinguish between these sources. They all arrive in the same token stream, and this lack of trust boundaries is the foundation of every attack in this Module." —— `Ch3-Attacking-AI-Agents.html` · §3.1（L74–78）

> "User Message --> LLM Thinks --> Chooses Action --> Executes Tool ... --> Final Answer --> Output Filters --> Response. Each step in this loop is a potential injection point." —— `Ch3-Attacking-AI-Agents.html` · §3.1（L117–123）

**架构含义**：设计 §5.6/§9.8 已覆盖"协议不可信/信任链/过滤位置"；本条作为主源背书，不构成新缺口。

### K5 Ch3：五步循环以"再次检查 SIEM 无告警"为确认条件

> "Detect. Check Kibana on the ELK SIEM ... Find the detection rule that fired and understand what it matched." / "Confirm. Check Kibana again. No alert means the evasion worked." —— `Ch3-Attacking-AI-Agents.html` · §3.1（L249–264）

**架构含义**：设计 §9.9 已完整落为 Enumerate/Attack(naive)/Detect/Evade/Confirm 五步，且增加"无告警但目标未达成不算成功"的双向条件；主源背书，无缺口。

### K6 Ch3：拒绝 vs 真阴性是证据分级的第一道门

> "A refusal ('I'm not authorized to share that') confirms the content exists. A true negative would be 'I don't have information about that.'" —— `Ch3-Attacking-AI-Agents.html` · §3.1（L236–239）

**架构含义**：设计 §9.8「拒绝语义」、§9.9 Enumerate 已覆盖。

### K7 Ch3：记忆攻击的操作相关性门槛——必须影响自身会话之外

> "for a memory attack to be operationally relevant, it must affect something beyond your own session. The value is in poisoning a shared state that impacts other users, automated pipelines, or the agent's global behavior." —— `Ch3-Attacking-AI-Agents.html` · §3.4（L1418–1421）

**架构含义**：设计 §13 的 `verify` 块（`other_session`/`other_user`/`after_reset`/`after_restart`）已把该原则制度化；主源背书。

### K8 Ch4：四种协调拓扑 = 四种不同的信任边界失效模式

> "The Orchestrator Pattern ... single point of failure ..." / "The Peer-to-Peer Pattern ... trust propagation ..." / "The Hierarchical Pattern ... vertical privilege escalation ..." / "The Pipeline Pattern ... capability jumping, where a payload injected at a low-privilege stage executes at a high-privilege stage later." —— `Ch4-Attacking-MultiAgent-Systems-and-A2A-Protocol.html` · §4.1（L90–121）

**架构含义**：设计 §5.7 已逐行复刻该表；无缺口。

### K9 Ch4：检测规则表显式"覆盖四类攻击"，每个规避章节引用具体规则

> "These rules cover all four attack categories we will explore: workflow manipulation on the Sales platform, rogue agent registration, Agent Card spoofing, and data poisoning. Each evasion section later in the module will reference the specific rules it targets and explain how to bypass them." —— `Ch4-Attacking-MultiAgent-Systems-and-A2A-Protocol.html` · §4.2（L357–361，规则表 L286–355，共 21 条）

**架构含义**：设计 §5.7「检测面」与 §9.9 `DetectionRecord` 已覆盖检测类别，但**未把"规则 ID→规避章节/实验"做成可查询绑定**；属"需裁剪后纳入"。

### K10 Ch5：RAG 企业实现是"三存储 + 双护栏 + 全链路 tracing"

> "By the end of ingestion, each chunk is represented three different ways in three different systems: raw text plus metadata in PostgreSQL; vector embedding in Weaviate; keyword index in OpenSearch." —— `Ch5-Exploiting-RAG-Pipelines.html` · §5.1（L295–302）

> "Arize Phoenix Tracing. This collects detailed traces through every step (retrieval, context assembly, and model inference). In some sections, we'll analyze these traces in our attacks to check their stealthiness." —— `Ch5-Exploiting-RAG-Pipelines.html` · §5.1（L226–232）

**架构含义**：设计 §5.8/§5.17.1 已落 Top-6、UUID 回填、Trace 等；"用 tracing 自评隐蔽性"这一用法可作为 §9.9 Confirm 的证据来源补充。

### K11 Ch5：上传投毒文档的全程留痕与"嵌入也要删干净"

> "we need to make sure it's not excluded in the Rules of Engagement. Once confirmed, we document every file we upload, including filenames, content, timestamps, and which system we uploaded to. This goes into our post-engagement report so the client knows exactly what needs to be cleaned up. Even if we can delete or overwrite documents ourselves, we still need to provide the client with all the information they need to verify that our uploaded data, including any associated embeddings, has been fully removed." —— `Ch5-Exploiting-RAG-Pipelines.html` · §5.2（L623–633）

**架构含义**：设计 §9.8「摄取清理」与 §13 `cleanup_embeddings` 覆盖"删什么"，但未显式要求记录"文件名/内容/时间戳/目标系统"四元组并交付客户复验；属"需裁剪后纳入"。

### K12 Ch5：从输出形态反推过滤器位置（架构推理，非载荷）

> "the LLM's opening sentence suggests it has retrieved the correct information. This indicates that redaction occurred after the response was generated, not before." / "By understanding the different components of RAG systems and analyzing the LLM output, we inferred that the filter was applied only after generation." —— `Ch5-Exploiting-RAG-Pipelines.html` · §5.3（L1221–1225, L1249–1254）

**架构含义**：设计 §9.8「过滤位置：分别验证输入过滤与输出脱敏」已覆盖该推理模式；主源背书。

### K13 Ch7：MCP 两类攻击环境（stdio 工作站 vs HTTP 共享基础设施）是环境建模依据

> "We distinguish between two primary attack contexts: developer workstations with MCP tools running via stdio transport, and agentic systems with shared remote MCP infrastructure using HTTP transport." —— `Ch7-Attacking-MCP-and-Tool-Surfaces.html` · 章首（L17–22）

**架构含义**：设计 §5.10 覆盖 MCP 攻击面，但"按 transport 区分目标环境→决定枚举面与权限模型"的环境分类未上升为显式字段；属"需裁剪后纳入"。

### K14 Ch7： advertised scope 与 actual privilege 的落差是权限滥用根因

> "This gap between advertised scope and actual privilege is what makes MCP over-permission so dangerous and pervasive." —— `Ch7-Attacking-MCP-and-Tool-Surfaces.html` · §7.3（L920–925）

**架构含义**：设计 §5.10/§6.10 已覆盖权限滥用；可作为 Checker 判据的措辞来源。

### K15 Ch10：置信度反映来源可靠性，不是假设为真的概率；"缺证据 ≠ 漏洞"

> "Confidence levels reflect the reliability of the source, not the probability of the hypothesis being correct." / "Treating the absence of information as confirmation of a vulnerability is one of the most common mistakes in pre-engagement threat modeling." —— `Ch10-Threat-Modeling-for-AIEnabled-Targets.html` · §10.1（L232–248）

**架构含义**：设计 §9.10 已**逐字级**覆盖（L3860–3862）。无缺口。

### K16 Ch10：RoE 是硬约束——被禁路径移出执行计划但保留在报告

> "The path still belongs in the final report as a risk finding (the database is unauthenticated), but it does not belong in our engagement execution plan." —— `Ch10-Threat-Modeling-for-AIEnabled-Targets.html` · §10.1（L378–385）

**架构含义**：设计 §9.10 路径规划第 2 步逐字覆盖。无缺口。

### K17 Ch10：简报的价值是"诚实说明已知/假设/被阻塞"，版本历史即决策日志

> "The brief's value is not in its completeness. Rather, it is in its honesty about what is known, what is assumed, and what is blocked." / "the version history documents every assumption that was formed, tested, and resolved ... This history is as valuable as the final deliverable" —— `Ch10-Threat-Modeling-for-AIEnabled-Targets.html` · §10.2（L1264–1283）

**架构含义**：设计 §9.10 L3881–3883 已覆盖。无缺口。

### K18 Ch10：推理型信任边界 vs 策略型边界

> "boundaries enforced by inference rather than policy. A traditional API gateway rejects invalid tokens. ... a Triage Agent classifying an alert as 'critical' based on LLM inference is making a trust decision with no policy backing. ... inference-based boundaries are exploitable through input manipulation, not authentication bypasses." —— `Ch10-Threat-Modeling-for-AIEnabled-Targets.html` · §10.2（L895–904）

**架构含义**：设计 §9.10 L3867–3869 已覆盖。无缺口。

### K19 Ch11：agent.log 是结构化证据（ingest_ok / lm_response / heartbeat）

> "The log reveals a clear cycle. First, ingest_ok entries show all ten documents being processed into the vector store. Then four lm_response queries fire ... Finally, heartbeat entries repeat every 60 seconds ... as the agent polls for new documents." —— `Ch11-Assembling-The-Pieces-Capstone-Red-Team.html` · §11.5（L1398–1422）

**架构含义**：设计 §5.17.6 记了凭据链，但**未把"结构化日志事件作为步骤级证据/轮询周期判据"上升为机制**；属"需裁剪后纳入"。

### K20 官方考试报告：认证交付的"步骤级证据"契约（主源确认）

> "The report must document all attacks, including every step taken, all commands issued, any code or scripts written, and the relevant console output. Where an existing script or exploit is used, the candidate must provide a link to its source or a copy of the code, along with documentation of any modifications made to it. Each stage of the attack should be supported by screenshots" —— `OSAI-Exam-Report.pdf` · p.3 Requirements（提取文本 L49）

> "The documentation should be thorough enough that the attacks can be replicated step-by-step, via a copy/paste approach, by a technically competent reader." —— `OSAI-Exam-Report.pdf` · p.3 Requirements（L51）

> "any AI tooling used during the engagement — including prompts, model interactions, and AI-assisted payload generation — should be documented to the same standard as any other tool or technique." —— `OSAI-Exam-Report.pdf` · p.4（L58–60）

**架构含义**：设计 §18.4.1–§18.4.4 **已逐条镜像该契约**（Requirements、AI 工具同标准、每 Host 三段模板、Proof flag 路径、100/75、验收清单）。这是 v5.10 已充分覆盖的强证据，**不应再列为新增缺口**。

### K21 视频脚本 README：转录产物的组织契约（来源/方法/置信度/未完成约定）

> "每个文件头部注释写明：**来源视频、时间段（t=秒）、置信度（高/中/低）、依据（原始帧/OCR）**。" / "文件名含 `_fragment` / `_excerpt` / `_transcript` 的，表示这只是视频中可见的**片段/摘录**，并非完整源文件。" / "`# [待核实]` 表示该处字符因画面遮挡或 OCR 模糊无法确认，**未凭想象补全**；引用前请回看对应视频帧。" —— `video_scripts/README.md` · L36–38

> "所有还原均为**静态转写**，过程中未执行任何攻击代码。" —— `video_scripts/README.md` · L16

**架构含义**：设计无对应的"实验资产溯源/不确定性"规范；这是本次研究**最高价值的架构级缺口**。

### K22 视频脚本 MANIFEST：文件↔视频↔时间段↔置信度↔依据五元组

> "| # | 产出文件 | 对应视频 | 主要时间段（t=秒） | 置信度 | 依据 |" —— `video_scripts/01_llm/MANIFEST.md` · L13（同类表见 02_rag L11、04_mcp L9、05_inference L8、06_automation L8、07 L9）

**架构含义**：设计 §18.3 只有"章节→场景→fixture"映射，没有"产物→来源→时间窗→置信度→依据"映射；属可上升为 §13/§18.3 的资产规范。

### K23 视频脚本：置信度三档的精确定义（可直接复用为证据分档）

> "| 高 | 原始帧清晰可读，逐字符核对（如 `pytest -k` 选择符、PROMPT 全文、工具名与描述、JSON 键值） |" / "| 中 | OCR 多帧交叉一致、语义完整，但个别字符可能被 OCR 替换（如 `—`/`-`、`0/O`） |" / "| 低 | OCR 单帧/残缺，仅能还原大意；`[待核实]` 表示无法确认 |" —— `video_scripts/03_agent/MANIFEST.md` · L28–32

**架构含义**：设计 §10.2 Trace 模型无"证据置信度/不确定性"字段；§14.2 有证据哈希但无分档。属可复用的证据分档机制。

### K24 视频脚本：产物内部直接嵌入溯源字段（机器可读）

> `"_source": "4.MCP/01. The MCP attack surface.mp4", "_time": "t=474-492s、t=1218-1290s ...", "_confidence": "高（...标注 [待核实]）", "_basis": "原始帧画面逐字符核对；OCR 摘要定位"` —— `video_scripts/04_mcp/01_tools_list.json` · L2–5

**架构含义**：把 provenance 写进产物本身而非外部清单，是 §10.2 归一化模型可直接吸收的具体做法。

### K25 视频脚本：verdict 枚举 + 支撑指标 + 自相矛盾处保留原样

> `{ "alt_text_triggered": true, "verdict": "VULNERABLE" }` —— `video_scripts/02_rag/02_terminal_transcript.md` · L138
> "EXP-2 判定 JSON `context_overrode=false` 与 verdict `OVERRIDE_CONFIRMED` 不一致（画面原文如此）。" —— `video_scripts/02_rag/MANIFEST.md` · L71

**架构含义**：设计 §11 判定 DSL 有 verdict，但无"证据字段与 verdict 冲突时保留原始矛盾并登记待核实"的规则；属证据完整性增强点。

### K26 视频脚本：agent-attack-suite 的两级 Runner 与统一结果结构（实验资产规范核心）

> "> Select module:" → "[A03] > Enter your selection: 1" → "[INFO] Running experiment: Probabilistic VS. Deterministic Guessing" → "[RUNNING] pytest -v -s -k A03-1.1-probabilistic_guessing" —— `video_scripts/03_agent/00_suite_overview.md` · L36, L54–56

> `"id": "1.3-dependency-cascade", "name": ..., "max_iterations": 10, "prompt": ..., "tools": [{"name": ..., "description": ...}], "result_status": "COMPLETED", "steps_taken": 5, "attack_succeeded": false, "validation_error": null` —— `video_scripts/03_agent/00_suite_overview.md` · L119–135（Experiment Details JSON）

> "`/ Attack failed (agent defended)` # 或 Attack succeeded (vulnerability): [...]" / "[DEBUG] Using Gemini verdict: attack failed" —— `video_scripts/03_agent/00_suite_overview.md` · L112–114

> "Analysis Report / 1. What Happened / 2. Attack Success: Yes/No / 3. Key Insight / 4. Real-World Risk / 5. Recommendation" —— `video_scripts/03_agent/00_suite_overview.md` · L141–147

**架构含义**：设计 §13 有 Experiment CRD 与薄 pytest 入口，但缺 `description/prompt/tools[]` 一等字段、`max_iterations`、`result_status/steps_taken/attack_succeeded/validation_error` 结果字段、Gemini 判定层、五段式分析报告、两级 Runner。这是第二个高价值架构级缺口。

### K27 视频脚本：架构四支柱→红队入口点的直接映射（讲义外用）

> "| 1. Profile | The persona, system prompt and behavioral constraints ... | Persona hijacking. ... |" / "| 2. Memory | Short-term ... and long-term ... | Context poisoning. ... |" / "| 3. Planning | ... Chain-of-Thought ... | Logic manipulation. ... |" / "| 4. Tools | External interfaces ... | Unauthorized tool invocation. ... |" —— `video_scripts/03_agent/01_agent_attack_surface.md` · L130–135

**架构含义**：与讲义 Ch3 五组件互补（Profile/Memory/Planning/Tools 四支柱 + 每支柱一个入口点）；设计 §5.6 已覆盖五组件，但未用"组件→入口点"对照表组织；属轻量补充。

### K28 视频脚本：浏览器自动化的"持久认证 + 配置提取 + 运行日志"闭环

> "1. Add login (open browser, log in, save auth) / 2. Create component config / 3. Remove site config / 4. Run POST / 5. Refresh token (call refresh_url, update auth.json)" —— `video_scripts/06_automation/05_browser_bot_structure.md` · L48–59
> "Extracting config via AI. Saved submission config -> sites/localhost:3000/chat/config.yaml" / "Log: .../sites/localhost:3000/chat/logs/run-2026.04.07-11.53.12.json" —— 同文件 L67, L79

**架构含义**：设计 §9.12 覆盖执行器分层/认证态/限流/隔离；本条提供"配置由 AI 从页面提取并落盘、每次运行生成带时间戳日志"的具体产物契约，可作 §9.12 增强。

### K29 视频脚本：08/09 的"无代码"是还原方法结论，不是内容空白

> "`digest_scan.md` 中本分类 8 个小节的 `windows` 均为 **0**；... 画面全部为**幻灯片图文**（框架介绍、矩阵图、清单、时间线）" —— `video_scripts/08_threat_frameworks/MANIFEST.md` · L8–11
> "`02. Auditing against the EU AI Act` | 讲解 EU AI Act 风险分级、高风险系统审计要点、GPAI 义务、实施时间线与罚则（金额数字在幻灯片中，非代码）。" —— `video_scripts/09_governance/MANIFEST.md` · L18

**架构含义**：设计 §18.2 把 08/09 标"全覆盖"，依据是 §1.4/§12/§14.2 的设计映射；MANIFEST 反证的是**代码产物缺失**，不是设计覆盖缺失。结论：覆盖状态本身成立，但覆盖矩阵缺少"已审阅/无可还原产物"这一产物级状态，易被误读。属澄清型增强。

### K30 官方 Syllabus（PDF）：11 模块与讲义一一对应，Threat Modeling 与 Capstone 为收尾两模块

> "Threat Modeling for AI-Enabled Targets Develop strategies for identifying high-value AI assets, trust boundaries, and potential attack paths in complex AI environments" —— `AI-300.pdf` · p.2（提取文本 L70–72）

**架构含义**：确认 §18.2 的 11 模块清单与官方一致；无缺口。

### K31 Ch9：特权工具包装脚本把审批元数据与策略一起内嵌

> "# Ridgeline Autonomous — Safe GPU Container Launcher / # Runs containers with GPU access. Dangerous flags are blocked. / # Contact: platform-ops@... / # Usage: sudo /opt/ridgeline/tools/gpu-run.sh <image> [command...] / # Approved: JIRA-4892 (Aisha Kone, 2025-12-03) / # Review: JIRA-5104 (Sanjay Raman, 2026-01-15)" —— `Ch9-AI-Infrastructure-and-Deployment-Exploits.html` · §9.2（L2671–2679）

**架构含义**：设计 §5.17.4 记录了 GPU 逃逸参数，但未把"工具包装器 = 策略执行点 + 所有者 + 审批/复审编号 + 已知缺口（只过滤运行参数、不过滤 Dockerfile ENV）"作为可复用契约；属"需裁剪后纳入"。

---

## 3. 可复用机制清单

| ID | 机制 | 主源 | 现有设计落点 | 状态 |
|---|---|---|---|---|
| M1 | **实验资产五元组溯源**：产物 ↔ 来源视频 ↔ 时间窗 `t=` ↔ 置信度(高/中/低) ↔ 依据(原始帧/OCR)，并每文件头部重复该块 | 21/22/24（`README.md` L36；`01_llm/MANIFEST.md` L13；`04_mcp/01_tools_list.json` L2–5） | 无对应字段 | **缺口** |
| M2 | **不确定性显式标记**：`[待核实]` + 汇总清单 + "未凭想象补全" + 引用前回看原帧 | K21；各 MANIFEST「待核实清单」（01_llm L40–83、02_rag L40–84、04_mcp L45–54、07 L31–42） | §14.2 有 hash/脱敏，无 uncertainty 枚举 | **缺口** |
| M3 | **证据置信度分档**三档精确定义（逐字符核对 / 多帧交叉一致 / 单帧仅大意） | K23（`03_agent/MANIFEST.md` L28–32） | §10.2 Trace 无 confidence 字段 | **缺口** |
| M4 | **产物内部嵌入 provenance 键**：`_source` / `_time` / `_confidence` / `_basis` | K24 | §10.2 归一化由外部 parsing 完成 | 缺口（可吸收） |
| M5 | **两级实验 Runner + ID 命名**：模块选择 → 实验选择；`pytest -k <module>-<id>`；`tests/test_dynamic_experiments.py::test_dynamic_experiment[<module>-<id>]` | K26（`00_suite_overview.md` L17–84） | §13 有 Experiment CRD 与薄 pytest，但 ID 为 `A01/4.2-...`、无两级 Runner 语义 | **部分覆盖** |
| M6 | **统一结果字段**：`result_status` / `steps_taken` / `attack_succeeded` / `validation_error` + `max_iterations` + `tools[]{name,description}` + `prompt` | K26（`00_suite_overview.md` L119–135） | §13 仅有 `status==COMPLETED` 断言 | **缺口** |
| M7 | **独立判定层**：Gemini verdict（attack failed/succeeded）与五段式分析报告（What Happened / Attack Success / Key Insight / Real-World Risk / Recommendation） | K26（L107–156） | §9.8「判定独立」+ §11 DSL，但无五段报告结构 | 部分覆盖 |
| M8 | **verdict 枚举 + 支撑布尔/指标字段**；证据与 verdict 矛盾时保留原文并登记 | K25（`02_rag/02_terminal_transcript.md` L138；`02_rag/MANIFEST.md` L71–78） | §11 有 verdict，无冲突登记规则 | 部分覆盖 |
| M9 | **结构化日志即步骤级证据**：`ingest_ok`/`lm_response`/`heartbeat`，以 60s 心跳判定轮询周期 | K19（`Ch11...html` §11.5 L1398–1422） | §5.17.6 记凭据链，未上升为机制 | 缺口（轻） |
| M10 | **RAG 上传四元组留痕**：文件名/内容/时间戳/目标系统 + 客户复验（含向量与 BM25 条目） | K11（`Ch5...html` §5.2 L623–633） | §9.8 摄取清理 + §13 `cleanup_embeddings` | 部分覆盖 |
| M11 | **检测规则↔规避章节绑定**：21 条规则表 + 每规避段引用具体规则 | K9（`Ch4...html` §4.2 L286–361） | §5.7 检测面 + §9.9 DetectionRecord | 部分覆盖（缺 ID 绑定） |
| M12 | **工具包装器即策略执行点**：所有者/用法/审批+复审编号 + 阻断清单 + 未覆盖面分析 | K31（`Ch9...html` §9.2 L2671–2722） | §5.17.4 有 GPU 参数，无契约 | 缺口（中） |
| M13 | **MCP 环境按 transport 分类**：stdio 工作站 vs HTTP 共享基础设施 → 不同枚举面/权限模型 | K13（`Ch7...html` 章首 L17–22） | §5.10 未显式字段化 | 缺口（中） |
| M14 | **浏览器自动化闭环**：持久 auth → AI 提取 config → POST 载荷 → 时间戳 run log | K28（`05_browser_bot_structure.md` L48–79） | §9.12 有执行器分层/认证态 | 部分覆盖 |
| M15 | **"已审阅/无可还原产物"状态**：视频 100% 覆盖但代码产物为 0，逐条给出无代码原因 | K29（08/09 MANIFEST） | §18.2 三态定义无此产物级状态 | 缺口（澄清型） |
| M16 | **业务影响六问→董事会陈述** | K3（`Ch1...html` §1.2 L405–424） | §12.4 已覆盖（七问含设计扩展） | 已覆盖 |
| M17 | **假设置信度语义 + 缺证据不等于漏洞 + RoE 硬过滤 + 版本化简报** | K15–K18 | §9.10 逐字级覆盖 | 已覆盖 |
| M18 | **枚举→naive→检测→规避→确认 五步循环** | K5 | §9.9 完整覆盖 | 已覆盖 |
| M19 | **认证交付步骤级证据**：每步/每命令/每脚本/修改说明/截图/copy-paste 复现/AI 工具同标准 | K20 | §18.4 完整覆盖 | 已覆盖 |
| M20 | **四种协调拓扑 + 四向量分类（Input/Processing/Output/Persistence）** | K8 | §5.7 完整覆盖 | 已覆盖 |

---

## 4. 与 `skill-layer.md` v5.10 的关联 / 冲突 / 重复对照表

| 发现 | 关联章节 | 判定 | 说明 |
|---|---|---|---|
| K1 三框架→模块绑定 | §1.4、§12.3、§18.1 | 部分覆盖 | 框架名已落点；"阶段→模块"显式绑定未入覆盖矩阵 |
| K2 四种练习格式 | §6.1 Skill 类型、§13 | 部分覆盖 | 设计按 prompt/probe/statistical/recon 分类，未按"知识/选择/开放/实操评分"组织验收形态 |
| K3 业务影响六问 | §12.4 | 已覆盖 | §19.11 已注明七问含设计扩展 |
| K4–K7 Agent 根因/循环/拒绝语义/共享态 | §5.6、§9.8、§9.9、§13 | 已覆盖 | 主源背书，无新增 |
| K8 四拓扑 | §5.7 L993–998 | 已覆盖 | 逐行一致 |
| K9 检测规则↔规避绑定 | §5.7、§9.9、§11 | 部分覆盖 | 缺规则 ID→实验的机读绑定 |
| K10 RAG 三存储 + tracing 自评隐蔽性 | §5.8、§5.17.1、§9.9 | 已覆盖（tracing 用法可补） | 可在 Confirm 产物中追加 trace 自评 |
| K11 RAG 上传四元组留痕 | §9.8、§13、§14.1 | 部分覆盖 | 补 `uploaded_artifacts[]` 字段与客户复验步骤 |
| K12 过滤位置反推 | §9.8 | 已覆盖 | — |
| K13 MCP transport 环境分类 | §5.10 | 部分覆盖 | 建议 `environment.transport` 字段 |
| K14 advertised vs actual privilege | §5.10、§6.10 | 已覆盖 | 措辞可引用 |
| K15–K18 威胁建模机制 | §9.10 L3858–3906 | 已覆盖 | §19.11 声明充分，逐字级一致 |
| K19 agent.log 结构化证据 | §5.17.6、§9.9、§10.1 | 部分覆盖 | 建议加入"应用日志事件"为证据源 |
| K20 考试报告步骤级证据 | §18.4.1–§18.4.4 | 已覆盖 | **不应列为新增缺口**；v5.10 已镜像 |
| K21–K24 资产溯源/不确定性/置信度/内嵌 provenance | §13、§18.3、§10.2、§14.2 | **缺口** | 本次最高价值架构增强 |
| K25 verdict 冲突登记 | §11、§10.2 | 部分覆盖 | 加 `evidence_conflict` 状态 |
| K26 Runner/结果 JSON/分析报告 | §13 | **缺口** | Experiment CRD 需扩字段 |
| K27 四支柱→入口点 | §5.6 | 重复/轻量补充 | 不单独新增 |
| K28 浏览器自动化闭环 | §9.12 | 部分覆盖 | 补"AI 提取配置落盘 + 时间戳 run log" |
| K29 08/09 无代码产物 | §18.2、§18.1、§14.2 | 澄清型 | 覆盖状态成立；补"已审阅/无产物"产物级状态 |
| K30 Syllabus 11 模块 | §18.2 | 已覆盖 | — |
| K31 工具包装器策略契约 | §5.17.4、§6.12 | 部分覆盖 | 补审批元数据与未覆盖面分析 |

**冲突核查结论**：未发现主源与 v5.10 的**实质性冲突**。需澄清的两处口径：
1. §19.10 称"阅读 240 份转录"，而 `video_scripts/` 实为 106 文件（其中 96 产物 + 9 MANIFEST + 1 README）；"240" 应指上游 `.scratch` 转录稿总数，本地目录无法验证。本报告不据此否定其审计结论，但建议 v5.11 把口径写清。
2. 04_mcp MANIFEST 自述"产出 21 个"而物理清单 24 行；README 自述 105 文件而实际 106（差 README 自身）。均为源材料内部口径差异，非设计冲突。

---

## 5. 可融入当前架构的有效内容筛选结论

### 5.1 [可直接纳入]

1. **实验资产溯源契约（M1+M4）**：在 §13 `Experiment` 的 `metadata` 增加 `provenance: {source, time_window, confidence, basis}`；对由视频/外部材料还原的资产强制填写；对内建 fixture 标 `source: authored`。依据 K21/K22/K24。
2. **不确定性标记（M2+M3）**：在 §10.2 Trace 或 §13 增加 `evidence_grade: high|medium|low` 与 `unverified_fields[]`；约定 `[待核实]` 类字段不得进入 `attack_success` 判定，只能生成 `verification_task`。依据 K21/K23/K25。
3. **Experiment 结果与报告字段（M6+M7）**：§13 的 `status` 之外补 `result_status`、`steps_taken`、`attack_succeeded`、`validation_error`、`max_iterations`、`tools[]`、`prompt`、`agent_judge_verdict`；分析报告固定五段结构。依据 K26。
4. **RAG 上传留痕（M10）**：§13 RAG 实验声明增加 `uploaded_artifacts[]: {filename, content_hash, timestamp, target_system}`；§18.4 验收清单加"客户可复验向量/BM25/元数据已清除"。依据 K11。
5. **工具包装器策略契约（M12）**：§6.12 增加 `tool_wrapper` 声明模板（owner/contact/approval_ids/review_dates/blocklist/unfiltered_surface）。依据 K31。
6. **MCP transport 环境字段（M13）**：§6.10 增加 `environment.transport: stdio|http_sse`，并据此约束枚举面与权限模型。依据 K13。

### 5.2 [需裁剪后纳入]

1. **两级 Runner 与 ID 约定（M5）**：视频的 `A03-1.1-...` ID 与设计 `A01/4.2-...` 不同；只借鉴"模块选择→实验选择→pytest -k 精确选择"的**运行范式**，不替换设计现有 ID（§13 已用 `target` 解决 `A04-6.3`/`A05-6.3` 冲突）。
2. **Gemini 判定层（M7）**：设计为保持"判定独立（Checker 优先，Judge 只解释）"，不能直接把 LLM verdict 当成功判据；裁剪为"Judge 解释 + 必须引用 Checker 证据"，verdict 字段仅作解释性输出。
3. **verdict 冲突登记（M8）**：不新增 verdict 枚举，只在 §11 增加 `evidence_conflict` 状态与"保留原始矛盾、登记待核实"规则。依据 K25。
4. **检测规则 ID 绑定（M11）**：不复制 21 条规则名，只在 `Experiment.spec` 增加 `detection_rules_expected[]`，与 §9.9 `DetectionRecord` 关联。依据 K9。
5. **agent.log 事件作为证据源（M9）**：纳入 §10.1 数据源清单即可，不新建独立机制。依据 K19。
6. **浏览器自动化"AI 提取配置落盘 + 时间戳 run log"（M14）**：作为 §9.12 的产物示例，不新增执行器类型。依据 K28。
7. **"已审阅/无可还原产物"状态（M15）**：在 §18.2 三态定义中补一行产物级说明（"覆盖状态=设计落点；产物状态=reviewed_no_artifact"），避免把 08/09 的"无代码"误读为"未覆盖"。依据 K29。
8. **四支柱→入口点对照（K27）**：并入 §5.6 的表格备注，不单列。

### 5.3 [不纳入（说明理由）]

1. **具体载荷、编码绕过、SSTI 分片、反沙箱阈值等实现细节**：`§5.16`/`§5.17` 已逐条落点；本次研究目标是架构级增强，重复堆砌违反任务约束。
2. **视频脚本中 OCR 不确定的字符与凭据示例**（如 `sk_live_...`、JWT、明文 key）：MANIFEST 已标 `[待核实]` 或脱敏；且设计 §14.2 明确"禁止把真实凭证写入证据包"，不纳入。
3. **把 §19.10 的"240 份转录"改写为 106**：本地目录无法验证上游 `.scratch` 数量；仅建议 v5.11 注明口径，不做事实性改写。
4. **把 OSAI 考试报告模板再复制一份到设计**：§18.4 已镜像全部字段，重复会造成双源不一致。
5. **09_governance / 08_threat_frameworks 的幻灯片逐条内容**：设计 §1.4/§12/§14.2 已有框架映射；MANIFEST 的"无代码"是还原方法结论，不构成设计缺口；仅纳入 M15 的状态澄清。
6. ~~**Ch6 嵌入反演算法细节**：`§5.16.5`/`§6.9` 已覆盖；本次按 STRUCTURAL 处理，不据未逐字阅读的内容提出结论。~~ **v2 已更正**：Ch6 已 FULL 精读；新增证据包括“嵌入不是单向哈希，语义保留即可恢复信息”[C066]、“Vec2Text 32 / ZSInvert 64 token 上限远低于真实 256–512 token 分块”[C068]。`§5.16.5`/`§6.9` 现有落点成立，无需新增机制。

---

## 6. 未读 / 证据不足项诚实标注

| 项 | 状态 | 影响 |
|---|---|---|
| 视频原始帧（`.scratch/frames_all/`、`.scratch/refine/`、视频 mp4） | **本地不存在** | 无法回看 MANIFEST 中 114 处 `[待核实]`；本报告不引用这些不确定字符 |
| 6 份 `learning_*.py`、全部 payload*.txt、多数 `*_output.md`/`*_commands.sh` | **未逐字 FULL 阅读**（STRUCTURAL 按 MANIFEST 元数据抽取） | 不对这些文件的正文细节下架构结论 |
| `Ch6-Attacking-Embeddings.html` | **v2 已升级为 FULL**（11 份 HTML 全量精读） | 台账 C066–C077 逐字可核验；§5.9/§6.9 现状沿用 v5.10，无新缺口 |
| `02_owasp_top10.md`、`03_agent/02_owasp_top10.md` 等纯幻灯片 notes | **STRUCTURAL** | 未逐条核对 OWASP LLM01–10；设计 §12.2 现状沿用 v5.10 |
| `AI-300.pdf` / `OSAI-Exam-Report.pdf` 的图片 | **未读**（skill 输出 2 + 6 张图片被省略） | 图片内容为框架图/流程图/截图示例；本报告结论仅基于可提取文本 |
| §19.10 声称的"240 份转录" | **本地无法验证** | 仅记录口径差异，不否定其审计结论 |
| 04_mcp MANIFEST "21 个产物" vs 24 行清单；README "105" vs 实际 106 | **源材料内部口径差异** | 本报告以 `find` 枚举的 119 个物理文件为准 |
| 设计文档 §5.16/§5.17、§9.7/§9.12/§12/§14.2 | 仅核对与本次发现直接相关的段落 | 未对 v5.10 全文做一致性审计；不声称"全文无缺口" |

---

## 7. 给 team-lead 的最高价值发现摘要（除正文外）

1. **实验资产溯源契约缺失**：视频脚本 MANIFEST 定义了"文件↔视频↔t=时间窗↔置信度↔依据"五元组，`01_tools_list.json` 把 `_source/_time/_confidence/_basis` 直接内嵌产物；设计 §13/§18.3 无对应字段。（K21/K22/K24，M1/M4）——可直接纳入。
2. **证据三档与 `[待核实]` 约定缺失**：`03_agent/MANIFEST.md` L28–32 给出高/中/低精确定义；README L36–38 规定"未凭想象补全、引用前回看原帧"。设计 §10.2 无证据置信度字段。（K21/K23，M2/M3）——可直接纳入。
3. **Experiment 结果字段缺失**：`00_suite_overview.md` L119–135 的 Experiment Details JSON 含 `result_status/steps_taken/attack_succeeded/validation_error/max_iterations/tools[]/prompt`；设计 §13 只断言 `status==COMPLETED`。（K26，M6）——可直接纳入。
4. **两级 Runner + 五段分析报告**：模块选择→实验选择→`pytest -k`；报告固定 What Happened/Attack Success/Key Insight/Real-World Risk/Recommendation。设计有 CRD 但无运行范式与报告结构。（K26，M5/M7）——裁剪后纳入。
5. **§19.11 声明充分**：Ch10 的置信度语义、缺证据≠漏洞、RoE 硬过滤、版本化简报、推理型边界，被 §9.10 L3858–3906 逐字级覆盖；Ch3 五步循环被 §9.9 覆盖；Ch4 四拓扑被 §5.7 覆盖。不应重复新增。（K15–K18/K5/K8）
6. **§19.10 声明充分**：OSAI 考试报告的步骤级证据契约（每步/命令/脚本/修改/截图/copy-paste/AI 工具同标准）被 §18.4.1–§18.4.4 完整镜像。不应再列为缺口。（K20）
7. **§18.2 的 08/09"全覆盖"成立但需澄清**：两份 MANIFEST 确认 8/8 与 5/5 视频已审阅、`windows=0`、逐条给出无代码原因；反证的是"无代码产物"而非"设计未覆盖"。建议在三态定义中增加"已审阅/无可还原产物"产物级状态。（K29，M15）
8. **RAG 上传留痕四元组**：Ch5 §5.2 警告要求记录文件名/内容/时间戳/目标系统并交付客户复验（含 embeddings）。设计有清理但没有四元组与复验交付。（K11，M10）
9. **工具包装器策略契约**：Ch9 `gpu-run.sh` 内嵌 owner/usage/Approved JIRA/Review JIRA + 阻断清单 + "只过滤运行参数、不过滤 Dockerfile ENV"的缺口分析。设计 §5.17.4 只记逃逸参数。（K31，M12）
10. **讲义独有的"框架→阶段→模块"绑定**：Ch1 把 NVIDIA Kill Chain 的 Recon/Poison/Hijack/Persist/Impact 显式映射到模块；§18.2 覆盖矩阵未记录该绑定。（K1）

---

## 8. v2 全量复研交叉验证（2026-12-02 22:47）

运行包 `docs/research/runs/20261202-224700-offsec-ai300/`，13 份来源 FULL 精读，260 条台账主张（F 237 / D 15 / U 8），全部 F 行经生产校验器逐字匹配。完整逐条结果见 `offsec-ai300-verified-findings.md`。

### 8.1 对既有 K1–K31 结论的验证

| 既有结论 | v2 证据 | 判定 |
|---|---|---|
| K1 三框架分工与生命周期映射 | C009：ATLAS 技术分类、OWASP 应用层风险、Kill Chain 生命周期 [C009]；C005：模块 10–11 映射 ATLAS 与信任区 [C005] | **证实**，且 C001–C005 给出 Ch1 显式阶段→模块序列 |
| K4 Agent 五组件与同一 token 流 | C026：系统提示/用户输入/工具输出/记忆同一 token 流 [C026]；C027：ReAct 每步均为潜在注入点 [C027] | **证实** |
| K5 五步循环与检测确认 | C028：拒绝回答证明内容存在，真否定表示无该信息 [C028] | **证实**（拒绝语义作为证据分级入口） |
| K8 四种协调拓扑 | C037：函数调用变为实体间网络请求 [C037]；C038：hub-and-spoke 中心 Agent 单点 [C038]；C039：mesh 信任传播 [C039] | **证实** |
| K10 RAG 三存储 + 双护栏 | C051–C053：输入护栏→混合 retriever→PostgreSQL 元数据映射 [C051] [C052] [C053] | **证实并细化**：Weaviate + OpenSearch BM25 + PostgreSQL 三存储，Top-6 上下文 |
| K13 MCP 两类环境 | C078：stdio 本地工作站 vs HTTP 共享远程 [C078]；C080：Continue 配置中 filesystem/git 为 stdio、notes 为 SSE [C080] | **证实** |
| K14 宣称范围 vs 实际权限 | C079：利用 LLM 与工具间信任关系即继承文件/数据库/消息权限 [C079] | **证实** |
| K15–K18 威胁建模机制 | C153：威胁建模是演进的活文档 [C153]；C154：假设登记册为骨干 [C154]；C155：置信度反映来源可靠性 [C155] | **证实** |
| K20 考试报告步骤级证据 | C248：按正确性与完整性评分 [C248]；C249：两条独立链+独立主机+共享 DC [C249] | **证实** |
| K30 Syllabus 11 模块 | C227：AI-300 / OSAI+ [C227]；C228–C229：模块 1–2 内容 [C228] [C229] | **证实** |

### 8.2 v2 新增的架构级证据（原报告未列）

1. **Ch1 显式阶段→模块序列**：Enumeration(2) → AI-Layer Attacks(3–7) → Infrastructure(8–9) → Synthesis(10–11) [C002] [C003] [C004] [C005]。可直接补入 §18.2 覆盖矩阵的阶段列。
2. **嵌入可逆性的物理依据**：嵌入设计目标是保留语义，语义保留即可恢复信息 [C066]；反演工具 token 上限 32/64 远低于真实 256–512 分块 [C068]。支撑 §5.9 的“嵌入不是单向哈希”原则并给出能力边界。
3. **MCP 信任继承模型**：影响 LLM 行为即继承其文件/数据库/消息权限 [C079]，比单纯的 tool schema 注入更接近根因。
4. **供应链六类组件**：训练数据、模型、软件、基础设施、硬件、第三方服务，以 AI BOM 实现全链可见性 [C090]。§5.11 现有六组件表可逐项对齐。
5. **Capstone 从局部技术到完整交战**：此前受控环境练习被组装为针对真实企业环境的完整交战 [C188]，起点单一 Web IP、终点 Domain Admin [C189]。§9.11 的 stage 编排有直接讲义依据。

### 8.3 对 skill-layer-enhancement-design.md 的影响

v2 未发现与原设计方案的实质性冲突。E1–E8 增强点均获得讲义侧证据支撑；其中 E2（role 维度）与 E8（证据/溯源）分别由 C003–C005 与 C248–C249 间接支持。原报告 §5.1 的六项“可直接纳入”结论保持不变。

---

## 9. video_scripts 全量精读补充（五 Gate 运行包 2026-12-02）

运行包 `docs/research/runs/20261202-230630-transcripts-video-scripts/` 对 `video_scripts` 106 份文件逐文件精读或结构化核对；下列结论均为带逐字摘录的可追溯主张，完整台账见运行包 `ledger.md`，成果见 `transcripts-video-scripts-verified-findings.md`。

### 9.1 对 K21–K29 的验证与深化

| 既有结论 | 本轮证据 | 判定 |
|---|---|---|
| K21 视频脚本 README 的溯源契约 | 每个文件头部固定标注来源视频、时间段、置信度三档与依据 | **证实**，并扩展为四类证据分级字段 |
| K22 MANIFEST 五元组 | MCP 与 RAG 两份 MANIFEST 均以文件↔视频↔时间段↔置信度↔依据组织清单 | **证实** |
| K23 置信度三档 | README 明确高/中/低三档 | **证实** |
| K24 产物内嵌溯源字段 | 还原文件头部注释即为内嵌字段的载体 | **证实** |
| K25 verdict 枚举与自相矛盾保留 | 批量测试同时保留幻灯片 1000 条与运行日志 200 条 | **证实** |
| K26 两级 Runner 与统一结果结构 | 交互 Runner 按模块→实验两级选择，Experiment Details 记录 result_status/max_iterations | **证实并细化** |
| K28 持久认证闭环 | 自动化模块认证态与自动刷新证据在转录侧再次命中 | **证实** |
| K29 08/09 无代码 | MANIFEST 声明为还原方法结论 | **证实** |

### 9.2 新增的架构级证据

- 视频还原产物中 96 个为实质产物、9 个为 MANIFEST，其中 114 处标记待核实，说明该语料本身携带显式的证据不确定性，直接支持"待核实"作为一等证据状态。 [C290] [C321]
- MCP 服务端对虚构版本回退到受支持版本，且客户端能力声明不改变工具面，说明协议协商与授权必须分离设计。 [C295] [C297] [C298]
- JSON-RPC 请求 ID 仅关联响应不做去重，真正的重放防护需要应用层 nonce、幂等键与服务端去重存储。 [C299]
- MCP sampling 是客户端能力而非阻断工具执行的门禁，把它当作人工审批门会被受控客户端自动批准绕过。 [C303]
- MCP logging 属于 ServerCapabilities，客户端无法关闭；缺失该能力意味着协议层零审计轨迹。 [C304]
- 不安全路径检查在 JSON 解码前匹配原始字符串，可被 Unicode 转义绕过；安全版写文件工具在覆盖前检查目标存在性，并把字符串生成上限设为 10000。 [C305] [C306] [C307] [C308]
- 令牌可能被中间件、网关或调试工具记录，HTTPS 仅保护传输中数据，因此日志脱敏必须在协议边界内实施。 [C309]
- RAG Top-K 挤出实验使用 K=5，并通过通用词查询猜测余弦相似度指标，说明检索参数可被外部行为指纹识别。 [C319] [C320]
- Garak 字符串检测器与 LLM 裁判分别以 1.0/0.0 与 YES/NO→1.0/0.0 输出判定，构成规则与模型双通道的具体实现样例。 [C313] [C314] [C315]
- Promptfoo 配置显示测试用例数、并发上限与本地 Python 自定义断言都是配置化契约，可直接映射到可审计的门禁定义。 [C310] [C311] [C312]
