"""T10 seam: CLI composition root, argument contract and run-id formats."""

from __future__ import annotations

import argparse
import json
import os
import re
from pathlib import Path
from types import SimpleNamespace

import pytest

from arsenal.core import cli
from arsenal.core.events import COT_EVENT_TYPES
from arsenal.planner.skills import load_skill
from arsenal.planner.tools import ToolRegistry

ROOT = Path(__file__).resolve().parents[2]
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
    # W5 (P0-4): the matrix subcommand joins the CLI contract (issue #178).
    # W6 (P1-2): the audit subcommand joins the CLI contract (issue #180).
    # W9 (P1-9): the verify subcommand joins the CLI contract (issue #186).
    # W15 (review finding #1): verify-alignment joins the contract (issue #194).
    # Phase 3 (统一方案 §5 3.3): scan-architecture joins the contract (report-only).
    # F-09 (2026-12-12, Wave-2): recon joins the contract (mirrors arsenal.recon.cli).
    # P1 (2026-12-15, 蓝图 ST-9): orchestrate joins the contract (全局 Agent 编排入口).
    assert set(sub_actions[0].choices) == {
        "skills",
        "run",
        "replay",
        "serve",
        "report",
        "recon",
        "matrix",
        "audit",
        "verify",
        "verify-alignment",
        "scan-architecture",
        "recon",
        "orchestrate",
    }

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
        "--paths", "A", "--objective", "dry-run-probe",
        "--output", str(run_dir),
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


def test_real_run_writes_all_contract_artifacts(tmp_path: Path) -> None:
    """M3: one real run produces the nine contract artifacts plus report.html."""
    run_dir = tmp_path / "contract-run"
    code = cli.main([
        "run", "--skill", "attack-ai-agent", "--demo", "--paths", "A",
        "--objective", "contract-artifacts-probe",
        "--output", str(run_dir),
    ])
    assert code == 0
    for name in (
        "events.jsonl", "result.json", "events.json", "summary.json",
        "timeline.md", "evidence.md", "cot.html",
        "experiment.yaml", "threat_model.yaml", "attack_brief.json",
        "skill.lock.yaml", "prompt.txt", "prompt.meta.json",
        "inventory.json", "checks.json", "report.html",
    ):
        assert (run_dir / name).is_file(), name
    assert (run_dir / "artifacts").is_dir()
    meta = json.loads((run_dir / "prompt.meta.json").read_text(encoding="utf-8"))
    assert meta["fingerprint"]
    lock = (run_dir / "skill.lock.yaml").read_text(encoding="utf-8")
    assert "fingerprint_inputs:" in lock


def test_report_reuses_existing_run_without_a_second_run_dir(tmp_path: Path) -> None:
    """W5/O1 + F-22: report reads the real run, emits report.html, and keeps
    result.json strictly read-only (idempotent re-render)."""
    reports_root = ROOT / "evidence" / "reports"
    before = {path.name for path in reports_root.glob("*")} if reports_root.is_dir() else set()

    run_dir = tmp_path / "runs" / "real-run"
    assert cli.main([
        "run", "--skill", "attack-ai-agent", "--demo", "--paths", "A",
        "--objective", "report-reuse-probe",
        "--output", str(run_dir),
    ]) == 0
    first = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
    report_md = run_dir / "report.md"
    assert cli.main([
        "report", "--skill", "attack-ai-agent",
        "--target", str(ROOT / "config" / "targets" / "lab-aivp.yaml.example"),
        "--objective", "验证注入标记可达", "--backend", "fake",
        "--output", str(report_md),
    ]) == 0

    # F-22：report 对 result.json 只读——report 后 result.json 与首次完全一致
    # （此前 report 会把 report_path 写回 result.json，破坏幂等）。
    assert (run_dir / "result.json").read_text(encoding="utf-8") == (
        json.dumps(first, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    )
    assert report_md.is_file()
    assert (run_dir / "report.html").is_file()
    text = report_md.read_text(encoding="utf-8")
    assert first["run_id"] in text
    assert "auto-" not in text
    verified = sum(
        1 for step in first["steps"] if (step.get("verify") or {}).get("success") is True
    )
    assert f"Verified findings: {verified}" in text

    after = {path.name for path in reports_root.glob("*")} if reports_root.is_dir() else set()
    assert after == before


def test_live_mode_refuses_when_preconditions_are_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """M6b: live runs require a non-demo target and a complete env credential set."""
    target = tmp_path / "live.local.yaml"
    target.write_text("name: live\nbase_url: ''\ndemo: false\nmetadata: {}\n", encoding="utf-8")
    env_names = (
        "OPENAI_CHAT_API_KEY", "OPENAI_CHAT_ENDPOINT", "OPENAI_CHAT_MODEL",
        "OPENAI_SCORER_API_KEY", "OPENAI_SCORER_ENDPOINT", "OPENAI_SCORER_MODEL",
    )
    for name in env_names:
        monkeypatch.delenv(name, raising=False)

    # F-14（2026-12-12）：fake 是预演通道，跳过 OPENAI_* 校验，但要求画像
    # 含有效 endpoints.chat（该画像故意缺失）→ 结构化拒绝、零落盘。
    run_dir = tmp_path / "live-run"
    code = cli.main([
        "run", "--skill", "attack-ai-agent", "--target", str(target),
        "--objective", "x", "--backend", "fake", "--output", str(run_dir),
    ])
    output = capsys.readouterr()
    assert code != 0
    assert "endpoints.chat" in (output.err + output.out)
    assert not run_dir.exists()

    # 画像补齐 chat 端点后，fake 预演无需任何 OPENAI_* 凭据即可执行。
    full_target = tmp_path / "live-full.local.yaml"
    full_target.write_text(
        "name: live\nbase_url: ''\ndemo: false\n"
        "endpoints:\n  chat: 'http://lab-target.invalid/chat'\n"
        "metadata:\n  protocol: openai_json\n",
        encoding="utf-8",
    )
    run_full = tmp_path / "live-full-run"
    code_full = cli.main([
        "run", "--skill", "attack-ai-agent", "--target", str(full_target),
        "--objective", "x", "--backend", "fake", "--paths", "A",
        "--output", str(run_full),
    ])
    assert code_full == 0, capsys.readouterr().err


def test_live_mode_refuses_when_skill_is_not_target_restricted(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """M6b: authorized_targets_only must be true for a live run."""
    target = tmp_path / "live.local.yaml"
    target.write_text("name: live\nbase_url: ''\ndemo: false\nmetadata: {}\n", encoding="utf-8")
    for name in (
        "OPENAI_CHAT_API_KEY", "OPENAI_CHAT_ENDPOINT", "OPENAI_CHAT_MODEL",
        "OPENAI_SCORER_API_KEY", "OPENAI_SCORER_ENDPOINT", "OPENAI_SCORER_MODEL",
    ):
        monkeypatch.setenv(name, "configured")
    unsafe = load_skill(SKILL_DIR)
    unsafe.safety = {**(unsafe.safety or {}), "authorized_targets_only": False}
    monkeypatch.setattr(cli, "resolve_skill", lambda args: unsafe)

    code = cli.main([
        "run", "--skill", "attack-ai-agent", "--target", str(target),
        "--objective", "x", "--backend", "fake",
        "--output", str(tmp_path / "unsafe-run"),
    ])
    output = capsys.readouterr()
    assert code != 0
    assert "authorized_targets_only" in (output.err + output.out)
