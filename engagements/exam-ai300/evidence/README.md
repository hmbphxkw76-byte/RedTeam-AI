# exam-ai300 交战实例 · 证据区

本目录是 AI-300 考试交战实例（`engagements/exam-ai300/`）的证据数据区。

## 与代码包工作区的边界

- **代码包工作区**：`scenarios/evidence/`（仓库顶层 `scenarios/` 代码包内）——存放证据链代码（`chain.py`、`__init__.py`）与**封存工作流**（`scripts/security/seal_scenarios_evidence.py` 的 `SCENARIOS_DIR` 硬编码目标，含 `.seal.local.json` 封存件）。该工作区路径被测试与门禁硬引用，不随实例迁移。
- **实例数据区**（本目录）：存放本交战实例的运行证据数据；未来考试运行产出的实例级证据落位于此。

## 明文报告纪律（两处同规）

- 明文文件必须使用 `.local.md` / `.local.txt` / `.local.json` 后缀；两处均已被 `.gitignore` 排除，**不会进入版本库**。
- 禁止执行 `git clean -fdx`（会删除被忽略的明文文件）；清理时只用 `git clean -fd`。
