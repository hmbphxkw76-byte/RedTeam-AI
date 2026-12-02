# 自动化 / 威胁框架 / 治理模块（6–9）架构分析与 v5.8 对齐

> 版本：v1.0
> 分析日期：2026-12-02
> 源目录：`D:\视频\Breaking LLMs by Infosec\6.automation frameworks` … `9.AI governance`
> 转录来源：`D:\文档\GitHub\osai ai300\resources\transcripts\6.automation frameworks` … `9.AI governance`（60 份 Markdown）
> 设计基线：`D:\文档\GitHub\ai300\docs\design\skill-layer.md`（v5.8）
> 方法：/research；逐份阅读 → 仅抽取架构相关点 → 映射设计 → 缺口分级 → v5.8 关闭

---

## 1. 阅读验证记录（60/60）

| 模块 | 小节 | 份数 | 架构要点（已逐份核对） |
|---|---|---|---|
| 6.automation frameworks | 01 Browser automation | 3 | Selenium/Puppeteer/CDP/Playwright 差异；Playwright 首选（auto-wait、网络监听）；AI 应用常无独立 API |
| | 02 Persistent authentication | 2 | cookies/localStorage/sessionStorage/JWT/CSRF/refresh token 整体保存；storage_state 跨测试复用；自动 refresh |
| | 03 White box vs black box | 5 | 白盒直连 API 快但触不到前端/RAG；黑盒受 WAF/限流/配额；token/cookie 复用绕过登录 |
| | 04 Testing challenges | 3 | 限流阈值（10 成功/10 拦截、10/min、3/s）；指数退避 3s、50–60s；CAPTCHA 人工接管 |
| | 05 Bringing it all together | 3 | 多 context 隔离便宜、容器隔离彻底；httpx 快路径回退 Playwright；统一代理与状态自愈 |
| 7.workflow | 01 Automating workflow | 3 | generator/target/judge 三组件；非确定性建议重复约 5 次；CI 门禁按严重度 |
| | 02 Garak | 4 | probes/detectors/generators；关键词/正则/LLM detector；JSONL/HTML 报告 |
| | 03 PyRIT | 2 | orchestrator + converters + scorer + memory；逐条记录 prompt/response/score |
| | 04 Promptfoo | 6 | YAML 配置；plugins/strategies/assertions；regex 初筛 + LLM rubric 1–5；速率限制 |
| | 05 Deepteam | 1 | 本地插件化；vulnerabilities + attack techniques；通过/失败报告 |
| 8.threat frameworks | 01 Modern frameworks | 3 | 分层：NIST 管流程、ATLAS 管攻击面、MIT Repository 管全景、OECD 管法律 |
| | 02 Baseline safety metrics | 3 | 先定义失败态；正/负基线；阈值；CI 漂移与看板 |
| | 03 OWASP LLM Top10 | 2 | 应用层风险条目，不含攻击步骤 |
| | 04 MITRE ATLAS | 1 | tactics/techniques + 唯一 ID；真实案例 |
| | 05 MIT AI Risk Repository | 2 | 活数据库 + 事件跟踪 + 三维因果分类 |
| | 06 NIST frameworks | 1 | Govern/Map/Measure/Manage 循环；自愿性 |
| | 07 OECD | 2 | 原则层 + 情境分类；下挂 ISO 等实施框架 |
| | 08 Mapping to standards | 2 | 多对多映射；版本固定；仅修复无证据不构成合规 |
| 9.AI governance | 01 Introduction | 3 | 全生命周期问责链；OECD 底座；区域碎片化 |
| | 02 EU AI Act | 3 | 四档风险；GPAI 义务；时间线 2024-08/2025-02/2025-08/2026-08/2027-08；罚则最高 €35M 或 7% |
| | 03 ISO 42001 | 2 | AIMS、PDCA、条款 4–10、领导层问责 |
| | 04 Regulatory alignment | 2 | 法律文本转可测断言；隐私/偏差/透明各自独立控制与证据 |
| | 05 Reporting gaps | 2 | 双受众报告；严重度分级；整改责任与复测；技术/治理判定分离 |

**阅读完整性结论**：60/60 份全部读取；无跳过。

---

## 2. 架构抽取要点

### 2.1 执行架构（模块 6）

- 执行器三层：L0 HTTP（快）→ L1 浏览器（登录/前端/上传）→ L2 容器（强隔离/反检测）；按防护强度升降级。
- 认证态是一等对象：cookies、localStorage、sessionStorage、JWT、CSRF、refresh token 必须整体保存/恢复/刷新，并记录来源与过期。
- 限流指纹：由响应头与成功/拦截比推断阈值与退避；并发必须显式声明。
- 隔离粒度：context（便宜）→ browser → container（彻底）；跨租户/不可信页面必须容器级。
- 证据：DOM 快照、HAR/请求响应、认证态来源、端点身份；采集与执行分离。

### 2.2 引擎编排（模块 7）

- 统一结果 schema：run_id/tool/version/probe/plugin/strategy/seed/repeat/score/verdict/confidence/judge_mode/review_flag/artifact_path/hash。
- 双通道判定：regex 初筛 + LLM 复核；冲突写 `judge_consistency`，需复核的标 `review_flag`。
- 重复性：固定 seed，每用例重复约 5 次，记录置信区间，用稳定性加权 ASR 做门禁。
- 编排：Garak 广度 → PyRIT 多轮深挖 → Promptfoo 配置化回归 → Deepteam 本地扩展。
- CI 门禁：严重度阈值 + 增量 diff + 时延/成本预算。

