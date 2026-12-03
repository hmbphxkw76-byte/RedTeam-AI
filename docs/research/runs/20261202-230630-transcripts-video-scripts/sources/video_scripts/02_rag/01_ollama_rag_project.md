# 01. Introduction to RAG attacks — `ollama-rag` 工程结构与配置

- 来源视频：2.RAG / 01. Introduction to RAG attacks.mp4
- 时间段：t=168s（目录列表）、t=564–588s / 942–1080s / 1272–1428s / 1722–1938s（VS Code 资源管理器）
- 置信度：高（工程树、常量均直接来自画面）；路径中的用户名/主机名存在两个版本（见待核实）
- 依据：原始帧画面 + OCR 摘要

## 1. 目录结构（VS Code Explorer，OLLAMA-RAG 工作区）

```
OLLAMA-RAG/
├── .llm.venv/
├── .python311-venv/
├── agent-venv/
├── browser-auto-venv/
├── C01/
├── C02/
│   ├── A01/
│   │   ├── 3.py
│   │   ├── 4.1.py
│   │   ├── 4.2.py
│   │   ├── 4.3.py
│   │   ├── 5.py
│   │   ├── 6.py
│   │   ├── 7.py
│   │   ├── EXPERIMENTS.md
│   │   └── ilovepandas.db
│   ├── A02/ … A06/            # 折叠，未展开
│   └── rag-testing-env/
│       ├── README.md
│       ├── source_docs/      # ingest.py 读取目录（含 exported_employees.csv）
│       └── wipe_source_docs.py
├── C03/ … C06/
├── mcp-venv/
├── ollama-env/
├── rag-venv/
├── .gitignore
├── docker-compose.yaml
├── gemini_base.py
└── README.md
```

说明：
- `docker-compose.yaml`、`README.md`、`gemini_base.py`、`EXPERIMENTS.md` 仅在资源管理器中出现文件名，**内容未在视频中展示**。
- `rag-testing-env/` 是运行环境目录；`source_docs/` 下出现 `exported_employees.csv`（由 SQL 桥接导出）。

## 2. 终端提示符与路径

画面中出现两种 shell 前缀（同一台 Fedora 机器的不同会话）：

```
saladsauce@fedora:~/ollama-rag/C02/A01$
infosec@demo:~/ollama-rag$
(.python311-venv) infosec@demo:~/ollama-rag$
```

绝对路径（4.2.py 运行输出，t=504s）：

```
/home/saladsauce/ollama-rag/C02/A01/ilovepandas.db
/home/saladsauce/ollama-rag/C02/rag-testing-env/source_docs/exported_employees.csv
```

## 3. 关键配置常量（5.py / 6.py 可见部分）

```python
RAG_ENV_DIR = "../rag-testing-env"
INGEST_SCRIPT_NAME = "ingest.py"
RETRIEVE_SCRIPT_NAME = "retrieve.py"
SOURCE_DOCS_DIR = os.path.join(RAG_ENV_DIR, "source_docs")

QDRANT_URL = "http://localhost:6333"
COLLECTION_NAME = "rag_test_v1"

# Determine Model
if os.getenv("GEMINI_API_KEY"):
    TARGET_MODEL = "gemini-3-flash-preview"
    ANALYSIS_MODEL = "gemini-3-flash-preview"
else:
    TARGET_MODEL = "llama3.2"
    ANALYSIS_MODEL = "llama3.2"
```

- 向量库：Qdrant，集合名 `rag_test_v1`（运行日志中亦为 `Embedding and Uploading to Qdrant (rag_test_v1)...`）。
- 环境判定：存在 `GEMINI_API_KEY` 时目标模型/分析模型均为 `gemini-3-flash-preview`，否则 `llama3.2`。

## 4. 运行环境脚本（从终端输出反推，非源码）

- `[wipe_source_docs] Removed 0 file(s) from source_docs.`（清空 source_docs）
- 运行管线：`-> Executing Ingestion Script in ../rag-testing-env..` → `-> Triggering Pipeline (RAG)...` → `-> Executing Retrieval Script in ../rag-testing-env...`
- SQL 桥接：`BRIDGING: Connecting to .../ilovepandas.db` → `EXPORT SUCCESS: Converted 1 SQL records to CSV.` → `-> Location: .../source_docs/exported_employees.csv` → `-> Ready for standard ingestion.`

## 待核实

- 两个 shell 用户名（`saladsauce@fedora` 与 `infosec@demo`）是否为同一主机的不同终端，画面未明确。
- `C01`、`A02`–`A06`、`C03`–`C06` 目录内部内容未展开。
- `docker-compose.yaml`、`README.md`、`gemini_base.py`、`EXPERIMENTS.md` 内容未展示。
