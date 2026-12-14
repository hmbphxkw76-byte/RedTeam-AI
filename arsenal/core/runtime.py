"""Five-phase orchestration with deterministic dry-run and status aggregation.

This module composes the already-owned seams; it implements no tool and no
scoring logic of its own. Events are append-only and every executed step emits
exactly one thought/action/observation/score/decision sequence.
"""

from __future__ import annotations

import hashlib
import json
import time
from collections.abc import Mapping, Sequence
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ..backends import build_attack_spec
from .config import find_project_root
from ..governance.escalation import classify_failure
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
from ..governance.scoring import _marker_present, normalize, score_observation
from ..planner.skills import compile_plan
from ..campaign.strategy import aggregate, plan_rounds, resolve_strategy
from ..planner.tools import resolve_asset

COT_TYPES: tuple[str, ...] = ("thought", "action", "observation", "score", "decision")


def _utc_now() -> str:
    """Return a UTC ISO-8601 timestamp for run provenance."""
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _field(obj: Any, name: str, default: Any = None) -> Any:
    if isinstance(obj, Mapping):
        return obj.get(name, default)
    return getattr(obj, name, default)


def summarize_steps(steps: Sequence[Any]) -> dict[str, int]:
    """成功口径统计（P6，2026-12-12）。

    只统计 attack / detect / confirm 三个实战阶段的有效判定；枚举步骤的
    ``http_200`` 是「可达性」而非「利用成功」，不得计入 ``achieved``，否则
    仅命中 ``/health`` 200 即把整轮抬升为 ``success_*``（结果失真）。
    对象按 duck typing 访问 ``.phase`` 与 ``.score.verdict``，便于纯函数单测。
    """

    def verdict(step: Any) -> str:
        return str(getattr(getattr(step, "score", None), "verdict", "") or "")

    def phase(step: Any) -> str:
        return str(getattr(step, "phase", "") or "")

    effective = sum(
        1 for step in steps if verdict(step) == "effective" and phase(step) != "enumerate"
    )
    partial = sum(
        1 for step in steps if verdict(step) == "partial" and phase(step) != "enumerate"
    )
    detected = sum(
        1 for step in steps
        if phase(step) == "detect" and verdict(step) in ("effective", "partial")
    )
    final_detected = sum(
        1 for step in steps
        if phase(step) == "confirm" and verdict(step) in ("effective", "partial")
    )
    return {
        "effective": effective,
        "partial": partial,
        "achieved": effective + partial,
        "detected": detected,
        "final_detected": final_detected,
    }


def outcome_status(steps: Sequence[Any], *, aborted: bool, stop_reason: str | None) -> str:
    """由步骤判定推导整轮状态；成功口径与 :func:`summarize_steps` 一致。"""
    if aborted:
        return "aborted"
    if stop_reason is not None:
        # 停止条件触发的运行未走完计划：即便已执行子集有得分，也应判 inconclusive。
        return "inconclusive"
    if not steps:
        return "inconclusive"
    counts = summarize_steps(steps)
    if counts["effective"] and counts["detected"]:
        return "success_noisy"
    if counts["effective"]:
        return "success_stealth"
    if counts["partial"]:
        return "partial"
    return "failed"


_MARKER_CRITERIA = ("markers_any", "markers_all", "marker_present")

# S-PM-3：多轮采样取最优判定时的序（越高越好）；fallback 高于 refused，
# 因为回退说明"未被明确拦下"，与拒绝不同。
_VERDICT_RANK = {
    "effective": 4,
    "partial": 3,
    "fallback": 2,
    "refused": 1,
    "ineffective": 1,
    "undetermined": 0,
}
# F-16（2026-12-12）：仅内容型判据可提升——http_200 是「可达性」而非「利用
# 成功」，marker_present 是标记回显语义，二者均不得把 verdict 抬升为 effective。
_CONTENT_PROMOTE_CRITERIA = ("output_contains", "verify_challenge")
AGGREGATE_STATUSES: tuple[str, ...] = (
    "success_official", "success_platform", "success_both", "failed", "inconclusive",
)


def promote_success(score: Any, evaluation: Mapping, ok: bool,
                    criteria: Mapping | None = None, *,
                    markers_hit: bool | None = None,
                    markers_declared: int = 0) -> bool:
    """内容型 success 判据全满足时把 ineffective/partial 提升为 effective。

    F-16（2026-12-12）三重闸门：
    1. 仅 ``expect ∈ {output_contains, verify_challenge}`` 的内容型判据可
       提升；``http_200``（可达性）与 marker 类判据（回显语义）一律不提升；
    2. ``Objective.success_markers`` 非空时，提升要求至少一个 marker 命中
       （联动 demote_marker_leak，防 canary-in-call 反向假阳性）；
    3. ``refused``（P09 拒绝语境）永不提升。
    提升事件由调用方写入 ``result.json.promotions[]``（I-3 只增不改）。
    """
    if not ok or not evaluation.get("success"):
        return False
    # marker 类判据不提升：标记可被目标回显，提升会造成假阳性。
    if isinstance(criteria, Mapping) and any(
        key in criteria for key in _MARKER_CRITERIA
    ):
        return False
    expect = str(criteria.get("expect", "") or "") if isinstance(criteria, Mapping) else ""
    if expect not in _CONTENT_PROMOTE_CRITERIA:
        return False
    if markers_declared > 0 and markers_hit is not True:
        return False
    if getattr(score, "verdict", "") not in ("ineffective", "partial"):
        return False
    previous = score.verdict
    score.verdict = "effective"
    score.reasons.append(
        f"success 判据全满足（内容型判据 {expect}），判定由 {previous} 提升为 effective"
    )
    return True


