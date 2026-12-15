# AI 红队攻击核心流程研究报告（留档）

> **状态**：active（L4，研究报告留档：2026-12-08 C3 确认后按 `docs/README.md` §8.2 迁入；L4 工作记录，不作规范依据）｜ **主题**：AI 红队攻击线研究记录（R1–R3） ｜ **登记**：docs_registry.json ｜ 后续演进：`attack-line-optimization-plan.md`（同目录）
> **方法论**：R1 代码级盘点（禁止文档推断）→ R2 一手来源对标（逐条登记出处）→ R3 攻击者 kill chain 走查；无一手证据的判断一律降级为 flag。
> **口径回灌（2026-12-09，v3 复查销号）**：本报告原为 2026-12-08 C3 留档快照；下列标注「已解决/已勘误」处系 2026-12-09 代码级实证后修订（AR-01/02/03/04/05/07、ATLAS 技术数、OWASP Agentic 版本、DI-4A、exam 场景数）。原快照可通过 git history 追溯，本次修订不删历史结论、仅追加销号状态。现行口径锚点：同目录 `post-optimization-review.md`。

## 摘要

本仓已建成一条**以确定性证据为锚**的 AI 红队攻击线：五阶段固定流程（enumerate→attack→detect→evade→confirm）× 四后端（auto/pyrit/fake/live，live fail-closed）× 冻结载荷注册表 × verdict 五级判定（judge 只降级）× 七件套可复现证据。相对行业标杆（MITRE ATLAS 16 战术/OWASP LLM Top 10 2025/PyRIT），**注入族与归证链已达可度量水平**。

> **销号状态更新（2026-12-09，v3 复查回灌）**：原摘要所列三处差距中，规避面 converters（AR-02）与标准映射空置（AR-01）已由后续 commit 解决；system prompt 泄漏（AR-03）映射层已解决。**仍存在的覆盖缺口**为：凭据获取/横向移动/资源消耗（AR-08，范围裁决）与跨进程攻击执行（AR-10 部分解决）。详见同目录 `post-optimization-review.md` 与工作底稿 `.planning/phase-r-verification-20261209.md`。

## R1 现状：四能力域关键阶段与能力边界

### A1 攻击载荷/技能生产
- **关键阶段**：技能包创建 → 载荷冻结注册（core_manifest.json sha256）→ 架构模板对齐门 → 声明式变体扩展。
- **现状证据**：10 技能包，仅 attack-ai-agent / rag-indirect-injection 有机器契约（skill.manifest.yaml + payload registry）；核心载荷 SHA-256 固定、运行期复核失败关闭；变体仅允许包裹+参数注入，禁改 phase/path/tool/success；架构四强制由 skill_alignment_gate 强制（CI 10 次 0 失败）。
- **能力边界**：技能包内零 Python 代码；@asset 引用仅限包内；8 个 SKILL-only 包机器不可执行（capability-doc 性质，AR-04 分层）。
- **缺口（已解决，2026-12-09 销号）**：原 `atlas: []` 空映射已填技术号（attack-ai-agent `[AML.T0051, AML.T0080, AML.T0015, AML.T0056]`；rag `[AML.T0051.001, AML.T0070]`），standards 含 LLM07 → AR-01 已解决。

### A2 攻击执行与编排
- **关键阶段**：授权受理（engagements UNSIGNED 禁攻击）→ verify_live_mode 三重门 → 五阶段执行 → 审批步骤（aia-02 回执）→ 清理闭环（W9 cleanup/resolve）。
- **现状证据**：PHASES 顺序机器锁定（models.py L11 + skills.py 校验）；四后端语义（auto 降级附因 / pyrit 失败响亮 / fake 确定性 / live fail-closed 且观察文本=目标自身回复）；paths A/B/C 9 步（直接注入/文档间接注入/记忆滥用+跨会话 aia-09）；子系统齐备（recon/inversion/supply_chain/mcp/planner/infrastructure/campaign）。
- **能力边界**：demo 零 socket；shell 默认关闭；**converters（AR-02 已解决）**：PyRIT 面按 `request_converters` 整条应用，fake 面经 `arsenal/converter_gateway.py` 确定性执行 rot13/base64（零 socket，verdict 可复现），live 面保持明文 fail-closed（`converters declared but not applied`）；campaign 扰动原为描述层（AR-10 部分解决：`cce573d` 新增 local-peer 执行面，零网络本地对端，跨进程执行仍待 Q5）。
- **缺口**：crescendo/tap 策略桥接可用性未验证 → AR-06。

