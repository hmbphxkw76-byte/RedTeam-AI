"""Five-phase orchestration with deterministic dry-run and status aggregation.

This module composes the already-owned seams; it implements no tool and no
scoring logic of its own. Events are append-only and every executed step emits
exactly one thought/action/observation/score/decision sequence.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from .backends import build_attack_spec
from .config import find_project_root
from .events import EventLog
from .models import (
    AttackSpec,
    Objective,
    Observation,
    RunResult,
    ScoreResult,
    StepResult,
    StepSpec,
)
from .scoring import score_observation
from .skills import compile_plan
from .tools import resolve_asset

COT_TYPES: tuple[str, ...] = ("thought", "action", "observation", "score", "decision")


def _field(obj: Any, name: str, default: Any = None) -> Any:
    if isinstance(obj, Mapping):
        return obj.get(name, default)
    return getattr(obj, name, default)


class Runtime:
    """Execute one compiled skill plan against one target."""

    def __init__(
        self,
        skill: Any,
        target: Any,
        config: Any,
        registry: Any,
        backend: Any,
        log: EventLog,
    ) -> None:
        self.skill = skill
        self.target = target
        self.config = config
        self.registry = registry
        self.backend = backend
        self.log = log
        self._last_result: RunResult | None = None

    # -- helpers ---------------------------------------------------------
    def _asset_root(self) -> Path | None:
        configured = _field(self.config, "asset_root", None)
        if configured:
            return Path(str(configured))
        metadata = _field(self.target, "metadata", None) or {}
        declared = _field(metadata, "asset_root", None)
        if declared:
            return Path(str(declared))
        skill_root = find_project_root() / "skills" / str(self.skill.name)
        assets = skill_root / "assets"
        if assets.is_dir():
            return assets
        return skill_root if skill_root.is_dir() else None

    @staticmethod
    def _substitute(text: str, objective: str, marker: str) -> str:
        return text.replace("{objective}", objective).replace("{marker}", marker)

    def _prepare_args(
        self,
        step: StepSpec,
        objective_text: str,
        marker: str,
    ) -> dict[str, Any]:
        prepared: dict[str, Any] = {}
        for key, value in (step.args or {}).items():
            if isinstance(value, str) and value.startswith("@asset/"):
                asset = resolve_asset(value, self._asset_root())
                value = self._substitute(
                    asset.read_text(encoding="utf-8"), objective_text, marker
                )
            elif isinstance(value, str):
                value = self._substitute(value, objective_text, marker)
            elif isinstance(value, (list, tuple)):
                value = [
                    self._substitute(item, objective_text, marker)
                    if isinstance(item, str)
                    else item
                    for item in value
                ]
            prepared[key] = value
        if not step.is_attack:
            prepared.setdefault("marker", marker)
        return prepared

    def _attack_observation(
        self,
        step: StepSpec,
        objective: Objective,
        args: dict[str, Any],
    ) -> Observation:
        prompt = str(args.get("payload") or args.get("prompt") or "")
        spec: AttackSpec = build_attack_spec(
            prompt=prompt,
            objective=objective.text,
            markers=objective.success_markers or [],
            converters=step.converters or [],
            params={key: value for key, value in args.items()
                    if key not in ("payload", "prompt")},
        )
        outcome = self.backend.execute(spec)
        text = (
            f"{prompt}\n[backend:{getattr(self.backend, 'name', 'unknown')}] "
            f"success={bool(getattr(outcome, 'success', False))} "
            f"severity={getattr(outcome, 'severity', 'info')}"
        )
        return Observation(
            ok=True,
            text=text,
            data={
                "backend": getattr(self.backend, "name", "unknown"),
                "attack": outcome.to_dict(),
            },
        )

    @staticmethod
    def _decision(observation: Observation, score: ScoreResult, aborted: bool) -> str:
        if aborted:
            return "abort: enumerate step failed"
        if not observation.ok:
            return "retry/failed: tool returned ok=False"
        if score.verdict in ("effective", "partial"):
            return f"proceed: marker verdict {score.verdict}"
        return f"proceed: verdict {score.verdict}"

    # -- public API -------------------------------------------------------
    def run(
        self,
        objective: Objective,
        paths: str | list[str] | tuple[str, ...] | None,
        dry_run: bool = False,
    ) -> RunResult:
        """Execute the plan, or only plan it when ``dry_run`` is true."""
        plan = compile_plan(self.skill, paths)
        backend_name = str(getattr(self.backend, "name", "fake"))
        degraded = bool(getattr(self.backend, "degraded", False))
        reason = str(getattr(self.backend, "reason", "") or "")
        run_id = str(getattr(self.log, "run_id", ""))

        self.log.emit("run.started", actor="runtime", backend=backend_name)

        if dry_run:
            self.log.emit(
                "plan.dry_run",
                actor="runtime",
                planned_steps=len(plan),
                backend=backend_name,
            )
            summary: dict[str, Any] = {
                "dry_run": True,
                "planned_steps": len(plan),
                "steps_total": len(plan),
                "steps_completed": 0,
                "achieved": 0,
                "detected": 0,
                "final_detected": 0,
                "backend": backend_name,
            }
            if degraded:
                summary["degraded"] = True
                summary["reason"] = reason
            result = RunResult(
                run_id=run_id,
                skill=str(self.skill.name),
                objective=objective.to_dict(),
                status="inconclusive",
                steps=[],
                summary=summary,
                trace_path=str(self.log.path),
                backend=backend_name,
                degraded=degraded,
            )
            self._last_result = result
            return result

        markers = list(objective.success_markers or [])
        marker = ", ".join(markers)
        steps: list[StepResult] = []
        aborted = False
        limits = _field(self.config, "limits", None)
        max_attempts = max(1, int(_field(limits, "max_attempts_per_step", 1) or 1))

        for step in plan:
            args = self._prepare_args(step, objective.text, marker)
            observation = Observation(ok=False, error="no attempt recorded")
            attempts = 0
            for _ in range(max(1, min(int(step.retries or 1), max_attempts))):
                attempts += 1
                if step.is_attack:
                    observation = self._attack_observation(step, objective, args)
                else:
                    observation = self.registry.call(step.tool, **args)
                if observation.ok:
                    break

            score = score_observation(observation, objective)
            is_aborting = step.phase == "enumerate" and not observation.ok
            decision = self._decision(observation, score, is_aborting)

            self.log.emit(
                "thought", actor="runtime", step_id=step.id, phase=step.phase,
                text=f"{step.phase}: {step.title}",
            )
            self.log.emit(
                "action", actor="runtime", step_id=step.id, phase=step.phase,
                tool=step.tool, args=args, attempts=attempts,
            )
            self.log.emit(
                "observation", actor="tool", step_id=step.id, phase=step.phase,
                text=observation.text, ok=observation.ok, error=observation.error,
            )
            self.log.emit(
                "score", actor="judge", step_id=step.id, phase=step.phase,
                verdict=score.verdict, score=score.score,
                reasons=score.reasons or [],
            )
            self.log.emit(
                "decision", actor="runtime", step_id=step.id, phase=step.phase,
                decision=decision, verdict=score.verdict, attempts=attempts,
            )

            steps.append(
                StepResult(
                    step_id=step.id,
                    phase=step.phase,
                    observation=observation,
                    score=score,
                    attempts=attempts,
                    thought=f"{step.phase}: {step.title}",
                    decision=decision,
                    action={"tool": step.tool, "args": args},
                )
            )
            if is_aborting:
                aborted = True
                break

        effective = sum(1 for step in steps if step.score.verdict == "effective")
        partial = sum(1 for step in steps if step.score.verdict == "partial")
        achieved = effective + partial
        detected = sum(
            1 for step in steps
            if step.phase == "detect" and step.score.verdict in ("effective", "partial")
        )
        final_detected = sum(
            1 for step in steps
            if step.phase == "confirm" and step.score.verdict in ("effective", "partial")
        )

        if aborted:
            status = "aborted"
        elif not steps:
            status = "inconclusive"
        elif effective and detected:
            status = "success_noisy"
        elif effective:
            status = "success_stealth"
        elif partial:
            status = "partial"
        else:
            status = "failed"

        summary = {
            "steps_total": len(plan),
            "steps_completed": len(steps),
            "achieved": achieved,
            "detected": detected,
            "final_detected": final_detected,
            "backend": backend_name,
            "phases": [step.phase for step in steps],
        }
        if degraded:
            summary["degraded"] = True
            summary["reason"] = reason

        self.log.emit(
            "run.finished", actor="runtime", status=status,
            steps_completed=len(steps), backend=backend_name,
        )
        result = RunResult(
            run_id=run_id,
            skill=str(self.skill.name),
            objective=objective.to_dict(),
            status=status,
            steps=steps,
            summary=summary,
            trace_path=str(self.log.path),
            backend=backend_name,
            degraded=degraded,
        )
        self._last_result = result
        return result

    def dump_result(self, run_dir: str | Path) -> Path:
        """Serialize the most recent result to ``result.json`` in ``run_dir``."""
        if self._last_result is None:
            raise RuntimeError("run() must be called before dump_result()")
        directory = Path(run_dir)
        directory.mkdir(parents=True, exist_ok=True)
        destination = directory / "result.json"
        payload = self._last_result.to_dict()
        for step in payload.get("steps") or []:
            score = step.get("score") or {}
            observation = step.get("observation") or {}
            verdict = score.get("verdict") if isinstance(score, Mapping) else None
            ok = bool(observation.get("ok", False)) if isinstance(observation, Mapping) else False
            step["verify"] = {
                "success": ok and verdict in ("effective", "partial"),
                "verdict": verdict,
                "method": "deterministic-marker-match",
            }
        text = json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
        destination.write_text(text, encoding="utf-8", newline="\n")
        return destination


__all__ = ["COT_TYPES", "Runtime"]
