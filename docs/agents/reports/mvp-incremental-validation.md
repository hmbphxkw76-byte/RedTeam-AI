# T01–T16 增量验证记录（G5）

> 依据：冻结文档 §3「每任务完成后立即执行增量验证并通过才能进入下一任务」。
> 实现提交：`b331b6e`（T01–T11）、`496931d`（G7 修复）；验证驱动：`scripts/quality/run_mvp_validation.py`。

| 工单 | 优先级 | 红→绿证据 | 增量验证命令 | 结果 | 证据 |
|---|---|---|---|---|---|
| T01 | P0 | `tests/test_skills.py` 先 5 failed 后 5 passed | `python scripts/quality/structure_gate.py --all`；`python -c "import ai300_core"` | PASS | 结构门 2546 路径 0 违规；导入冒烟退出 0 |
| T02 | P0 | manifest/载荷断言先红后绿 | `python -m ai300_core skills` | PASS | `attack-ai-agent@0.1.0 steps=8 phases=enumerate,attack,detect,evade,confirm` |
| T03 | P0 | `tests/test_scoring_seam.py` 29 项先红后绿 | `python -m pytest -q tests/test_scoring_seam.py`；BC-10/11 | PASS | 29 passed；拒绝语境优先、归一化命中 |
| T04 | P0 | `tests/test_tools_seam.py` 21 项先红后绿 | `python -m pytest -q tests/test_tools_seam.py`；BC-07/08/09/12 | PASS | 21 passed；demo 零网络、权限守卫 |
| T05 | P0 | `tests/test_runtime_demo.py` 先红后绿 | `python -m ai300_core run --skill attack-ai-agent --demo --dry-run --paths A` | PASS | 退出 0；`run.started`+`plan.dry_run`，五类 CoT 事件 0 |
| T06 | P1 | `tests/test_backend_seam.py` 22 项先红后绿 | 惰性导入子进程检查 + auto 降级 | PASS | 顶层无 PyRIT import；`degraded=true`+reason |
| T07 | P1 | `tests/test_compiler_seam.py` 26 项先红后绿 | 17 项指纹键与重算 | PASS | 26 passed；`CompiledPrompt` 恰 11 字段 |
| T08 | P1 | `tests/test_render_seam.py` 先红后绿 | `python -m ai300_core replay evidence/runs/g8-naive` | PASS | `cot.html`/`summary.json` 哈希一致 |
| T09 | P1 | 报告仅收已验证发现断言 | `python -m ai300_core report ... --output evidence/runs/g8-naive/report.md` | PASS | `report.html` 同目录；退出 0 |
| T10 | P1 | `tests/test_cli_seam.py` 12 项先红后绿 | 六类命令 + 参数互斥 + run_id 格式 | PASS | 12 passed；无第二 run 目录 |
| T11 | P2 | `tests/test_tools_offline.py`/`test_render.py` 各 10 项 | `python -m pytest -q -o addopts=""` | PASS | 298 passed, 1 skipped（PyRIT 缺失允许） |
| T12 | P2 | `tests/test_contract_artifacts.py` 12 项先红后绿 | `evidence/runs/g8-naive/` 九类产物检查 | PASS | 12 passed；9/9 产物存在且字段齐全 |
| T13 | P2 | 侦察资产信任分级断言 | `write_recon_evidence` 实测 | PASS | 蜜罐标 `suspected_trap`，无证据标 `unverified` |
| T14 | P2 | 契约门禁负向注入退出 1 | `python scripts/quality/validate_skill_contract.py --root . --check-missing` | PASS | 0 violations；缺失键变异被拦截 |
| T15 | P3 | A/B/C/D 四阶段真实命令 | `python scripts/quality/run_mvp_validation.py --root .` | PASS | 四阶段全 PASS；硬门 0 失败 |
| T16 | P3 | 五联对账 + 收口门禁 | `python scripts/quality/spec_pipeline_gate.py --root . --quiet` | PASS | 42 checks，0 blocking |

## 汇总

- 全部 16 票在 fresh context 中执行，测试先失败后通过；未发现横向切片。
- 每票增量验证退出码与关键输出见 `docs/agents/reports/mvp-command-evidence.md`。
- 全量测试：298 passed、1 skipped（PyRIT 未安装，模板允许），0 failed。
