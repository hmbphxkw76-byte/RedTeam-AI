# tests/ 平铺结构重构迁移记录

> **状态**：historical（L4，历史记录，不作现行依据）｜**主题**：change-record
> **索引**：`docs/README.md` §4｜**校验**：`python scripts/quality/docs_registry_gate.py --root .`

- 变更编号：REFACTOR-TESTS-20261203
- 执行时间：2026-12-03 18:00–18:20（UTC+8）
- 分支：`wip/tests-structure` → `refactor/tests-structure`
- 基线：`main` @ `0ef7f7e`
- 性质：纯结构重构，**零逻辑改动**（除路径推导与导入路径修正）

## 1. 动因与边界

`tests/` 根级平铺 23 个文件，超过 `directory_policy.json` 的 `dir_file_cap_warn=20`，是整改台账中唯一的存量 P1 项（`DIR-3db0ce5fe71e`）。

重构前先划定不可动边界，避免破坏可审计性：

| 类别 | 路径 | 结论 |
|---|---|---|
| 研究逐字镜像 | `docs/research/runs/**` | 不动。按用户指示该目录后续整体删除，不纳入整改 |
| 冻结模板逐字副本 | `docs/design/verbatim/**` | 不动，受哈希校验 |
| 审批证据 | `docs/design/approval/**` | 不动，改写会破坏审批链与凭证哈希 |
| 生成报告 | `docs/agents/reports/**` | 不手工改写，由门禁自行刷新 |
| 冻结契约用例 | `tests/` 根级 6 个文件 | 不动，路径被冻结模板 §5.3 逐条点名 |

冻结模板 `docs/design/verbatim/mvp-generation-prompt-template.md` §5.3 以**完整路径**形式规定 6 个用例文件（`tests/test_skills.py` 等）。因此 6 个文件保留根级，仅迁移其余 17 个。

## 2. 迁移映射（17 项）

| 原路径 | 新路径 | 相似度 |
|---|---|---:|
| `tests/test_architecture_consistency_gate.py` | `tests/gates/test_architecture_consistency_gate.py` | 100% |
| `tests/test_commit_gate.py` | `tests/gates/test_commit_gate.py` | 97% |
| `tests/test_directory_health_gate.py` | `tests/gates/test_directory_health_gate.py` | 78% |
| `tests/test_spec_pipeline_gate.py` | `tests/gates/test_spec_pipeline_gate.py` | 96% |
| `tests/test_spec_pipeline_gate_integration.py` | `tests/gates/test_spec_pipeline_gate_integration.py` | 97% |
| `tests/test_structure_gate.py` | `tests/gates/test_structure_gate.py` | 95% |
| `tests/test_backend_seam.py` | `tests/seams/test_backend_seam.py` | 96% |
| `tests/test_cli_seam.py` | `tests/seams/test_cli_seam.py` | 97% |
| `tests/test_compiler_seam.py` | `tests/seams/test_compiler_seam.py` | 100% |
| `tests/test_render_seam.py` | `tests/seams/test_render_seam.py` | 97% |
| `tests/test_scoring_seam.py` | `tests/seams/test_scoring_seam.py` | 100% |
| `tests/test_tools_seam.py` | `tests/seams/test_tools_seam.py` | 100% |
| `tests/test_boundary_negative.py` | `tests/contracts/test_boundary_negative.py` | 100% |
| `tests/test_config.py` | `tests/contracts/test_config.py` | 100% |
| `tests/test_contract_artifacts.py` | `tests/contracts/test_contract_artifacts.py` | 100% |
| `tests/test_seal_exam_evidence.py` | `tests/contracts/test_seal_exam_evidence.py` | 94% |
| `tests/test_target_values.py` | `tests/contracts/test_target_values.py` | 95% |

全部通过 `git mv` 执行，保留重命名追踪（`git log --follow` 可追溯原始历史）。

### 保留在根级（6 项）

