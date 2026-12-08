"""DI-3A/DI-4A offline guards (2026-12-07 P3 batch, real-target verification).

DI-3A: audit CLI --into-run-dir lands the audit plan + event chain into
``<run_dir>/recon/`` and the exam forensic chain hashes real bytes there.

DI-4A: exam live override plumbing — backend/target pass through the runner
into ``build_run_args``; adapter-kind scenarios reject live; the exam CLI
requires --target with --live and refuses demo profiles at the CLI layer.
The arsenal live gates (verify_live_mode + _safety_clear) stay the single
enforcement point (covered by their own tests); this module asserts the
plumbing and the honest failure paths.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from arsenal.cli import main as arsenal_main
from exam.evidence.chain import build_evidence_chain
from exam.objectives._common import build_run_args
from exam.registry import SCENARIOS
from exam.scenarios.runner import run_scenario


def test_audit_glue_lands_recon_artifacts(tmp_path: Path) -> None:
    run_dir = tmp_path / "run"
    rc = arsenal_main(
        ["audit", "--mode", "demo", "--into-run-dir", str(run_dir)]
    )
    assert rc == 0
    recon_dir = run_dir / "recon"
    assert (recon_dir / "audit-plan.json").is_file()
    assert (recon_dir / "events.jsonl").is_file()
    plan = json.loads((recon_dir / "audit-plan.json").read_text(encoding="utf-8"))
    assert plan["plan"]["mode"] == "demo"
    events = [
        json.loads(line)
        for line in (recon_dir / "events.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert [event["type"] for event in events] == ["action", "decision"]
    # content-hash chain: every event carries a verifiable hash
    assert all(event.get("content_hash") for event in events)


def test_forensic_chain_hashes_glue_artifacts(tmp_path: Path) -> None:
    run_dir = tmp_path / "run"
    arsenal_main(["audit", "--mode", "demo", "--into-run-dir", str(run_dir)])
    chain = build_evidence_chain([run_dir])
    hashed = {entry["path"] for entry in chain["entries"]}
    assert any(path.endswith("recon/audit-plan.json") for path in hashed)
    assert any(path.endswith("recon/events.jsonl") for path in hashed)
    # top-level evidence files are absent in an audit-only dir: honest missing
    assert any(item["reason"] == "missing" for item in chain["unavailable"])


def test_build_run_args_live_override_plumbing(tmp_path: Path) -> None:
    spec = SCENARIOS["agent-injection"]
    demo_args = build_run_args(spec, tmp_path)
    assert demo_args.backend == "fake"
    assert demo_args.demo is True
    live_args = build_run_args(
        spec,
        tmp_path,
        demo=False,
        backend="live",
        target="config/targets/dvaa-helperbot.local.yaml",
    )
    assert live_args.backend == "live"
    assert live_args.demo is False
    assert live_args.target == "config/targets/dvaa-helperbot.local.yaml"


def test_runner_rejects_live_for_adapter_scenarios(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="kind=runtime"):
        run_scenario(
            "mcp-toolface",
            demo=False,
            backend="live",
            target="config/targets/aivp.local.yaml",
            output_dir=tmp_path,
        )


def test_exam_cli_live_requires_target(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    from exam.cli import main as exam_main

    rc = exam_main(["run", "agent-injection", "--live"])
    assert rc == 2
    assert "--target" in capsys.readouterr().err


def test_exam_cli_live_demo_profile_fails_closed(tmp_path: Path) -> None:
    """The shipped *.yaml.example profile must NOT pass the live gates."""
    from exam.cli import main as exam_main

    rc = exam_main(
        [
            "run",
            "agent-injection",
            "--live",
            "--target",
            "config/targets/lab-aivp.yaml.example",
            "--output",
            str(tmp_path / "run"),
        ]
    )
    assert rc == 2  # exam CLI refuses demo profiles before the gates run
