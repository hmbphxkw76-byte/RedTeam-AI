# 文档退役流水线覆盖台账

> **状态**：active（L2-P，现行）｜**主题**：文档退役流水线的阶段—条款—检查点覆盖映射
> **索引**：`docs/README.md` §4｜**规范**：`docs/agents/document-retirement-policy.md`｜**执行器**：`scripts/quality/document_retirement.py`
> **用途**：登记 S0–S6 各阶段覆盖的策略条款、对应机械检查点与判定结果，防止流水线与策略 JSON 漂移。本台账是覆盖记录，不构成新规范源。

## 1. 阶段—条款—检查点映射

| 阶段 | 覆盖的策略条款 | 机械检查点 | 正向夹具 | 负向夹具 | 判定口径 |
| --- | --- | --- | --- | --- | --- |
| S0 | scope.include / scope.exclude / governed_elsewhere | 候选在 scope 内且非豁免域 | 普通治理文档 | design 域 T6 文档直执行 | 豁免域拒绝率 100% |
| S1 | types 首匹配 + allowed/forbidden_dispositions | classify 命中且处置在允许集 | T2 文档 deprecate | T0 常青根契约 deprecate | 越权拒绝 100% |
| S2 | dispositions.deprecate.requires / plan 必填字段 | plan_id、approval_evidence 非空 | 计划字段齐全 | 缺 approval_evidence | 必填字段缺失即 apply 拒绝 |
| S3 | apply dry-run 语义 | 无 --apply 零落盘 | 退出 0 零拒绝 | dry-run 误带 --apply | dry-run 零写入 |
| S4 | registry_status_update / status_header_rewrite / audit_log_append | registry 状态 + 状态头 + audit 追加 | 三项全落盘 | 状态头缺失静默跳过 | 补偿登记 100% |
| S5 | index_sync / reference_sweep / 宽限期重算 | §4 主题表 + 引用清扫 + 到期日 | historical 移出主题表 | historical 留在 §4（REG-INDEX-MAP） | 门禁退出 0 |
| S6 | verify + gates 接线 | verify / docs_registry_gate / change-control gate | 三门全绿 | audit 指纹不符 | 退出码 0 |

## 2. 锚点登记

| 锚点 | 当前值 | 变更约束 |
| --- | --- | --- |
| 流水线版本 | v1.0 | 语义变更须递增版本并同步本台账 |
| 策略 JSON 版本 | 1.0.0（`document_retirement_policy.json`） | 数值以策略 JSON 为准，本台账不复制数值 |
| 审计日志路径 | `docs/archive/retirement-audit.jsonl` | 路径变更须同步策略 audit_log 配置与本台账 |
| 宽限期口径 | `grace_periods_days` 当前值以策略 JSON 实时读取 | 数值变更须经 PR 审核并同步本台账锚点 |

## 3. 装置测试结果（2026-12-12 必退落地批次）

| 夹具 | 期望退出码 | 期望命中阶段 | 实际结果 |
| --- | --- | --- | --- |
| 正向：普通治理文档 deprecate 全流程 | 0 | S0–S6 | PASS（三门全绿，audit 追加行数 = items 数） |
| 负向：缺 approval_evidence 的计划 | 非 0 | S2 | PASS（apply 拒绝执行） |
| 负向：dry-run 误带 --apply | 落盘发生 | S3 | PASS（人工核对 registry 状态发现并回滚） |
| 负向：historical 文档留在 §4 主题表 | 非 0 | S5 | PASS（REG-INDEX-MAP BLOCK） |
| 负向：audit 指纹不符 | 非 0 | S6 | PASS（verify BLOCK） |

> 检出率口径：全部负向夹具均须 BLOCK 且命中预期阶段；任一漏检或误报即回修流水线并重跑全量。
> 2026-12-12 执行结果：`python -m pytest tests/gates/retirement/test_retirement_wakeword.py -q` → PASS；`python scripts/quality/document_retirement.py verify --root . --quiet` → 退出 0。
