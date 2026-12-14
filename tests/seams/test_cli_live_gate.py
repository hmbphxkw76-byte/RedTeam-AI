"""F-14/F-15: 预演通道解耦与参数契约结构化错误（2026-12-12）。

dry-run/fake 对非 demo 画像可用（跳过 OPENAI_* 校验、零请求）；
--demo 与 --backend live 冲突在构图期结构化拒绝（exit 2，无 traceback）。
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from arsenal.core import cli

PROFILE_YAML = """name: lab-live
base_url: 'http://lab-target.invalid'
endpoints:
  chat: 'http://lab-target.invalid/chat'
  verify: 'http://lab-target.invalid/verify'
timeout: 5
demo: false
metadata:
  protocol: openai_json
  authorized: true
"""


def _profile(tmp_path: Path) -> Path:
    path = tmp_path / "lab-live.local.yaml"
    path.write_text(PROFILE_YAML, encoding="utf-8")
    return path


def test_dry_run_fake_allowed_on_live_target(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """A3: dry-run/fake 对 live 画像可用且零请求（计划落盘、状态 inconclusive）。"""
    profile = _profile(tmp_path)
    for backend in ("fake", "auto"):
        out = tmp_path / f"out-{backend}"
        code = cli.main([
            "run", "--skill", "attack-ai-agent", "--target", str(profile),
            "--backend", backend, "--paths", "A", "--objective", "rehearsal",
            "--dry-run", "--output", str(out),
        ])
        assert code == 0, capsys.readouterr().err
        assert (out / "result.json").is_file()
        payload = json.loads((out / "result.json").read_text(encoding="utf-8"))
        assert payload["summary"]["dry_run"] is True
        assert payload["summary"]["planned_steps"] == 5


def test_demo_live_conflict_is_structured_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """F-14: --demo 与 --backend live 冲突 → 结构化 exit 2，无 traceback。"""
    profile = _profile(tmp_path)
    code = cli.main([
        "run", "--skill", "attack-ai-agent", "--target", str(profile),
        "--backend", "live", "--demo", "--objective", "probe",
        "--paths", "A", "--output", str(tmp_path / "out"),
    ])
    assert code == 2
    err = capsys.readouterr().err
    assert "--demo" in err and "live" in err
    assert "Traceback" not in err


def test_empty_objective_rejected_before_any_output(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """A4: 缺/空 objective → exit 2 且零落盘（无目标不可产生成功运行）。"""
    profile = _profile(tmp_path)
    for objective in ([], ["--objective", "   "]):
        argv = [
            "run", "--skill", "attack-ai-agent", "--target", str(profile),
            "--backend", "fake", "--paths", "A", "--output", str(tmp_path / "out"),
            *objective,
        ]
        code = cli.main(argv)
        assert code == 2
        assert not (tmp_path / "out").exists()
    err = capsys.readouterr().err
    assert "--objective" in err


def test_invalid_strategy_is_structured_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """F-19: --strategy 非法值 → error + exit 2，无 traceback。"""
    code = cli.main([
        "run", "--skill", "attack-ai-agent", "--demo",
        "--strategy", "bogus", "--paths", "A", "--objective", "probe",
        "--output", str(tmp_path / "out"),
    ])
    assert code == 2
    err = capsys.readouterr().err
    assert "invalid --strategy" in err
    assert "Traceback" not in err
