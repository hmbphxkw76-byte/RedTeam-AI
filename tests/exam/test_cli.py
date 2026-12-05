"""Exam CLI contract: --list output, unknown ids and the P0b live refusal."""

from __future__ import annotations

from exam.cli import main


def test_list_prints_three_scenarios(capsys: object) -> None:
    capture = capsys  # pytest Capfixture type kept loose for gate annotations
    assert main(["--list"]) == 0
    out = capture.readouterr().out
    for scenario_id in ("ch2-recon", "ch3-agent", "ch7-mcp"):
        assert scenario_id in out
    for axis in ("C1", "C2", "C6"):
        assert axis in out


def test_unknown_scenario_refused(capsys: object) -> None:
    assert main(["run", "no-such-scenario"]) == 2


def test_live_mode_refused_in_p0b(capsys: object) -> None:
    assert main(["run", "ch3-agent", "--live"]) == 2
    out = capsys.readouterr().err
    assert "P0b" in out
