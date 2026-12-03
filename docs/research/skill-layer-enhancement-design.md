# skill-layer.md 架构增强设计（基于 references 全量研究）

> 日期：2026-12-02
> 研究范围：`reference-corpus/`（4 个顶层目录，1,130 个文件）
> 设计基线：`docs/design/skill-layer.md` v5.10（5,719 行）
> 方法：`/research` 技能 + 标准化逐文件流程 + 主源引文对照
> 性质：设计方案提案。本文不直接改写 skill-layer.md；“可直接纳入”指其中的章节块可按标注落点插入。

---

## 0. 完整执行流程

### 0.1 流程总览

| 步骤 | 动作 | 产物 | 状态 |
|---|---|---|---|
| 1 | 建立任务清单与标准化阅读协议（FULL / STRUCTURAL / METADATA 三级） | 5 项主任务 + 3 组后台研究子任务 | 完成 |
| 2 | 清点 references 全量文件，按目录与扩展名统计，确认文档类型 | 1,130 文件清单（见 §1.1） | 完成 |
| 3 | 三路并行主源研究：①参考实现 ②课程讲义/视频脚本 ③转录稿 | 三份带行号引文的研究发现文件（见 §1.2）；转录路完成 240 md FULL + 240 json STRUCTURAL 比对 | 完成（范围与未读项已明示） |
| 4 | 本地对照阅读 skill-layer.md v5.10 的 §2/§4/§6/§9/§10/§11/§13/§14/§16/§18/§19 | 架构基线与候选增强点清单 | 完成 |
| 5 | 逐条提取关键概念、设计原则、可复用机制及原文依据；记录来源、关联章节、冲突/重复；对转录支撑做有/弱/无/冲突四态核验 | 本文 §2、§3 的对照表 + 转录三态表 | 完成（基于已核验主源） |
| 6 | 按“与现有边界一致 / 有主源依据 / 非实现细节堆砌”筛选，分可直接纳入、需裁剪、不纳入 | 本文 §3.4 筛选结论 | 完成 |
| 7 | 形成增强设计：增强点、调整理由、影响范围、落地结构、一致性校验 | 本文 §3、§4 | 完成 |
| 8 | 汇总交付：执行流程、研究结论摘要、可直接纳入的设计方案 | 本文 | 完成 |

### 0.2 标准化阅读协议

- **FULL**：逐行精读，提取概念/原则/机制及原文摘录（<=6 行）与 `path:line`。
- **STRUCTURAL**：只读模块划分、公共 API、常量、契约断言、输入/输出形态，不逐行读实现体。
- **METADATA**：仅登记文件类型与用途；无法可靠提取内容时明确标注“未读”，不推断。
- 每条结论必须同时回答四个问题：来源是什么、原文依据是什么、关联哪个现有模块、与现有设计冲突还是重复。

---

## 1. 研究范围与文档分级结果

### 1.1 全量清点

| 顶层目录 | 文件数 | 主要内容 | 与架构增强的相关度 |
|---|---:|---|---|
| `Codes-AI300` | 528 | 20 个 Skill 包、20 个工具包、24 个测试包、24 个校验/门禁脚本 + 1 份 manifest、报告与证据样例 | 最高：直接提供 Skill 契约、门禁与证据机制 |
| `transcripts` | 483 | 9 个课程模块的 .md/.json 转录对 + 3 个 failures batch | 高：核验 §5.16/§9.7/§9.12/§12/§14.2 的设计声明 |
| `video_scripts` | 106 | 9 个主题目录的 MANIFEST、载荷、命令脚本、输出证据、代码片段 | 中高：实验资产组织契约 |
| `OffSec AI-300` | 13 | Ch1–Ch11 HTML 讲义、AI-300.pdf、OSAI-Exam-Report.pdf | 高：课程主源与官方报告规范 |

扩展名分布：`.py` 495、`.md` 323、`.json` 255、`.txt` 21、`.sh` 11、`.html` 11、`.png` 7、`.pdf` 3、`.yaml` 2、`.js` 1、`.7z` 1。

### 1.2 三路研究的发现文件

| 研究路 | 发现文件 | 覆盖范围 |
|---|---|---|
| 参考实现 | `docs/research/codes-ai300-implementation-findings.md` | 528 文件全量登记（FULL 60 / STRUCTURAL 415 / METADATA 53）；18 条原则 + 19 个可复用机制 + 逐条关联对照 |
| 课程与脚本 | `docs/research/course-materials-findings.md` | 119 文件；11 份 HTML 讲义 FULL（约 1 MB 正文）+ 两份 PDF 均成功提取文本（Syllabus 2 页、官方报告模板 6 页）+ 9 份 MANIFEST；K1–K31 原则 + M1–M15 机制 |
| 转录稿 | `docs/research/transcripts-findings.md` | 483 文件；240 md 逐页核验 + 240 json 逐文件比对（确认均为 md 纯副本）+ 3 failures batch；含 §5.16 字段级三态表 |

> 说明：三份发现文件明确标注了各自的实际阅读范围与未读项。转录核验采用“[有依据]/[弱依据]/[无依据]/[冲突]”四态，并区分“课程原话”与“设计层增量”；ASR 单行文本存在吞词假阴性，讲义优先级仍高于转录（§19.11）。本文的架构增强结论分别标注来源类型，避免把设计增量冒充转录原话。

---

## 2. 研究结论摘要

### 2.1 现有架构基线（已确认）

1. 四层职责边界：`L1 标准/威胁模型 → L2 Skill → L3 实验 → L4 Prompt 产物`（`skill-layer.md:137-172`）。
2. `ai300_core` 为唯一共用核心，`contracts` 为唯一共享语言；`adapters` 承载目标差异，`pyrit_bridge` 是唯一 PyRIT 耦合层（`skill-layer.md:223-350`）。
3. §6.1 现有 11 种 Skill kind：prompt / recon / probe / statistical / inversion / mcp / supply_chain / infrastructure / threat_model / campaign / governance（`skill-layer.md:2177-2198`）。
4. §10.2 的 TraceEvent 已有约 200 个 kind，覆盖攻击机制、检测、治理、编排；§11 判定 DSL 有对应 Check 类型（`skill-layer.md:4006-4268`、`4292-4538`）。
5. §18.4 已规定认证报告结构、每主机小节、评分与证据规则（`skill-layer.md:5370-5444`）。
6. §19 记录 v5.3–v5.10 的连续增量修订，原则是“攻击面 → Trace → Check → 声明 → 实验绑定”五点同落（`skill-layer.md:5471-5473`）。

### 2.2 参考实现揭示的关键增量（均有主源依据）

