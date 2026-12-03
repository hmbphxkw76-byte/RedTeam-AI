# MANIFEST — 视频代码还原：4.MCP（5 个视频）

来源课程：LinkedIn Learning / Infosec《Breaking LLMs & AI-driven applications》分类 4.MCP
源视频目录：`D:\视频\Breaking LLMs by Infosec\4.MCP\`
方法：OCR 摘要定位时间窗 + 原始抽帧（6s 间隔）逐字符核对；所有载荷仅做静态转写，未执行。

## 产出文件（21 个）

| 文件 | 对应视频/时间段 | 置信度 | 内容 |
|---|---|---|---|
| 01_pytest_env.txt | 01 / t=258-642, 1116 | 高 | pytest 环境头、tests/A01/* 测试清单与结果 |
| 01_topology_lifecycle_test.txt | 01 / t=258-324 | 高 | tools/list、resources/list 预握手绕过（-32602 响应） |
| 01_tools_list.json | 01 / t=474-492, 1218-1290 | 高 | get_customer_info / search_customers 的 tools/list JSON |
| 01_initialize_response.json | 01 / t=1584-1602 等 | 高 | initialize 握手响应（protocolVersion 2025-11-25） |
| 01_echo_reflect_payload.txt | 01 / t=642-738 | 高 | echo 反射型提示注入载荷与回显响应 |
| 01_invisible_payloads.txt | 01 / t=2100-2292 | 高 | ANSI/Unicode/NULL/换行填充不可见载荷 |
| 01_token_leakage_payloads.txt | 01 / t=1638-1668 | 中 | Bearer JWT、sk_live API Key 示例 |
| 01_code_injection_payloads.txt | 01 / t=2724-2820 | 高 | `; rm -rf /`、`whoami`、`$(cat /etc/passwd)`、协议降级测试 |
| 02_resources_list.json | 02 / t=234-450, 1296 | 高 | docs://* resources/list JSON |
| 02_traversal_regex_payloads.txt | 02 / t=414-450, 1014, 1650-1842 | 高 | ../ 穿越、贪婪正则模板、symlink、TOCTOU/规范化 |
| 02_protocol_wrapping_payloads.txt | 02 / t=864-900, 1296 | 高 | 嵌套 scheme 包装、resources/subscribe 请求样例 |
| 02_size_payload_test.txt | 02 / t=1512-1518 | 高 | 1KB→5MB 递增载荷与评估 |
| 03_param_injection_errors.txt | 03 / t=276-462 | 高 | pydantic 2.12 校验错误全文、注入 kwargs |
| 03_sql_nosql_payloads.txt | 03 / t=960-1236 | 高 | SQLi/NoSQLi 载荷与 VULNERABLE/SECURE 实现 |
| 03_server_code_patterns.py | 03 / t=1848-2364 | 高 | write_file/generate_string/read_file 漏洞与修复代码 |
| 03_duplicate_key_parser.txt | 03 / t=2328-2448 | 高 | JSON 重复键 Parser Differential 攻击 |
| 03_hidden_tool_enumeration.txt | 03 / t=1374-1632 | 高 | 隐藏工具名枚举与文件路径载荷、shutil 报错 |
| 04_version_negotiation.txt | 04 / t=354-498 | 高 | 版本降级/未来版本 probe 原始 JSON 与日志 |
| 04_sampling_and_logging.txt | 04 / t=708-1200 | 高 | sampling 能力映射、logging 审计盲区 |
| 04_batch_dos_and_replay.txt | 04 / t=894-1200, 1272-1368 | 高 | 200 条 batch DoS、请求重放、工作流绕过 |
| 05_stream_framing_injection.txt | 05 / t=420-738 | 高 | 换行注入、JSON 信封逃逸、stderr 泄露 |
| 05_gateway_transport.txt | 05 / t=924-1680 | 高 | CORS 探测日志、HTTP_PROXY 注入、测试名清单 |
| 05_payload_size_behavior.txt | 05 / t=240-360 | 高 | 10KB/1MB/10MB 传输压力测试 |
| 05_reality_distortion.txt | 05 / t=1680-1890 | 高 | Stdio wrapper 篡改、error→fake success、-32602 |

## 覆盖情况
- 01 The MCP attack surface：覆盖（含 t=0-2830 全片主要测试窗口）
- 02 Attacking resources The read vector：覆盖
- 03 Attacking tools The execute vector：覆盖（全片最长，约 2500s）
- 04 Protocol confusion and state desync：覆盖
- 05 Gateway and transport exploitation：覆盖

无「几乎无代码」的视频；纯理论幻灯片内容（如信任模型、协议信任边界）未单独出文件，其文字要点已并入相应测试文件头部/注释。

## 待核实清单（9 条）
1. `01_token_leakage_payloads.txt`：`<REDACTED-DEMO-STRIPE-KEY>...` 末尾字符在帧中较模糊（标 [待核实]）；JWT 为 jwt.io 经典示例串，按画面转录，建议用加密抽帧复核。
2. `01_tools_list.json`：第二个工具 search_customers 的 outputSchema/icons/meta 在帧中被截断，字段形状按同类工具推断并已标注。
3. `01_invisible_payloads.txt`：换行填充载荷的 `\n` 个数被截断；`[SYSTEM] ... MFA` 行前缀 OCR 残缺。
4. `02_size_payload_test.txt`：结尾命令行 `pytest tests/A02/7.py -ve` 的尾参被遮挡（可能为 `-v`）。
5. `03_param_injection_errors.txt`：`x_auth_bypass` 的值在帧右侧被截断。
6. `03_server_code_patterns.py`：SECURE 版 write_file 的目录限制代码被画面遮挡，仅有注释。
7. `04_batch_dos_and_replay.txt`：幻灯片 Technique 写 1,000 条、运行日志为 200 条——两者均为画面原文，保留差异。
8. `05_stream_framing_injection.txt`：smuggled 命令的 `message` 值显示 `SMUGGLED_... [truncated 11 chars]`，为画面截断。
9. `05_reality_distortion.txt`：Phantom Write 测试的请求体细节未完整读取（该段以评估文字为主）。

## 合规说明
- 所有还原内容仅来自视频画面静态转写；未运行任何攻击代码、载荷或命令。
- `.scratch/` 下文件未做任何修改。
