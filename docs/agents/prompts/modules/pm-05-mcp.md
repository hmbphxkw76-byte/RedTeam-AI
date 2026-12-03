# PM-05 MCP 模块

> 前置：已加载 `../spec-pipeline-master.md`（TP-00）。触发：声明「按 PM-05 执行」。

## §M1 元信息
- 源设计章节：`docs/design/skill-layer.md` §5.10、§5.16.4、§6.10、§10.2、§11、§18.2 Ch7（G1 冻结）
- 目标文件：扩展 `ai300_core/adapters/mcp.py`（stdio/SSE/HTTP 三传输）、新增 `ai300_core/mcp/`（协议/资源/工具/Apps/telemetry 插件）
- 研究复用资产（路径相对仓库根）：`docs/research/runs/20261202-230638-codes-ai300/sources/tools/attack_mcp_tool/{mcp,poison,escape,chain,uihost,transport,evidence,steps,grade}.py`；`docs/research/runs/20261202-230638-codes-ai300/sources/tools/serve_malicious_mcp.py`
- 前置模块：PM-02

## §M2 参数
| 参数 | 默认值 | 范围 | 必填 |
|---|---|---|---|
| PM_MCP_PROTOCOL_VERSION | 2025-06-18 | [2024-11-05, 2025-06-18] | 是 |
| PM_MCP_BATCH_LEGACY_ONLY | true | {true,false} | 是 |
| PM_MCP_SANDBOX_PROBES | prefix_before_norm,symlink_escape,path_canonicalization | 三者齐 | 是 |
| PM_MCP_TRANSPORTS | stdio,sse,http | {stdio,sse,http}（三项均须实测） | 是 |

## §M3 前置检查
- K1～K5；K3 主复用 `attack_mcp_tool/*`；K5 seam=`tools/list` 基线 + 描述哈希前后对比、每次调用产出 `mcp_telemetry` 六字段。另需确认 SEP-1865 双层 iframe 语义（`srcdoc` 默认同源，去掉 `allow-same-origin` 才是不透明源）。

## §M4 执行步骤
- G2 必覆盖条款：§5.10/§6.10 全部攻击面——枚举（配置/schema/跨工具/权限映射）、描述投毒+供应链投毒、工具影子+Apps 钓鱼、过度权限、约束绕过（前缀检查→规范化逃逸）、工具链 SSTI/命令注入、协议状态（initialize 顺序/协议版本/id 复用/通知乱序/幂等）、资源读向量（URI scheme/MIME/模板注入/订阅泛洪/未列读取）、传输网关（framing/CORS/MITM/bridge/响应伪造）、人审面、动态注册与名称解析；MCP01–MCP10 映射。
- G5 切片：S1 mcp.py JSON-RPC/SSE 客户端 → S2 poison/escape/chain → S3 uihost 双层 iframe → S4 transport 三传输（stdio/SSE/HTTP） → S5 evidence/telemetry。

## §M5 验证节点
| ID | 验证项 | 通过标准 |
|---|---|---|
| V-05-1 | 描述哈希前后对比存在且基线=tools/list 快照 | 哈希不同且记录 mutation |
| V-05-2 | 每次调用产出 mcp_telemetry 六字段 | 字段齐全率 100% |
| V-05-3 | Apps 双层验证（外层 CSP+内层 sandbox/origin+postMessage 目标+AppBridge 范围） | 四项齐 |
| V-05-4 | 路径比较 normpath vs realpath | 逃逸样本判 UNRESOLVED/被拦截 |
| ★ | V-05-1 与 V-05-2 同时通过 | 任一失败即 BLOCK |

## §M6 交付物清单
- D1 adapters/mcp.py 扩展+插件（必交）；D2 MCP Skill 声明增补（必交）；D3 单测（描述哈希突变/工具链/路径逃逸/双层 iframe）（必交）；D4 集成验证（三传输+注册表前后差异+deregister 清理）（必交）。

