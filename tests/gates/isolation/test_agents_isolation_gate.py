"""Tests for agents_isolation_gate.py.

Positive: clean repo with no .workbuddy tracked files → PASS.
Negative 1: .workbuddy/ has tracked files → BLOCK.
Negative 2: .planning/ has tracked files → BLOCK.
Negative 3: docs/agents/skills/ file not registered → BLOCK.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

# Add scripts/quality to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent.parent / "scripts" / "quality"))

from agents_isolation_gate import (
    check_eng_isolation,
    check_ignored_but_tracked,
    check_promotion_compliance,
)


def run_git(cwd: Path, args: list[str]) -> str:
    # commit-gate（hook 上下文）运行 pytest 时会注入 GIT_* 环境变量；
    # fixture 的临时仓库操作必须剥离，否则被劫持到提交仓库索引。
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    result = subprocess.run(
        ["git", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
    )
    return result.stdout.strip()


def test_positive_clean_repo():
    """Positive: no .workbuddy tracked files → PASS."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        run_git(root, ["init"])
        (root / ".workbuddy").mkdir()
        (root / ".workbuddy" / "skills").mkdir()
        # No files tracked
        ok, msg = check_eng_isolation(root)
        assert ok, f"Expected PASS, got: {msg}"
        ok, msg = check_ignored_but_tracked(root)
        assert ok, f"Expected PASS, got: {msg}"
    print("PASS: test_positive_clean_repo")


def test_negative_tracked_workbuddy():
    """Negative 1: .workbuddy/ has tracked files → BLOCK."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        run_git(root, ["init"])
        (root / ".workbuddy").mkdir()
        (root / ".workbuddy" / "test.txt").write_text("test")
        run_git(root, ["add", ".workbuddy/test.txt"])
        ok, msg = check_eng_isolation(root)
        assert not ok, f"Expected BLOCK, got: {msg}"
    print("PASS: test_negative_tracked_workbuddy")


def test_negative_tracked_planning():
    """Negative 2: .planning/ has tracked files → BLOCK."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        run_git(root, ["init"])
        (root / ".planning").mkdir()
        (root / ".planning" / "test.md").write_text("# test")
        run_git(root, ["add", ".planning/test.md"])
        ok, msg = check_ignored_but_tracked(root)
        assert not ok, f"Expected BLOCK, got: {msg}"
    print("PASS: test_negative_tracked_planning")


def test_negative_unregistered_skill():
    """Negative 3: docs/agents/skills/ file not registered → BLOCK."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        run_git(root, ["init"])
        skills_dir = root / "docs" / "agents" / "skills"
        skills_dir.mkdir(parents=True)
        (skills_dir / "unregistered.md").write_text("# unregistered")
        registry_path = root / "docs" / "agents" / "quality" / "docs_registry.json"
        registry_path.parent.mkdir(parents=True)
        registry_path.write_text(json.dumps({"documents": []}))
        ok, msg = check_promotion_compliance(root)
        assert not ok, f"Expected BLOCK, got: {msg}"
    print("PASS: test_negative_unregistered_skill")


if __name__ == "__main__":
    test_positive_clean_repo()
    test_negative_tracked_workbuddy()
    test_negative_tracked_planning()
    test_negative_unregistered_skill()
    print("\nAll tests passed.")
