# 文档归档登记簿

> **状态**：active（L3，现行）｜**主题**：文档归档登记
> **索引**：`docs/README.md` §4｜**校验**：`python scripts/quality/document_retirement.py verify --root .`

本登记簿由 `scripts/quality/document_retirement.py apply --plan <确认计划>` 的 archive/delete
处置追加维护：每次归档追加一行；归档副本被物理删除时在该行行尾追加「已删除」标记
（`verify` 据此豁免存在性核验）。恢复方式：git 历史（`git log --follow`）或按本簿逆向移回
并同步 `docs_registry.json`。

退役审计日志：`docs/archive/retirement-audit.jsonl`（首次处置时创建，追加式只增不改，
9 要素 + 指纹，校验规则见 `docs/agents/quality/document_retirement_policy.json`）。
规则正文：`docs/agents/document-retirement-policy.md`。

| 原路径 | 归档路径 | 日期 | 处置 | 说明 | superseded_by |
|---|---|---|---|---|---|
