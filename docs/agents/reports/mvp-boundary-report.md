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
