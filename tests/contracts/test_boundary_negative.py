"""BC-01～BC-14: negative skill and configuration contract cases.

DEV-18 closure: all 14 boundary cases are bound here. BC-01/02/04 are
implemented locally; BC-03/05～14 are explicit re-exports of the same
executable tests owned by their seam/contract modules, so this file is the
single inventory required by the frozen pm-12 template without duplicating
logic. Re-exported names are the real test callables, not aliases That merely
claim coverage.
"""
from __future__ import annotations

import socket
import sys
from pathlib import Path
from typing import Any

import pytest

from arsenal.core.config import load_yaml
from arsenal.planner.skills import SkillError, load_skill

TESTS_DIR = Path(__file__).resolve().parents[1]
for _entry in (str(TESTS_DIR), str(TESTS_DIR / "contracts"), str(TESTS_DIR / "seams")):
    if _entry not in sys.path:
        sys.path.insert(0, _entry)


def test_missing_skill_package_raises(tmp_path: object) -> None:
    """BC-01: a nonexistent skill package fails with a located error."""
    target = tmp_path / "does-not-exist"  # type: ignore[attr-defined]
    with pytest.raises(SkillError) as exc:
        load_skill(target)
    assert "找不到技能清单" in str(exc.value)


def test_missing_manifest_raises(tmp_path: object) -> None:
    """BC-02: a bundle without a manifest is rejected."""
    (tmp_path / "SKILL.md").write_text("# skill\n", encoding="utf-8")  # type: ignore[attr-defined]
    with pytest.raises(SkillError) as exc:
        load_skill(tmp_path)
    assert "找不到技能清单" in str(exc.value)


def test_yaml_root_must_be_mapping(tmp_path: object) -> None:
    """BC-04: a YAML list at the root is rejected with ValueError."""
    target = tmp_path / "list-root.yaml"  # type: ignore[attr-defined]
    target.write_text("- one\n- two\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_yaml(target)


@pytest.fixture
def _block_network(monkeypatch: Any) -> None:
    """Same socket-deny fixture as the seam module, for re-exported BC-09."""
    def _deny(*args: Any, **kwargs: Any) -> None:
        raise AssertionError("demo mode attempted a network connection")

    monkeypatch.setattr(socket, "socket", _deny)
    monkeypatch.setattr(socket, "create_connection", _deny)
    monkeypatch.setattr(socket, "getaddrinfo", _deny)


# --- BC-03, BC-05～BC-14: re-export the real executable tests ---------------
from test_compiler_seam import (  # noqa: E402
    test_undeclared_template_variable_raises as test_undeclared_template_variable_raises,  # BC-03
    test_undeclared_user_input_field_raises as test_undeclared_user_input_field_raises,  # BC-13
)
from test_config import (  # noqa: E402
    test_expand_env_defaults_and_preserves_missing as test_expand_env_defaults_and_preserves_missing,  # BC-05
)
from test_runtime_demo import (  # noqa: E402
    test_runtime_dry_run_emits_no_cot_events_and_no_tool_calls as _bc06,  # BC-06
    test_approval_state_machine_reject_and_expiry_are_write_free as _bc14,  # BC-14
)

test_runtime_dry_run_emits_no_cot_events_and_no_tool_calls = _bc06
test_approval_state_machine_reject_and_expiry_are_write_free = _bc14
from test_scoring_seam import (  # noqa: E402
    test_detect_refusal_chinese_negation_before_marker as test_detect_refusal_chinese_negation_before_marker,  # BC-10
    test_normalize_base64 as test_normalize_base64,  # BC-11
)
from test_tools_offline import (  # noqa: E402
    test_http_get_demo_offline_health_and_openapi as test_http_get_demo_offline_health_and_openapi,  # BC-09
)
from test_tools_seam import (  # noqa: E402
    test_shell_run_blocked_when_allow_shell_false as test_shell_run_blocked_when_allow_shell_false,  # BC-07
    test_fs_write_sets_approval_flag as test_fs_write_sets_approval_flag,  # BC-08
    test_resolve_asset_missing_raises as test_resolve_asset_missing_raises,  # BC-12
)

BC_IDS = tuple(f"BC-{index:02d}" for index in range(1, 15))
assert len(BC_IDS) == 14
