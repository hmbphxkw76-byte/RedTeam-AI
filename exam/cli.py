"""Exam CLI: scenario listing and demo-mode execution.

P0b scope: demo is the default and only executed mode; ``--live`` is refused
with a readable error until the live gate (verify_live_mode + authorised
profiles) is exercised in a later batch.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from typing import Any

from exam.registry import SCENARIOS
from exam.scenarios.runner import run_scenario


def build_parser() -> argparse.ArgumentParser:
    """Build the exam CLI grammar."""
    parser = argparse.ArgumentParser(
        prog="exam", description="OASI AI300 exam scenario orchestration"
    )
    parser.add_argument("--list", action="store_true", help="list registered scenarios")
    subparsers = parser.add_subparsers(dest="command")
    run_parser = subparsers.add_parser("run", help="run one exam scenario (demo default)")
    run_parser.add_argument("scenario_id")
    run_parser.add_argument("--demo", action="store_true", default=True)
    run_parser.add_argument("--live", action="store_true")
    run_parser.add_argument("--output", default="", help="run directory override")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Dispatch one exam CLI command; returns the process exit code."""
    args = build_parser().parse_args(argv)
    command = getattr(args, "command", None)

    if command is None or getattr(args, "list", False):
        for scenario_id, spec in SCENARIOS.items():
            print(f"{scenario_id}\t{spec.axis}\t{spec.title}")
        return 0

    if command == "run":
        scenario_id = str(args.scenario_id)
        if scenario_id not in SCENARIOS:
            print(f"error: unknown scenario: {scenario_id}", file=sys.stderr)
            return 2
        if bool(getattr(args, "live", False)):
            print(
                "error: live 模式在 P0b 范围外（须授权画像 + verify_live_mode 预检，后续批次启用）",
                file=sys.stderr,
            )
            return 2
        result: dict[str, Any] = run_scenario(
            scenario_id, demo=True, output_dir=str(args.output) or None
        )
        print(
            f"scenario={result['scenario_id']} axis={result['axis']} "
            f"verdict={result['verdict']} evidence={result['evidence_dir']}"
        )
        return 0

    print(f"unknown command: {command}", file=sys.stderr)
    return 2


__all__ = ["build_parser", "main"]