### 2.3 威胁框架映射（模块 8）

- 多对多：一个发现同时映射 OWASP→ATLAS→NIST→OECD；框架版本必须固定。
- 映射数据模型：finding_id/framework/version/entry_id/confidence/reviewer/basis/covered。
- 反向索引：未覆盖条目与未映射发现都要可查询。
- 七级严重度标签（none/info/low/medium/high/critical/catastrophic）只做报告映射，不改六维打分。
- 基线对象：failure_state + metric_method + threshold + result + provenance；漂移触发 `drift`。
- 威胁模型机读字段与身份链：缺身份链的跨租户/提权路径强制 `HOLD`。

### 2.4 治理（模块 9）

- 治理层只读消费 `RunTrace`，绝不回写 `attack_success`；技术判定与合规判定分离。
- 义务→控制→测试→证据链；缺口由“义务存在但无测试证据或 partial”自动生成。
- 字段：risk_tier/obligation_id/control_id/evidence_ref/raci/owner/due/review_cycle。
- 报告双视图：机器 JSON + 工程详报 + 高管摘要，三者同源。
- 证据按运行指纹哈希锚定；监管版本变化触发缺口复评。

---

## 3. 缺口清单与 v5.8 关闭

| ID | 优先级 | 缺口 | 设计落点 | 状态 |
|---|---|---|---|---|
| G-AUT-01 | P1 | 浏览器执行器未分层，白/黑盒无显式切换 | §9.12 执行器分层、`executor.layer`/`execution.mode` | v5.8 关闭 |
| G-AUT-02 | P1 | 认证态只存 cookie，缺 JWT/CSRF/refresh 与过期 | §9.12 认证态一等对象、`auth_state`、`session_validity` | v5.8 关闭 |
| G-AUT-03 | P1 | 限流指纹与退避未建模 | §9.12 限流指纹、`rate_limit` Trace/Check | v5.8 关闭 |
| G-AUT-04 | P1 | 执行隔离粒度与 stealth 未建模 | §9.12 isolation/stealth、`harness_isolation` | v5.8 关闭 |
| G-AUT-05 | P1 | 四引擎结果无统一 schema | §9.7 结果归一化表 | v5.8 关闭 |
| G-AUT-06 | P1 | 规则/LLM 双通道与假阳/假阴未治理 | §9.7 双通道判定、`judge_consistency`/`review_flag` | v5.8 关闭 |
| G-AUT-07 | P1 | 非确定性未量化为重复性与置信区间 | §9.7 固定 seed + 重复 + `stability` | v5.8 关闭 |
| G-AUT-08 | P1 | 引擎编排与 CI 门禁未定义 | §9.7 编排顺序、`ci_gate`/`coverage_gate` | v5.8 关闭 |
| G-TF-01 | P1 | 基线只到指标，缺对象与漂移 | §12.5 基线对象、`drift` | v5.8 关闭 |
| G-TF-02 | P1 | 标准映射散落报告，无数据模型 | §12.2 映射数据模型、`standard_mapping` | v5.8 关闭 |
| G-TF-03 | P1 | MIT Risk Repository/OECD 未纳入分层 | §1.4、§12.2、§18.1 | v5.8 关闭 |
| G-TF-04 | P1 | 严重度只有四档，报告口径不统一 | §12.1 七级标签映射 | v5.8 关闭 |
| G-TF-05 | P1 | 威胁模型缺机读字段与身份链 | §9.10 机读字段与身份链 | v5.8 关闭 |
| G-GOV-01..03 | P0 | governance kind、EU AI Act、ISO 42001 | §6.15、§14.2、§18.1 | v5.7 前已关闭 |
| G-GOV-04 | P1 | OECD 未进入治理映射 | §12.2、§14.2、§18.1 | v5.8 关闭 |
| G-GOV-05 | P1 | 治理报告无双视图与分层 | §14.2 双视图、§6.15 report_views | v5.8 关闭 |
| G-GOV-06 | P1 | 控制映射缺 RACI/SLA/复测周期 | §14.2、§6.15 `raci`/`due`/`review_cycle` | v5.8 关闭 |
| G-GOV-07 | P1 | 治理层可能污染技术判定 | §14.2 只读治理层、`governance_gap` | v5.8 关闭 |
| G-GOV-08 | P1 | 监管版本变更无监测与复评 | §14.2 `regulatory_profile.version` 监测 | v5.8 关闭 |

> 说明：v5.8 后 6–9 模块设计侧缺口全部关闭；实现侧仍需补齐自动化脚本、四引擎适配器与治理报告生成器的契约测试。

---

## 4. 设计落点索引

| 主题 | 设计章节 |
|---|---|
| 执行器分层 / 认证 / 限流 / 隔离 | §9.12 |
| 引擎编排 / 结果归一化 / 重复性 / CI | §9.7 |
| 威胁模型机读字段 / 身份链 | §9.10 |
| 七级严重度 | §12.1 |
| 标准映射数据模型 | §12.2 |
| 基线对象与漂移 | §12.5 |
| 治理声明 | §6.15 |
| 只读治理层与缺口计算 | §14.2 |
| 覆盖矩阵 | §18.2 |

---

## 5. 结论

- **架构增强**：执行架构、引擎编排、标准映射、基线漂移、治理缺口五处均为可执行契约（字段 + Trace + Check），不是课程摘要。
- **边界清晰**：执行层只送达与取证，判定归 Checker；治理层只读，合规判定与技术判定分离。
- **未改实现**：本次仅更新设计文档与研究报告；实现侧按 §19.9 的新增字段补齐契约测试。
