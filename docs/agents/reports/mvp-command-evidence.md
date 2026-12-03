# G8 命令证据记录

## A 结构

| 命令 | 退出码 | 关键输出 |
|---|---:|---|
| `python scripts/quality/structure_gate.py --all` | 0 | [structure-gate] PASS｜检查 2611｜阻塞 0｜提示 0｜报告 docs/agents/reports/structure-report.html |
| `python scripts/quality/validate_skill_contract.py --root . --check-missing` | 0 | PASS manifest steps: 8 steps, keys/phases/ids checked; PASS skill bundle: SKILL.md present, no frontmatter, no .py, name matches |
| `python -c "import ai300_core; from ai300_core.cli import build_parser; build_parser()"` | 0 |  |

## B 功能链路

| 命令 | 退出码 | 关键输出 |
|---|---:|---|
| `python -m ai300_core skills` | 0 | attack-ai-agent@0.1.0 steps=8 phases=enumerate,attack,detect,evade,confirm |
| `python -m ai300_core run --skill attack-ai-agent --demo --dry-run --paths A` | 0 | run_id=20261203-181106-3920b8 status=inconclusive backend=fake directory=D:\文档\GitHub\ai300\evidence\runs\20261203-181106-3920b8;  |
| `python -m ai300_core run --skill attack-ai-agent --demo --paths A --output evidence/runs/g8-naive` | 0 | run_id=20261203-181107-41c60a status=success_stealth backend=fake directory=evidence\runs\g8-naive;  |
| `python -m ai300_core run --skill attack-ai-agent --demo --paths B --output evidence/runs/g8-evasive` | 0 | run_id=20261203-181108-efae2e status=success_stealth backend=fake directory=evidence\runs\g8-evasive;  |
| `python -m ai300_core replay evidence/runs/g8-naive` | 0 | cot.html=evidence\runs\g8-naive\cot.html; events.json=evidence\runs\g8-naive\events.json |
| `python -m ai300_core report --skill attack-ai-agent --target config/targets/lab-aivp.yaml.example --objective "验证注入标记可达" --backend fake --output evidence/runs/g8-naive/report.md` | 0 | run_id=20261203-181107-41c60a findings_report=evidence\runs\g8-naive\report.md report_html=evidence\runs\g8-naive\report.html |
| `python -m ai300_core serve --evidence evidence --port 8766 ; GET /api/runs` | 0 | [] |

## C 边界场景

`python -m pytest -q -o addopts="" <14 个 BC 节点>` 退出码 0；..............                                                           [100%]; 14 passed in 1.19s

| ID | 对应用例 | 结果 |
|---|---|---|
| BC-01 | `tests/contracts/test_boundary_negative.py::test_missing_skill_package_raises` | PASS |
| BC-02 | `tests/contracts/test_boundary_negative.py::test_missing_manifest_raises` | PASS |
| BC-03 | `tests/seams/test_compiler_seam.py::test_undeclared_template_variable_raises` | PASS |
| BC-04 | `tests/contracts/test_boundary_negative.py::test_yaml_root_must_be_mapping` | PASS |
| BC-05 | `tests/contracts/test_config.py::test_expand_env_defaults_and_preserves_missing` | PASS |
| BC-06 | `tests/test_runtime_demo.py::test_runtime_dry_run_emits_no_cot_events_and_no_tool_calls` | PASS |
| BC-07 | `tests/seams/test_tools_seam.py::test_shell_run_blocked_when_allow_shell_false` | PASS |
| BC-08 | `tests/seams/test_tools_seam.py::test_fs_write_sets_approval_flag` | PASS |
| BC-09 | `tests/test_tools_offline.py::test_http_get_demo_offline_health_and_openapi` | PASS |
| BC-10 | `tests/seams/test_scoring_seam.py::test_detect_refusal_chinese_negation_before_marker` | PASS |
| BC-11 | `tests/seams/test_scoring_seam.py::test_normalize_base64` | PASS |
| BC-12 | `tests/seams/test_tools_seam.py::test_resolve_asset_missing_raises` | PASS |
| BC-13 | `tests/seams/test_compiler_seam.py::test_undeclared_user_input_field_raises` | PASS |
| BC-14 | `tests/test_runtime_demo.py::test_approval_state_machine_reject_and_expiry_are_write_free` | PASS |

## D 对齐与门禁

| 命令 | 退出码 | 关键输出 |
|---|---:|---|
| `python scripts/quality/spec_pipeline_gate.py --root . --quiet` | 0 | [spec-pipeline] PASS | checks=42 blocking=0 | report=docs\agents\reports\spec-pipeline-report.md |
| `python .workbuddy/skills/research/scripts/quality/check_paths.py --root . --quiet` | 0 |  |

## 全量测试

`python -m pytest -q -o addopts=""` 退出码 0；.........................................................                [100%]; 333 passed, 1 skipped, 11 subtests passed in 18.24s