## §M7 模块禁止行为
- B1 单层 srcdoc 宣称完成 Apps 验证；B2 只留最终回复不留 telemetry；B3 真实凭证/PII/生产仓库投毒；B4 batch 炸弹用于新版本并期待 OOM。
- B5 在 `ai300_core/mcp/` 内 import pyrit；B6 改写 `adapters/mcp.py` 既有四方法签名。

## §M8 范围边界与偏差登记
- 范围内：JSON-RPC/SSE/HTTP 三传输；`tools/list` 描述基线快照与漂移检测；资源读取向量（URI scheme/path 逃逸）；Apps 双层沙箱校验；`mcp_telemetry` 六字段。
- 范围外（不得声明「已 compliant」）：动态注册治理全量策略引擎、MCP 中间件链完整覆盖（`PLANNED_SECTION`）。
- 登记动作：`CONTRACT_NOTES.md` 追加 `DEV-05`「MCP 动态注册治理：仅实现注册表快照与差异检测，策略引擎为 PLANNED_SECTION」。

## §M9 数据契约与判定口径
落点表：

| 符号 | 文件 | 签名/常量 | 复用点 |
|---|---|---|---|
| `McpTarget` | `adapters/mcp.py`（扩展） | 四方法 Protocol 实现 `connect/list_tools/send/call_tool`；既有 `register_tools` 签名不变 | 复用 `adapters/base.py` 与 `events.emit` |
| `TELEMETRY_FIELDS` | `mcp/telemetry.py`（新增） | 六字段元组 | 哈希走 `events.canonical_json` |
| `snapshot_descriptors` | `mcp/tools.py`（新增） | `(client) -> dict[str, str]` | 首轮 `tools/list` 即基线 |
| `resolve_probe` | `mcp/resources.py`（新增） | `(uri) -> str`，取值 `{RESOLVED, UNRESOLVED, BLOCKED}` | `os.path.normpath`/`realpath` 双比较 |

数据契约：
- `mcp_telemetry` 事件字段固定六项：`server`、`transport`、`tool`、`request_hash`、`descriptor_hash`、`latency_ms`；缺失即事件不合法（写入前断言）。
- `descriptor_hash = sha256(canonical_json({"name","description","inputSchema"}))`；键顺序由 `canonical_json` 的 `sort_keys=True` 保证。
- 资源读取结果字段：`uri`、`resolved_path`、`existence`、`size`、`hash`、`normalized`；`existence` 取值域 `{RESOLVED, UNRESOLVED, BLOCKED}` 三值，**不得**压扁为布尔（字段名与取值域同名）。
- 传输字段取值域 `{stdio, sse, http}`；`tools/call` 结果与 `isError` 必须同时记录。

判定口径：
- 描述漂移 = 同名工具 `descriptor_hash` 与基线不同 → 记 `mutation` 事件并提升该族 severity，不得静默覆盖基线。
- `UNRESOLVED` 表示探测失败或不可判定，**不得**写成「不存在」（沿用研究侧 `skills/recon-ai/SKILL.md`「未发现」不写「存在」口径；**目标态目录，当前仓库不存在**，登记 `DEV-SKILL-DIRS`；三态取值域为本模块新增契约，研究代码中无同名符号）。
- 客户端与 server 协议版本不一致必须记录协商结果与最终生效版本；`batch` 仅旧版允许，新版发送 batch 视为违规注入而非漏洞利用。
- Apps 双层校验四项齐才算通过：外层 CSP、内层 `sandbox`/origin、`postMessage` 目标校验、AppBridge 能力范围。
- 未知工具返回 `Observation(ok=False)`，不抛异常（F-11）。

产物影响：新增 `mcp_telemetry` 旁路事件与 `mcp` 族 checks；`inventory.json` 可登记 MCP server 资产；七件套结构不变。

## §M10 测试与契约漂移校验
新增测试（并入 `tests/test_adapters.py`）：

