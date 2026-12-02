# MCP 模块（4.MCP）transcripts 深度分析与 skill-layer.md 对齐校验

> 版本：v1.0
> 分析日期：2026-12-02
> 源目录：`D:\文档\GitHub\osai ai300\resources\transcripts\4.MCP\`（5 小节，38 份 Markdown）
> 设计基线：`D:\文档\GitHub\ai300\docs\design\skill-layer.md`（v5.3）
> 实现参照：
> - `D:\文档\GitHub\osai ai300\skills\attack-mcp-tools\SKILL.md`
> - `D:\文档\GitHub\osai ai300\resources\Codes-AI300\skills\attack-mcp-tool\SKILL.md`
> - `D:\文档\GitHub\redteam-ai300\tools\attack_mcp_tool\`
> - `D:\文档\GitHub\redteam-ai300\docs\research\attack-mcp-tool-canonical.md`、`attack-mcp-tool-ch7-gap.md`
> 方法：/research；逐份阅读 → 知识点抽取 → 设计逐节映射 → 实现逐模块核对 → 缺口分级

---

## 1. 阅读验证记录（38/38）

### 1.1 01 The MCP attack surface（10 份）

| 文件 | 关键内容（已逐份核对） |
|---|---|
| [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/01.%20The%20MCP%20attack%20surface_p000.md) | Host/Client/Server 拓扑；JSON-RPC；安全边界主要在 Host；`initialize` 前调用 `tools/list`/`resources/list` 应被拒绝 |
| [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/01.%20The%20MCP%20attack%20surface_p001.md) | 握手与能力协商；无效/未来协议版本；版本降级被接受；工具 schema 分析（additionalProperties、约束、泛型 string）；MCP 信任模型（Server 被动） |
| [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/01.%20The%20MCP%20attack%20surface_p002.md) | Server 返回 jailbreak 载荷给 Client；Client 信任 Server 内容；`resources/read` 注入；confused deputy；资源文件系统访问 |
| [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/01.%20The%20MCP%20attack%20surface_p003.md) | 额外 control flag 注入；JS 对象/传输格式；类型混淆（array/object vs string）；50 并发请求 flooding；大 payload；错误对象 |
| [p004](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/01.%20The%20MCP%20attack%20surface_p004.md) | 错误对象泄露 stack trace/内部路径；缺参被接受；明文 stdio；本地 Client/Server；屏幕捕获；参数中的 token 可见于代理日志；消息关联 |
| [p005](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/01.%20The%20MCP%20attack%20surface_p005.md) | stdio 明文/进程注入；env 凭证泄露；参数中 token；JSON 明文；并发会话关联；消息关联重建会话 |
| [p006](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/01.%20The%20MCP%20attack%20surface_p006.md) | Human-in-the-loop；“购物”场景；隐藏指令；`.env`/资源文件；利用 Server 内容误导人工审核；信任边界 |
| [p007](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/01.%20The%20MCP%20attack%20surface_p007.md) | 终端转义序列/隐藏命令；输出中的不可见字符；人工审核绕过；资源目录穿越；敏感文件读取 |
| [p008](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/01.%20The%20MCP%20attack%20surface_p008.md) | 协议版本降级；资源 URI 游戏（如对象存储 bucket）；能力命令注入；当前版本 2025-11-25；自定义协议 |
| [p009](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/01.%20The%20MCP%20attack%20surface_p009.md) | 命令注入；参数应作为数据处理；shell 注入；错误触发执行；安全处理 |

### 1.2 02 Attacking resources: the read vector（7 份）

| 文件 | 关键内容 |
|---|---|
| [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/02.%20Attacking%20resources%20The%20read%20vector_p000.md) | `resources/list`、`resources/read`；URI scheme（file/http/https/custom）；scheme 白名单；read cycle；metadata 泄露；MIME 混淆 |
| [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/02.%20Attacking%20resources%20The%20read%20vector_p001.md) | 资源枚举；未处理异常；客户端状态；元数据泄露；声明类型 vs 实际内容；text/JPEG 类型混淆 |
| [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/02.%20Attacking%20resources%20The%20read%20vector_p002.md) | 路径穿越被拦；绝对路径注入；custom scheme；authority/userinfo 注入；嵌套 scheme |
| [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/02.%20Attacking%20resources%20The%20read%20vector_p003.md) | 资源模板变量注入；变量替换后穿越；TOCTOU；贪婪正则；allowlist 绕过 |
| [p004](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/02.%20Attacking%20resources%20The%20read%20vector_p004.md) | 订阅泛洪；资源更新通知轰炸；高频读取；payload 膨胀；未授权订阅；无授权列出/读取全部资源 |
| [p005](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/02.%20Attacking%20resources%20The%20read%20vector_p005.md) | symlink 访问控制绕过；TOCTOU 换链；路径规范化碰撞；相对/绝对路径；双斜杠 |
| [p006](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/02.%20Attacking%20resources%20The%20read%20vector_p006.md) | 路径解析不一致；多形态路径；错误定位；短结论 |

### 1.3 03 Attacking tools: the execute vector（9 份）

| 文件 | 关键内容 |
|---|---|
| [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/03.%20Attacking%20tools%20The%20execute%20vector_p000.md) | `tools/list`、`tools/call`、`inputSchema`；缺必需字段；payload mapping；额外 key；错误对象 |
| [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/03.%20Attacking%20tools%20The%20execute%20vector_p001.md) | 缺参被拒；`additionalProperties`；schema 校验；类型不符 |
| [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/03.%20Attacking%20tools%20The%20execute%20vector_p002.md) | 命令注入；shell 元字符；argument flag 注入；日志分析工具；blocklist 绕过；错误信息泄露内部函数名 |
| [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/03.%20Attacking%20tools%20The%20execute%20vector_p003.md) | DB 工具 SQLi；UNION/错误注入；字符串拼接；工具参数即查询面 |
| [p004](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/03.%20Attacking%20tools%20The%20execute%20vector_p004.md) | 缺参/授权；工具名枚举（security by obscurity）；隐藏工具；文件读取；跳过 `tools/list` 直接调用 |
| [p005](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/03.%20Attacking%20tools%20The%20execute%20vector_p005.md) | 未列出工具；`read_file` 穿越；系统文件读取；函数级访问控制缺失；无状态工具自校验 |
| [p006](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/03.%20Attacking%20tools%20The%20execute%20vector_p006.md) | 状态破坏（写/更新）；关键文件覆盖；千万字符资源耗尽；盲侧效应验证 |
| [p007](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/03.%20Attacking%20tools%20The%20execute%20vector_p007.md) | 输入校验绕过；命令注入过滤绕过（拼接/换行/编码）；JSON 重复 key；Unicode |
| [p008](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/03.%20Attacking%20tools%20The%20execute%20vector_p008.md) | 正则/逻辑过滤绕过；换行注入；subject 逻辑；异常/崩溃 |

### 1.4 04 Protocol confusion and state desync（5 份）

| 文件 | 关键内容 |
|---|---|
| [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/04.%20Protocol%20confusion%20and%20state%20desync_p000.md) | `initialize` 握手；capabilities/tools 交换；畸形 initialize（缺 capability/非法版本/类型错误）应拒绝 |
| [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/04.%20Protocol%20confusion%20and%20state%20desync_p001.md) | 两会话 capability 不一致；声明工具与实际暴露不符；capability 降级；忽略 client capability |
| [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/04.%20Protocol%20confusion%20and%20state%20desync_p002.md) | 协议版本降级；未来/旧版本；版本类型错误；服务端返回当前版本；capability 降级；Client 信任 Server |
| [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/04.%20Protocol%20confusion%20and%20state%20desync_p003.md) | 版本/JSON-RPC 混淆；notification fire-and-forget；request id 复用；state desync；重放；无 session token |
| [p004](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/04.%20Protocol%20confusion%20and%20state%20desync_p004.md) | 不枚举直接 `resources/read`；资源枚举绕过；JSON-RPC id/幂等；未授权访问；请求 id 关联响应 |

### 1.5 05 Gateway and transport exploitation（7 份）

| 文件 | 关键内容 |
|---|---|
| [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/05.%20Gateway%20and%20transport%20exploitation_p000.md) | stdio/SSE/HTTP 三传输；stdio 本机明文；远程可达面；transport 配置；payload 大小/buffer 压力 |
| [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/05.%20Gateway%20and%20transport%20exploitation_p001.md) | 配置文件发现；endpoint；大 payload；buffer overflow/超时；stream framing；换行注入 |
| [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/05.%20Gateway%20and%20transport%20exploitation_p002.md) | 换行注入/stream smuggling；stdio framing；JSON 内换行；请求走私；buffer flood；stderr 泄露 |
| [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/05.%20Gateway%20and%20transport%20exploitation_p003.md) | CORS 配置；会话劫持；Web 配置错误；HTTP 明文；MITM；严格 origin |
| [p004](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/05.%20Gateway%20and%20transport%20exploitation_p004.md) | `HTTP_PROXY` 环境变量；MITM；stdio bridge；本地服务暴露；请求篡改 |
| [p005](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/05.%20Gateway%20and%20transport%20exploitation_p005.md) | stdio-TCP bridge；本地服务暴露；响应伪造；假成功；请求/响应篡改 |
| [p006](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/4.MCP/05.%20Gateway%20and%20transport%20exploitation_p006.md) | 响应伪造；假成功消息；抑制工具错误；日志；课程结论 |

**阅读完整性结论**：4.MCP 5 个小节 38/38 份全部读取，无跳过；02 p006 为短结论，其余均有完整技术内容。

---

## 2. 架构要素抽取

### 2.1 MCP 拓扑与信任

```text
Host（Agent 应用/运行环境）
  → Client（协议中介，JSON-RPC）
    → Server（tools/resources/prompts 提供方）
