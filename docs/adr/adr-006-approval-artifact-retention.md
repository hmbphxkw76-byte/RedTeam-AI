# ADR-006: 审批工件的两级保留（决策永久 / 原文限期）

> **状态**：active（L1，现行）｜**主题**：决策：审批证据保留多久、保留到什么粒度
> **索引**：`docs/README.md` §4｜**校验**：`python scripts/quality/docs_registry_gate.py --root .`

- 状态：Accepted
- 日期：2026-12-04
- 相关：ADR-005、`docs/design/approval/README.md` §1.2、`scripts/quality/approval_retention.py`

## 上下文

`docs/design/approval/` 曾占 17 MB，其中 `approval.jsonl` 11 MB、`requests/` 5.6 MB。
原因是每条审批事件把整份文件快照内联进 `changes` 字段：51 行日志里有 10 条事件单条即达 2.4 MB，
而 `requests/` 又保存了同一份内容的全量上下文。

同时，ADR-005 把 `approval.jsonl`、`requests/`、`receipts/` 一律判为「不可重建，必须入库」，
这条结论对**决策事实**成立，对**原文快照**过强：`design_guard enforce` 只读取
`receipts/<id>.json` 的 `after_hashes`，`approval.jsonl` 的 `changes` 与 `requests/`
原文都不参与任何校验（已核对 `design_guard.py` 的 `enforce` 分支）。

用户决策（2026-12-04）：不需要长期保留完整审批原文。

## 决策

审批工件按**粒度**分层，而非整体保留或整体删除：

| 工件 | 保留期 | 理由 |
|---|---|---|
| `receipts/<id>.json` | 永久 | 唯一校验依据，KB 级 |
| `approval.jsonl` 事件本体 | 永久 | 时间、请求号、审批人、结论、理由，构成可审计的决策序列 |
| `approval.jsonl` 的 `changes` 载荷 | 压缩为摘要 | 超过 4 KiB 即替换为 `changes_digest`/`changes_count`/`changes_paths` |
| `requests/<id>.json` | 90 天 | 到期打包 `archive/*.tar.gz` 后删除原文件 |

三条不变式：

1. **行数与顺序不变**：压缩只替换字段内容，「只追加、不删行」仍然成立。
2. **决策可复核**：任一条历史决策都能凭 `changes_paths` + `changes_digest` 与 git 历史对账。
3. **校验不受影响**：`enforce` 依赖的 `after_hashes` 在 `receipts/` 中，压缩与归档都不触碰。

## 结果

- `approval.jsonl` 11 MB → 18 KB（−99.8%），`docs/design/approval/` 17 MB → 5.7 MB。
- 保留窗口内的原文仍在本机可查；超期原文仅存压缩包，且压缩包不入库。
- 代价：超出 90 天且未归档的原文不可再逐字复核，只能凭摘要与 git 历史比对。若某次审批需要长期
  逐字留证，应在该 `requests/<id>.json` 上显式标记 `retain: true` 并由人工豁免归档。

## 备选方案与取舍

| 方案 | 结论 |
|---|---|
| 全部永久保留 | 体量随审批次数线性增长，单条 2.4 MB 不可持续 |
| 只保留 `receipts/`，日志与请求全删 | 丢失「谁在何时因何批准」的决策序列，审计链断裂 |
| 把 `requests/` 整体移出版本控制 | 保留窗口内的复核能力也一并失去；且新克隆仓库对在途请求无法 `execute` |
