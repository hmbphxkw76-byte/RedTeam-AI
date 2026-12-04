# ADR-005: 生成物与审计证据的入库边界

> **状态**：active（L1，现行）｜**主题**：决策：哪些生成物入库、哪些按需生成
> **索引**：`docs/README.md` §4｜**校验**：`python scripts/quality/docs_registry_gate.py --root .`

- 状态：Accepted
- 日期：2026-12-04
- 相关：`docs/agents/documentation-ssot-standards.md` §7、`.gitignore`、`docs/design/approval/README.md`

## 上下文

`docs/` 体积曾达 39 MB，其中 `docs/design/approval/` 17 MB、`docs/research/runs/` 15 MB、
`docs/design/alignment/reports/` 3 MB。构成多为脚本副产物。同时存在两个反向问题：

1. **重复**：`alignment/reports/` 同时保留 strict 与非 strict 两套报告，读者无从判断以哪份为准。
2. **噪声**：门禁每跑一次就重写十余份报告，`git status` 长期不干净，真实改动被淹没；而
   `docs/agents/reports/ci-cd-audit-20261203.md` 又被其他文档按行号引用，删不得。

"生成物是否入库"没有统一答案，因此需要按**可重建性**与**被引用方式**分类裁决。

## 决策

判定顺序：先问"能否重建"，再问"是否被当作证据引用"。

| 类别 | 判定 | 处理 |
|---|---|---|
| 可重建 + 无引用 | 通知、strict 报告 | **不入库**：`.gitignore` 排除，按需生成 |
| 可重建 + 被引用 | 门禁报告、对齐报告 | **入库**，但不得与内容改动同批提交（跑完验证即 `git checkout` 还原） |
| 不可重建 | `approval.jsonl`、`requests/`、`receipts/` | **必须入库**：审批证据链，删除即失去可审计性 |
| 追加式 | `*-skip.jsonl`、`*-alerts.jsonl`、`approval.jsonl` | 入库，只增不改；diff 本身即证据 |

具体条目：

- `.gitignore` 排除 `docs/design/approval/notifications/**`（CLI 可重放）与
  `docs/design/alignment/reports/*-strict.*`（默认非 strict 报告才是基准）。
- `docs/agents/reports/` 保留，其中生成型文件在 registry 的 `generated_globs` 中**逐个列举**。
- 入库报告的使用纪律写入 `docs/agents/documentation-ssot-standards.md` §7.2。

## 后果

- 正向：仓库瘦身约 3 MB；`git status` 只在真实改动时变脏；strict 模式歧义消除，报告只有一个基准版本。
- 风险：`notifications/**` 移出索引后，历史通知只能从 `approval.jsonl` 重建。已确认该日志完整记录
  请求 ID、审批人、时间与结论，重建路径可用（`docs/design/approval/README.md` 记录命令）。
- 约束：`requests/` **不得**归档到对象存储或删除——`design_guard enforce` 用其 `after_hashes`
  逐文件比对，缺失即无法判定变更是否获批。

## 替代方案

| 方案 | 否决理由 |
|---|---|
| 报告全部不入库 | 多个文档按行号引用报告内容，删除即断链；故障排查失去快照 |
| 报告全部入库且随提交更新 | 每提交塞入十余份生成 diff，评审噪声大于信息量 |
| 全部转 CI artifact | 本地与离线场景无 artifact，且行号引用需要稳定路径 |
