# ADR-003: 单一运行根目录，禁止第二个 run 目录

> **状态**：active（L1，现行）｜**主题**：decision-record
> **索引**：`docs/README.md` §4｜**校验**：`python scripts/quality/docs_registry_gate.py --root .`

- 状态：Accepted
- 日期：2026-12-03
- 相关：`docs/design/verbatim/mvp-generation-prompt-template.md`、`GLOSSARY.md`（证据七件套）

## 上下文

冻结基线规定一次运行的权威事实源是 `evidence/runs/<run_id>/events.jsonl` 与 `result.json`，证据七件套在该目录下成套落盘，replay 应可确定性重建。若命令在别处另建一个 run 目录（例如 `evidence/reports/auto-<timestamp>/`），会出现两个事实源：`result.json` 的 `run_id` 与实际事件归属错位，报告引用不存在的运行目录，五联对账与哈希链失效。

## 决策

1. 唯一运行根目录为 `evidence/runs/<run_id>/`；七件套必须成套写入该目录。
2. 禁止在 `evidence/runs/` 之外新建任何 run 目录；`report` 类命令只做只读派生输出，不得再生成一套七件套。
3. 每个 `events.jsonl` 只属于一个 `run_id`，`seq` 从 1 连续递增无重复；跨运行边界必须切分文件，不得追加到同一文件（防止 W1 类事实源混淆）。
4. 派生文件（`summary.json`、`timeline.md`、`evidence.md`、`cot.html`）由 `write_outputs` / `replay` 从权威源渲染，replay 前后逐字节一致；任何手写或"另存"派生文件视为违规。

## 后果

- 正向：`run_id` 与事件、报告一一对应，哈希链可复核，满足 M-18（事件哈希可重算率 100%）。
- 代价：报告查看器必须按 `evidence/runs/<run_id>/` 定位产物，不能在第二目录缓存副本；尚未落地的双目录行为按偏差处理，不计覆盖。
- 验证纪律：`CONTRACT_NOTES.md` 中登记的偏差一律不计为实现覆盖；未实际执行的能力（如审批状态机、实况目标）标记为待验证。
