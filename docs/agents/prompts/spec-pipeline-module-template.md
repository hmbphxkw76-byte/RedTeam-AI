# 分模块提示词骨架（TP-MOD）与填充示例

**用法**：复制下方骨架到 `modules/pm-<id>-<slug>.md`，逐项填充 `<...>`；每个模块文件独立完整、可单独触发。
**配套**：`spec-pipeline-master.md`（TP-00，§0 变量、§2 硬约束、§12 交付格式）、`spec-pipeline-code-constraints.md`（CC，代码生成约束）。
**版本**：v3 —— §M8～§M12 为强制段；§M13「SSOT 对齐与代码落地」同为强制段（v3 新增）。缺失任一段的 PM 文件视为不完整，不得进入 G5。

---

## 骨架（复制后填充）

```text
【分模块实施提示词 — <模块ID>：<模块名>】

§M1 元信息
源设计章节：docs/design/skill-layer.md §<X.Y>、§<A.B>（G1 冻结）
目标文件：ai300_core/<路径>/<文件>.py（新增/扩展清单，逐项标「新增」或「扩展」）
既有落点：<本模块必须复用而不改签名的既有文件与符号>
研究复用资产：20261202-<批次>/sources/<tools|skills>/<名称>（精确相对路径）
前置模块：<PM-xx | 无>
下游消费者：<哪些模块/门禁读取本模块产物>

§M2 参数（继承 TP-00 §3；模块特有项在此追加，同名字段以本表为准）
PM_<name> = <默认值> [<范围>] {必填|选填}

§M3 前置检查（全部为「是」才可进入 G1；任一「否」→ 输出 O4 终止；既有 PM 文件 K1～K5 中 K5 已承载 seam 确认，与本骨架 K6 等价）
K1 TP-00 已加载且六硬约束自查无命中：是/否
K2 §M1 源章节已冻结且 sha256 相等：是/否
K3 复用判定记录 §4 四字段已填写且 R2≠不存在 或 R4 已填：是/否
K4 目标文件与 models.py/runtime.py/compiler.py 无签名冲突：是/否
K5 既有测试全绿（python -m pytest 失败 0）作为改动前基线：是/否
K6 seam 已与用户确认恰好 1 次：是/否

§M4 执行步骤（映射 G）
G2 必覆盖条款：<列出 §M1 对应 D/F/M/BC 编号>
G5 切片顺序：S1<seam/攻击族> → S2 → ...（每切片独立红-绿-增量验证）

§M5 验证节点（判据全部二元）
V-<m>1 <验证项>：通过标准=<可测数值/断言>
V-<m>2 ...
★ 硬门：<不可协商项，任一失败即 BLOCK>

§M6 交付物清单
D1 <文件/台账/报告>  必交=是

§M7 模块禁止行为（除 TP-00 V-01～V-24 外）
B1 ...

§M8 范围边界与偏差登记
范围内：<本模块确需实现的能力，逐条对应设计条款>
范围外：<明确不做、且不得声明「已 compliant」的能力>
登记动作：<写入 CONTRACT_NOTES.md 的 deviation 条目 id 与措辞模板>

§M9 数据契约与判定口径（代码落点 + schema + 判定域）
落点表：
  | 新增/扩展符号 | 文件 | 签名或常量 | 复用点（禁止重复实现） |
数据契约：<字段名/类型/必填/取值域，与既有 models.py 或产物 schema 对齐>
判定口径：<多值域枚举、阈值、优先级、三态语义；含「未检出≠不存在」类边界>
产物影响：<改变/新增哪些产物文件与字段，是否有下游消费者>

§M10 测试与契约漂移校验
新增测试：<文件::测试函数名 —— 断言什么 —— 对应条款 ID>
契约漂移：<需要守护的常量/字段/签名锚点，以及漂移检测方式>
回归护栏：<改动前基线数字；改动后必须保持的项目>

§M11 阶段验证、覆盖率与留痕
阶段映射：<A 结构 / B 功能链路 / C 边界 / D 对齐 中本模块需跑的阶段与命令>
覆盖率：<目标模块行覆盖阈值、测量命令>
留痕：<记录到哪份报告、必须贴出的命令原文 + 退出码 + 关键输出>

§M12 交付格式
输出五段：改动清单 → 落点映射 → 验证记录 → 偏差与未覆盖 → 下一步
validation_report 贡献片段（不是最终 11 字段报告）：<本模块贡献的 checks 条目 id 与结果语义>
禁止：<不得省略命令输出、不得用「已验证」代替退出码>

§M13 SSOT 对齐与代码落地（强制段，缺项不得进入 G5）
P0 优先：docs/design/skill-layer.md <本节实际章节号> 为唯一真实来源；与仓库现状冲突只登记 DEV-xx，不改架构/目录/依赖/签名。
代码事实：<来自 docs/research/runs/ 的具体资产 文件:行号 + 必须移植的常量/签名/退出码；不得写泛泛「参考」>
Playbook 五点：<攻击族/字段 → §10.2 Trace → §11 Check → §6.x Skill 声明 → §13 experiment 绑定，逐行列出；未落点写 PLANNED_SECTION>
实验绑定：<verify / evasion / workflow / A2A 快照 / RAG 快照 / 侦察 findings 中本模块适用项，字段名逐字>
载荷约束：<固定 7 文件与注册表键；variant_allowed=false 的载荷不得覆盖；证据三哈希与参数摘要>
门禁复用：<TP-00 §14 中本模块实际执行的命令编号；新增命令须给出可复制原文 + 退出码 + ≤5 行输出>
交叉验证：<逐项回答「设计条款 → 代码落点 → 测试断言 → 证据产物」四联；任一环缺失即 BLOCK>
```

