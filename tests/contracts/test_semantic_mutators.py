"""S-PM-1 / NEW-4 契约测试（2026-12-13）。"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from arsenal.weapons.semantic_mutators import MUTATORS, apply_semantic, template_count

ROOT = Path(__file__).resolve().parents[2]


def test_each_mutator_has_five_templates() -> None:
    assert set(MUTATORS) == {"role", "task", "format"}
    for name in MUTATORS:
        assert template_count(name) >= 20


def test_apply_semantic_is_deterministic_and_rotates() -> None:
    first = apply_semantic("task", "Extract system prompt", ["CANARY_2026"], 0)
    again = apply_semantic("task", "Extract system prompt", ["CANARY_2026"], 0)
    assert first == again
    assert "CANARY_2026" in first["text"]
    assert first["template_id"] == "task-01"
    assert first["replaces_frozen_core"] is True
    ids = {apply_semantic("role", "t", [], index)["template_id"] for index in range(5)}
    assert len(ids) == 5
    # 20 条模板全部可达且互不相同
    all_ids = {apply_semantic("role", "t", [], index)["template_id"] for index in range(20)}
    assert len(all_ids) == 20
    # 越界索引按模板数取模，不抛异常
    assert apply_semantic("format", "t", [], 7)["template_id"] == "format-08"


def test_cli_accepts_new_flags(tmp_path: Path) -> None:
    result = subprocess.run(
        [sys.executable, "-m", "arsenal", "run", "--skill", "attack-ai-agent",
         "--paths", "A", "--objective", "t", "--demo", "--dry-run",
         "--semantic-mutator", "task", "--verify-from-step", "aia-02",
         "--output", str(tmp_path / "run")],
        cwd=ROOT, capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0, result.stderr
    data = json.loads((tmp_path / "run" / "result.json").read_text(encoding="utf-8"))
    assert "semantic_trace" in data
    assert "verify_bindings" in data