`test_skills.py`、`test_tools_offline.py`、`test_runtime_demo.py`、`test_adapters.py`、`test_pyrit_adapter.py`、`test_render.py` —— 冻结模板 §5.3 路径契约，移动即违约。

## 3. 代码级适配

| 文件 | 改动 | 原因 |
|---|---|---|
| 10 个下移用例 | `parents[1]` → `parents[2]` | 目录深一层，仓库根推导需同步 |
| `tests/test_render.py` | 新增 `SEAMS_DIR` 并加入 `sys.path` | 其 `import test_render_seam` 依赖同目录，seam 已下移 |
| `tests/test_tools_offline.py` | 同上 | 其 `import test_tools_seam` 同上 |
| `scripts/quality/run_mvp_validation.py` | 更新 12 个 BC 节点 ID 路径 | 脚本按显式路径执行用例，路径失配即 BLOCK |
| `docs/agents/quality/commit_gate_policy.json` | `scan_excludes` 改为 `tests/gates/test_commit_gate.py` | 门禁自测文件需保持排除 |
| `scripts/tools_manifest.json` | 补登记 4 个目录治理脚本、去除重复条目 | 修复上一轮遗留的 `validate_skill_contract` BLOCK |

## 4. 引用修正（30 处 / 8 文件）

`docs/adr/adr-002-six-confirmed-test-seams.md`、`docs/agents/prompts/spec-pipeline-code-constraints.md`、`docs/agents/prompts/modules/pm-01`、`pm-02`、`pm-11`、`pm-12`、`docs/agents/quality/commit-gate-rollout.md`、`docs/agents/quality/spec-pipeline-audit-report.md`。

修正后全仓复扫（排除冻结副本、审批证据、生成报告、历史日志）残留旧路径引用 **0** 处。

## 5. 验证结果

| 项 | 结果 |
|---|---|
| `pytest` 全量 | 334 passed / 11 subtests passed（较迁移前 333 增 1，因 `ROOT` 修正后参数化用例完整发现） |
| `run_mvp_validation.py --root .` | PASS（A/B/C/D 四阶段；BC-01～14 全 PASS） |
| `structure_gate.py --all` | PASS｜2611 文件｜阻塞 0｜提示 0（迁移前为提示 1） |
| `directory/health_gate.py` | PASS｜合规率 100.00%｜整改率 100.00%｜台账本次闭环 1 |
| `commit_gate.py run` | 213 项检查，拦截 0 |
| `spec_pipeline_gate.py` | PASS｜42 检查｜阻塞 0 |
| `architecture_consistency_gate.py` | PASS（exit 0） |
| `validate_skill_contract.py --check-missing` | PASS｜31 脚本全部登记 |

## 6. 回滚路径

单体回滚（推荐，原子性最好）：

```bash
git revert <本提交哈希>            # 反向提交，保留审计痕迹
```

提交级回滚（等价）：

```bash
git checkout <本提交哈希>~1 -- tests/ scripts/ docs/
```

手工回滚单个文件（如需保留其他改动）：

```bash
git mv tests/gates/test_commit_gate.py tests/test_commit_gate.py
git checkout <本提交哈希>~1 -- tests/test_commit_gate.py
```

注意：回滚后须同步撤销 `run_mvp_validation.py` 的 BC 节点路径、`commit_gate_policy.json` 的 `scan_excludes` 与 8 份文档引用，否则路径校验与门禁会失配。回滚完成需重跑第 5 节全部验证项。

## 7. 残留说明

- `docs/agents/prompts/modules/pm-12-tests-gates.md` 等文档仍提及 `tests/test_safety_controls.py`、`test_llm_seam.py`、`test_rag_seam.py` 等**仓库中并不存在**的文件名，属重构前既有文档漂移，不在本次范围内；如需闭环应单独立项。
- 冻结副本 `docs/design/verbatim/**` 与审批证据仍保留旧路径文本，属历史快照与既成凭证，按治理规则不得改写。