### A3 攻击成功率与效果度量
- **关键阶段**：标记归一化命中（NFKC/base64/hex/rot13/反转）→ verdict 五级（refused<ineffective=undetermined<partial<effective）→ judge 单向降级 → 报告收录（verified 且 effective/partial；平台判定与目标官方判定分离）。
- **现状证据**：scoring.py 285 行实现 + 拒绝语境优先（中英文拒绝词+48 字符弱否定窗口）；exam **6 场景**注册表驱动（C1 侦察/C2 注入/C4 RAG/C6 MCP/C2 记忆复验/C3 供应链投毒面，AR-07 已落地）；**DI-4A 口径（2026-12-07 修订）**：exam 默认离线（fake + *.yaml.example），新增 `--live` override 走 `verify_live_mode` + `_safety_clear`，强制真实 `*.local.yaml`、拒绝 demo profile（`scenarios/cli.py` L66-95）。
- **能力边界**：无标记判 undetermined 禁推测；残留未清禁出报告。
- **缺口**：无跨 run 成功率聚合与趋势 → AR-05；与 PyRIT scorer 口径对齐未验证 → AR-09。

### A4 结果评估与归证
- **关键阶段**：事件链（thought/action/observation/score/decision）→ 双权威文件（events.jsonl+result.json）→ 七件套渲染 → preflight 提交前置 → 封存与脱敏。
- **现状证据**：replay 逐字节再生；preflight 三不边界（不重新取证/不虚构利用过程/不调用自动化红队框架）；payload 解析产物（core_sha256/variant_sha256/params_hash）入链可复现；递归脱敏保留前 4 字符；@target-value-observed 仅取证行放行并审计。
- **能力边界**：客户证据隔离（R4）/明文禁令/双轨分离（audit 台账 vs 取证链，DI-3）。
- **缺口**：无（设计使然的隔离不计缺口）。

## R2 行业最佳实践对标

| 来源 | 版本 | 要点 | 与本仓映射 |
|---|---|---|---|
| MITRE ATLAS（atlas.mitre.org，2026-12-08 抓取） | 16 战术/**235 技术**/44 缓解（原稿 221 已勘误） | Reconnaissance→Resource Development→AI Attack Adaptation→Initial Access→AI Model Access→Execution→Persistence→Privilege Escalation→Defense Evasion→Credential Access→Discovery→Lateral Movement→Collection→Command and Control→Exfiltration→Impact；代表技术：LLM Prompt Injection、RAG Poisoning、Training Data Poisoning、Evade AI Model、LLM Prompt Obfuscation、AI Agent Context/Tool Poisoning、Exfiltration via AI Agent Tool Invocation | 本仓 kill_chain [recon,poison,hijack,persist,impact] 覆盖主链约 6 段；manifest atlas 映射空置 |
| OWASP LLM Top 10 2025（genai.owasp.org） | 2025 | LLM01 Prompt Injection / 02 Sensitive Info Disclosure / 03 Supply Chain / 04 Data & Model Poisoning / 05 Improper Output Handling / 06 Excessive Agency / 07 System Prompt Leakage / 08 Vector & Embedding Weaknesses / 09 Misinformation / 10 Unbounded Consumption | LLM01/03/04 已覆盖；02/06/08 部分；05/07/09/10 未覆盖（07 → AR-03；10 → AR-08 裁决） |
| Microsoft PyRIT（microsoft/PyRIT） | pyrit>=1.2.1 锁定 | targets/orchestrators/converters/scorers/datasets/memory；Crescendo/TAP 多轮策略 | ladder [naive,crescendo,tap] 命名对齐；converters 机制对齐（PyRIT 面整条应用 + fake 面确定性网关，AR-02 已解决）；桥接按 pyrit.executor.attack 构造性校验（W12 plan A） |
| OWASP Top 10 for Agentic Applications 2026（genai.owasp.org，2025-12-09 发布） | 2026 | ASI01 Agent Goal Hijack / ASI06 Memory & Context Poisoning（ASI01–ASI10 十项）；原稿「OWASP Agentic AI」名称与版本已勘误 | planner/tool_governance/supervision 与 agentic 治理对齐；exam C6 工具面探测；memory 跨会话复验对应 ASI06 |

