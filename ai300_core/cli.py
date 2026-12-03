"""Composition root: parser, subcommands, run ids and argument arbitration.

No scoring, tool or rendering logic lives here; the CLI only wires the owned
seams together and turns failures into readable messages.
"""

from __future__ import annotations

import argparse
import secrets
import sys
import webbrowser
from datetime import datetime
from pathlib import Path
from typing import Any, Sequence

from .backends import make_backend
from .config import find_project_root, load_config, load_target_profile
from .events import EventLog
from .models import Objective, RunResult
from .render import replay, write_outputs
from .report_gen import generate_report
from .runtime import Runtime
from .server import serve
from .skills import list_skills, load_skill
from .tools import build_default_registry

BACKEND_CHOICES = ("auto", "pyrit", "fake")


def build_parser() -> argparse.ArgumentParser:
    """Build the exact CLI grammar required by contract section 10."""
    parser = argparse.ArgumentParser(
        prog="ai300", description="AI300 deterministic injection evaluation runtime"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    skills_parser = subparsers.add_parser("skills", help="list available skill bundles")
    skills_parser.add_argument("--root", default=None, help="skills root directory")

    run_parser = subparsers.add_parser("run", help="execute one skill plan")
    run_parser.add_argument("--skill", default="attack-ai-agent")
    run_parser.add_argument("--target", default="")
    objective_group = run_parser.add_mutually_exclusive_group()
    objective_group.add_argument("--objective", default="")
    objective_group.add_argument("--prompt-file", default=None)
    run_parser.add_argument("--markers", default="")
    run_parser.add_argument("--paths", default="")
    run_parser.add_argument("--backend", choices=BACKEND_CHOICES, default="auto")
    run_parser.add_argument("--demo", action="store_true")
    run_parser.add_argument("--dry-run", action="store_true")
    run_parser.add_argument("--output", default="")
    run_parser.add_argument("--open", action="store_true")

    replay_parser = subparsers.add_parser("replay", help="re-render one run directory")
    replay_parser.add_argument("run_dir")

    serve_parser = subparsers.add_parser("serve", help="serve the evidence viewer")
    serve_parser.add_argument("--evidence", default="evidence")
    serve_parser.add_argument("--port", type=int, default=8765)

    report_parser = subparsers.add_parser("report", help="generate a verified-findings report")
    report_parser.add_argument("--skill", required=True)
    report_parser.add_argument("--target", required=True)
    report_parser.add_argument("--objective", required=True)
    report_parser.add_argument("--output", required=True)
    report_parser.add_argument("--markers", default="")
    report_parser.add_argument("--paths", default="")
    report_parser.add_argument("--backend", choices=BACKEND_CHOICES, default="auto")
    report_parser.add_argument("--title", default="Success findings report")
    return parser


def new_run_id() -> str:
    """Return ``YYYYMMDD-HHMMSS-<6 hex>``."""
    return f"{datetime.now().strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(3)}"


def new_report_run_id() -> str:
    """Return ``auto-YYYYMMDD-HHMMSS``."""
    return f"auto-{datetime.now().strftime('%Y%m%d-%H%M%S')}"


def resolve_objective(args: argparse.Namespace) -> str:
    """Read the objective text; ``--prompt-file`` always wins over inline text."""
    prompt_file = getattr(args, "prompt_file", None)
    if prompt_file:
        return Path(prompt_file).read_text(encoding="utf-8")
    return str(getattr(args, "objective", "") or "")


def resolve_markers(args: argparse.Namespace, skill: Any) -> list[str]:
    """Use ``--markers`` when supplied, otherwise the skill's declared markers."""
    raw = str(getattr(args, "markers", "") or "")
    if raw:
        return [part.strip() for part in raw.split(",") if part.strip()]
    return list(getattr(skill, "success_markers", None) or [])


def resolve_skill(args: argparse.Namespace) -> Any:
    """Resolve ``--skill`` as a directory or as a name under ``skills/``."""
    requested = str(getattr(args, "skill", "") or "attack-ai-agent")
    if Path(requested).is_dir():
        return load_skill(requested)
    candidate = find_project_root() / "skills" / requested
    if not candidate.is_dir():
        raise FileNotFoundError(f"skill not found: {requested} (tried {candidate})")
    return load_skill(candidate)


def prepare_target(args: argparse.Namespace, skill: Any) -> Any:
    """Load a target profile, falling back to ``.yaml.example`` when missing."""
    requested = str(getattr(args, "target", "") or "")
    if requested:
        path = Path(requested)
        if not path.is_file():
            fallback = Path(str(path) + ".example")
            if not fallback.is_file():
                raise FileNotFoundError(
                    f"target not found: {requested} (also tried {fallback})"
                )
            path = fallback
    else:
        targets_dir = find_project_root() / "config" / "targets"
        default = targets_dir / "lab-aivp.yaml.example"
        if default.is_file():
            path = default
        else:
            candidates = sorted(targets_dir.glob("*.yaml.example"))
            if not candidates:
                raise FileNotFoundError(f"no demo target profile in {targets_dir}")
            path = candidates[0]

    target = load_target_profile(path)
    if getattr(args, "demo", False):
        target.demo = True
    markers = resolve_markers(args, skill)
    if markers:
        target.metadata = {**(target.metadata or {}), "markers": markers}
    return target


def _run_directory(args: argparse.Namespace, cfg: dict[str, Any], run_id: str) -> Path:
    requested = str(getattr(args, "output", "") or "")
    if requested:
        return Path(requested)
    evidence = str(cfg.get("evidence_dir", "evidence"))
    return find_project_root() / evidence / "runs" / run_id


def execute_run(
    args: argparse.Namespace,
    *,
    run_id: str | None = None,
) -> tuple[RunResult, Path]:
    """Wire one run end to end and return its result plus run directory."""
    skill = resolve_skill(args)
    cfg = load_config()
    target = prepare_target(args, skill)
    markers = resolve_markers(args, skill)
    chosen_id = run_id or new_run_id()
    run_dir = _run_directory(args, cfg, chosen_id)
    run_dir.mkdir(parents=True, exist_ok=True)

    log = EventLog(chosen_id, run_dir / "events.jsonl")
    registry = build_default_registry(target, cfg, log)
    backend = make_backend(getattr(args, "backend", "auto"), cfg, target)
    runtime = Runtime(skill, target, cfg, registry, backend, log)
    objective = Objective(text=resolve_objective(args), success_markers=markers)
    result = runtime.run(
        objective, getattr(args, "paths", ""), dry_run=bool(getattr(args, "dry_run", False))
    )
    runtime.dump_result(run_dir)
    try:
        write_outputs(run_dir, log.load_events(), result.to_dict())
    except Exception as exc:  # rendering must never abort a completed run
        print(f"warning: rendering failed: {exc}", file=sys.stderr)
    return result, run_dir


def _open_browser(run_dir: Path) -> None:
    try:
        webbrowser.open((run_dir / "cot.html").resolve().as_uri())
    except Exception as exc:
        print(f"warning: cannot open browser: {exc}", file=sys.stderr)


def main(argv: Sequence[str] | None = None) -> int:
    """Dispatch one CLI command; returns the process exit code."""
    args = build_parser().parse_args(argv)
    command = args.command

    if command == "skills":
        found = list_skills(args.root)
        for skill in found:
            print(
                f"{skill.name}@{skill.version} steps={len(skill.steps)} "
                f"phases={','.join(skill.phases)}"
            )
        if not found:
            print("no skills found")
        return 0

    if command == "run":
        result, run_dir = execute_run(args)
        print(
            f"run_id={result.run_id} status={result.status} "
            f"backend={result.backend} directory={run_dir}"
        )
        if getattr(args, "open", False):
            _open_browser(run_dir)
        return 0

    if command == "replay":
        written = replay(args.run_dir)
        for name, path in sorted(written.items()):
            print(f"{name}={path}")
        return 0

    if command == "serve":
        serve(args.evidence, port=args.port)
        return 0

    if command == "report":
        run_id = new_report_run_id()
        cfg = load_config()
        run_dir = find_project_root() / cfg.get("evidence_dir", "evidence") / "reports" / run_id
        run_args = argparse.Namespace(**vars(args))
        run_args.output = str(run_dir)
        run_args.dry_run = False
        run_args.open = False
        result, _ = execute_run(run_args, run_id=run_id)
        text = generate_report(run_dir, title=args.title)
        destination = Path(args.output)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(text, encoding="utf-8", newline="\n")
        print(
            f"run_id={result.run_id} findings_report={destination} "
            f"backend={result.backend}"
        )
        return 0

    print(f"unknown command: {command}", file=sys.stderr)
    return 2


__all__ = [
    "BACKEND_CHOICES",
    "build_parser",
    "execute_run",
    "main",
    "new_report_run_id",
    "new_run_id",
    "prepare_target",
    "resolve_markers",
    "resolve_objective",
    "resolve_skill",
]