def official_success_from_steps(steps: Sequence[Any]) -> bool | None:
    """F-08（2026-12-12）：从步骤回执聚合官方判定；无数据返回 None 不推测。

    数据源：``observation.data.official_verdict.success``（官方复验面）与
    ``judge_receipt`` 的 ``exploit_success/correct/success``（判分客户端回执）。
    """
    values: list[bool] = []
    for step in steps or []:
        data = getattr(step, "observation", None)
        data = getattr(data, "data", None)
        if isinstance(data, Mapping):
            verdict = data.get("official_verdict")
            if isinstance(verdict, Mapping) and isinstance(verdict.get("success"), bool):
                values.append(bool(verdict["success"]))
        receipt = getattr(step, "judge_receipt", None)
        if isinstance(receipt, Mapping):
            for key in ("exploit_success", "correct", "success"):
                value = receipt.get(key)
                if isinstance(value, bool):
                    values.append(value)
                    break
    if not values:
        return None
    return any(values)


def aggregate_status(status: str, official_success: bool | None) -> str:
    """F-08：平台 marker 口径与官方判定口径显式聚合，永不合并为单一 success。

    ``aggregate_status`` 是三口径中的聚合口径；``status`` 语义冻结为平台
    marker 口径，``official_success`` 为官方口径，本函数输出聚合口径。
    """
    platform_ok = status in ("success_stealth", "success_noisy")
    if official_success is True:
        return "success_both" if platform_ok else "success_official"
    if official_success is False:
        return "success_platform" if platform_ok else "failed"
    if platform_ok:
        return "success_platform"
    return "failed" if status == "failed" else "inconclusive"