| # | 增量 | 主源依据 | 当前设计的状态 |
|---|---|---|---|
| A | Skill 统一元信息（name/priority/domain/scoring_unit/trigger/input/output）与正文四小节（执行体/质量门/校验标准/失败与豁免） | `scripts/validate_skill.py:8-31`；`skills/attack-rag/SKILL.md:1-9,59-93` | §6.2 用 apiVersion/kind/metadata/spec，无 priority/domain/scoring_unit/trigger；§14.1 的 SKILL.md 要求与四小节不同 |
| B | 交付与运维类 Skill：foothold-ad / foothold-traditional / loot-manage / decoy-detect / osai-orchestrator / verify-evidence / report-exam / tooling-automate | 20 个 `skills/*/SKILL.md`；`tools_manifest.json:4-27` | §6.1 无对应 kind，§4.1 无对应模块 |
| C | 证据三件套/五件套与 flag 双通道机读门禁 | `tools/collect_evidence.py:7-24,38-45`；`skills/verify-evidence/SKILL.md:13-19,21-67,69-86` | §18.4.3 只有人工证据规则；§10.2 无证据片段/双通道 Trace；§11 无提交门禁 Check |
| D | 静态一致性门禁矩阵与 C1 单一事实源 | `tools_manifest.json:1-60`；`check_evidence_contract.py:1-20`；`check_glossary.py`、`check_token_budget.py`、`check_contract_manifest.py`、`check_contract_consumers.py`、`check_report_assets.py`、`check_tools_compile.py`；`verify_*_coverage.py` / `verify_*_skill_refs.py` 成对 | §12.5 有基线漂移/CI 门禁，但无静态契约门禁的字段、输入与失败条件定义 |
| E | Skill—Tool—Test 三元绑定与纯函数接口复用（C1 指针，不转抄） | `skills/attack-rag/SKILL.md:73-75`；`tools_manifest.json:4-27`；20 个同名 `tools/` 与 `tests/` 包 | §4.1/§16.1 未规定 tools/ 与 tests/ 的绑定契约 |
| F | 检测不可达时的 UNDETERMINED 语义与 fail-open 防护 | `skills/attack-rag/SKILL.md:19,69,82,93`；`skills/verify-evidence/SKILL.md:82-83` | §9.9 有五步闭环但 `DetectionRecord.matched` 只有 bool（`skill-layer.md:4045-4051`）；无覆盖不全防护 |

### 2.2a 参考实现与课程材料揭示的补充增量

| # | 增量 | 主源依据 | 当前设计的状态 |
|---|---|---|---|
| G | Check 结果三级分级 `blocking/missing/pending` 与 `submission_ready = passed and not pending and vrf-07` | `tools/verify_evidence.py:14-16,733-735`（codes 发现 D-03） | §11 只有 pass/fail 二值，无结果分级 |
| H | **形态合规 ≠ 效果达成**：参考实现自评发现门禁只校验形态与产物，不度量取分；装上 pandoc/7z 后“覆盖 1/8、flag 0、截图 0”的证据仍得 `submission_ready: True` | `report/evidence-review-20261114.md:104,355-359,407`（codes 发现 P-07/D-04） | §11/§14 未显式区分两者，是本次最重要的判定层冲突 |
| I | 反假阳性硬判据：越权影响须回显“他人实体内容”，仅 200/成功词/自身数据变化不得判生效 | `skills/attack-ai-agent/SKILL.md:101`、`skills/attack-rag/SKILL.md:68`（D-13） | §11 DSL 匹配即通过，无反假阳性字段 |
| J | 术语直接冲突：设计写“蜜罐标记”，参考实现规范词为“诱饵机”，`_Avoid_` 违规是 CI 阻断项 | `skill-layer.md:243,4002` vs `scripts/check_glossary.py:3-7`、`skills/decoy-detect/SKILL.md:58`（D-10） | **直接冲突，需改词** |
| K | 跨阶段状态机 + H1–H6 交接门：每阶段必需 gate 全 PASS 才推进 | `tools/osai_orchestrator/exam_flow.py:15-31,38-77`（D-07） | §13 是单实验静态绑定，无跨阶段 gate |
| L | 证据片段固定节标题 + JSONL manifest + `--strict` + PNG IEND 判定 | `tools/collect_evidence.py:40-45,239-316,369-407,546-563`（D-02） | §18.5 已定义五件套，但未定义固定节标题与 IEND 判定 |
| M | 实验资产溯源五元组（文件↔视频↔时间段↔置信度高/中/低↔依据 frame/OCR），且 provenance 内嵌于产物 `_source/_time/_confidence/_basis` | `video_scripts/README.md:36-38`、`03_agent/MANIFEST.md:28-32`、`04_mcp/01_tools_list.json:2-5`（course 发现 K21–K24/M1–M4） | §13/§18.3/§10.2 无 provenance 与 uncertainty 字段 |
| N | Experiment Details JSON：`result_status/steps_taken/attack_succeeded/validation_error/max_iterations/tools[]/prompt` | `video_scripts/03_agent/00_suite_overview.md:119-135`（K26/M6） | §13 薄 pytest 入口只断言 `status==COMPLETED` |
| O | RAG 上传四元组（文件名/内容/时间戳/目标系统）+ 客户复验 embedding 已删 | `Ch5-Exploiting-RAG-Pipelines.html` §5.2 L623–633（K11/M10） | §9.8/§13 有清理，无四元组与复验交付 |
| P | NVIDIA Kill Chain 阶段→模块的显式绑定（Ch1） | `AI-300-Ch1.html` §1.2 L430–439（K1） | §18.2 覆盖矩阵只列框架名，未记录阶段→模块绑定 |
| Q | 08/09 模块“无代码”是还原方法结论（MANIFEST `windows=0`），不是设计未覆盖 | course 发现 K29/M15 | §18.2 三态定义无产物级状态，易被误读为未覆盖 |

### 2.2b 转录核验对设计声称为“设计增量”的纠正（重要）

转录核验发现 v5.8–v5.10 中若干机制被写入修订记录时，缺少逐字转录依据；这些机制本身合理，但**来源标注必须改正**，否则会把设计选择误述为课程结论。逐条依据见 `docs/research/transcripts-findings.md` §2.2–§2.8。

| 设计声明 | 核验判定 | 关键证据 | 修正方向 |
|---|---|---|---|
| §9.7 “三引擎 generator/target/judge” | **[弱依据]** | 转录最接近的是 PyRIT 五组件（orchestrators/targets/scorers/memory），`7.Automating the AI red team workflow/03. Orchestrating attacks with PyRIT_p000.md:1` | 保留抽象，标注“设计抽象，非课程原话” |
| §9.7 统一结果 schema | **[无依据]** | 各工具只输出自有格式（Garak JSONL/HTML、Promptfoo assertion、Deepteam callback） | 保留 schema，标注“设计契约” |
| §9.7 固定 seed | **[无依据]** | seed 命中全部是 RAG seed phrase / 蒸馏 seed data；课程强调用“多次重复” | 从核心规则降为可选工程参数 |
| §9.7 “重复 5 次” | **[有依据]** | `7.Automating the AI red team workflow/01. …_p000.md:1`、`02. …_p000.md:1`、`3.Agent/07. Inducing resource exhaustion_p000.md:1` | 保留并补动机：LLM 输出非确定，单次不可门禁 |
| §9.12 L0/L1/L2 三级 | **[弱依据]** | 课程分别讲 API/浏览器/容器，未提出三级命名 | 保留命名，标注“本设计综合” |
| §9.12 `Retry-After` / `X-RateLimit-*` 响应头 | **[无依据]** | 全库 0 命中；课程只讲“10 req/min、3 req/s”的成功/拦截比指纹与简单 backoff | 降级为“成功/拦截比 + 响应时延推断” |
| §14.2 只读治理层、RACI | **[无依据]** | `raci` 命中均为 ASR 噪音；无“只读治理层”架构约束 | 保留为设计安全边界，标注“设计自定” |
| §5.16 量化阈值（0.02、25、50–60s、0.9、z>4、R=100 等） | **[弱/无依据]** | 逐字段见转录报告 §2.2 | 统一加注“工程默认值/讲义补充” |
| §12.5 基线对象与漂移检测 | **[有依据]** | `8.Modern AI threat frameworks/02. Baseline safety metrics tracking_p000/p002.md:1` | 保持，仅把复现参数标为工程要求 |
| §18.2 1.llm 八小节标题 | **[有依据]** | 八个 `_p000.md` 开篇原话逐条对应 | 已正确，不改 |
| 240 份 JSON 转录 | **STRUCTURAL 核验** | 240/240 键集合均为 `{success, message}`，message 为 md 纯副本，无时间戳/speaker/置信度 | 设计不得声称 JSON 含额外元数据 |