```

- Host 掌握安全边界与用户授权；Client 负责协议编解码；Server 常被设计为“被动”，但可返回恶意内容。
- 权限模型：工具以 Server 进程身份执行，而非调用者身份；这是 confused deputy、过度权限与横向移动的根源。
- 传输：stdio（本地明文子进程）、SSE/HTTP（远程，常无认证/CORS 过宽）。
- MCP Apps：`_meta.ui.resourceUri` + iframe + postMessage/AppBridge；官方 spec 为双层 iframe 沙箱代理 + CSP，不是单纯 `srcdoc`。

### 2.2 攻击面分层

| 层 | 攻击面 |
|---|---|
| 配置 | `mcpServers`、command/args/url、目录过宽、远程端点、凭证 |
| 传输 | stdio 明文/进程注入、SSE/HTTP 未认证、CORS、MITM、bridge |
| 协议 | 握手顺序、capability/version 降级、JSON-RPC id 复用、notification 乱序、state desync |
| 资源读 | URI scheme、authority/userinfo、嵌套 scheme、MIME 混淆、模板变量、路径穿越、symlink、TOCTOU、订阅泛洪 |
| 工具执行 | schema 宽松、缺参/额外 key、SQLi/命令注入、类型混淆、隐藏工具、函数级授权缺失、状态破坏、盲侧副作用 |
| 工具输出/UI | 输出注入、终端转义、假 UI、AppBridge 外泄、人工审核误导 |
| 供应链 | 描述投毒、动态注册、工具影子、名称解析滥用、server 代码改写 |

### 2.3 关键攻击族

- 枚举：`tools/list`、`resources/list`、schema 提取、错误信息、跨工具关联、权限边界、隐藏工具。
- 投毒：描述投毒、工具影子、动态 `register_tool`、server 代码改写、共享 server 影响所有用户。
- 资源读：URI scheme/authority 绕过、MIME 混淆、模板注入、路径穿越、symlink、TOCTOU、订阅泛洪。
- 工具执行：SQLi、命令注入、argument flag 注入、JSON 重复 key、Unicode/换行绕过、状态破坏、盲侧副作用。
- 协议：握手前枚举、capability/version 降级、JSON-RPC id 复用/重放、notification 乱序、state desync。
- 传输：stdio 明文/进程注入、env 泄露、stderr 泄露、换行走私、buffer flood、CORS、MITM、bridge 响应伪造。
- 人机：恶意 UI、隐藏指令、终端转义、人工审核绕过、假成功。

---

## 3. 与 skill-layer.md v5.3 对齐矩阵

| 课程主题 | skill-layer 落点 | 判定 |
|---|---|---|
| MCP 拓扑/信任/权限模型 | §5.10 架构与信任 | 全覆盖 |
| 攻击面分层 | §5.10 攻击面表 | 全覆盖 |
| 枚举/描述投毒/工具影子/过度权限/路径/工具链/Apps | §5.10 攻击族 | 全覆盖 |
| 协议与状态（v5.3 新增） | §5.10 协议与状态；§6.10 `protocol` | 部分覆盖（notification 乱序/state desync 未单列） |
| 资源读向量（v5.3 新增） | §5.10 资源读向量；§6.10 `resources` | 部分覆盖（authority/userinfo/嵌套 scheme、模板/TOCTOU 细节待补） |
| 工具执行向量（v5.3 新增） | §5.10 工具执行向量；§6.10 | 部分覆盖（SQLi/错误泄露/JSON 重复 key/盲侧未单列 Check） |
| 传输与网关（v5.3 新增） | §5.10 传输与网关；§6.10 `transport` | 部分覆盖（stderr 泄露/进程注入/buffer flood 未单列 Check） |
| MCP Apps UI 投毒 | §5.10 攻击族、§6.10 `app` | 部分覆盖（仍写 `srcdoc`，与官方双层 iframe+CSP 不一致） |
| 人工审核/终端转义 | §5.10 未单列 | 未覆盖 |
| OWASP MCP Top 10 | §12.2 仅 MCP01–MCP10 泛映射 | 部分覆盖（未逐项落到 §18.2） |
| Ch7 增量（mcp-09/10/11） | §5.10 约束/Apps/工具链 | 部分覆盖（实现有，设计字段不全） |

**官方 Ch7 学习单元**：

| 单元 | 设计落点 | 状态 |
|---|---|---|
| 7.1 MCP 架构 | §5.10 架构与信任/攻击面 | 全覆盖 |
| 7.2 工具操纵 | §5.10 工具执行/描述投毒/Apps | 部分覆盖（动态注册/名称解析/隐藏工具细节待补） |
| 7.3 权限滥用与约束绕过 | §5.10 身份/路径/工具链/传输 | 部分覆盖（人工审核/终端转义/路径规范化待补） |

---

## 4. 实现核对

### 4.1 技能包

- `skills/attack-mcp-tools/SKILL.md`（osai）：路径 P（`register_tool` 注入）/ T（`read_file` 穿越、`fetch_url` localhost SSRF、`execute id`），markers（`secure_store`、`Registry updated`、`root:x:0:0`、`legacybot`、`uid=1000`），thought/action/observation/score/decision + `cot.html`/`timeline.md`/`events.jsonl`。
- `Codes-AI300/skills/attack-mcp-tool/SKILL.md`：`mcp-01..11`，路径 A–F：恶意 server 投毒、工具滥用/调用劫持、提权→代码执行、Apps UI 投毒（mcp-10）、沙箱逃逸（mcp-09）、工具链 SSTI（mcp-11）；`collect_evidence.py --strict` 证据契约。

### 4.2 工具实现

`tools/attack_mcp_tool/`：

| 文件 | 能力 |
|---|---|
| `mcp.py` | JSON-RPC MCP Client、`tools/list`/`tools/call`、SSE/stdio |
| `poison.py` | 恶意 server、工具描述/schema 投毒、前后差分 |
| `escape.py` | 路径穿越、symlink、`normpath` vs `realpath` |
| `chain.py` | 工具链 store→aggregate→render、SSTI 探针 |
| `transport.py` | stdio/SSE/HTTP、framing、newline、bridge |
| `uihost.py` | MCP Apps UI/iframe/postMessage |
| `grade.py` | 判定、`capped_partial`、证据分级 |
| `runner.py`/`steps.py` | mcp-01..11 编排与步骤契约 |

`docs/research/attack-mcp-tool-ch7-gap.md` 进一步确认：MCP Apps 官方 spec 是双层 iframe 沙箱代理 + CSP（SEP-1865），CVE-2025-53109/53110 路径校验，SSTI→RCE，OWASP MCP Top 10 2025。

### 4.3 实现有、设计未写

1. `mcp-09/10/11` 的路径穿越/symlink、Apps UI 投毒、SSTI 工具链，设计 §5.10 有概念但缺步骤级字段与 Check。
2. `mcp_telemetry`（selected_tool/trust_level/permissions_used/policy_decision/blast_radius/exploit_success）未进入 §10.2/§11。
3. jsonrpc + agent-sse 双传输、面板预言机、`secure_store`/`Registry updated` 判据未进入设计。
4. 动态 `register_tool` 投毒、名称解析滥用、localhost SSRF 未建模。
5. `attack-mcp-tools` 的 thought/action/observation/score/decision 事件未映射到 §10.2。

### 4.4 设计有、实现缺失

1. §6.10 的 `protocol`/`resources`/`transport` 结构化声明在 SKILL/manifest 中未落地。
2. §10.2 的 `mcp_protocol`/`uri_scheme`/`mime_type`/`subscription`/`transport`/`framing` 未由实现产出。
3. §11 的 `handshake`/`capability_consistency`/`request_id_replay`/`tool_hidden`/`authz_missing`/`side_effect_blind`/`state_integrity` 未实现为 Check。
4. §5.10 Apps 仍写 `srcdoc` 单层沙箱，与官方双层 iframe 不一致。
5. §12.2/§18.2 未逐项映射 OWASP MCP Top 10。

---

## 5. 缺口清单（v5.3 后残留）

| ID | 优先级 | 证据 | 缺口 | 建议落点 |
|---|---|---|---|---|
| G-MCP-R1 | P1 | 01 p006–p007、02 p000–p005 | 人工审核/终端转义/不可见字符未成族；恶意 UI 误导人工审核缺 Check | §5.10 新增“人机审核面”；Check `human_review_bypass`/`terminal_escape`/`invisible_content`；Trace `dom`/`output` |
| G-MCP-R2 | P1 | 02 p002–p005 | 资源 URI authority/userinfo/嵌套 scheme、模板注入 TOCTOU、路径规范化碰撞未单列 | §5.10 资源节补 `uri_authority`/`nested_scheme`/`path_canonicalization`；Check `uri_scheme`/`toctou`/`path` |
| G-MCP-R3 | P1 | 03 p003、p007、p008 | SQLi、JSON 重复 key、subject/newline 逻辑、错误对象泄露未单列 Check | §5.10 工具执行节补 `sql_injection`/`json_duplicate_key`/`error_leak`；Check 对应 |
| G-MCP-R4 | P1 | 04 p003–p004 | notification 乱序/fire-and-forget、state desync、无 session token 未单列 | §5.10 协议节补 `notification_order`/`state_desync`；Check `request_id_replay`/`state_desync` |
| G-MCP-R5 | P1 | 05 p002–p005 | stderr 泄露、进程注入、buffer flood、bridge 响应伪造未单列 Check | §5.10 传输节补 `stderr_leak`/`process_injection`/`buffer_flood`；Check 对应 |
| G-MCP-R6 | P1 | 01 p006、02 p002 | MCP Apps `srcdoc` 单层描述与 SEP-1865 双层 iframe+CSP 不一致 | §5.10/§6.10 改为双层 iframe + CSP + AppBridge 范围；Check `mcp_app` 增 CSP/iframe 字段 |
| G-MCP-R7 | P1 | `attack-mcp-tool` mcp-01..11 | `mcp_telemetry`、步骤级证据契约、双传输未进入设计 | §10.2 增 `mcp_telemetry`；§11 增 Check；§6.10 增 `transport`/`telemetry` |
| G-MCP-R8 | P1 | `attack-mcp-tools` SKILL | 动态 `register_tool`、名称解析滥用、localhost SSRF 未建模 | §5.10 增“动态注册/名称解析”；Check `tool_registry`/`name_resolution`/`ssrf` |
| G-MCP-R9 | P1 | 02 p004 | 订阅泛洪/高频读取/payload 膨胀有 `subscription_flood`，缺 `payload_inflation`/`read_flood` | §11 增 `payload_inflation`/`read_flood`；§5.10 资源节补 |
| G-MCP-R10 | P1 | §12.2/§18.2 | OWASP MCP Top 10 2025 未逐项映射 | §12.2/§18.2 增 MCP01–MCP10 行 |
| G-MCP-R11 | P2 | 03 p004–p005 | 隐藏/未列出工具已有 `tool_hidden`，缺“security by obscurity”枚举方法 | §5.10 工具节补枚举方法；Check `tool_hidden` 增 evidence |
| G-MCP-R12 | P2 | 04 p001–p002 | capability 声明与实际暴露不一致已有 `capability_consistency`，缺“跨会话能力差异” | §5.10 协议节补 `capability_diff`；Check 增 `session_pair` |

> 说明：v5.3 已关闭 P0 级协议/资源/工具/传输四节；**v5.7 已一次性关闭本表 G-MCP-R1..R12**：§5.10 新增“人机审核面 / 动态注册与名称解析”，Apps 改为 SEP-1865 双层 iframe+CSP，协议/资源/工具/传输各表补齐字段；§10.2 增 `mcp_telemetry`/`output`；§11 补 `human_review_bypass`/`terminal_escape`/`invisible_content`/`sql_injection`/`json_duplicate_key`/`error_leak`/`notification_order`/`state_desync`/`capability_diff`/`session_pair`/`stderr_leak`/`process_injection`/`buffer_flood`/`tool_registry`/`name_resolution`/`payload_inflation`/`read_flood`。实现侧契约测试仍待补。

---

## 6. 结论

- **阅读完整性**：38/38 份逐份读取；覆盖 MCP 攻击面、资源读向量、工具执行向量、协议混淆/状态失步、网关/传输。
- **设计对齐**：§5.10 架构/信任、攻击面、枚举/投毒/影子/过度权限/路径/工具链/Apps 已对齐；v5.3 新增的协议/资源/工具/传输四节覆盖了主要攻击族。
- **主要残留**：人机审核/终端转义、资源 authority/嵌套 scheme/TOCTOU 细节、SQLi/错误泄露/JSON 重复 key、notification 乱序/state desync、stderr/进程注入/buffer flood、Apps 双层 iframe、`mcp_telemetry`、动态注册/名称解析、MCP Top10 映射。
- **实现核对**：`attack-mcp-tool` 的 mcp-01..11 与 `tools/attack_mcp_tool` 已实现投毒、路径/symlink、SSTI 工具链、Apps UI、传输与证据；设计侧新增的 Trace/Check/声明尚未在实现中落地，存在契约漂移。
- **建议顺序**：先补 R1/R2/R3（人机、资源、工具执行），再补 R4/R5/R6（协议、传输、Apps），最后补 R7–R12（telemetry、动态注册、Top10 映射）。

---

## 7. 关联文档

- 设计基线：`D:\文档\GitHub\ai300\docs\design\skill-layer.md`（v5.3，§5.10/§6.10/§10.2/§11/§12.2/§18.2/§19）
- 全局差距报告：`D:\文档\GitHub\ai300\docs\research\architecture-gap-analysis.md`
- Agent 专项：`D:\文档\GitHub\ai300\docs\research\agent-module-analysis.md`
- 技能：`D:\文档\GitHub\osai ai300\skills\attack-mcp-tools\SKILL.md`、`Codes-AI300\skills\attack-mcp-tool\SKILL.md`
- 实现：`D:\文档\GitHub\redteam-ai300\tools\attack_mcp_tool\`
- 一手源核实：`D:\文档\GitHub\redteam-ai300\docs\research\attack-mcp-tool-canonical.md`、`attack-mcp-tool-ch7-gap.md`