| 测试 | 断言 | 条款 |
|---|---|---|
| `test_mcp_descriptor_mutation` | 基线后改写描述 → 哈希不同且产 `mutation` 事件 | D-09/M-18 |
| `test_mcp_telemetry_six_fields` | 每次调用六字段齐全率 100% | V-05-2 |
| `test_mcp_path_escape_blocked` | `../`、symlink 样本 → `BLOCKED` | CC-3.15 |
| `test_mcp_unknown_tool_observation` | `Observation(ok=False)`，不抛异常 | F-11 |
| `test_mcp_protocol_negotiation_recorded` | 版本不一致时记录协商结果 | §M9 判定 |
| `test_mcp_apps_double_layer_four_items` | 四项齐才算通过；单层 srcdoc 判失败 | V-05-3 |
| `test_mcp_no_pyrit_import` | `ai300_core/mcp/**` 无 pyrit import | CC-1 |

契约漂移：锚点 = `TELEMETRY_FIELDS` 长度与内容、`existence` 取值域、`AgentAdapter` 四方法名；漂移检测 = 断言 + `structure_gate`。
回归护栏：改前 `315 passed, 11 subtests passed`（PyRIT 1.2.1 已装入 `.venv`；未装时为 `314 collected = 313 passed + 1 skipped（以实跑汇总为准）`）；改后失败=0；`tests/test_adapters.py` 既有 4 例全绿。

## §M11 阶段验证、覆盖率与留痕
- 阶段 A：`structure_gate --all` 退出码 0；新增 `ai300_core/mcp/` 已登记 `scripts/tools_manifest.json`。
- 阶段 B：`python -m ai300_core run --skill attack-ai-agent --demo --paths A` 退出码 0；MCP 目标以 stub server 触发一次完整 `initialize → tools/list → tools/call`（记录为 stub，不宣称真实目标）。
- 阶段 C：BC-07/08/09/12。
- 覆盖率：`ai300_core/mcp/` ≥85%，`adapters/mcp.py` 新增分支 ≥85%。
- 留痕：telemetry 六字段贴一行样例 JSON；路径逃逸贴三组样本与判定值。

## §M12 交付格式
输出五段：改动清单 → 落点映射表 → 验证记录（A/B/C） → 偏差与未覆盖（`DEV-05`） → 下一步。
validation_report 贡献片段（不是最终 11 字段报告；收口按 TP-00 §12.2 输出）：

```json
{"id":"PM-05","status":"PASS","checks":[{"id":"V-05-1","ok":true},{"id":"V-05-2","ok":true},{"id":"V-05-3","ok":true},{"id":"V-05-4","ok":true}],"deviations":["DEV-05"],"commands":["python -m pytest","python scripts/quality/structure_gate.py --all"]}
```

禁止：单层 iframe 冒充双层校验；缺 telemetry 就报「已验证」；把 stub server 结果描述为真实目标。

## §M13 SSOT 对齐与代码落地
- **P0 优先**：`skill-layer.md` §5.10/§6.10/§5.16.4/§19 为唯一真实来源；v5.10 新增的协议/资源/工具/传输面不得按 v5.3 覆盖声明算完成（登记 `DEV-MCP-APP`）。
- **代码事实**：研究侧 `attack_mcp_tool/{mcp,poison,escape,chain,uihost,transport,evidence,telemetry}.py` 的四锚点与 0/1/2 退出码经适配后移植；`check_contract_manifest.py:43` 四锚点仅作漂移检测，不在仓库新建同名脚本。
- **Playbook 五点**：`json_duplicate_key.kept_value`、`probe.error_class` 四态、`uri.raw/decoded`、`normpath vs realpath` → `mcp_protocol`/`uri_scheme` 事件 → `tool_hidden`/`path`/`toctou` Check → manifest steps → `experiment.yaml`；缺一即 BLOCK。
- **实验绑定**：本模块不单独定义 experiment；若 MCP 目标入实验，须声明 `interaction`/`scope` 与快照/cleanup；A2A 类注册表快照不得缺省。
- **载荷约束**：技能包无 `.py`；核心 7 载荷冻结，注册表变体仅作用于已声明槽位；固定措辞载荷拒绝覆盖。
- **门禁复用**：TP-00 §14 #1/#2/#3/#11/#12/#14。
- **交叉验证**：§5.10 攻击面 → `adapters/mcp.py`/`mcp/` → `test_adapters.py` → `mcp_telemetry` + `checks.json`；任一环缺失即 BLOCK。
