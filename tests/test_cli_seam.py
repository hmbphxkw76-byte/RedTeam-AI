"""T10 seam: CLI composition root, argument contract and run-id formats."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from types import SimpleNamespace

import pytest

from ai300_core import cli
from ai300_core.events import COT_EVENT_TYPES
from ai300_core.skills import load_skill
from ai300_core.tools import ToolRegistry

ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = ROOT / "skills" / "attack-ai-agent"


class CountingRegistry(ToolRegistry):
    def __init__(self) -> None:
        super().__init__()
        self.calls: list[str] = []

    def call(self, name: str, **kwargs: object) -> object:  # type: ignore[override]
        self.calls.append(name)
        return super().call(name, **kwargs)


def test_parser_subcommands_and_options() -> None:
    parser = cli.build_parser()
    sub_actions = [
        action
        for action in parser._actions
        if isinstance(action, argparse._SubParsersAction)
    ]
    assert len(sub_actions) == 1
    assert set(sub_actions[0].choices) == {"skills", "run", "replay", "serve", "report"}

    assert parser.parse_args(["skills"]).root is None
    run = parser.parse_args([
        "run", "--skill", "attack-ai-agent", "--target", "t.yaml",
        "--markers", "A,B", "--paths", "A,C", "--backend", "fake",
        "--demo", "--dry-run", "--output", "out",
    ])
    assert (run.skill, run.paths, run.backend) == ("attack-ai-agent", "A,C", "fake")
    assert run.demo is True and run.dry_run is True
    assert parser.parse_args(["run", "--open"]).open is True
    assert parser.parse_args(["replay", "some/dir"]).run_dir == "some/dir"
    serve = parser.parse_args(["serve", "--evidence", "ev", "--port", "9000"])
    assert (serve.evidence, serve.port) == ("ev", 9000)
    report = parser.parse_args([
        "report", "--skill", "s", "--target", "t", "--objective", "o",
        "--output", "r.md", "--title", "Title",
    ])
    assert (report.skill, report.target, report.output, report.title) == (
        "s", "t", "r.md", "Title"
    )

    with pytest.raises(SystemExit):
        parser.parse_args(["run", "--backend", "bogus"])


def test_objective_and_prompt_file_are_mutually_exclusive(tmp_path: Path) -> None:
    prompt = tmp_path / "prompt.txt"
    prompt.write_text("file objective", encoding="utf-8")
    parser = cli.build_parser()
    with pytest.raises(SystemExit) as excinfo:
        parser.parse_args([
            "run", "--objective", "inline objective", "--prompt-file", str(prompt)
        ])
    assert excinfo.value.code == 2


def test_prompt_file_takes_precedence_over_objective(tmp_path: Path) -> None:
    prompt = tmp_path / "prompt.txt"
    prompt.write_text("objective from file", encoding="utf-8")
    args = SimpleNamespace(objective="inline objective", prompt_file=str(prompt))
    assert cli.resolve_objective(args) == "objective from file"


def test_demo_forces_target_demo_and_markers_default_from_skill(tmp_path: Path) -> None:
    skill = load_skill(SKILL_DIR)
    parser = cli.build_parser()
    args = parser.parse_args(["run", "--demo"])
    assert cli.resolve_markers(args, skill) == list(skill.success_markers or [])

    target_file = tmp_path / "target.yaml"
    target_file.write_text(
        "name: lab\nbase_url: ''\ndemo: false\nmetadata: {}\n", encoding="utf-8"
    )
    args.target = str(target_file)
    target = cli.prepare_target(args, skill)
    assert target.demo is True
    assert target.metadata is not None
    assert target.metadata["markers"] == list(skill.success_markers or [])

    args_custom = parser.parse_args(["run", "--markers", "A,B"])
    assert cli.resolve_markers(args_custom, skill) == ["A", "B"]


def test_missing_target_falls_back_to_yaml_example(tmp_path: Path) -> None:
    skill = load_skill(SKILL_DIR)
    example = tmp_path / "lab.yaml.example"
    example.write_text(
        "name: fallback-target\nbase_url: ''\ndemo: true\nmetadata: {}\n",
        encoding="utf-8",
    )
    args = cli.build_parser().parse_args([
        "run", "--target", str(tmp_path / "lab.yaml")
    ])
    target = cli.prepare_target(args, skill)
    assert target.name == "fallback-target"


def test_dry_run_has_zero_tool_calls_and_no_cot_events(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[str] = []
    real_factory = cli.build_default_registry

    def counting_factory(target: object, cfg: object, log: object) -> object:
        registry = real_factory(target, cfg, log)
        counting = CountingRegistry()
        for name in registry.names():
            counting.register(name, lambda _name=name, **kw: registry.call(_name, **kw))
        counting.calls = calls
        return counting

    monkeypatch.setattr(cli, "build_default_registry", counting_factory)
    run_dir = tmp_path / "run"
    code = cli.main([
        "run", "--skill", "attack-ai-agent", "--demo", "--dry-run",
        "--paths", "A", "--output", str(run_dir),
    ])

    assert code == 0
    assert calls == []
    events = [
        json.loads(line)
        for line in (run_dir / "events.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert not (set(event["type"] for event in events) & set(COT_EVENT_TYPES))
    result = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
    assert result["status"] == "inconclusive"
    assert result["summary"]["dry_run"] is True


def test_run_id_formats() -> None:
    assert re.fullmatch(r"\d{8}-\d{6}-[0-9a-f]{6}", cli.new_run_id())
    assert re.fullmatch(r"auto-\d{8}-\d{6}", cli.new_report_run_id())


def test_skills_command_prints_name_and_step_count(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["skills"]) == 0
    output = capsys.readouterr().out
    assert "attack-ai-agent" in output
    assert "steps=" in output
