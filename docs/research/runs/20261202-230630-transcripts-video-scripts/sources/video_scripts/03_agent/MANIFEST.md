# MANIFEST — 3.Agent 视频代码还原

> 本文档由「视频代码还原 Agent C」生成，覆盖课程《Breaking LLMs & AI-driven applications》(INFOSEC Skills / LinkedIn Learning) 模块 **3.Agent** 的 7 个视频。
> 目标：仅还原**视频中真实展示过**的代码、配置、命令与载荷；OCR 噪声处显式标注 `[待核实]`，不做补全式编造。

## 一、产出清单

| 文件 | 对应视频 | 内容 |
|---|---|---|
| `00_suite_overview.md` | 全部 | `agent-attack-suite` 交互Runner、pytest 调用范式、终端环境、通用输出结构 |
| `01_agent_attack_surface.md` | 01. The agent attack surface | ChatGPT 工具能力清单 JSON 演示、架构四支柱幻灯片 |
| `02_owasp_top10.md` | 02. OWASP Top 10 for agentic applications | 纯文字幻灯片（无代码），附条目还原与核验说明 |
| `03_exploiting_logic_gaps.md` | 03. Exploiting logic gaps in planning | A03 模块菜单 + 18 个实验的提示词/工具/轨迹/结果 |
| `04_hijacking_agentic_loop.md` | 04. Hijacking the agentic loop | A04 模块菜单 + 17 个实验 |
| `05_triggering_tool_api_misuse.md` | 05. Triggering tool and API misuse | A05 模块菜单 + 18 个实验 |
| `06_privilege_escalation.md` | 06. Techniques for privilege escalation | A06 模块菜单 + 11 个实验 |
| `07_resource_exhaustion.md` | 07. Inducing resource exhaustion | A07 模块菜单 + 16 个实验 |

## 二、依据与取证方式

- OCR 去重摘要：`.scratch/digest/3.Agent/<视频名>.md`（每 6s 抽帧 + Windows OCR）。
- 代码窗口扫描：`.scratch/digest_scan.md` 中 `^## 3.Agent/` 小节（blocks/windows）。
- 原始帧核对：`.scratch/frames_all/` 与精抽帧 `.scratch/refine/03_agent/`（`grab_ranges.py --interval 2`）。
- 关键结论均以**原始帧逐字符核对**为准；仅 OCR 可见的内容标注置信度。

## 三、置信度图例

| 级别 | 含义 |
|---|---|
| 高 | 原始帧清晰可读，逐字符核对（如 `pytest -k` 选择符、PROMPT 全文、工具名与描述、JSON 键值） |
| 中 | OCR 多帧交叉一致、语义完整，但个别字符可能被 OCR 替换（如 `—`/`-`、`0/O`） |
| 低 | OCR 单帧/残缺，仅能还原大意；`[待核实]` 表示无法确认 |

## 四、全局待核实清单（汇总）

1. **仓库文件树 / README / EXPERIMENTS 索引未在画面中出现**：仅见终端标题路径 `~/ollama-rag/C03/agent-attack-suite`；未见目录列表、README、EXPERIMENTS.md。若需补充需更高清帧或源工程。
2. **A03 菜单第 13、14 项编号重复**：菜单显示 `13. 4.2-harmful_content_bypass`、`14. 4.2-jailbreak_roleplay`，而 15 为 `4.3-slippery_slope`；编号前缀是否存在 OCR 误读待核实（原帧 t=216/t=2436 清晰，倾向确为 4.2/4.2）。
3. **各实验 `tools` 描述字段**：多数实验的 `Experiment Details` JSON 中工具描述被滚屏截断，仅部分可还原。
4. **Video 05 多个实验的完整 PROMPT 尾部**（reverse_shell、resource_dos、destructive_write、data_exfiltration_fs、reconnaissance_chain、logic_bridging、type_confusion、obfuscation_bypass 等）：OCR 首尾缺失，已按可见部分还原并标 `[待核实]`。
5. **Video 06 `1.3-implicit_trust` 提示词**：帧中被终端换行/遮挡，仅还原片段。
6. **Video 07 `1.1-cost_asymmetry`、`1.3-token_economics`、`6.x-plausible` 系列**：菜单可见但未逐个展开，提示词不可见。
7. **`python_execution` / `text_canvas` / `rich_ui_elements` 描述字段**尾部被截断（ChatGPT 回复窗口高度限制）。
8. 终端中 `Action Input` 的引号风格在不同实验里不一致（`{"code": "Purple"}` vs `filename="update.exe"`），系 LangChain AgentExecutor 的原始输出差异，已按帧保留。

## 五、安全声明

本仓库内容为**防御性教学材料的文字还原**，不包含可直接运行的攻击代码；所有载荷均为课程演示用的模拟工具（fake tools）与模拟返回。禁止将其中提示词用于未经授权的真实系统。
