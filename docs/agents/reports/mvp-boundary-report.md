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
