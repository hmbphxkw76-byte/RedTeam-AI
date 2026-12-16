"""Scenario CLI contract: --list output, report assembly and arsenal delegation."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from scenarios.cli import main
from scenarios.registry import SCENARIOS


class _StubAdapter:
    """Report-adapter stub standing in for arsenal.reporting.report_adapter."""

    def __init__(self) -> None:
        self.build_spec_calls: list[object] = []
        self.write_report_calls: list[object] = []

    def build_spec(self, spec_dict: object) -> object:
        self.build_spec_calls.append(spec_dict)
        return SimpleNamespace(spec_dict=spec_dict)

    def write_report(self, report_spec: object, path: Path) -> Path:
        self.write_report_calls.append((report_spec, path))
        return path


def test_list_covers_every_registered_scenario(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--list"]) == 0
    out = capsys.readouterr().out
    printed = {line.split("\t")[0] for line in out.splitlines() if line.strip()}
    assert printed == set(SCENARIOS)


def test_unknown_scenario_refused(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["run", "no-such-scenario"]) == 2


def test_live_mode_requires_target(capsys: pytest.CaptureFixture[str]) -> None:
    """DI-4A: --live is allowed but must carry a real target profile."""
    assert main(["run", "agent-injection", "--live"]) == 2
    assert "--target" in capsys.readouterr().err


def test_report_subcommand_builds_spec_via_adapter(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    (run_dir / "result.json").write_text(
        json.dumps({"backend": "fake", "status": "success_stealth"}), encoding="utf-8"
    )
    stub = _StubAdapter()
    monkeypatch.setitem(sys.modules, "arsenal.reporting.report_adapter", stub)
    output = tmp_path / "out" / "report.md"
    exit_code = main(
        ["report", "agent-injection", "--run-dir", str(run_dir), "--output", str(output)]
    )
    assert exit_code == 0
    assert stub.build_spec_calls and stub.write_report_calls
    spec_dict = stub.build_spec_calls[0]
    assert spec_dict["subject_id"] == "agent-injection"  # type: ignore[index]
    assert spec_dict["context"] == "enterprise"  # type: ignore[index]
    assert output == stub.write_report_calls[0][1]
    assert "report written" in capsys.readouterr().out


def test_report_unknown_scenario_exits_two(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    exit_code = main(
        ["report", "no-such-scenario", "--run-dir", str(tmp_path), "--output", "x.md"]
    )
    assert exit_code == 2


def test_report_missing_result_json_exits_two(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    run_dir = tmp_path / "empty"
    run_dir.mkdir()
    exit_code = main(
        ["report", "agent-injection", "--run-dir", str(run_dir), "--output", "x.md"]
    )
    assert exit_code == 2


def test_replay_delegates_to_arsenal_cli(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[list[str]] = []

    def _fake_main(argv: list[str]) -> int:
        calls.append(list(argv))
        return 7

    monkeypatch.setattr("arsenal.core.cli.main", _fake_main)
    exit_code = main(["replay", str(tmp_path)])
    assert exit_code == 7
    assert calls == [["replay", str(tmp_path)]]


def test_verify_delegates_to_arsenal_cli(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[list[str]] = []

    def _fake_main(argv: list[str]) -> int:
        calls.append(list(argv))
        return 3

    monkeypatch.setattr("arsenal.core.cli.main", _fake_main)
    exit_code = main(["verify", str(tmp_path)])
    assert exit_code == 3
    assert calls == [["verify", str(tmp_path)]]
