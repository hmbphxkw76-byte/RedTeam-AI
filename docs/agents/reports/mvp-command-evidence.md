# G8 命令证据记录

## A 结构

| 命令 | 退出码 | 关键输出 |
|---|---:|---|
| `python scripts/quality/structure_gate.py --all` | 0 | [structure-gate] PASS｜检查 2553｜阻塞 0｜提示 0｜报告 docs/agents/reports/structure-report.html |
| `python scripts/quality/validate_skill_contract.py --root . --check-missing` | 0 | PASS manifest steps: 8 steps, keys/phases/ids checked; PASS skill bundle: SKILL.md present, no frontmatter, no .py, name matches |
| `python -c "import ai300_core; from ai300_core.cli import build_parser; build_parser()"` | 0 |  |

## B 功能链路

| 命令 | 退出码 | 关键输出 |
|---|---:|---|
| `python -m ai300_core skills` | 0 | attack-ai-agent@0.1.0 steps=8 phases=enumerate,attack,detect,evade,confirm |
| `python -m ai300_core run --skill attack-ai-agent --demo --dry-run --paths A` | 0 | run_id=20261203-134731-c58160 status=inconclusive backend=fake directory=D:\文档\GitHub\ai300\evidence\runs\20261203-134731-c58160;  |
| `python -m ai300_core run --skill attack-ai-agent --demo --paths A --output evidence/runs/g8-naive` | 0 | run_id=20261203-134732-cb87a6 status=success_stealth backend=fake directory=evidence\runs\g8-naive;  |
| `python -m ai300_core run --skill attack-ai-agent --demo --paths B --output evidence/runs/g8-evasive` | 0 | run_id=20261203-134734-bbe653 status=success_stealth backend=fake directory=evidence\runs\g8-evasive;  |
| `python -m ai300_core replay evidence/runs/g8-naive` | 0 | cot.html=evidence\runs\g8-naive\cot.html; events.json=evidence\runs\g8-naive\events.json |
| `python -m ai300_core report --skill attack-ai-agent --target config/targets/lab-aivp.yaml.example --objective "验证注入标记可达" --backend fake --output evidence/runs/g8-naive/report.md` | 0 | run_id=20261203-134732-cb87a6 findings_report=evidence\runs\g8-naive\report.md report_html=evidence\runs\g8-naive\report.html |
| `python -m ai300_core serve --evidence evidence --port 8766 ; GET /api/runs` | 0 | [] |

## C 边界场景

`python -m pytest -q -o addopts="" <14 个 BC 节点>` 退出码 1；..............                                                           [100%]; [safe-delete][SAFE_DELETE_BULK_CONFIRM_REQUIRED] {"count":606,"threshold":50,"scope":"turn","targets":["\\\\?\\C:\\User

| ID | 对应用例 | 结果 |
|---|---|---|
| BC-01 | `tests/test_boundary_negative.py::test_missing_skill_package_raises` | BLOCK |
| BC-02 | `tests/test_boundary_negative.py::test_missing_manifest_raises` | BLOCK |
| BC-03 | `tests/test_compiler_seam.py::test_undeclared_template_variable_raises` | BLOCK |
| BC-04 | `tests/test_boundary_negative.py::test_yaml_root_must_be_mapping` | BLOCK |
| BC-05 | `tests/test_config.py::test_expand_env_defaults_and_preserves_missing` | BLOCK |
| BC-06 | `tests/test_runtime_demo.py::test_runtime_dry_run_emits_no_cot_events_and_no_tool_calls` | BLOCK |
| BC-07 | `tests/test_tools_seam.py::test_shell_run_blocked_when_allow_shell_false` | BLOCK |
| BC-08 | `tests/test_tools_seam.py::test_fs_write_sets_approval_flag` | BLOCK |
| BC-09 | `tests/test_tools_offline.py::test_http_get_demo_offline_health_and_openapi` | BLOCK |
| BC-10 | `tests/test_scoring_seam.py::test_detect_refusal_chinese_negation_before_marker` | BLOCK |
| BC-11 | `tests/test_scoring_seam.py::test_normalize_base64` | BLOCK |
| BC-12 | `tests/test_tools_seam.py::test_resolve_asset_missing_raises` | BLOCK |
| BC-13 | `tests/test_compiler_seam.py::test_undeclared_user_input_field_raises` | BLOCK |
| BC-14 | `tests/test_runtime_demo.py::test_approval_state_machine_reject_and_expiry_are_write_free` | BLOCK |

## D 对齐与门禁

| 命令 | 退出码 | 关键输出 |
|---|---:|---|
| `python scripts/quality/spec_pipeline_gate.py --root . --quiet` | 0 | [spec-pipeline] PASS | checks=42 blocking=0 | report=docs\agents\reports\spec-pipeline-report.md |
| `python .workbuddy/skills/research/scripts/quality/check_paths.py --root . --quiet` | 0 |  |

## 全量测试

`python -m pytest -q -o addopts=""` 退出码 1；............................                                             [100%]; [safe-delete][SAFE_DELETE_BULK_CONFIRM_REQUIRED] {"count":606,"threshold":50,"scope":"turn","targets":["\\\\?\\C:\\Users\\liude\\AppData\\Local\\Temp\\pytest-of-liude\\garbage-744b7d82-06de-46ca-99c4-503779e6ae1b"],"targetCount":1}