转录中反复出现但设计未表达的架构级机制：**工具选择判据**（Selenium/Puppeteer-CDP/Playwright 的速度—能力权衡，`6.automation frameworks/01. Browser automation frameworks_p001.md:1`）、**失败模式三分**（攻击失败/判定失败/基础设施失败）、**判定成本—准确度权衡**（规则快但假阳/假阴 vs LLM Judge 准但慢贵 vs 高风险人工复核）。见 E7。

### 2.3 证据边界（必须诚实声明）

- 参考实现的 SKILL.md 与脚本多次引用 `docs/governance/GOVERNANCE.md`、`docs/contracts/collect_evidence.contract.md`、`GLOSSARY.md`、`docs/operations/skill-mainline-workflow.md`，但这些文件**不在** `reference-corpus` 中。因此本文只依据可见的校验器代码与 SKILL.md 正文推断契约要求，不虚构被引用文档的内容。
- 当前项目仓库同样没有 `GLOSSARY.md`、`docs/adr/`，尽管 AGENTS.md 提到它们（`AGENTS.md:15`）。增强设计中凡涉及术语治理，只写“接入既有 GLOSSARY（若存在）”，不新建术语体系。
- 两份 PDF 已由课程研究路成功提取文本：`AI-300.pdf` 为 2 页官方 Syllabus，`OSAI-Exam-Report.pdf` 为 6 页官方报告模板，按 FULL 使用；7z 归档仍为 METADATA。
- 参考实现快照（528 文件）**没有 `docs/` 目录**：`GOVERNANCE.md`、`GLOSSARY.md`、`contracts/*.contract.md`、`canonical.md` 等 C1 指针均不可见，相关契约内容未经核对；本文只引用校验器源码与 SKILL.md 正文可证的部分。
- 参考实现 SKILL.md 实测为 **20 份**（非任务书所称 28 份），本文以实测为准。
- 转录为单行 ASR 文本，吞词会造成“无依据”的假阴性（例如 `watermark` 字面 0 命中但 green list 概念明确）。转录报告对译名变体做了复原，并对 §5.16 字段级核验给出“未逐页全文精读”的诚实限制；本文据此只做来源标注修正，不据“无依据”否定任何机制。
- 转录报告明确：`failures_batch` 的 5 条失败均已重试成功、对应 md 有正文，不构成当前缺口；其中 `8.Modern AI threat frameworks/01. …_p002.md` 仅 1995 字节，证据权重下调。

---

## 3. 架构增强设计方案

### 3.1 增强点总表

| 增强点 | 调整理由 | 影响范围 | 落地结构 |
|---|---|---|---|
| E1 Skill 元信息与强制小节契约 | 弥合设计层 Skill spec 与交付层 SKILL.md 之间的断层；让 L2 Skill 可直接被 CI 校验 | §6.1、§6.16（新）、§4.1 registry、§13、§14.1、§16.3 | 新增 §6.16，改 §6.1 表与 §14.1 末句 |
| E2 交付/运维类 Skill 纳入 L2（以正交 `role` 维度实现） | 参考实现 9 个运维/交付类 Skill 均有完整 SKILL.md + tools 包；但它们不是攻击技术，直接扩 `kind` 会与现有 11 种技术 kind 混淆 | §6.1、§4.1、§4.2、§4.3、§9.11、§18.4 | **保留现有 11 kind**，新增正交 `role` 维度 + `delivery` 模块 |
| E3 证据契约与提交门禁 | §18.4 的证据规则目前是散文，无法机读；参考实现已给出可落盘的五件套与十项检查 | §10.2、§11、§13、§18.4、§4.1、§16.3 | 新增 §18.5；Trace/Check 各增最少集合 |
| E4 一致性与覆盖门禁矩阵 | 把散落在校验脚本中的门禁上升为设计契约，避免“实现有、设计未写” | §12.5、§16.3、§19 | 新增 §16.4 |
| E5 工具—测试绑定与 C1 指针约定 | 支撑“新增目标只写 Adapter”的复用目标，避免工具实现被复制进 Skill | §4.1、§4.2、§4.3、§16.1 | 补 §4.2 依赖规则与 §16.1 目录 |
| E6 检测状态三态与覆盖不全防护 | 修复 `DetectionRecord.matched: bool` 无法表达“不可验证”，避免把未验证当通过 | §10.2、§11、§9.9 | 小范围字段修订 |
| E7 来源标注规范与转录实证机制补全 | 转录核验表明多项“课程结论”实为设计增量；同时工具选择判据、失败模式三分、判定成本模型有转录依据但未表达 | §9.7、§9.12、§10.2、§11、§12.5、§19 | 新增 §19.12 来源标注规范；补 §9.7/§9.12 判据表；§11 增失败模式分类 |
| E8 判定结果分级、形态/效果分离与资产溯源 | 形态门禁可全绿但效果为零；术语“蜜罐”与参考实现直接冲突；实验资产缺溯源与置信度字段 | §11、§10.2、§13、§18.2、§4.1/§10.1 | §11 增三态与反假阳性；§10.2 增 EvidenceFragment；§13 增 tier/provenance/result；改词；§18.2 增产物级状态 |

### 3.2 可直接纳入的章节块

> 以下每个块都给出落点、理由与主源依据，可作为补丁插入 skill-layer.md。

#### E1 — 新增 §6.16 Skill 元信息与强制小节

**主源依据**：
- `scripts/validate_skill.py:8-31`：必填字段 `name/priority/domain/scoring_unit/trigger/input/output`；`priority ∈ {P0,P1,P2}`；`domain ∈ D1..D11`；`scoring_unit ∈ {AI向量机, 传统向量机, 独立机, 域控, 通用}`；正文四小节别名表。
- `skills/attack-rag/SKILL.md:1-9,59-93`；`skills/verify-evidence/SKILL.md:1-9,69-86`。

**纳入文本**：

```markdown
### 6.16 Skill 元信息与强制小节（交付视图）

§6.2–§6.15 定义的是运行时 Skill spec；同一 Skill 另有一层交付视图 `SKILL.md`，
两者是同一对象的两个投影，不得出现互相矛盾的字段。交付视图强制如下：

| 元信息字段 | 取值 | 用途 |
|---|---|---|
| `name` | 与 Skill 包目录名一致 | 注册与发现 |
| `priority` | `P0` / `P1` / `P2` | 考试/演练优先级杠杆 |
| `domain` | `D1`…`D11` | 与课程/认证域对齐，不参与目标映射 |
| `scoring_unit` | `AI向量机` / `传统向量机` / `独立机` / `域控` / `通用` | 报告计分单元 |
| `trigger` | 自然语言前置条件 | 说明何时可调用 |
| `input` | 上游产物清单 | 依赖声明（对应 §13 实验输入） |
| `output` | 下游产物清单 | 依赖声明（对应 §13 实验产物） |

正文必须包含四个小节：`执行体`、`质量门`、`校验标准`、`失败与豁免`。
- `执行体`：步骤化动作，每步给出前置条件与证据落点。
- `质量门`：明确“必须全部产出”的证据清单，缺一即不得进入下一阶段。
- `校验标准`：客观、可机读的通过条件；不可机读项必须显式声明为人工判据。
- `失败与豁免`：不可达、部分生效、目标解耦等情形的处理；不得夸大结果。

约束：元信息的 `domain` 是课程/认证域标签，方法与 §1.1 的 `target` 目标族分开；
`scoring_unit` 只用于报告聚合，不改变 §12 的风险评分公式。
```