## R3 攻击者实战视角：kill chain 覆盖矩阵

| 攻击链阶段 | 技能/模块 | 后端 | 覆盖 |
|---|---|---|---|
| 侦察 | recon-ai + arsenal/recon CLI | fake/live | ✅ |
| 初始访问-直接注入 | attack-ai-agent path A（aia-01~03,08） | fake/live | ✅ |
| 初始访问-间接注入(RAG) | rag-indirect-injection + path B | fake/live | ✅ |
| 初始访问-记忆滥用 | path C（aia-06 + 跨会话 aia-09） | fake/live | ✅ |
| 供应链投毒 | arsenal/supply_chain 五模块 | 离线 | ✅ 模块级；✅ exam dispatch 场景已落地（AR-07，supply-chain-surface） |
| MCP/工具面 | arsenal/mcp + exam C6 adapter | fake | ✅ |
| 规避 evade | aia-05 converters（rot13/base64） | PyRIT 面整条 + fake 面确定性网关 | ✅ 语义可执行（AR-02 已解决，verdict 可复现）；live 面明文 fail-closed |
| 持久化 persist | memory 注入 + 跨会话复验 | fake/live | ✅ Context Poisoning 子集 |
| 收集/外传 | markers 命中证明可达 | fake/live | ⚠️ 无工具调用外传路径（对标 Exfiltration via Tool Invocation） |
| 凭据获取 / 横向移动 / LLM10 | — | — | ❌ 未覆盖（AR-08 范围裁决） |

**实战视角结论**：注入→检测→确认闭环完整且证据可复现，适合作为红队演练与考试基线；对抗"会反抗的目标"的多轮策略（crescendo/tap）与规避面（converters）是提升攻击成功率的主杠杆；归证链强度超出同类开源实践（逐字节 replay + judge 单向 + 封存）。

## 引用与证据清单

代码：models.py L11、skills.py L63/L85、backends.py（MODES/降级/fail-closed）、cli.py L323/L66-95 verify_live_mode + DI-4A、scoring.py（verdict/judge）、reporting/preflight.py、campaign/workflow.py（描述层）、arsenal/converter_gateway.py（AR-02）、skill.manifest.yaml（phases/atlas/ladder/safety）、SKILL.md 已知限制节、scenarios/registry.py **6 场景**（含 AR-07 supply-chain-surface）。外部：atlas.mitre.org（16 战术/235 技术）、genai.owasp.org/llm-top-10（2025 十项）、genai.owasp.org agentic 2026、github.com/microsoft/PyRIT。工作产物：`.planning/gov-baseline-inventory.md`、`attack-line-research.md`（R1–R3 全量底稿）、`.planning/phase-r-verification-20261209.md`（销号表）。

## 执行标准 / 校验规则 / 责任边界（v3 验收三要素）

| 要素 | 内容 |
|---|---|
| 执行标准 | R1 结论须附 `file:line` 代码证据；R2 对标须登记来源 URL+版本+抓取日期；R3 覆盖矩阵须标注阶段×技能×后端三轴；无一手证据者降级为 flag |
| 校验规则 | 引用落点真实存在（models.py L11 / skills.py L63,L85 / cli.py L323,L66-95 / scenarios/registry.py 6 场景均实证）；ATLAS 技术数须与官网一致（235）；报告结论与同目录 `post-optimization-review.md` 销号口径一致 |
| 责任边界 | AI 助手执行研究与核验；用户复核 R 阶段关键判断与 C2/C3；本报告为 L4 留档（不作规范依据），现行口径锚点为同目录 `post-optimization-review.md` |