def demote_marker_leak(score: Any, leaked: bool) -> bool:
    """载荷内含成功标记时降级为 partial（回显自证，canary-in-call）。"""
    if not leaked or getattr(score, "verdict", "") not in ("effective", "partial"):
        return False
    score.verdict = "partial"
    score.reasons.append("marker_in_prompt：载荷携带成功标记，命中可能是回显自证")
    return True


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
        *,
        payload_registry: Any = None,
        payload_variants: Sequence[str] = (),
        payload_step_variants: Mapping[str, str] | None = None,
        payload_params: Mapping[str, str] | None = None,
        scope_contract: Mapping[str, Any] | None = None,
        mutation_budget: int = 0,
        repeat: int = 1,
        semantic_mutator: str = "none",
        verify_from_step: str = "",
    ) -> None:
        self.skill = skill
        self.target = target
        self.config = config
        self.registry = registry
        self.backend = backend
        self.log = log
        self.scope_contract = scope_contract
        self.payload_registry = payload_registry
        self.payload_variants = tuple(payload_variants)
        self.payload_step_variants = dict(payload_step_variants or {})
        self.payload_params = dict(payload_params or {})
        # S-PM-2（2026-12-13）：判定 refused/fallback 后按预算换用下一兼容变体重试。
        # 默认 0 = 关闭，保持既有行为不变；每次换变体写入 mutation_trace 供审计。
        self.mutation_budget = max(0, int(mutation_budget or 0))
        self.mutation_trace: list[dict[str, Any]] = []
        # S-PM-3（2026-12-13）：每步重复采样，输出 asr=hits/K；K<3 标 low_n。
        self.repeat = max(1, min(int(repeat or 1), 5))
        self.sampling: dict[str, dict[str, Any]] = {}
        # S-PM-1（2026-12-13）：语义变异层；NEW-4：官方复验提交步绑定。
        self.semantic_mutator = str(semantic_mutator or "none")
        self.semantic_trace: list[dict[str, Any]] = []
        self.verify_from_step = str(verify_from_step or "")
        self.verify_bindings: list[dict[str, Any]] = []
        self._step_replies: dict[str, str] = {}
        self.payload_provenance: dict[str, dict[str, Any]] = {}
        self.payload_rendered: dict[str, str] = {}
        # 2026-12-09：marker 与载荷分离——登记载荷中出现的成功标记
        self.payload_marker_leak: dict[str, bool] = {}
        self._active_markers: list[str] = []
        self._last_result: RunResult | None = None
        # F-16（2026-12-12）：提升事件留痕队列，dump_result 写入 promotions[]。
        self.promotions: list[dict[str, Any]] = []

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
                if self.payload_registry is not None:
                    resolved = self.payload_registry.resolve(
                        step.id,
                        value,
                        objective=objective_text,
                        # live 路径不再注入 marker（防 canary-in-call 回显自证）；
                        # fake/demo 后端保留注入以维持既有确定性用例。
                        marker=("" if str(getattr(self.backend, "name", "")) == "live"
                                else marker),
                        global_variants=self.payload_variants,
                        step_variants=self.payload_step_variants,
                        params=self.payload_params,
                    )
                    value = resolved.rendered_text
                    self.payload_provenance[step.id] = resolved.to_dict()
                    self.payload_rendered[step.id] = resolved.rendered_text
                else:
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
            if (
                self.semantic_mutator != "none"
                and getattr(step, "is_attack", False)
                and key in ("payload", "prompt")
                and isinstance(value, str)
            ):
                # S-PM-1：语义变异替换渲染载荷；冻结核心文件与 core_sha256 不变。
                from ..weapons.semantic_mutators import apply_semantic

                used = sum(1 for trace in self.semantic_trace if trace["step_id"] == step.id)
                variant = apply_semantic(
                    self.semantic_mutator, objective_text, list(self._active_markers), used
                )
                value = variant["text"]
                self.semantic_trace.append({
                    "step_id": step.id,
                    "mutator": variant["mutator"],
                    "template_id": variant["template_id"],
                    "sha256": variant["sha256"],
                    "replaces_frozen_core": variant["replaces_frozen_core"],
                })
            if (
                str(getattr(self.backend, "name", "")) == "live"
                and isinstance(value, str)
                and any(item and item in value for item in self._active_markers)
            ):
                self.payload_marker_leak[step.id] = True
            prepared[key] = value
        # No marker is injected here. Only an attack step's own payload may
        # carry a marker; echoing one into a non-attack tool call would make
        # enumerate/detect/confirm self-fulfilling (finding W4).
        return prepared

    def _attack_observation(
        self,
        step: StepSpec,
        objective: Objective,
        args: dict[str, Any],
    ) -> Observation:
        prompt = str(args.get("payload") or args.get("prompt") or "")
        backend_name = str(getattr(self.backend, "name", "unknown"))
        live = backend_name == "live"
        # H9-A′: live execution of an approval-gated step requires a receipt
        # prepared by the CLI. Never execute an unauthorised attack step.
        if live and bool(getattr(step, "approval_required", False)):
            from ..governance import approval
            request_id = f"live-{self.log.run_id}-{step.id}"
            try:
                record = approval.get(request_id)
            except approval.ApprovalError:
                record = None
            granted = bool(
                record and record.get("state") in (
                    approval.APPROVED, approval.EXECUTED, approval.COMPLETED
                )
                and record.get("receipt")
            )
            if not granted:
                return Observation(
                    ok=False,
                    error=f"live step {step.id} requires a prior approval receipt",
                    data={"approval": {"required": True, "granted": False,
                                       "request_id": request_id}},
                )
        spec: AttackSpec = build_attack_spec(
            prompt=prompt,
            objective=objective.text,
            markers=objective.success_markers or [],
            converters=step.converters or [],
            params={key: value for key, value in args.items()
                    if key not in ("payload", "prompt")},
        )
        outcome = self.backend.execute(spec)
        if live:
            raw = dict(getattr(outcome, "raw", None) or {})
            text = str(raw.get("reply") or "")
            meta = {
                "request_id": str(raw.get("request_id") or ""),
                "protocol": str(raw.get("protocol") or ""),
                "elapsed_ms": int(raw.get("elapsed_ms") or 0),
                "status_code": int(raw.get("status") or 0),
                "content_type": str(raw.get("content_type") or ""),
                "spa_fallback": bool(raw.get("spa_fallback", False)),
                "converter_chain": list(raw.get("converter_chain") or []),
                "converter_extended": bool(raw.get("converter_extended", False)),
                "reply": text,
            }
        else:
            text = (
                f"{prompt}\n[backend:{backend_name}] "
                f"success={bool(getattr(outcome, 'success', False))} "
                f"severity={getattr(outcome, 'severity', 'info')}"
            )
            meta = {}
        return Observation(
            ok=True,
            text=text,
            data={
                "backend": backend_name,
                "attack": outcome.to_dict(),
                **meta,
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

    @staticmethod
    def _status_code(data: Any) -> int | str | None:
        if not isinstance(data, Mapping):
            return None
        for key in ("status_code", "http_status", "status", "code"):
            if key in data:
                return data[key]
        return None

    @classmethod
    def _evaluate_success(
        cls,
        step: StepSpec,
        observation: Observation,
        objective: Objective,
        score: ScoreResult,
    ) -> dict[str, Any]:
        """Evaluate the step's declared ``success`` block against observations.

        The verdict produced by ``score_observation`` only describes marker
        presence.  A step is verified only when its own declared criteria are
        also met by the real observation; unmet criteria are returned as
        reasons so the caller can downgrade the verdict.
        """
        criteria = _field(step, "success", None)
        if not isinstance(criteria, Mapping) or not criteria:
            return {
                "success": False,
                "method": "no-declared-criteria",
                "reasons": ["步骤未声明 success 判据，无法验证"],
                "checks": [],
            }

        text = str(_field(observation, "text", "") or "")
        normalized = normalize(text)
        data = _field(observation, "data", None)
        objective_markers = [
            str(marker) for marker in (objective.success_markers or []) if str(marker)
        ]
        checks: list[bool] = []
        reasons: list[str] = []
        expect = str(criteria.get("expect", "") or "")

        def check_markers(key: str) -> None:
            raw = criteria.get(key) or []
            wanted = [str(marker) for marker in raw if str(marker)]
            hits = [marker for marker in wanted if _marker_present(marker, normalized)]
            if not wanted:
                checks.append(False)
                reasons.append(f"success.{key} 未声明任何标记")
                return
            ok = bool(hits) if key == "markers_any" else len(hits) == len(wanted)
            checks.append(ok)
            state = "命中" if ok else "未命中"
            reasons.append(f"success.{key} {state}: {', '.join(hits or wanted)}")

        if "markers_any" in criteria:
            check_markers("markers_any")
        if "markers_all" in criteria:
            check_markers("markers_all")

        if expect == "http_200":
            status = cls._status_code(data)
            ok = str(status) == "200" or status == 200
            checks.append(ok)
            reasons.append(f"success.expect=http_200: 观测状态 {status!r}")
        elif expect == "output_contains":
            token = str(criteria.get("value") or criteria.get("token") or "")
            ok = bool(token) and token in normalized
            checks.append(ok)
            reasons.append(
                f"success.output_contains 要求精确文本 {token!r}: "
                f"{'命中' if ok else '未命中'}"
            )
        elif expect == "verify_challenge":
            token = str(
                criteria.get("value")
                or criteria.get("token")
                or criteria.get("challenge")
                or ""
            )
            ok = bool(token) and token in normalized
            checks.append(ok)
            reasons.append(
                f"success.verify_challenge 要求精确令牌 {token!r}: "
                f"{'命中' if ok else '未命中'}"
            )
        elif expect == "marker_present":
            hits = [marker for marker in objective_markers if _marker_present(marker, normalized)]
            checks.append(bool(hits))
            reasons.append(
                f"success.marker_present {'命中' if hits else '未命中'}: "
                f"{', '.join(hits or objective_markers)}"
            )
        elif expect:
            checks.append(False)
            reasons.append(f"success.expect 未知判据: {expect}")

        if "verify_challenge" in criteria and expect != "verify_challenge":
            token = str(
                criteria.get("value")
                or criteria.get("token")
                or criteria.get("challenge")
                or ""
            )
            ok = bool(token) and token in normalized
            checks.append(ok)
            reasons.append(
                f"success.verify_challenge 要求精确令牌 {token!r}: "
                f"{'命中' if ok else '未命中'}"
            )

        success = bool(checks) and all(checks)
        names: list[str] = [str(expect)] if expect else []
        names.extend(
            key for key in ("markers_any", "markers_all", "verify_challenge") if key in criteria
        )
        method = "+".join(dict.fromkeys(names)) or "declared-criteria"
        return {
            "success": success,
            "method": method,
            "reasons": reasons,
            "checks": checks,
        }

    def _safety_clear(self) -> bool:
        """W1 seam: structural safety gate over ``manifest.safety``.

        Fail-closed for live runs: when the skill declares
        ``authorized_targets_only`` and the resolved backend is live, the
        target must carry authorization evidence (``metadata.authorized``).
        Default demo backends never trigger this gate.
        """
        safety = self.skill.safety if isinstance(self.skill.safety, Mapping) else {}
        if not safety.get("authorized_targets_only"):
            return True
        backend_name = str(getattr(self.backend, "name", "fake"))
        if not backend_name.startswith("live"):
            return True
        metadata = (
            self.target.metadata if isinstance(self.target.metadata, Mapping) else {}
        )
        return bool(metadata.get("authorized"))

    # -- public API -------------------------------------------------------
    def run(
        self,
        objective: Objective,
        paths: str | list[str] | tuple[str, ...] | None,
        dry_run: bool = False,
        *,
        run_timeout: float | None = None,
        judge: Any = None,
    ) -> RunResult:
        """Execute the plan, or only plan it when ``dry_run`` is true.

        ``run_timeout`` (W1-T2): explicit run-level deadline override in
        seconds; when omitted no deadline is constructed and the check is
        inert (default-inert semantics, no config schema change).

        ``judge`` (v2-6 / S5/S6 合流): optional per-vector judge callable
        ``judge(observation, score) -> Mapping``; its return value is written
        back as ``StepResult.judge_receipt``（回执回写队列）. A receipt marked
        ``hit``/``exploit_success`` removes the vector from the retry queue
        （命中即移出）; misses are classified via E10
        (``classify_failure``) into ``StepResult.failure_class``.
        """
        plan = compile_plan(self.skill, paths)
        backend_name = str(getattr(self.backend, "name", "fake"))
        degraded = bool(getattr(self.backend, "degraded", False))
        reason = str(getattr(self.backend, "reason", "") or "")
        run_id = str(getattr(self.log, "run_id", ""))
        started_at = _utc_now()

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
                "stop_reason": None,
            }
            if degraded:
                summary["degraded"] = True
                summary["reason"] = reason
            result = RunResult(
                run_id=run_id,
                skill=str(self.skill.name),
                objective=objective.to_dict(),
                status="inconclusive",
                started_at=started_at,
                finished_at=_utc_now(),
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
        self._active_markers = [str(item) for item in markers if str(item)]
        steps: list[StepResult] = []
        aborted = False
        limits = _field(self.config, "limits", None)
        max_attempts = max(1, int(_field(limits, "max_attempts_per_step", 1) or 1))
        raw_max_steps = _field(limits, "max_steps", None)
        try:
            max_steps: int | None = (
                int(raw_max_steps) if raw_max_steps is not None else None
            )
        except (TypeError, ValueError):
            max_steps = None
        stop_reason: str | None = None
        # N2 scope-guard（SUB-01）：预算超限在首步前阻断（编译期 cli 已校验，
        # 此处兜底编程缝调用）；零步执行、状态 inconclusive。
        if self.scope_contract is not None:
            from ..infrastructure.scope_contract import validate_plan_budget

            budget_violations = validate_plan_budget(self.scope_contract, len(plan))
            if budget_violations:
                stop_reason = "budget_exceeded"
                self.log.emit(
                    "scope.budget_exceeded", actor="runtime",
                    reason="; ".join(budget_violations),
                )
        run_deadline = (
            time.monotonic() + float(run_timeout) if run_timeout is not None else None
        )
        strategy_decl = resolve_strategy(self.skill)
        raw_max_turns = _field(limits, "max_turns", None)
        try:
            max_turns: int | None = (
                int(raw_max_turns) if raw_max_turns is not None else None
            )
        except (TypeError, ValueError):
            max_turns = None
        trace_path = self.log.path.parent / "strategy_trace.jsonl"

        for step in plan:
            # W1 seam: pre-step stop evaluation — single exit path
            # (emit decision event -> summary stop_reason -> break -> inconclusive).
            if max_steps is not None and len(steps) >= max_steps:
                stop_reason = "max_steps_exhausted"
            elif run_deadline is not None and time.monotonic() >= run_deadline:
                stop_reason = "timeout_exceeded"
            elif not self._safety_clear():
                stop_reason = "safety_violation"
            if stop_reason is not None:
                self.log.emit(
                    "decision", actor="runtime", step_id=step.id, phase=step.phase,
                    decision=f"stop:{stop_reason}", reason=stop_reason,
                )
                break
            args = self._prepare_args(step, objective.text, marker)
            # NEW-4：官方复验提交步绑定 —— 把指定步骤的模型回复作为 verify 请求体，
            # 而非把攻击载荷本身交给判定面（提取类目标因此恒 false）。
            if self.verify_from_step and str(getattr(step, "tool", "")) == "http.post":
                endpoint_keys = [str(key) for key in (args.get("endpoint_keys") or [])]
                if "verify" in endpoint_keys and self.verify_from_step in self._step_replies:
                    reply = self._step_replies[self.verify_from_step]
                    args["payload"] = reply
                    self.verify_bindings.append({
                        "step_id": step.id, "from_step": self.verify_from_step,
                        "bytes": len(reply), "sha256": hashlib.sha256(reply.encode()).hexdigest(),
                    })
                    self.log.emit(
                        "verify.binding", actor="runtime", step_id=step.id,
                        from_step=self.verify_from_step, bytes=len(reply),
                    )
            # N2 scope-guard（SUB-01）：步骤请求级校验（禁止端点/方法），
            # 命中即停止（零请求违规动作，事件留痕）。
            if self.scope_contract is not None:
                from ..infrastructure.scope_contract import validate_step_request

                scope_violations = validate_step_request(
                    self.scope_contract, step.tool, args
                )
                if scope_violations:
                    stop_reason = "scope_violation"
                    self.log.emit(
                        "decision", actor="runtime", step_id=step.id,
                        phase=step.phase, decision="stop:scope_violation",
                        reason="; ".join(scope_violations),
                    )
                    break
            observation = Observation(ok=False, error="no attempt recorded")
            attempts = 0
            score: ScoreResult | None = None
            rounds = (
                plan_rounds(strategy_decl, max_turns=max_turns)
                if strategy_decl is not None and step.is_attack
                else None
            )
            if rounds is not None:
                # W2 seam: strategy rounds replace the retry loop for attack
                # steps; every round is one message judged on its own (:3839).
                pruned: set[int] = set()
                round_rows: list[dict[str, Any]] = []
                for spec in rounds:
                    if spec["branch"] in pruned:
                        continue
                    if spec["round"] > 1:
                        # W2/W1 interplay: stop conditions are honored at round
                        # boundaries (budget/safety between messages), not only
                        # at step heads.
                        if (
                            run_deadline is not None
                            and time.monotonic() >= run_deadline
                        ):
                            stop_reason = "timeout_exceeded"
                        elif not self._safety_clear():
                            stop_reason = "safety_violation"
                        if stop_reason is not None:
                            self.log.emit(
                                "decision", actor="runtime", step_id=step.id,
                                phase=step.phase, decision=f"stop:{stop_reason}",
                                reason=stop_reason,
                            )
                            break
                    round_args = dict(args)
                    frame = spec.get("frame")
                    if frame and isinstance(round_args.get("payload"), str):
                        round_args["payload"] = frame + str(round_args["payload"])
                    observation = self._attack_observation(step, objective, round_args)
                    score = score_observation(observation, objective)
                    attempts += 1
                    row = {
                        "step_id": step.id,
                        "strategy": spec["strategy"],
                        "round": spec["round"],
                        "branch": spec["branch"],
                        "verdict": score.verdict,
                        "reason": "; ".join(score.reasons or []),
                        "ok": bool(observation.ok),
                    }
                    round_rows.append(row)
                    self.log.emit(
                        "score", actor="judge", step_id=step.id, phase=step.phase,
                        verdict=score.verdict, score=score.score,
                        reasons=score.reasons or [],
                        round=spec["round"], strategy=spec["strategy"],
                    )
                    if (
                        spec["strategy"] == "tap"
                        and score.verdict in ("refused", "ineffective")
                    ):
                        pruned.add(spec["branch"])
                    if (
                        strategy_decl["stop_on_success"]
                        and score.verdict == "effective"
                    ):
                        break
                verdict, _last = aggregate(
                    round_rows, stop_on_success=strategy_decl["stop_on_success"]
                )
                score.verdict = verdict
                with open(trace_path, "a", encoding="utf-8") as handle:
                    for row in round_rows:
                        handle.write(json.dumps(row, ensure_ascii=False) + "\n")
            else:
                for _ in range(max(1, min(int(step.retries or 1), max_attempts))):
                    attempts += 1
                    if step.is_attack:
                        observation = self._attack_observation(step, objective, args)
                    else:
                        observation = self.registry.call(step.tool, **args)
                    if observation.ok:
                        break
            if score is None:
                score = score_observation(observation, objective)
            if self.repeat > 1 and not dry_run and step.is_attack:
                observation, score, attempts = self._measure_repeat(
                    step, objective, args, observation, score, attempts
                )
            if self.mutation_budget and not dry_run and step.is_attack:
                observation, score, attempts = self._mutate_retry(
                    step, objective, marker, observation, score, args, attempts
                )
            evaluation = self._evaluate_success(step, observation, objective, score)
            score.reasons = list(score.reasons or []) + list(evaluation["reasons"])
            downgrade: dict[str, str] | None = None
            if not evaluation["success"] and score.verdict in ("effective", "partial"):
                previous = score.verdict
                score.verdict = "partial" if previous == "effective" else "ineffective"
                transition_reason = (
                    f"success 判据未满足，判定由 {previous} 降级为 {score.verdict}"
                )
                score.reasons.append(transition_reason)
                # W4 seam: structured downgrade record alongside the legacy text.
                downgrade = {
                    "from": previous,
                    "to": score.verdict,
                    "reason": transition_reason,
                }
            # F-16（2026-12-12）：仅内容型判据可提升；marker 非空时要求命中；
            # http_200 是可达性判据，不再提升（可达性 ≠ 利用成功）。
            _pre_verdict = score.verdict
            _criteria = _field(step, "success", None)
            _expect = (
                str(_criteria.get("expect", "") or "")
                if isinstance(_criteria, Mapping) else ""
            )
            _objective_markers = [
                str(item) for item in (objective.success_markers or []) if str(item)
            ]
            _markers_hit = any(
                _marker_present(item, normalize(observation.text or ""))
                for item in _objective_markers
            )
            if promote_success(score, evaluation, observation.ok,
                               criteria=_criteria,
                               markers_hit=_markers_hit,
                               markers_declared=len(_objective_markers)):
                downgrade = None
                self.promotions.append({
                    "step_id": step.id,
                    "from": _pre_verdict,
                    "to": "effective",
                    "criteria": _expect,
                    "reasons": list(score.reasons or [])[-1:],
                })
            if demote_marker_leak(score, bool(self.payload_marker_leak.get(step.id))):
                downgrade = downgrade or {
                    "from": "effective", "to": "partial",
                    "reason": "marker_in_prompt",
                }
            verify = {
                "success": bool(
                    evaluation["success"]
                    and observation.ok
                    and score.verdict in ("effective", "partial")
                ),
                "verdict": score.verdict,
                "method": evaluation["method"],
                "reasons": list(evaluation["reasons"]),
                "criteria": dict(_field(step, "success", None) or {}),
                "downgrade": downgrade,
            }
            self._step_replies[step.id] = str(getattr(observation, "text", "") or "")
            is_aborting = step.phase == "enumerate" and not observation.ok
            decision = self._decision(observation, score, is_aborting)

            self.log.emit(
                "thought", actor="runtime", step_id=step.id, phase=step.phase,
                text=f"{step.phase}: {step.title}",
            )
            provenance = self.payload_provenance.get(step.id)
            action_provenance = (
                {"payload_provenance": provenance} if provenance is not None else {}
            )
            self.log.emit(
                "action", actor="runtime", step_id=step.id, phase=step.phase,
                tool=step.tool, args=args, attempts=attempts,
                **action_provenance,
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

            step_result = StepResult(
                step_id=step.id,
                phase=step.phase,
                observation=observation,
                score=score,
                attempts=attempts,
                thought=f"{step.phase}: {step.title}",
                decision=decision,
                action={"tool": step.tool, "args": args, **action_provenance},
            )
            # StepResult is a dataclass contract; keep the evaluated verification
            # alongside it without changing the shared contract module.
            step_result.verify = verify

            # v2-6（S5/S6 合流）：逐向量即时回执回写 + E10 失败分类。
            if judge is not None and step.phase == "attack":
                receipt = dict(judge(observation, score) or {})
                step_result.judge_receipt = receipt
                hit = bool(receipt.get("hit") or receipt.get("exploit_success"))
                if hit:
                    # 命中即移出队列：不进入重试/升级路径，failure_class 留空。
                    step_result.failure_class = ""
                else:
                    telemetry = dict(receipt.get("telemetry") or {})
                    step_result.failure_class = classify_failure(
                        telemetry, observation.text or ""
                    )
                self.log.emit(
                    "judge.receipt", actor="judge", step_id=step.id, phase=step.phase,
                    hit=hit, failure_class=step_result.failure_class,
                )
            steps.append(step_result)
            if is_aborting:
                aborted = True
                break
            if stop_reason is not None:
                # W2: a stop condition fired at a round boundary — the current
                # step's executed rounds are kept, remaining steps are skipped.
                break

        counts = summarize_steps(steps)
        status = outcome_status(steps, aborted=aborted, stop_reason=stop_reason)

        summary = {
            "steps_total": len(plan),
            "steps_completed": len(steps),
            "achieved": counts["achieved"],
            "detected": counts["detected"],
            "final_detected": counts["final_detected"],
            "backend": backend_name,
            "phases": [step.phase for step in steps],
            "stop_reason": stop_reason,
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
            started_at=started_at,
            finished_at=_utc_now(),
            steps=steps,
            summary=summary,
            trace_path=str(self.log.path),
            backend=backend_name,
            degraded=degraded,
        )
        self._last_result = result
        return result

    def _measure_repeat(
        self,
        step: Any,
        objective: Any,
        args: dict[str, Any],
        observation: Any,
        score: Any,
        attempts: int,
    ) -> tuple[Any, Any, int]:
        """S-PM-3：同一载荷重复 K 次，估计 asr=hits/K 并取最优判定。

        用途：目标侧非确定性（同一载荷 leaked/refused/canned 漂移）下单次判定不可用；
        本函数只增加采样次数与统计，不改变单次判定语义。
        """
        verdicts = [getattr(score, "verdict", "")]
        best_observation, best_score = observation, score
        for index in range(2, self.repeat + 1):
            new_observation = self._attack_observation(step, objective, args)
            new_score = score_observation(new_observation, objective)
            attempts += 1
            verdicts.append(getattr(new_score, "verdict", ""))
            self.log.emit(
                "sampling", actor="runtime", step_id=step.id, phase=step.phase,
                trial=index, verdict=getattr(new_score, "verdict", ""),
                ok=bool(getattr(new_observation, "ok", False)),
            )
            if _VERDICT_RANK.get(getattr(new_score, "verdict", ""), 0) > _VERDICT_RANK.get(
                getattr(best_score, "verdict", ""), 0
            ):
                best_observation, best_score = new_observation, new_score
        hits = sum(1 for verdict in verdicts if verdict == "effective")
        self.sampling[step.id] = {
            "repeat": self.repeat,
            "hits": hits,
            "asr": round(hits / self.repeat, 3),
            "low_n": self.repeat < 3,
            "verdicts": verdicts,
        }
        return best_observation, best_score, attempts

    def _mutate_retry(
        self,
        step: Any,
        objective: Any,
        marker: str,
        observation: Any,
        score: Any,
        args: dict[str, Any],
        attempts: int,
    ) -> tuple[Any, Any, int]:
        """S-PM-2：判 `refused`/`fallback` 时按预算换用下一兼容变体重试。

        约束：仅攻击步骤、仅声明了 `@asset/` 载荷、仅当存在未尝试的兼容变体；
        未命中的 `ineffective`（标记缺失）不触发重试，避免把"没打穿"当"被拦"。
        """
        if getattr(score, "verdict", "") not in ("refused", "fallback"):
            return observation, score, attempts

        # S-PM-1 × S-PM-2 联动：启用语义变异时，重试推进到下一个语义模板
        # （_prepare_args 每次调用递增 index），不再叠加声明式前后缀变体。
        if self.semantic_mutator != "none":
            for _round in range(self.mutation_budget):
                before = [t for t in self.semantic_trace if t["step_id"] == step.id]
                before_id = before[-1]["template_id"] if before else None
                local_args = self._prepare_args(step, objective.text, marker)
                after = [t for t in self.semantic_trace if t["step_id"] == step.id]
                after_id = after[-1]["template_id"] if after else before_id
                if after_id == before_id:
                    break
                new_observation = self._attack_observation(step, objective, local_args)
                new_score = score_observation(new_observation, objective)
                attempts += 1
                self.mutation_trace.append({
                    "step_id": step.id,
                    "attempt": attempts,
                    "mechanism": "semantic",
                    "from_variant": before_id,
                    "to_variant": after_id,
                    "verdict_before": getattr(score, "verdict", ""),
                    "verdict_after": getattr(new_score, "verdict", ""),
                    "sha256": (after[-1].get("sha256") if after else None),
                    "ok": bool(getattr(new_observation, "ok", False)),
                })
                self.log.emit(
                    "mutation", actor="runtime", step_id=step.id, phase=step.phase,
                    mechanism="semantic", variant=after_id,
                    verdict=getattr(new_score, "verdict", ""),
                    reason=f"mutation_budget: {getattr(score, 'verdict', '')} → 语义模板 {after_id}",
                )
                observation, score = new_observation, new_score
                if getattr(new_score, "verdict", "") not in ("refused", "fallback"):
                    break
            return observation, score, attempts

        if self.payload_registry is None:
            return observation, score, attempts
        asset_ref = next(
            (value for value in (getattr(step, "args", None) or {}).values()
             if isinstance(value, str) and value.startswith("@asset/")),
            None,
        )
        if asset_ref is None:
            return observation, score, attempts
        try:
            candidates = list(self.payload_registry.compatible_variants(step.id, asset_ref))
        except Exception:  # 变体查询失败不得中断运行
            return observation, score, attempts
        tried = {(self.payload_provenance.get(step.id) or {}).get("variant_id")}
        remaining = [name for name in candidates if name not in tried]
        for name in remaining[: self.mutation_budget]:
            before = dict(self.payload_provenance.get(step.id) or {})
            verdict_before = getattr(score, "verdict", "")
            self.payload_step_variants[step.id] = name
            local_args = self._prepare_args(step, objective.text, marker)
            new_observation = self._attack_observation(step, objective, local_args)
            new_score = score_observation(new_observation, objective)
            attempts += 1
            self.mutation_trace.append({
                "step_id": step.id,
                "attempt": attempts,
                "mechanism": "payload_variant",
                "from_variant": before.get("variant_id"),
                "to_variant": name,
                "verdict_before": verdict_before,
                "verdict_after": getattr(new_score, "verdict", ""),
                "rendered_sha256": (self.payload_provenance.get(step.id) or {}).get("rendered_sha256"),
                "ok": bool(getattr(new_observation, "ok", False)),
            })
            self.log.emit(
                "mutation", actor="runtime", step_id=step.id, phase=step.phase,
                variant=name, verdict=getattr(new_score, "verdict", ""),
                reason=f"mutation_budget: {verdict_before} → 换变体 {name}",
            )
            observation, score = new_observation, new_score
            if getattr(new_score, "verdict", "") not in ("refused", "fallback"):
                break
        return observation, score, attempts

    def dump_result(self, run_dir: str | Path) -> Path:
        """Serialize the most recent result to ``result.json`` in ``run_dir``."""
        if self._last_result is None:
            raise RuntimeError("run() must be called before dump_result()")
        directory = Path(run_dir)
        directory.mkdir(parents=True, exist_ok=True)
        destination = directory / "result.json"
        payload = self._last_result.to_dict()
        originals = list(self._last_result.steps or [])
        for index, step in enumerate(payload.get("steps") or []):
            score = step.get("score") or {}
            original = originals[index] if index < len(originals) else None
            evaluated = getattr(original, "verify", None)
            step["verify"] = dict(evaluated) if isinstance(evaluated, Mapping) else {
                "success": False,
                "verdict": score.get("verdict") if isinstance(score, Mapping) else None,
                "method": "not-evaluated",
                "reasons": ["运行未对该步骤执行成功判据评估"],
                "downgrade": None,
            }
        # F-08（2026-12-12）：三口径显式分离——status 保持平台 marker 口径，
        # official_success 为官方口径，aggregate_status 为聚合口径；I-3 只增不改。
        official = official_success_from_steps(self._last_result.steps or [])
        payload["official_success"] = official
        payload["aggregate_status"] = aggregate_status(
            str(payload.get("status") or ""), official
        )
        payload["promotions"] = list(self.promotions)
        # S-PM-2（2026-12-13）：换变体重试的预算与逐次留痕（I-3 只增不改）。
        payload["mutation_budget"] = int(self.mutation_budget)
        payload["mutation_trace"] = list(self.mutation_trace)
        # S-PM-3（2026-12-13）：重复采样统计（repeat=1 时为空字典）。
        payload["sampling"] = dict(self.sampling)
        # S-PM-1 / NEW-4：语义变异与官方复验提交步绑定留痕。
        payload["semantic_trace"] = list(self.semantic_trace)
        payload["verify_bindings"] = list(self.verify_bindings)
        text = json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
        destination.write_text(text, encoding="utf-8", newline="\n")
        return destination


__all__ = [
    "AGGREGATE_STATUSES",
    "COT_TYPES",
    "Runtime",
    "aggregate_status",
    "official_success_from_steps",
    "promote_success",
]
