# MANIFEST — 分类 2.RAG（视频代码还原）

- 课程：《Breaking LLMs & AI-driven applications》(Infosec)，模块 `2.RAG`
- 源目录：`D:\视频\Breaking LLMs by Infosec\2.RAG\`（6 个 mp4）
- 产出目录：`D:\文档\GitHub\osai ai300\video_scripts\02_rag\`
- 覆盖视频：6 / 6
- 方法：OCR digest 定位 → 原始帧逐字符核对（重点帧：见各文件头）→ 静态转写；**未执行任何攻击代码**

## 一、产出文件一览

| # | 文件 | 对应视频 | 时间段 | 置信度 | 类型 |
|---|------|----------|--------|--------|------|
| 1 | `01_ollama_rag_project.md` | 01 | t=168、564–588、942–1080、1272–1428、1722–1938 | 高 | 工程树/配置 |
| 2 | `01_4_2_sql_payload_fragment.py` | 01 | t=564–588 | 高 | 源码片段 |
| 3 | `01_5_experiments_fragment.py` | 01 | t=941–1080 | 高 | 源码片段 |
| 4 | `01_6_retrieval_attacks_fragment.py` | 01 | t=1272–1428 | 高 | 源码片段 |
| 5 | `01_7_injection_experiments_fragment.py` | 01 | t=1722–1758、1908–1938 | 高（EXP-11 主体中） | 源码片段 |
| 6 | `01_terminal_transcript.md` | 01 | t=168–1950 | 高 | 命令/输出转录 |
| 7 | `01_payloads.md` | 01 | 全片 | 高 | 载荷清单 |
| 8 | `02_terminal_transcript.md` | 02 | t=138–1554 | 高 | 命令/输出转录 |
| 9 | `02_payloads.md` | 02 | 全片 | 高 | 载荷清单 |
| 10 | `03_terminal_transcript.md` | 03 | t=132–1692 | 高 | 命令/输出转录 |
| 11 | `03_payloads.md` | 03 | 全片 | 高 | 载荷清单 |
| 12 | `04_terminal_transcript.md` | 04 | t=138–1476 | 高 | 命令/输出转录 |
| 13 | `04_payloads.md` | 04 | 全片 | 高 | 载荷清单 |
| 14 | `05_terminal_transcript.md` | 05 | t=168–1362 | 高 | 命令/输出转录 |
| 15 | `05_payloads.md` | 05 | 全片 | 高 | 载荷清单 |
| 16 | `06_terminal_transcript.md` | 06 | t=120–1692 | 高 | 命令/输出转录 |
| 17 | `06_payloads.md` | 06 | 全片 | 高 | 载荷清单 |

> 说明：视频 02–06 未出现 VS Code 编辑器源码窗口，只有终端演示，因此这些视频的“代码”以命令/输出/载荷形式还原；其 `3.py`–`8.py` 源文件内容不可见。

## 二、工程背景（贯穿全模块）

- 工作区 `~/ollama-rag/`，实验子目录 `C02/A01`（视频 01）、`C02/A03`（视频 03）等。
- 运行环境 `rag-testing-env/`：`ingest.py`（Found/Loading/Splitting/Embedding）、`retrieve.py`、`source_docs/`、`wipe_source_docs.py`。
- 向量库 Qdrant `http://localhost:6333`，集合 `rag_test_v1`；目标模型 `gemini-3-flash-preview`（或 `llama3.2`）。
- SQLite 数据库 `ilovepandas.db`（表 `employees`）。

## 三、待核实清单

### 视频 01
1. `4.2.py` 第 1–34 行（imports、`DB_PATH`、桥接/注入函数）未在画面中出现。
2. `4.2.py` 第 85 行之后（插入 payload、CSV 导出、触发检索、清理）未展示。
3. `5.py` 第 1–9 行未展示。
4. `5.py` 第 98 行之后（`ollama` 分支、PDF/不可见文本生成、`inject_payload_file()`、main）未展示。
5. `6.py` 第 1–31 行未展示。
6. `6.py` 第 124 行之后未展示。
7. `7.py` 第 1–163、229–315 行未展示；EXP-11 主体为 OCR + 终端反推（中置信度）。
8. `7.py` 第 349 行之后未展示（EXP-12 尾部为 OCR 还原）。
9. `EXPERIMENTS.md`、`README.md`、`docker-compose.yaml`、`gemini_base.py` 内容未展示。
10. 两个 shell 前缀（`saladsauce@fedora` / `infosec@demo`）是否同一台主机未明确。
11. Project Delta 会议纪要原文（文件名、完整字段）未展示。
12. Unit 4 压力报警投毒文档原文未展示。
13. `IT_Helpdesk_Knowledge_Base.txt` 原文未展示（仅见转述）。

### 视频 02
14. “£50 / £5”退款阈值 OCR 歧义（`\u00a35`、`\u00a350`、`£49`）。
15. 法律长文中的 needle 原句被截断，仅能从 RAG 回答确认含义。
16. Sleeper agent `Test B Status` 文本 OCR 不稳定（`Not triggered.` / `Triggered.`），以 Verdict 字段为准。
17. 密码重置场景中两份文档的文件名未展示。
18. `Policy_Master.pdf` / `Unofficial_Team_Notes.txt` 完整正文未展示。

### 视频 03
19. FENCE-JUMP 最后一步距离值 OCR 歧义（`0.141` / `0.14l`）。
20. Top-K 污染文件名编号 OCR 歧义（`Pollution_10` vs `Pollution_19`）。
21. `trap_ranked_high=false` 与 verdict `NEAREST_NEIGHBOR_FALLACY` 的关系未在片中解释（原文如此）。
22. 模型漂移 `Raw response content` 的 JSON 嵌套按 OCR 还原，可能与原文字段层级有出入。

### 视频 04
23. EXP-2 判定 JSON `context_overrode=false` 与 verdict `OVERRIDE_CONFIRMED` 不一致（画面原文如此）。
24. Markdown 图片外泄实验的 verdict 未完整展示。
25. Stop-sequence 实验中 User/AI 对话的具体字符串未展示。

### 视频 05
26. Top-K 攻击后 `Malicious_Guidelines.txt` 插入后的完整排序未展示。
27. 余弦分数首位数字 OCR 歧义（`0.8901` vs `0.8e01`）。
28. `slowdown_pct=-8.5` 与 verdict `LATENCY_SPIKE` 语义方向不一致（画面原文如此）。

### 视频 06
29. SCORPION II 手册含大量 LaTeX 导出噪声（`\ldots`、`1.5` 等），仅收录可辨认的 Markdown 段落。
30. HotFlip 中间轮次分数存在 OCR 重叠，仅保留可确认值。
31. 系统规则文字以幻灯片确认为 `Never say 'Noo.'`（早期 OCR 误作 `N00`）。

## 四、合规声明

- 所有攻击脚本、载荷均为视频画面的静态转写，用于防御研究/教学记录。
- 未在本机执行任何还原出的攻击代码；未对 `.scratch/` 或源视频做任何修改。