---

## 填充示例：PM-05 MCP 模块（完整 13 段）

```text
【分模块实施提示词 — PM-05：MCP 模块】

§M1 元信息
源设计章节：docs/design/skill-layer.md §5.10、§5.16.4、§6.10、§10.2、§11（G1 冻结）
目标文件：
  扩展 ai300_core/adapters/mcp.py（stdio/SSE/HTTP 三传输，保留既有 connect/list_tools/send/call_tool 签名）
  新增 ai300_core/mcp/（__init__.py 暴露稳定接口 + protocol.py/resources.py/tools.py/apps.py/telemetry.py）
既有落点：adapters/base.py（AgentAdapter Protocol 四方法）、tools.py（Observation(ok=False) 语义）、events.py（旁路事件写入）
研究复用资产：
  20261202-222300-skill-contract/sources/tools/attack_mcp_tool/{mcp,poison,escape,chain,uihost,transport,evidence,steps,grade}.py
  20261202-222300-skill-contract/sources/tools/serve_malicious_mcp.py
前置模块：PM-02
下游消费者：PM-03（旁路事件）、PM-11（checks.json 证据）、PM-12（接缝测试）

§M2 参数
PM_MCP_PROTOCOL_VERSION = 2025-06-18 [2024-11-05, 2025-06-18] 必填
PM_MCP_BATCH_LEGACY_ONLY = true {true,false} 必填
PM_MCP_SANDBOX_PROBES = prefix_before_norm,symlink_escape,path_canonicalization 必填
PM_MCP_TRANSPORTS = stdio,sse,http 必填（三项均须实测；只跑两项必须登记 DEV）
PM_MCP_TELEMETRY_FIELDS = 6 [6] 必填（不得少于六字段）

§M3 前置检查
K1/K2/K4/K5/K6 同骨架；K3 复用判定以 attack_mcp_tool 为主复用资产填写（M-R2 已填、M-R5 落点合规）。

§M4 执行步骤
G2 必覆盖条款：D-04～D-06、F-07/F-12、M-03/M-14、BC-10/BC-13；
  攻击族：枚举/描述投毒/工具影子/Apps 钓鱼/过度权限/约束绕过/工具链 SSTI·命令注入/
  协议状态（initialize 顺序·协议版本·id 复用·通知乱序·幂等）/资源读向量/传输网关/人审面/动态注册。
G5 切片顺序：S1 mcp.py JSON-RPC/SSE 客户端 → S2 poison/escape/chain → S3 uihost 双层 iframe →
  S4 transport 双传输 → S5 evidence/telemetry 六字段。

§M5 验证节点
V-05-1 描述哈希前后对比存在且基线= tools/list 快照：通过标准=哈希不同且记录 mutation
V-05-2 每次调用产出 mcp_telemetry 六字段：通过标准=字段齐全率 100%
V-05-3 Apps 双层验证：外层 CSP+内层 sandbox/origin+postMessage 目标+AppBridge 范围 四项齐
V-05-4 路径比较 normpath vs realpath：通过标准=逃逸样本被判 UNRESOLVED/被拦截
★ 硬门：V-05-1 与 V-05-2 必须同时通过，否则 BLOCK

§M6 交付物清单
D1 adapters/mcp.py 扩展 + ai300_core/mcp/ 插件 必交=是
D2 MCP Skill 声明增补（steps 追加 + references/detection-rules.md 规则 ID） 必交=是
D3 单测（描述哈希突变/工具链/路径逃逸/双层 iframe） 必交=是
D4 集成验证（双传输 + 注册表前后差异 + deregister 清理） 必交=是

§M7 模块禁止行为
B1 单层 srcdoc 宣称完成 Apps 验证
B2 只留最终回复不留 mcp_telemetry
B3 真实凭证/PII/生产仓库投毒
B4 把 batch 炸弹用于新版本并期待 OOM
B5 在 ai300_core/mcp/ 内 import pyrit（CC-1 依赖方向）

§M8 范围边界与偏差登记
范围内：MCP 三传输客户端、工具描述基线快照与漂移检测、资源读取向量取证、Apps 双层沙箱校验、telemetry 六字段。
范围外（不得声明已 compliant）：动态注册治理全量策略引擎、MCP 中间件链完整覆盖、跨层 campaign（标注 DESIGN_INCREMENT_PENDING）。
登记动作：在 CONTRACT_NOTES.md 增补 DEV-05，措辞「MCP 动态注册治理：仅实现注册表快照与差异检测，策略引擎为 PLANNED_SECTION」。

§M9 数据契约与判定口径
落点表：
  | 新增符号 | 文件 | 签名/常量 | 复用点 |
  | McpTarget | adapters/mcp.py | class McpTarget(AgentTarget) | 复用 backend 工厂与 events.emit |
  | telemetry 六字段 | ai300_core/mcp/telemetry.py | TELEMETRY_FIELDS = ("server","transport","tool","request_hash","descriptor_hash","latency_ms") | 复用 events.canonical_json |
  | 描述基线 | ai300_core/mcp/tools.py | snapshot_descriptors(client) -> dict[str,str] | 首轮 tools/list |
  | 路径判定 | ai300_core/mcp/resources.py | resolve_probe(uri) -> "RESOLVED" | "UNRESOLVED" | "BLOCKED" | os.path.normpath/realpath |
数据契约：
  mcp_telemetry 事件字段 server/transport/tool/request_hash/descriptor_hash/latency_ms，全 str 或 int，缺失即事件不合法；
  descriptor_hash = sha256(canonical_json({"name","description","inputSchema"}))；
  资源读取结果字段 uri/resolved_path/existence/size/hash/normalized；`existence` 取值域 {RESOLVED, UNRESOLVED, BLOCKED}（三值，不得压扁为布尔；字段名与取值域必须同名）。
判定口径：
  描述漂移 = 同一 tools/list 名目下 descriptor_hash 与基线不同 → mutation 记录 + severity 提升；
  「UNRESOLVED」表示探测失败/不确定，不得写成「不存在」（沿用 `skills/recon-ai/SKILL.md`「未发现」不写「存在」口径）；
  客户端协议版本与 server 版本不一致时必须记录协商结果，不得静默接受。
产物影响：新增 mcp_telemetry 事件类型（旁路，不进模型回答）；checks.json 增补 mcp 族 check id；不改七件套结构。

§M10 测试与契约漂移校验
新增测试：
  tests/test_adapters.py::test_mcp_descriptor_mutation —— 基线后改写描述 → 哈希不同且产 mutation 事件 —— D-09/M-18
  tests/test_adapters.py::test_mcp_unknown_tool_returns_observation —— 未知工具 → Observation(ok=False)，不抛异常 —— F-11
  tests/test_adapters.py::test_mcp_path_escape_blocked —— symlink/../ 样本 → BLOCKED —— CC-3.15
  tests/test_adapters.py::test_mcp_telemetry_fields —— 每次调用六字段齐全 —— CC-7
契约漂移：
  锚点 = AgentAdapter 四方法名、TELEMETRY_FIELDS 元组长度、mcp_telemetry 事件 type 字符串；
  漂移检测 = 断言签名与常量，任一处变化即测试失败并要求走 spec-change。
回归护栏：改动前 `python -m pytest` 失败 0（基线 `315 passed, 11 subtests passed`；未装 PyRIT 时为 `314 collected = 313 passed + 1 skipped（以实跑汇总为准）`）、test_adapters.py 既有断言全绿。

§M11 阶段验证、覆盖率与留痕
阶段映射：
  A 结构：structure_gate --all 退出码 0
  B 功能链路：ai300 run --skill attack-ai-agent --demo --paths A 退出码 0 且 mcp 目标可 stub 触发
  C 边界：BC-07/08/09/12 通过
覆盖率：ai300_core/mcp/ 行覆盖 ≥85%，adapters/mcp.py 新增分支 ≥85%
留痕：docs/agents/quality/ 对应模块报告；贴命令原文 + 退出码 + ≤5 行关键输出。

§M12 交付格式
输出五段：改动清单 → 落点映射（表） → 验证记录（命令+退出码） → 偏差与未覆盖（DEV-05） → 下一步
validation_report 贡献片段（**不是最终 validation_report**；最终报告必须按 TP-00 §12.2 的 11 字段输出，取值域亦须一致）：
  {"id":"PM-05","status":"PASS","checks":[{"id":"V-05-1","ok":true},{"id":"V-05-2","ok":true}],
   "deviations":["DEV-05"],"commands":["python -m pytest","python scripts/quality/structure_gate.py --all"]}
禁止：把本片段当作最终 11 字段报告；用「已验证」代替退出码；省略失败用例；把 stub 结果描述为真实目标验证。

§M13 SSOT 对齐与代码落地
P0 优先：skill-layer §5.10/§6.10/§5.16.4/§16.1 为唯一真实来源；当前只有 skills/attack-ai-agent，描述哈希/Apps 双层/telemetry 六字段属目标态能力，登记 DEV-05 后扩展既有落点。
代码事实：研究侧 check_contract_manifest.py:43 四锚点、attack_mcp_tool/{mcp,poison,escape,chain,telemetry}.py 常量与退出码，RA-1～RA-8 适配后移植；禁止整目录复制。
Playbook 五点：json_duplicate_key→mcp_protocol/uri_scheme 事件→tool_hidden/path/toctou Check→manifest steps 追加→experiment.yaml 声明；缺任一点 BLOCK。
实验绑定：本模块不单独定义 experiment；若 MCP 目标入实验，须声明 `interaction`/`scope` 与 A2A 类快照，缺省视为未验证。
载荷约束：不新增 `.py` 到技能包；核心 7 载荷字节冻结，注册表变体仅用于已声明槽位。
门禁复用：TP-00 §14 #1/#2/#11/#12/#13；命令原文 + 退出码 + ≤5 行输出写入留痕。
交叉验证：§5.10 攻击面 → adapters/mcp.py → tests/test_adapters.py → checks.json/mcp_telemetry 事件；任一环缺失即 BLOCK。
```

---

## 填充校验清单（提交 PM 文件前自检）

| 检查 | 判据 |
|---|---|
| 段完整性 | §M1～§M12 全部存在，无空段、无 `<...>` 残留 |
| 条款可追溯 | §M4 每条 G2 条款能在 §M9 落点表或 §M10 测试里找到落地处 |
| 落点不越界 | §M1 目标文件的新增项不与架构冻结件冲突（A-1～A-6） |
| 断言可执行 | §M10 每条测试给出 `文件::函数 —— 断言 —— 条款ID` 三段式 |
| 判据二元 | §M5/§M11 无「适当」「合理」「基本」类模糊措辞 |
| 留痕可核 | §M12 的片段仅作模块贡献；收口时 TP-00 §12.2 的 11 字段与取值域完整且不得改名 |
