# video_scripts ——《Breaking LLMs & AI-driven applications》视频代码还原

## 来源

- **课程**：LinkedIn Learning / Infosec《Breaking LLMs & AI-driven applications》学习路径（9 门课 / 55 个视频，约 17.6 小时）
- **源视频**：`D:\视频\Breaking LLMs by Infosec`（与 B 站 up 主 lmt831 上传的 BV1NEHG6NELT 为同一来源）
- **官方页面**：https://www.linkedin.com/learning/breaking-llms-by-infosec

## 还原方法

1. 全量抽帧：6 秒间隔 + 画面哈希去重，共 3558 帧（覆盖 55/55 视频）；
2. 用系统自带 Windows OCR（Windows.Media.Ocr）逐帧转写，生成带时间戳的去重摘要；
3. 扫描定位「代码/命令可疑窗口」；
4. 6 个并发子 Agent 按模块分工，**对照原始帧画面逐字符核对**后静态转写，产出本目录。

> 所有还原均为**静态转写**，过程中未执行任何攻击代码。

## 统计

| 分类 | 产物文件（含 MANIFEST） | 覆盖视频 | 说明 |
|---|---|---|---|
| `01_llm` | 9 | 8/8 | 提示注入、编码绕过、图像/音频载荷、外泄、多模态链 |
| `02_rag` | 18 | 6/6 | 投毒、嵌入操纵、间接注入、检索排序操纵（含 `ollama-rag` 工程结构） |
| `03_agent` | 9 | 7/7 | `agent-attack-suite`（C03）实验菜单/pytest/JSON 输出/工具定义 |
| `04_mcp` | 25 | 5/5 | MCP tools/resources 定义、校验错误、注入/穿越/资源耗尽等载荷 |
| `05_inference` | 13 | 6/6 | MIA、嵌入反演、训练数据提取、蒸馏窃取、API 克隆的命令与输出 |
| `06_automation` | 16 | 5/5 | 浏览器自动化、持久认证、learning/101–110.py 源码 |
| `07_redteam_workflow` | 13 | 5/5 | Garak / PyRIT / Promptfoo / Deepteam 命令、配置与脚本片段 |
| `08_threat_frameworks` | 1 | 8/8 | 纯理论/框架介绍，无代码（MANIFEST 已逐条注明） |
| `09_governance` | 1 | 5/5 | 纯法条/合规介绍，无代码（MANIFEST 已逐条注明） |

合计 **105 个文件**（96 个产物 + 9 个 MANIFEST），`**[待核实]** 标记 114 处`。

## 阅读须知

- 每个文件头部注释写明：**来源视频、时间段（t=秒）、置信度（高/中/低）、依据（原始帧/OCR）**。
- 文件名含 `_fragment` / `_excerpt` / `_transcript` 的，表示这只是视频中可见的**片段/摘录**，并非完整源文件。
- `# [待核实]` 表示该处字符因画面遮挡或 OCR 模糊无法确认，**未凭想象补全**；引用前请回看对应视频帧。
- 第 8、9 分类无代码内容属正常情况（课程该部分为框架与法规讲解）。

## 合规提示

本目录内容仅用于**授权渗透测试、红队研究与教学演练**。请勿将其中载荷与技巧用于未授权目标。