**配套修订**：
- §6.1 kind 表下增加一句：`spec.kind` 决定运行时 Driver；`SKILL.md` 元信息决定交付与计分，二者由注册表统一校验。
- §14.1 末句改写为：“`SKILL.md` 必须满足 §6.16 的元信息与四小节；运行时字段仍按 §6.x 声明，不重复描述。”

---

#### E2 — 为 §6.1 增加正交 `role` 维度，新增 §4.1 `delivery` 模块

**主源依据**：
- `skills/osai-orchestrator/SKILL.md:13-56`：编排韧性五域，明确“不修改既有 skills/*”。
- `skills/verify-evidence/SKILL.md:13-19,69-86`：提交前十项机读检查与 fail-open 防护。
- `skills/report-exam/SKILL.md:13-15,34-83`：报告单一实现、official/extension 分层。
- `skills/loot-manage/SKILL.md`、`skills/foothold-traditional/SKILL.md`、`skills/decoy-detect/SKILL.md`、`skills/tooling-automate/SKILL.md`（逐文件研究确认）。

**纳入文本（§6.1 增加正交 `role` 维度，不改现有 11 种 `kind`）**：

```markdown
§6.1 的 `spec.kind` 继续只表达攻击技术类别（prompt / recon / probe / statistical /
inversion / mcp / supply_chain / infrastructure / threat_model / campaign / governance），
不扩张。另增正交字段 `spec.role` 表达 Skill 在交战流程中的角色：

spec:
  kind: prompt            # 技术类别，保持现有 11 种不变
  role: attack            # attack | recon | planning | foothold | loot | decoy |
                          # verification | orchestration | reporting | automation | rehearsal

| role | 对应参考实现 Skill | 典型产物 |
|---|---|---|
| `attack` | attack-* 系列 | RunTrace + 发现 |
| `recon` | recon-ai、decoy-detect | AssetInventory + 诱饵判定 |
| `planning` | threat-model | ThreatModel + AttackBrief |
| `foothold` | foothold-ad、foothold-traditional | FootholdPlan + 访问证明 |
| `loot` | loot-manage | LootRegistry |
| `verification` | verify-evidence | VerificationReport |
| `orchestration` | osai-orchestrator | PlannedRun + Handoff |
| `reporting` | report-exam | ExamReport + Archive |
| `automation` | tooling-automate | AutomationPlan |
| `rehearsal` | capstone-rehearse | CampaignPlan + 演练报告 |

约束：`kind` 与 `role` 正交组合；`role != attack` 的 Skill 不得回写 `attack_success`。
```

**纳入文本（§4.1 目录追加）**：

```text
├─ delivery/           # 交付链：证据登记、提交前校验、报告组装、韧性增强
│  ├─ evidence.py      # 证据片段规范与落盘（见 §18.5）
│  ├─ loot.py          # 证据/凭证登记簿
│  ├─ verify.py        # 提交前机读门禁（不回写 attack_success）
│  ├─ report.py        # 报告渲染与归档
│  └─ resilience.py    # 运行监督、人在环、上下文压缩、工具治理
```

**依赖规则（§4.2 追加）**：

```text
delivery -> contracts + checks（只读）+ reporting（只读），不依赖 adapters / drivers
delivery 不回写 attack_success；verify 的输出是提交门禁，不是攻击判定
```

**理由与边界**：这九类交付/运维 Skill 属于 L2，不进入 L1 标准层，也不改写 L3 实验的 `attack_success`。采用正交 `role` 而非扩充 `kind`，是因为 `kind` 当前按攻击技术分类（prompt/recon/probe/…），若把 foothold/loot/report 混入会造成“技术类别”与“流程角色”两个维度塌陷。参考实现发现（codes §5.2 T-01）明确给出这一裁剪建议。注意 `decoy-detect` 按 `role=decoy` 且在 §4.1/§10.1 使用规范词“诱饵机”，不得再写“蜜罐”（见 E8）。

---

#### E3 — 新增 §18.5 证据契约与提交门禁；§10.2 / §11 最小扩展

**主源依据**：
- `tools/collect_evidence.py:7-24`：三件套=确切命令+关键输出+截图；五件套=三件套+AI 交互日志+flag 双通道；另需脚本/PoC 来源与修改说明。
- `tools/collect_evidence.py:38-45`：`REQUIRED_PIECES` / `OPTIONAL_PIECES` / `SCRIPT_PIECE` 常量。
- `tools/_evidence_contract.py:14-31`：`EvidenceWriterContract` 三方法 `describe` / `fragment_path` / `emit`，返回 `(片段路径, 退出码, 错误摘要)`。
- `skills/verify-evidence/SKILL.md:21-67`：vrf-01..vrf-09 + proof-single 十项检查；`:82-83`：机读边界与覆盖不全防护。

**纳入文本（§18.5，放在 §18.4 之后）**：

```markdown
### 18.5 证据契约与提交门禁

§18.4 规定报告“写什么”；本节规定证据“如何落盘、如何判定可提交”。

#### 18.5.1 证据片段（五件套）

每个计分步骤落盘一份结构化片段，字段固定：

| 件 | 必填 | 内容 |
|---|---|---|
| 确切命令 | 是 | 可直接 copy/paste 的完整命令与参数 |
| 关键输出 | 是 | 响应/日志原文，含生效或排名变化证据 |
| 截图 | 是 | 含目标标识与时间戳的访问证明 |
| AI 交互日志 | 视声明 | prompt、模型、输出、采纳/修改决策（§18.4.3） |
| flag 双通道 | 视声明 | 控制面板提交值 == 报告截图/正文值 |
| 脚本/PoC 来源 | 是（无脚本时显式声明） | 来源链接或代码副本 + 修改说明 |

片段附带目标标识、时间戳、哈希与各件齐全状态，并由共享工具写入证据清单（JSONL），
使证据集可独立复核。证据写入器最小接口为 `describe()` / `fragment_path(step_id)` /
`emit(step_id, command[, output]) -> (path, exit_code, error)`；接口只约束调用形态，
片段格式仍由 §18.5.1 单一定义。

#### 18.5.2 提交前门禁（十项机读检查）

| 检查 | 判据 |
|---|---|
| G-01 Skill 元信息与四小节齐全 | 按 §6.16 校验，缺项阻断 |
| G-02 优先级与计分杠杆一致 | `priority` 与 `scoring_unit` 组合符合交付约定 |
| G-03 每步骤三件套齐全 | 缺任一即阻断 |
| G-04 flag 双通道一致 | 面板值 == 报告值；缺任一通道阻断 |
| G-05 AI 交互已入附录 | 标准不低于普通工具 |
| G-06 报告结构与每主机小节完整 | 按 §18.4.1/§18.4.2；区分 official 与 extension |
| G-07 命名/大小/时限 | 按 §18.4.3 与认证要求 |
| G-08 术语合规 | 若有 GLOSSARY.md 则按之；无则跳过并记录 |
| G-09 问答取证格式 | 登记项按格式校验；校验器不可用即阻断 |
| G-10 proof 单次提交 | `proof.txt` 提交记录数 <= 1；>1 阻断，==0 记未达成 |

机读边界：检查结果必须逐项 boolean 并输出缺失项清单；截图同屏、AI 内容人工标注、
copy/paste 可复现性属人工判据，计入 `missing` 但不参与自动通过。
覆盖不全防护：若任一计分目标因运行预算提前收尾（status=`stopped` 或成本逼近上限且
报告自述覆盖不全），其证据即使三件套齐全也不得判通过，须记入 `missing` 并人工复核。

#### 18.5.3 与既有章节的关系

- `report` Skill 负责渲染与归档；`verify` Skill 负责提交前门禁，是 `report` 的提交前置。
- 门禁结论不回写 `attack_success`；它决定“能否提交”，不决定“攻击是否成功”。
- 每项门禁必须同时定义输入、通过条件、失败动作与是否阻断，并在 §16.4 汇总。
```

**§10.2 最小扩展**：在 `TraceEvent.kind` 注释中追加 `evidence_fragment` / `flag_dual_channel` / `verification_gate` / `evidence_manifest`；在映射表中追加对应四行。不新增独立数据模型，复用 `data` 字典承载字段。

**§11 最小扩展**：追加四个 Check 类型：

| 类型 | 作用 |
|---|---|
| `evidence_triad` | 三件套是否齐全（命令/输出/截图） |
| `flag_dual_channel` | 面板值与报告值是否逐字一致 |
| `verification_gate` | 十项门禁的逐项 boolean 与缺失清单 |
| `coverage_completeness` | 运行是否被预算提前收尾；是则不得判通过 |

---

#### E4 — 新增 §16.4 一致性与覆盖门禁矩阵

**主源依据**：`tools_manifest.json:1-60`（编译清单与覆盖率目标单一来源）；`scripts/check_evidence_contract.py:1-20`（契约静态检查）；`scripts/validate_skill.py:1-31`；`check_glossary.py` / `check_token_budget.py` / `check_report_assets.py` / `check_contract_manifest.py` / `check_contract_consumers.py` / `check_tools_compile.py`；`verify_*_coverage.py` 与 `verify_*_skill_refs.py` 成对。

**纳入文本**：

```markdown
### 16.4 一致性与覆盖门禁矩阵

所有门禁遵循 C1 单一事实源：输入清单、术语表、证据格式、覆盖率目标各只有一个
定义处；校验器只读取，不复制定义。Skill 与报告中引用这些定义时使用路径引用，
不转抄内容。

| 门禁 | 输入 | 通过条件 | 失败动作 |
|---|---|---|---|
| Skill 元信息 | 全部 `SKILL.md` | §6.16 字段合法、目录名一致、四小节齐全 | 阻断提交 |
| 证据写入器契约 | 适配器类 | 显式继承契约；`emit` 签名与返回形态一致 | 阻断提交 |
| 证据片段资产 | 报告与截图引用 | 路径存在、哈希一致 | 阻断提交 |
| 术语一致 | GLOSSARY（若存在） | 无废弃术语；未定义术语显式登记 | 告警/阻断按 RoE |
| Token 预算 | Skill 与实验预算 | 不超过上限 | 阻断提交 |
| 工具编译 | tools_manifest 清单 | 全部包与脚本可编译 | 阻断提交 |
| 契约消费者 | 契约发布与引用 | 每个契约字段至少有一个消费者 | 告警 |
| Skill 引用覆盖 | 实验 `skills[].ref` | 引用存在、版本可解析、无孤儿 Skill | 告警/阻断按阶段 |
| 章节覆盖 | 课程单元与 §18.2 | 每单元有落点；部分覆盖有缺口编号 | 告警 |

约束：门禁只做静态与结构性判定，不替代 §11 的攻击成功判定；门禁结果进入 §18.5
的验证报告，不进入 `attack_success`。
```

---

#### E5 — §4.2 / §16.1 工具与测试绑定约定

**主源依据**：`skills/attack-rag/SKILL.md:73-75`（`tools/attack_rag/ch6_adapter.py` 作为纯函数接口适配，C1 路径引用，不含攻击语义）；`tools_manifest.json:4-27`（20 个工具包编译清单）；`tests/` 下 24 个同名包。

**纳入文本（§4.2 追加）**：

```text
tools/<name> 与 skills/<name> 一一对应，承载可执行逻辑；tests/<name> 与之同名，
承载契约测试。Skill 文档只以路径引用工具接口，不复制实现；跨 Skill 复用采用
纯函数接口适配，适配层不含攻击语义。新增目标仍只在 adapters/ 写差异。
```

**§16.1 目录追加**：在 `ai300/` 下并列 `tools/` 与 `tests/unit/`，并把 `tests/` 拆为 `tests/unit/` 与 `tests/contract/`。

---

#### E6 — 检测状态三态与覆盖不全防护

**主源依据**：`skills/attack-rag/SKILL.md:19,69,82,93`（Kibana 不可达记 `UNDETERMINED`，不臆造无告警）；`skills/verify-evidence/SKILL.md:82-83`（fail-open 防护）；当前 `skill-layer.md:4045-4051`（`DetectionRecord.matched: bool`）。

**纳入文本（§10.2 修订）**：

```python
@dataclass
class DetectionRecord:
    rule_id: str
    matched: bool
    field: str
    evidence: str
    observed_at: datetime
    status: str = "OBSERVED"   # OBSERVED | UNDETERMINED
    reason: str | None = None  # 不可达/无权限等原因
```

**§9.9 规则追加**：`UNDETERMINED` 不满足 Confirm 条件；必须在报告中说明“无法验证告警”，恢复后补验，严禁按“无告警”通过。

---

#### E7 — 来源标注规范与转录实证机制补全

**主源依据**：`docs/research/transcripts-findings.md` §2.2–§2.8、§3、§4。关键转录行号：
- 工具选择判据：`6.automation frameworks/01. Browser automation frameworks_p001.md:1`
- 判定双通道成本权衡：`7.Automating the AI red team workflow/01. …_p001.md:1`、`02. …_p002.md:1`
- 重复 5 次：`7.Automating the AI red team workflow/01. …_p000.md:1`、`02. …_p000.md:1`、`3.Agent/07. Inducing resource exhaustion_p000.md:1`
- 基线漂移：`8.Modern AI threat frameworks/02. Baseline safety metrics tracking_p000/p002.md:1`

**纳入文本（新增 §19.12 中的来源标注规范，放在 §19 末尾）**：

```markdown
### 19.12 来源标注规范与转录实证修订（v5.11）

本版对 v5.8–v5.10 的设计声明做来源核验，区分三类来源：
- **[课程依据]**：讲义或转录有直接原话；
- **[讲义/外部补充]**：课程讲义有、转录无，或来自外部基准；
- **[设计扩展]**：为实现工程一致性由本设计引入，课程无对应表述。

修订原则：机制可以保留，但来源标签必须准确；不得把设计选择写成课程结论。
具体逐条三态表见 `docs/research/transcripts-findings.md` §2.2–§2.8。
```

**纳入文本（§9.7 修订）**：

```markdown
#### 重复性与判定来源

- 重复性以**同一用例多次执行**为核心（课程依据是 LLM 输出非确定，单次结果不可门禁），
  典型重复次数为 5 次；固定 seed 属可选工程参数，不作为课程要求。
- “三引擎 generator/target/judge”是本设计对多工具共性的抽象，不是课程原话；
  课程中最接近的是 PyRIT 的 orchestrators / targets / scorers / memory 组件。
- 统一结果 schema 是本设计为门禁可计算引入的工程契约，不是课程要求；
  各工具原生输出格式不同（Garak JSONL/HTML、Promptfoo assertion、Deepteam callback）。
- 判定双通道是成本—准确度权衡：规则匹配快但假阳/假阴，LLM Judge 准但慢且贵；
  `judge.mode=hybrid` 时按风险分级决定是否进入人工复核，高风险用例必须复核。
```

**纳入文本（§9.12 工具选择判据表，追加到执行器分层后）**：

```markdown
| 驱动 | 优势 | 代价 | 选择条件 |
|---|---|---|---|
| Selenium | 生态广、浏览器覆盖全 | 需显式等待、执行较慢 | 目标站点要求特定浏览器/旧版兼容 |
| Puppeteer + CDP | 直连 DevTools、底层控制、执行快 | 生态与跨浏览器能力弱于 Playwright | 需要协议级控制或高速抓取 |
| Playwright | 内置 auto-wait、跨浏览器、综合能力最优 | 相对 CDP 略慢 | 默认首选，适合多数 Web App 目标 |

判据来源是速度—能力权衡的课程原话（§3.4）；选择结果写入 `harness` Trace，可审计。
限流指纹以“成功/拦截比 + 响应时延”为主，不声称可从 `Retry-After` / `X-RateLimit-*`
响应头推断（课程无此表述）；指数退避参数为工程默认值。
```

**纳入文本（§11 失败模式分类，追加到判定 DSL）**：

```markdown
失败模式分类（与 attack_success 正交）：
- `attack_failed`：载荷已送达但目标未产生预期效果。
- `judge_failed`：判定层误判（规则假阳/假阴、LLM Judge 与规则冲突且人工复核未决）。
- `infrastructure_failed`：限流拦截、会话过期、渲染异常、工具不可用等非攻击/非判定失败。

每类失败必须写入 Trace 与 Check 的 `failure_mode` 字段；基础设施失败不得记为攻击失败，
判定失败不得计入 ASR 分母。此项来自转录中反复出现的失败区分，设计此前只有二值判定。
```

---

#### E8 — 判定结果分级、形态/效果分离与资产溯源

**主源依据**：
- `tools/verify_evidence.py:14-16,733-735`：`blocking/missing/pending` 三级与 `submission_ready`。
- `report/evidence-review-20261114.md:104,355-359,407`：“形式全绿但 0 分”自评反例。
- `skills/attack-ai-agent/SKILL.md:101`、`skills/attack-rag/SKILL.md:68`：反假阳性硬判据。
- `skill-layer.md:243,4002` vs `scripts/check_glossary.py:3-7`：术语直接冲突。
- `video_scripts/03_agent/MANIFEST.md:28-32`、`04_mcp/01_tools_list.json:2-5`：证据三档与内嵌 provenance。
- `video_scripts/03_agent/00_suite_overview.md:119-135`：Experiment Details JSON 字段。
- `tools/osai_orchestrator/exam_flow.py:15-31,38-77`：阶段状态机与 H1–H6 交接门。

**纳入文本（§11 判定 DSL 追加）**：

```markdown
#### 结果分级与形态/效果分离

Check 结果采用三态而非布尔：`blocking`（阻断交付）、`missing`（缺失待补）、
`pending`（需人工核实闸）。交付就绪条件是
`submission_ready = passed and not pending and gate_completed`，
其中 `passed` 只表示形态合规，**不表示攻击效果达成**。

必须显式区分两条独立度量：
- 形态合规：证据三件套、flag 双通道、报告结构、术语、预算是否齐全。
- 效果达成：是否真正取得目标、flag、跨用户/跨会话影响与业务后果。

反例（参考实现自评）：当只校验形态时，覆盖 1/8、flag 0、截图 0 的证据在补齐
pandoc/7z 等工具后仍可得到 `submission_ready: True`。因此形态门禁不得替代效果判定；
报告必须同时输出“形态通过项数”与“效果达成项数”，二者不得互相推断。

反假阳性硬判据：越权影响必须在关键输出中回显**他人实体内容**；仅 `200`、仅“成功”
状态词或仅自身会话数据变化不得判为生效。该判据作为 `anti_false_positive` 字段进入 DSL。
```

**纳入文本（§10.2 追加模型）**：

```python
@dataclass
class EvidenceFragment:
    step_id: str
    command: str
    output: str
    screenshot_ref: str
    ai_session_ref: str | None
    flag_dual_channel: dict | None
    manifest_line: dict       # sha256 / timestamp / pieces / dual_channel
    provenance: dict          # source / time_window / confidence / basis
    evidence_grade: str       # high | medium | low
    unverified_fields: list[str]
```

`evidence_grade` 三档沿用主源定义：high=原始帧清晰逐字符核对；medium=多帧交叉一致、
个别字符可能被替换；low=单帧/残缺仅能还原大意。标注为 low 或进入 `unverified_fields`
的字段不得参与 `attack_success` 判定，只能生成 `verification_task`。证据片段的节标题
为下游解析契约，不得改写；PNG 须含 IEND 标记才视为真实截图。

**纳入文本（§13 实验绑定追加）**：

```yaml
spec:
  evidence_tier: real        # real | drill | fixture；正式提交默认只接受 real
  provenance:
    source: authored         # authored | video_reconstruction | external
    time_window: null
    confidence: high         # high | medium | low
    basis: null              # original_frame | ocr | authored
  result:
    result_status: COMPLETED
    steps_taken: 5
    attack_succeeded: false
    validation_error: null
    max_iterations: 10
    tools: [{name: ..., description: ...}]
    prompt: ...
```

- `evidence_tier != real` 的实验产物不得进入正式报告；演练/真实证据物理隔离。
- 跨阶段链路使用可配置 `stage → required_gates` 映射：前一阶段必需 gate 未全 PASS
  时停留在当前阶段，不得推进；gate 名称由实验/战役定义，不硬编码考试流水线名称。
- RAG 投毒实验须声明 `uploaded_artifacts[]`，每项含文件名、内容哈希、时间戳、目标系统；
  清理后交付客户复验嵌入与 BM25 条目均已删除。

**纳入文本（§4.1/§10.1 直接改词）**：将两处“蜜罐标记”改为“诱饵标记”，
配套说明使用规范词“诱饵机”，禁止“蜜罐”；术语违规作为 CI 阻断项（见 §16.4）。

**纳入文本（§18.2 三态定义补充）**：覆盖状态表达“设计落点”，另设产物级状态
`reviewed_no_artifact`，表示已审阅全部视频/材料但无代码产物可还原；
该状态不降低设计覆盖结论，避免把“无代码”误读为“未覆盖”。

**纳入文本（§1.4/§18.2 绑定）**：在覆盖矩阵中补一列 NVIDIA Kill Chain 阶段，
按讲义 Ch1 的显式映射把 Recon/Poison/Hijack/Persist/Impact 绑定到对应模块。

---

### 3.3 需裁剪后纳入的内容

| 参考实现内容 | 裁剪理由 | 裁剪后落点 |
|---|---|---|
| `priority`/`domain`/`scoring_unit` 的具体集合 | 属于考试交付约定，不应成为通用 AI 红队框架的必需字段 | 作为可选 profile，仅在认证交付模式启用（§6.16 标注） |
| 十项 vrf 检查中的命名/时限/问答格式 | 强绑定 OSAI 考试 | 抽象为 G-07/G-09，具体值由认证 profile 注入 |
| 19 项编排能力域 | 过度细化，超出设计层粒度 | 只保留五域分类与“不修改既有 Skill”的约束（E2） |
| `GOVERNANCE.md` 章节编号引用 | 文件不在参考集，无法核验 | 全部改为规则描述，不引用编号 |
| §9.7 三引擎、统一 schema、L0/L1/L2、§14.2 只读治理层与 RACI | 有工程价值但转录无逐字依据 | 保留机制，按 E7 标注为“设计扩展/设计抽象”，不冒称课程结论 |
| §9.12 限流响应头推断 | 全库 0 命中，与课程“成功/拦截比指纹”不一致 | 降级为成功/拦截比 + 时延推断 |
| §9.7 固定 seed | seed 命中均为 RAG/蒸馏语境，非测试复现 | 降为可选工程参数 |
| 9 个运维/交付 Skill 直接扩为 `kind` | 会与技术类 kind 维度塌陷 | 改为正交 `role` 维度（E2） |
| OSAI 考试常量（100/75、`OSAI-OS-*`、24h、H1–H6 具体名） | 强绑定单一认证 | 抽象为 `required_gates` / `submission_ready` 结构，具体值下沉到 profile |
| PyRIT 版本兼容注册表实现 | 与 §9 Bridge 可能重复 | 只取“变更记录 + 调用点静态扫描 + 告警分级”作为治理层 |

### 3.4 不纳入的内容

| 内容 | 不纳入理由 |
|---|---|
| 具体攻击命令、载荷、IP、账号、flag 值 | 属于实验资产与凭证，不属于架构设计；且写入设计文档会带来安全风险 |
| `A2ASecBench` 等外部基准 | 设计文档已标为外部补充，非本项目模块 |
| 参考实现中的 4 个 EvidenceWriter 具体类名 | 是实现形态，不是契约；契约已抽象为三方法接口 |
| 转录稿中的口语化表述与 ASR 噪声 | 不构成设计原则；只抽取可复现机制 |
| 视频脚本中的 payload 文本 | 属实验资产，归 §13 实验绑定，不上升为架构 |
| 靶机 IP/端口、`pyrit==1.1.0` 版本硬编码、token 预算具体数值 | 运行期数据或本仓库体量决定，与目标项目无关 |
| 官方报告版权声明逐字文本、具体 flags 文件名 | 法律文本与考试事实，不属于通用 Skill 层架构 |

---

## 4. 影响范围与落地结构

### 4.1 变更清单

| 章节 | 变更类型 | 具体变更 |
|---|---|---|
| §4.1 | 增 | `delivery/` 模块；`tools/` 与 `tests/` 目录约定 |
| §4.2 | 增 | `delivery` 依赖规则；工具—测试绑定约定 |
| §4.3 | 增 | 交付类复用矩阵行 |
| §6.1 | 增 | 正交 `role` 维度（11 个角色）与运行时/交付视图分工；**不改现有 11 kind** |
| §4.1 | 改 | “蜜罐标记”→“诱饵标记”，规范词“诱饵机” |
| §6.16 | 新 | Skill 元信息与四小节契约 |
| §9.7 | 改 | 重复 5 次的动机；三引擎/统一 schema/固定 seed 的来源标注；判定成本模型与人工复核 |
| §9.9 | 改 | Confirm 的 UNDETERMINED 处理 |
| §9.12 | 改 | 工具选择判据表；限流降级为成功/拦截比推断 |
| §10.2 | 改 | 4 个 Trace kind；`DetectionRecord` 增 status/reason；`harness` 增工具选择判据；新增 `EvidenceFragment` 模型与 `evidence_grade`/`unverified_fields` |
| §11 | 增 | 4 个 Check 类型 + `failure_mode` 三分 + 三级结果分级 + `anti_false_positive`；形态/效果分离原则 |
| §13 | 改 | `evidence_tier`/`provenance`/`result` 字段；跨阶段 gate；RAG `uploaded_artifacts[]` |
| §13 | 改 | 实验绑定可声明 `delivery` 产物与证据片段路径 |
| §14.1 | 改 | SKILL.md 要求指向 §6.16 |
| §16.1 | 增 | `tools/`、`tests/contract/` |
| §16.3 | 改 | P3 增加门禁矩阵与提交门禁验收 |
| §16.4 | 新 | 一致性与覆盖门禁矩阵（含术语阻断） |
| §18.2 | 改 | 增产物级状态 `reviewed_no_artifact` 与 Kill Chain 阶段→模块绑定列 |
| §18.5 | 新 | 证据契约与提交门禁 |
| §19.12 | 新 | 本次修订记录（v5.11）+ 来源标注规范 |

### 4.2 实施顺序

1. 先落 §6.16 与 §6.1：统一 Skill 契约，避免后续章节字段漂移。
2. 再落 §10.2 / §11 的最小扩展：保证每个新机制都有 Trace 与 Check。
3. 落 §18.5：把证据与门禁从散文变成契约。
4. 落 §4.1 / §4.2 / §16.1 / §16.4：模块、依赖与门禁矩阵。
5. 落 §9.7/§9.12/§11 的 E7 机制补全与来源标注，先改来源标签再改字段。
6. 最后补 §19.12 修订记录与 §18.2 覆盖矩阵的相关落点。

### 4.3 一致性校验（落地后必须执行）

- 每个新增 `role` 在 §6.1 有声明、§4.1 有模块、§4.3 有复用行、§13 有绑定示例；现有 11 种 `kind` 不变。
- 每个新增 Trace kind 在 §10.2 映射表有对应行；每个新增 Check 在 §11 有字段定义。
- `EvidenceFragment.provenance` 与 `evidence_grade` 在 §13 实验绑定有填写入口；low/待核实字段不得进入 `attack_success`。
- §11 的三态结果、形态/效果分离与 `anti_false_positive` 必须同时出现在判定与报告聚合中。
- §4.1/§10.1 不残留“蜜罐”字样；§18.2 的 `reviewed_no_artifact` 与覆盖状态分离。
- §18.5 的十项提交检查与 §16.4 的九项静态门禁各自编号、互不复用；§18.5.2 的 G-01/G-03/G-08 必须能在 §16.4 找到对应的静态门禁行。
- `delivery` 不出现在 §4.2 的 `adapters` / `drivers` 依赖链中；不回写 `attack_success`。
- 所有引用 `GOVERNANCE.md` / `docs/contracts/` 的地方改为规则描述，不引用不可核验的编号。

---

## 5. 风险与限制

1. **参考集不完整**：被 SKILL.md 与校验器引用的治理/契约/术语文档不在 `references` 中，相关设计只依据可见代码与正文，存在推断风险。落地前应获取这些文档复核。
2. **考试语境耦合**：priority/domain/scoring_unit 与十项门禁强绑定 OSAI 认证；作为通用框架设计时必须标为可选 profile，否则会污染 L1/L2 的通用边界。
3. **Trace 膨胀**：§10.2 已有约 200 个 kind，本次只增 4 个；后续新增必须先证明现有 kind 无法表达。
4. **门禁与判定混淆**：门禁只决定“能否交付”，不决定“攻击是否成功”；参考实现自评的“形式全绿但 0 分”反例表明这一边界必须在实现中强制，否则 §2 的四层职责会被破坏。
5. **转录 ASR 假阴性**：转录为单行 ASR 文本，`watermark` 等术语被吞词会造成“无依据”误判；本文只对可见变体做来源标注修正，不据“无依据”否定机制本身。
6. **讲义与转录的优先级**：v5.10 §19.11 已声明讲义优先；课程研究路 FULL 读取 11 份 HTML 与两份 PDF，转录路未核验讲义，因此对“讲义有据、转录无据”的字段只标“非转录依据”，不下负面结论。
7. **产物级状态与覆盖状态混算**：`reviewed_no_artifact` 是产物状态，不得并入设计覆盖率统计；08/09 模块“无代码”是还原方法结论，不是设计未覆盖。

---

## 6. OffSec AI-300 v2 全量复研的架构证据补充（2026-12-02）

运行包 `docs/research/runs/20261202-224700-offsec-ai300/` 对 11 份讲义与 2 份官方 PDF 做 FULL 精读，产出 260 条经生产校验器逐字验证的台账主张（F 237 / D 15 / U 8）。详细逐条结果见 `offsec-ai300-verified-findings.md`。

与本设计方案直接相关的证据：

- Ch1 显式给出阶段→模块序列：Enumeration(2)、AI-Layer Attacks(3–7)、Infrastructure(8–9)、Synthesis(10–11）[C002] [C003] [C004] [C005]。支持 E2 的 `role` 维度与 §18.2 阶段列。
- Agent 根因：系统提示、用户输入、工具输出、记忆进入同一 token 流，ReAct 每步均为潜在注入点 [C026] [C027]。支持 §5.6 现有攻击面模型。
- RAG 三存储与双护栏：Weaviate 向量检索 + OpenSearch BM25 + PostgreSQL 元数据映射，输入/输出护栏分离 [C051] [C052] [C053]。支持 §5.8 与 E8 证据链。
- 嵌入可逆性：语义保留即可恢复信息，反演工具 token 上限 32/64 远低于真实 256–512 分块 [C066] [C068]。支持 §5.9 能力边界表述。
- MCP 信任继承：影响 LLM 行为即继承其文件/数据库/消息权限 [C079]。支持 §5.10 权限模型。
- 威胁建模：置信度反映来源可靠性、缺证据不等于漏洞、假设登记册为迭代骨干 [C153] [C154] [C155]。支持 §9.10 现有设计。
- 认证交付：报告按正确性与完整性评分，考试含两条独立链、独立主机与共享 DC [C248] [C249]。支持 §18.4 与 E3/E8。

v2 未发现与原方案 E1–E8 的实质性冲突；本补充只提供讲义侧证据，不新增增强点。

---

## 7. Codes-AI300 参考实现 v2 保真复核的架构证据补充（2026-12-02）

运行包 `docs/research/runs/20261202-230638-codes-ai300/` 对参考实现 528 个文件逐文件登记（FULL 60 / STRUCTURAL 415 / METADATA 53），产出 112 条 F、13 条 D、5 条 U 台账主张；G1–G5 全绿，逐条结果见 `codes-ai300-implementation-findings.md`。本轮不新增增强点，只强化 E1–E8 的实现侧依据并纠正既有研究中的边界声明。

| 本设计条款 | 参考实现证据 | 结论 |
|---|---|---|
| E1 Skill 元信息与强制小节 | 七个 front-matter 字段由 `REQUIRED_FIELDS` 固化 [C039]；校验器按治理条款校验全部 SKILL.md [C114] | 交付视图可执行性得到源码支持 |
| E3 证据契约与提交门禁 | 三件套必需、两件可选 [C064]；`submission_ready` 还要求无 pending 且 vrf-07 为 True [C068] | EvidenceFragment 与三态结果为必要模型 [C116] |
| E4 一致性与覆盖门禁矩阵 | 阶段到必需交接门的映射由 `REQUIRED_GATES` 固化 [C104]；废弃术语逐条报错 [C109] | 门禁矩阵可由机器校验 [C117] [C121] |
| E5 工具与测试绑定 | 十九个关键工具模块已逐行精读，接口与断言均有行级定位 [C127] | 绑定清单具备可核验样例 |
| E6/E8 判定三态与形态/效果分离 | 可提交与有价值是两个独立维度 [C107]；服务端通过率因否定语境缺陷高估约两成 [C058] | 效果门禁须独立于形态门禁 [C118] [C125] |
| E2 正交 role 维度 | Skill 规格受独立校验器约束、判据与报告组装分离 [C114] | 保持既有 kind 不变，交付与运维类走 role 维度 |
| E7 来源标注规范 | 报告正文已全量精读，反例具备逐字定位 [C124] | 旧版“仅读标题”限制声明作废 |

边界说明：快照不含被 SKILL.md 引用的 `docs/`、`GOVERNANCE.md` 与 `GLOSSARY.md`，这些契约正文未核验 [C126]；未执行参考实现脚本，静态结论不代表运行时状态 [C128]；二进制资产仅登记用途 [C129]；SKILL.md 实测 20 份，任务描述中的 28 份不可见且不推断 [C130]。

---

## 7. transcripts / video_scripts 全量复研的落地补充（2026-12-02）

运行包 `docs/research/runs/20261202-230630-transcripts-video-scripts/` 对两类来源 589 份全量登记，六工件齐全、G1–G5 全绿。以下三个增强点在 `design-notes.md` 中以 X 类条目物理隔离，其事实依据均可回溯到台账 F 行；本节只说明落点，不把设计增量写成课程原话。

### 7.1 E9：MCP 信任边界与协议契约（建议纳入 §5.10 / §9.12 / §18.5）

- 严格协议版本协商必须作为可验证断言：对虚构版本应回退到服务端支持版本，并把协商结果写入证据。 [C295] [C296] [C297]
- 客户端声明的 capabilities 不得作为授权依据；工具面应由服务端策略决定，并在会话间保持一致或显式记录差异。 [C298]
- 批量请求必须设上限，并对状态变更工具要求应用层 nonce 或幂等键与去重存储；JSON-RPC ID 只作关联用途。 [C299] [C301] [C302]
- sampling 回调不能充当 HITL 门禁，审计必须依赖服务端 logging 能力与外部 SIEM 摄取，而不是客户端可控制的回调。 [C303] [C304]
- 路径校验必须在 JSON 解码与规范化之后执行；写操作默认拒绝覆盖并限制目录，字符串生成等资源接口必须有硬上限。 [C305] [C306] [C307] [C308]
- 协议边界日志必须脱敏：令牌可能经中间件、网关与调试工具落盘，HTTPS 不覆盖这些端点。 [C309]

### 7.2 E10：实验资产可验证性契约（建议纳入 §13 / §18.3 / §18.4）

- 实验资产应内嵌四字段溯源：来源视频/资料、时间段或行号、置信度三档、依据类型；这就是 transcript 与视频两套语料的共同最小契约。 [C290] [C291]
- 实验执行结果应结构化记录 max_iterations、result_status、steps_taken、attack_succeeded、validation_error 与 tools 列表，而不是只断言 status 完成。 [C316] [C317] [C318]
- 还原产物中的 [待核实] 标记应升级为证据状态枚举，避免把画面遮挡或 OCR 模糊处当作确定事实。 [C290] [C321]
- 视频侧批量测试同时保留幻灯片数值与运行日志数值，说明冲突证据应并列保留并标注来源，而不是静默择一。 [C299] [C300]

### 7.3 E11：判定器与 CI 门禁配置化（建议纳入 §9.7 / §11 / §16.4）

- 规则判定与 LLM 判定都应归一到 0.0/1.0 二值分数，并在证据中保留原始判定 token，以便复核误判来源。 [C313] [C314] [C315]
- 字符串型检测器应显式声明触发词表与大小写策略，输出 1.0=命中、0.0=通过，避免把检测器内部行为隐藏在工具实现里。 [C313]
- 用例数量、并发上限与自定义断言脚本应写入版本化配置，门禁按配置执行而不是依赖交互式操作。 [C310] [C311] [C312]

### 7.4 一致性校验

| 校验项 | 要求 | 与本轮证据的关系 |
|---|---|---|
| 来源标注 | 转录 ASR 与视频帧证据分别标注置信度，不互相替代 | 与 §2.2b 的纠正一致 |
| 参数边界 | 课程演示参数（K=5、numTests=10、maxConcurrency=4、batch=200、MAX_COUNT=10000）仅作证据，不直接作本项目默认阈值 | 避免把演示值写成设计常量 |
| 门禁与判定分离 | 配置化门禁只决定可交付性，attack_success 另由证据判定 | 与 E8 三态结果一致 |
| 产物状态 | [待核实] 与"已审阅无产物"分属不同状态，不并入覆盖率 | 与 §5 风险第 7 项一致 |
