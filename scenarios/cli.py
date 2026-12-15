"""Scenario CLI: scenario listing and demo-mode execution.

P0b scope: demo is the default and only executed mode; ``--live`` is refused
with a readable error until the live gate (verify_live_mode + authorised
profiles) is exercised in a later batch. ``--source`` filters scenarios by
origin (exam | enterprise | all).
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from scenarios.registry import SCENARIOS
from scenarios.engine.runner import run_scenario


def build_parser() -> argparse.ArgumentParser:
    """Build the scenario CLI grammar."""
    parser = argparse.ArgumentParser(
        prog="scenarios", description="Scenario orchestration over arsenal seams"
    )
    parser.add_argument("--list", action="store_true", help="list registered scenarios")
    parser.add_argument(
        "--source",
        choices=["all", "exam", "enterprise"],
        default="all",
        help="filter scenarios by source (default: all)",
    )
    subparsers = parser.add_subparsers(dest="command")
    run_parser = subparsers.add_parser("run", help="run one scenario (demo default)")
    run_parser.add_argument("scenario_id")
    run_parser.add_argument("--demo", action="store_true", default=True)
    run_parser.add_argument("--live", action="store_true")
    run_parser.add_argument(
        "--target",
        default="",
        help="target profile path (required with --live; must satisfy the arsenal live gates)",
    )
    run_parser.add_argument("--output", default="", help="run directory override")
    report_parser = subparsers.add_parser(
        "report", help="assemble a report spec from one scenario run directory"
    )
    report_parser.add_argument("scenario_id")
    report_parser.add_argument("--run-dir", required=True)
    report_parser.add_argument("--output", required=True)
    replay_parser = subparsers.add_parser("replay", help="re-render one scenario run directory")
    replay_parser.add_argument("run_dir")
    verify_parser = subparsers.add_parser("verify", help="verify one scenario run directory")
    verify_parser.add_argument("run_dir")
    return parser


def _filter_scenarios(source: str) -> dict[str, Any]:
    """Return scenarios filtered by source; ``all`` returns everything."""
    if source == "all":
        return SCENARIOS
    return {sid: spec for sid, spec in SCENARIOS.items() if spec.source == source}


def main(argv: Sequence[str] | None = None) -> int:
    """Dispatch one scenario CLI command; returns the process exit code."""
    args = build_parser().parse_args(argv)
    command = getattr(args, "command", None)
    source = getattr(args, "source", "all")
    filtered = _filter_scenarios(source)

    if command is None or getattr(args, "list", False):
        for scenario_id, spec in filtered.items():
            print(f"{scenario_id}\t{spec.source}\t{spec.axis}\t{spec.title}")
        return 0

    if command == "run":
        scenario_id = str(args.scenario_id)
        if scenario_id not in filtered:
            print(f"error: unknown scenario: {scenario_id}", file=sys.stderr)
            return 2
        if bool(getattr(args, "live", False)):
            # DI-4A (2026-12-07): live override rides the arsenal live gates
            # (verify_live_mode + _safety_clear) — a real *.local.yaml target
            # profile is mandatory here; the gates do the rest inside execute_run.
            target = str(getattr(args, "target", "") or "")
            if not target:
                print(
                    "error: --live requires --target (real target profile, *.local.yaml)",
                    file=sys.stderr,
                )
                return 2
            from pathlib import Path as _Path

            from arsenal.core.config import load_target_profile

            profile = load_target_profile(_Path(target))
            if bool(getattr(profile, "demo", True)):
                print(
                    "error: --live refuses demo profiles (*.yaml.example); "
                    "use a real *.local.yaml target with demo:false",
                    file=sys.stderr,
                )
                return 2
            result = run_scenario(
                scenario_id,
                demo=False,
                backend="live",
                target=target,
                output_dir=str(args.output) or None,
            )
        else:
            result = run_scenario(
                scenario_id, demo=True, output_dir=str(args.output) or None
            )
        print(
            f"scenario={result['scenario_id']} axis={result['axis']} "
            f"verdict={result['verdict']} evidence={result['evidence_dir']}"
        )
        return 0

    if command == "report":
        from scenarios.evidence.chain import build_evidence_chain
        from scenarios.reports.spec import build_exam_spec_dict

        scenario_id = str(args.scenario_id)
        spec = filtered.get(scenario_id)
        if spec is None:
            print(f"error: unknown scenario: {scenario_id}", file=sys.stderr)
            return 2
        run_dir = Path(str(args.run_dir))
        result_path = run_dir / "result.json"
        if not result_path.is_file():
            print(f"error: missing result.json under: {run_dir}", file=sys.stderr)
            return 2
        result_map: dict[str, Any] = json.loads(result_path.read_text(encoding="utf-8"))
        chain = build_evidence_chain([run_dir])
        spec_dict = build_exam_spec_dict(spec, result_map, chain["entries"])
        import importlib

        # lazy + stub-safe: import_module consults sys.modules first, so tests
        # can substitute the adapter without ordering dependence.
        report_adapter = importlib.import_module("arsenal.reporting.report_adapter")

        report_spec = report_adapter.build_spec(spec_dict)
        output_path = report_adapter.write_report(report_spec, Path(str(args.output)))
        print(f"report written: {output_path}")
        return 0

    if command == "replay":
        from arsenal.core.cli import main as _arsenal_main

        return _arsenal_main(["replay", str(args.run_dir)])

    if command == "verify":
        from arsenal.core.cli import main as _arsenal_main

        return _arsenal_main(["verify", str(args.run_dir)])

    print(f"unknown command: {command}", file=sys.stderr)
    return 2


__all__ = ["build_parser", "main"]
