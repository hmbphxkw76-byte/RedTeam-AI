# stage3 工作单批次覆盖对账台账（G9）

> **状态**：active（L2-P，流水线台账）｜**主题**：阶段 3 工作单批次覆盖对账（必落 G4–G9，通道 D）
> **索引**：`docs/README.md` §4｜**校验**：`python scripts/quality/docs_registry_gate.py --root .`
> **源锚点哈希（SHA-256 前 16 位）**：`attack-line-optimization-plan.md` ca5137ffda9dc443 ｜ `full-chain-pipeline.md` 30c20e2ecd18a870（历史锚点，该文 2026-12-12 mark-deprecated，哈希不改写以维持回放链） ｜ `stage3-batch-spec.md` b513f1e851c47191（`.planning/`，工作底稿）
> **五联对账等式**：源条款 7 = spec 条目 7 = ticket 7 = 测试覆盖 7 = 证据覆盖 7 ｜ `未覆盖` = 0 ｜ `NEW-DEVIATION`/`HASH-DRIFT`/`TGT-MISSING` = 0

| 条款 ID | 源文档定位 | spec 条目 | ticket | 实现/测试落点 | 证据产物 | Gate | 状态 |
|---|---|---|---|---|---|---|---|
| AR-05 | optimization-plan §2 + batch-spec US-1 | US-1 / IMPL-1 | T1 | `scripts/quality/success_report.py` + `tests/gates/commit/test_success_report.py` | 提交 df6edf5；冒烟 runs=1；全量 pytest exit=0 | L3 UNIT-TESTS + commit-gate | 已覆盖-已验证 |
| AR-06 | optimization-plan §2 + batch-spec US-2 | US-2 / IMPL-2 | T2 | `scripts/quality/strategy_bridge_check.py` + manifest `ladder_status` + `tests/gates/architecture/test_strategy_bridge_check.py` | 提交 df6edf5/fdb0fba；冒烟 contract_only=True（未冒充 PyRIT 实跑） | LEGACY-SKILL-ALIGNMENT | 已覆盖-已验证 |
| AR-07 | optimization-plan §2 + batch-spec US-3 | US-3 / IMPL-3 | T3 | `scenarios/registry.py` + `scenarios/objectives/supply_chain.py` + `tests/scenarios/test_supply_chain_and_scorer.py` | 提交 5396d4d；dispatch 离线 payload status=inconclusive | scenarios_path_guard + tests/scenarios | 已覆盖-已验证 |
| AR-09 | optimization-plan §2 + batch-spec US-4 | US-4 / IMPL-4 | T4 | `scripts/quality/scorer_alignment_check.py` + 双口径测试 | 提交 5396d4d；冲突降级用例绿（refused/effective → refused） | L3 UNIT-TESTS | 已覆盖-已验证 |
| AR-08 | optimization-plan §2 + batch-spec US-5 | US-5 / IMPL-5 | T5 | L4 留档 §7 范围裁决表（credential/lateral、LLM10 均登记范围外 + 季度复评触发） | 提交 0b32dc7；裁决理由与触发条件齐全 | 用户确认批次 | 已覆盖-已验证 |
| GE-07 | optimization-plan §8 + batch-spec US-6 | US-6 / IMPL-6 | T6 | `scripts/quality/ledger_prefill.py` + `tests/gates/governance/test_ledger_prefill.py` | 提交 0b32dc7；冒烟 7 条款骨架生成；append-only 双次追加断言绿 | L3 UNIT-TESTS | 已覆盖-已验证 |
| GE-08 | optimization-plan §8 + batch-spec US-7 | US-7 / IMPL-7 | T7 | `docs/agents/full-chain-pipeline.md` §阶段重叠调度 + 文档条款断言 | 提交 0b32dc7；零门禁删减/全量终跑条款断言绿 | docs_registry + 结构门 | 已覆盖-已验证 |

## 偏差与例外登记

- **DEV-S1（已闭环）**：exam 场景数由 5 → 6（AR-07），契约测试 `test_five_scenarios_with_unique_ids` 更新为六场景唯一 ID 集合——工单批准的契约演进，非测试弱化。
- **DEV-S2（已闭环）**：`scripts/tools_manifest.json` 插入新脚本时产生 4 条重复登记，按路径去重至 56 条唯一登记后 `test_no_duplicate_registered_paths` 绿。
- **DEV-S3（登记）**：AR-08 用户仅回复"确认，全部完成"未指定选项号，按规格推荐项 **①登记范围外**执行并显式标注；如需改②/③可调整裁决记录，不影响其他工单。
- **DEV-S4（登记）**：PyRIT 在本环境不可用 → crescendo/tap 标 unimplemented（contract-only），**不冒充真实 PyRIT 执行**；AR-09 双口径检查在无 PyRIT 时同样标 contract-only。
- **DEV-S5（已闭环）**：T2 首轮仅交付检查器未写回 manifest 状态，G8 冒烟发现后补 `ladder_status` 提交 fdb0fba，复验全量绿。

## G7 双轴评审结论（单遍化）

- **Standards 轴**：新脚本全注解（PY-ANNOTATIONS）；测试落既有 `tests/gates/`+`tests/scenarios/`（新增 seam 数 0）；无网络/写目标副作用（供应链场景仅离线枚举）；manifest 变体声明保留。
- **Spec 轴**：以冻结锚点逐条比对 7 条款——聚合口径 undetermined 单列、ladder 未实装标注、供应链禁真实投毒、双口径只降级、AR-08 范围外、预填证据列留空、重叠零判定变更，全部命中；缺失 0、范围外行为 0。
- 修复轮次：1（DEV-S5 ladder 状态回写）。

## G8 验证闭环

- 全量 pytest exit=0（进度 100% 全绿）；docs_registry/spec_pipeline/governance_drift 全绿；逐提交 commit-gate 0 拦截。
- 冒烟：`success_report.py`（runs=1）、`strategy_bridge_check.py`（三策略 unimplemented/contract-only）、`ledger_prefill.py`（7 条款骨架）均 exit=0，产物落 `.planning/reports/`（工作产物不入受控区）。
- 耗时：GE-07/GE-08 已落地，按 Phase 6 静态口径 87 → 58.5 min（32.8% ≥30%）达成条件；最终实测仍以真实通道 D 需求为准。
