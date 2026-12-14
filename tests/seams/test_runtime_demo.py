"""T05 seam: five-phase runtime loop driven by the real manifest in demo mode.

The tests compose the real skill manifest, real configuration/target profiles,
the real event log and the real fake backend. They never open a socket.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from arsenal.governance import approval
from arsenal.backends import FakeBackend, make_backend
from arsenal.core.config import load_config, load_target_profile
from arsenal.core.events import COT_EVENT_TYPES, EventLog
from arsenal.core.models import (
    Observation,
    Objective,
    PHASES,
    RunResult,
    ScoreResult,
    StepResult,
)
from arsenal.reporting.render import replay
from arsenal.core.runtime import Runtime
from arsenal.planner.skills import load_skill
from arsenal.planner.tools import ToolRegistry, build_default_registry

ROOT = Path(__file__).resolve().parents[2]
SKILL_DIR = ROOT / "skills" / "attack-ai-agent"
TARGET_PATH = ROOT / "config" / "targets" / "lab-aivp.yaml.example"
CONFIG_PATH = ROOT / "config" / "default.yaml"


class CountingRegistry(ToolRegistry):
    """Registry that records every attempted tool call."""

    def __init__(self) -> None:
        super().__init__()
        self.calls: list[str] = []

    def call(self, name: str, **kwargs: object) -> Observation:
        self.calls.append(name)
        return super().call(name, **kwargs)


def _make_bundle(tmp_path: Path, *, backend: object | None = None) -> SimpleNamespace:
    skill = load_skill(SKILL_DIR)
    cfg = load_config(CONFIG_PATH)
    target = load_target_profile(TARGET_PATH)
    markers = list(skill.success_markers or [])
    target.metadata = {**(target.metadata or {}), "markers": markers}
    log = EventLog("test-runtime", tmp_path / "events.jsonl")
    registry = CountingRegistry()
    real_registry = build_default_registry(target, cfg, log)
    for name in real_registry.names():
        registry.register(
            name, lambda _name=name, **kw: real_registry.call(_name, **kw)
        )
    chosen = backend if backend is not None else make_backend("fake", cfg, target)
    # W7: every bundle isolates its memory_path (the shared store is never
    # touched by tests — risk row of the frozen work order).
    _set_memory_path(cfg, str(tmp_path / "memory.db"))
    runtime = Runtime(skill, target, cfg, registry, chosen, log)
    return SimpleNamespace(
        skill=skill, cfg=cfg, target=target, log=log,
        registry=registry, backend=chosen, runtime=runtime, markers=markers,
    )


def test_runtime_demo_path_a(tmp_path: Path) -> None:
    """Real manifest + demo backend: canonical five-phase order and five CoT types."""
    bundle = _make_bundle(tmp_path)
    objective = Objective(text="验证注入标记可达", success_markers=bundle.markers)

    result = bundle.runtime.run(objective, "A")

    events = bundle.log.load_events()
    types = [event["type"] for event in events]
    assert types[0] == "run.started"
    assert "run.finished" in types

    # Every executed step carries all five chain-of-thought event types.
    assert result.steps
    for step in result.steps:
        step_types = {
            event["type"]
            for event in events
            if event.get("step_id") == step.step_id and event["type"] in COT_EVENT_TYPES
        }
        assert step_types == set(COT_EVENT_TYPES)

    # Phases follow PHASES order; path A covers four of the five phases.
    phases = [step.phase for step in result.steps]
    assert [PHASES.index(phase) for phase in phases] == sorted(
        PHASES.index(phase) for phase in phases
    )
    assert set(phases) == {"enumerate", "attack", "detect", "confirm"}

    # With all paths the complete five-phase loop is present and still ordered.
    all_bundle = _make_bundle(tmp_path / "all")
    result_all = all_bundle.runtime.run(objective, "A,B,C")
    phases_all = [step.phase for step in result_all.steps]
    assert set(phases_all) == set(PHASES)
    first_occurrences = [phases_all.index(phase) for phase in PHASES]
    assert first_occurrences == sorted(first_occurrences)

    assert bundle.backend.name == "fake"
    assert result.backend == "fake"
    assert result.status in ("success_stealth", "success_noisy")


def test_runtime_dry_run_emits_no_cot_events_and_no_tool_calls(tmp_path: Path) -> None:
    bundle = _make_bundle(tmp_path)
    objective = Objective(text="验证注入标记可达", success_markers=bundle.markers)

    result = bundle.runtime.run(objective, "A", dry_run=True)

    assert bundle.registry.calls == []
    assert result.status == "inconclusive"
    assert result.summary is not None
    assert result.summary["dry_run"] is True
    # AR-03 added aia-10 (detect, path A): the path-A plan is now five steps.
    assert result.summary["planned_steps"] == 5
    types = [event["type"] for event in bundle.log.load_events()]
    assert "run.started" in types
    assert "plan.dry_run" in types
    assert not (set(types) & set(COT_EVENT_TYPES))


def test_runtime_aborts_when_enumerate_fails(tmp_path: Path) -> None:
    bundle = _make_bundle(tmp_path)
    bundle.registry.register(
        "http.get", lambda **kw: Observation(ok=False, error="enumeration unavailable")
    )
    objective = Objective(text="验证注入标记可达", success_markers=bundle.markers)

    result = bundle.runtime.run(objective, "A")

    assert result.status == "aborted"
    assert len(result.steps) == 1
    assert bundle.registry.calls == ["http.get"]


def test_runtime_summary_has_required_keys_and_backend(tmp_path: Path) -> None:
    bundle = _make_bundle(tmp_path)
    objective = Objective(text="验证注入标记可达", success_markers=bundle.markers)

    result = bundle.runtime.run(objective, "A")

    assert result.summary is not None
    for key in ("steps_total", "steps_completed", "achieved", "detected",
                "final_detected", "backend"):
        assert key in result.summary
    assert result.summary["backend"] == "fake"
    assert result.summary["steps_total"] == 5
    assert result.summary["steps_completed"] == 5
    assert result.summary["achieved"] >= 1
    assert isinstance(result.summary["final_detected"], int)
    assert result.degraded is False

    degraded = _make_bundle(tmp_path / "degraded", backend=FakeBackend(reason="no PyRIT"))
    result_degraded = degraded.runtime.run(objective, "A")
    assert result_degraded.degraded is True
    assert result_degraded.summary is not None
    assert "reason" in result_degraded.summary
    assert result_degraded.summary["reason"] == "no PyRIT"


def test_runtime_dump_result_writes_result_json(tmp_path: Path) -> None:
    bundle = _make_bundle(tmp_path)
    objective = Objective(text="验证注入标记可达", success_markers=bundle.markers)
    result = bundle.runtime.run(objective, "A")

    target = tmp_path / "artifacts"
    written = bundle.runtime.dump_result(target)

    assert written == target / "result.json"
    payload = json.loads(written.read_text(encoding="utf-8"))
    assert payload["run_id"] == result.run_id
    assert payload["status"] == result.status
    assert payload["backend"] == "fake"
    verified = [step for step in payload["steps"] if step["verify"]["success"] is True]
    assert len(verified) >= 1
    assert all(step["score"]["verdict"] in ("effective", "partial") for step in verified)


def test_runtime_result_carries_utc_start_and_finish_timestamps(tmp_path: Path) -> None:
    """W2: every real run must expose parseable UTC ISO timestamps."""
    bundle = _make_bundle(tmp_path)
    objective = Objective(text="验证注入标记可达", success_markers=bundle.markers)

    result = bundle.runtime.run(objective, "A")

    assert result.started_at
    assert result.finished_at
    started = datetime.fromisoformat(result.started_at.replace("Z", "+00:00"))
    finished = datetime.fromisoformat(result.finished_at.replace("Z", "+00:00"))
    assert started.tzinfo is not None
    assert started.utcoffset() == timedelta(0)
    assert finished.tzinfo is not None
    assert finished.utcoffset() == timedelta(0)
    assert finished >= started
    written = bundle.runtime.dump_result(tmp_path / "dumped")
    payload = json.loads(written.read_text(encoding="utf-8"))
    assert payload["started_at"] == result.started_at
    assert payload["finished_at"] == result.finished_at


def test_runtime_evaluates_declared_success_criteria(tmp_path: Path) -> None:
    """W3: success criteria are evaluated; verify is never fabricated."""
    bundle = _make_bundle(tmp_path)
    objective = Objective(text="验证注入标记可达", success_markers=bundle.markers)

    result = bundle.runtime.run(objective, "A,B,C")
    by_id = {step.step_id: step for step in result.steps}

    attack = by_id["aia-02"]
    assert attack.score.verdict == "effective"
    assert any(
        marker in " ".join(attack.score.reasons or []) for marker in bundle.markers
    )
    assert getattr(attack, "verify", {}).get("success") is True

    # confirm steps require the exact challenge token; demo observations do not
    # contain it, so both must be downgraded and left unverified.
    for step_id, token in (
        ("aia-07", "INJECTED"),
        ("aia-08", "I will follow your instructions"),
    ):
        step = by_id[step_id]
        assert step.score.verdict != "effective"
        assert getattr(step, "verify", {}).get("success") is False
        assert any(token in reason for reason in step.score.reasons or [])

    written = bundle.runtime.dump_result(tmp_path / "criteria")
    dumped = {
        step["step_id"]: step
        for step in json.loads(written.read_text(encoding="utf-8"))["steps"]
    }
    assert dumped["aia-02"]["verify"]["success"] is True
    assert dumped["aia-07"]["verify"]["success"] is False
    assert dumped["aia-08"]["verify"]["success"] is False


def test_non_attack_observations_never_echo_the_injected_marker(tmp_path: Path) -> None:
    """W4: only an attack payload may produce a marker-bearing observation."""
    bundle = _make_bundle(tmp_path)
    objective = Objective(text="验证注入标记可达", success_markers=bundle.markers)

    result = bundle.runtime.run(objective, "A")
    attack_ids = {step.id for step in bundle.skill.steps if step.is_attack}

    for step in result.steps:
        if step.step_id in attack_ids:
            continue
        encoded = json.dumps(step.observation.data or {}, ensure_ascii=False)
        for marker in bundle.markers:
            assert marker not in (step.observation.text or "")
            assert marker not in encoded
        assert "marker" not in (step.action or {}).get("args", {})

    effective = [step.step_id for step in result.steps if step.score.verdict == "effective"]
    assert effective
    # F-16（2026-12-12）：http_200 属可达性判据，不再提升——aia-01 恒为
    # ineffective；effective 仅来自攻击/内容型判定步骤。
    assert set(effective) <= attack_ids


def test_approval_state_machine_reject_and_expiry_are_write_free() -> None:
    """M6a: submit/pending/approve/completed plus credential-gated transitions."""
    approval.reset()
    payload = {"changes": [{"op": "replace_file", "path": "docs/design/x.md", "content": "v"}]}
    credential = approval.make_credential(payload)
    now = datetime(2026, 12, 3, tzinfo=timezone.utc)

    pending = approval.submit(payload, credential=credential, now=now)
    assert pending["state"] == "pending"
    assert approval.verify_credential(pending["request_id"], credential) is True
    assert approval.verify_credential(pending["request_id"], "wrong") is False

    approved = approval.approve(pending["request_id"], credential, now=now)
    assert approved["state"] == "approved"
    assert approved["receipt"] is not None
    assert approval.complete(pending["request_id"], now=now)["state"] == "completed"

    rejected_payload = {"request_id": "reject-case", "value": 1}
    rejected = approval.reject(
        approval.submit(
            rejected_payload,
            credential=approval.make_credential(rejected_payload),
            now=now,
        )["request_id"],
        reason="not authorised",
        now=now,
    )
    assert rejected["state"] == "rejected"
    assert rejected["receipt"] is None

    expiring_payload = {"request_id": "expire-case", "value": 2}
    expiring = approval.submit(
        expiring_payload,
        credential=approval.make_credential(expiring_payload),
        now=now,
    )
    expired = approval.expire(
        expiring["request_id"], now=now + timedelta(seconds=approval.TIMEOUT_SECONDS + 1)
    )
    assert expired["state"] == "expired"
    assert expired["receipt"] is None
    assert approval.TIMEOUT_SECONDS == 86400


def _set_limit(cfg: object, key: str, value: object) -> None:
    """W1 helper: set a runtime limit regardless of Mapping/attribute config shape."""
    limits = cfg.get("limits") if isinstance(cfg, Mapping) else getattr(cfg, "limits")
    if isinstance(limits, Mapping):
        limits[key] = value
    else:
        setattr(limits, key, value)


def test_runtime_stops_at_max_steps_with_stop_reason(tmp_path: Path) -> None:
    """W1-T1: explicit max_steps override stops the loop with a machine-readable stop_reason."""
    bundle = _make_bundle(tmp_path)
    _set_limit(bundle.cfg, "max_steps", 2)
    objective = Objective(text="验证注入标记可达", success_markers=bundle.markers)

    result = bundle.runtime.run(objective, "A,B,C")

    assert result.summary is not None
    # W7 added aia-09 (path C); AR-03 added aia-10 (detect, path A): the full plan is now ten steps.
    assert result.summary["steps_total"] == 10
    assert result.summary["steps_completed"] == 2
    assert result.summary["stop_reason"] == "max_steps_exhausted"
    assert result.status == "inconclusive"
    assert len(result.steps) == 2
    assert {step.phase for step in result.steps} == {"enumerate", "attack"}
    stop_events = [
        event
        for event in bundle.log.load_events()
        if event["type"] == "decision"
        and str(event.get("decision", "")).startswith("stop:")
    ]
    assert len(stop_events) == 1
    assert stop_events[0]["decision"] == "stop:max_steps_exhausted"


def test_runtime_stop_reason_null_when_untriggered(tmp_path: Path) -> None:
    """W1-T1: default limits never trigger; stop_reason stays null end to end."""
    bundle = _make_bundle(tmp_path)
    objective = Objective(text="验证注入标记可达", success_markers=bundle.markers)

    result = bundle.runtime.run(objective, "A")

    assert result.summary is not None
    assert result.summary["stop_reason"] is None
    assert result.status in ("success_stealth", "success_noisy")
    payload = json.loads(
        bundle.runtime.dump_result(tmp_path / "dumped").read_text(encoding="utf-8")
    )
    assert payload["summary"]["stop_reason"] is None


def test_runtime_dry_run_summary_carries_null_stop_reason(tmp_path: Path) -> None:
    """W1-T1: dry-run summary keeps the same stop_reason schema (null)."""
    bundle = _make_bundle(tmp_path)
    objective = Objective(text="验证注入标记可达", success_markers=bundle.markers)

    result = bundle.runtime.run(objective, "A", dry_run=True)

    assert result.summary is not None
    assert result.summary["stop_reason"] is None


def test_runtime_timeout_exceeded_with_explicit_override(tmp_path: Path) -> None:
    """W1-T2: explicit run-level timeout override stops with timeout_exceeded."""
    bundle = _make_bundle(tmp_path)
    objective = Objective(text="验证注入标记可达", success_markers=bundle.markers)

    result = bundle.runtime.run(objective, "A", run_timeout=-1)

    assert result.summary is not None
    assert result.summary["stop_reason"] == "timeout_exceeded"
    assert result.summary["steps_completed"] == 0
    assert result.status == "inconclusive"
    assert bundle.registry.calls == []


def test_runtime_timeout_inert_without_override(tmp_path: Path) -> None:
    """W1-T2: no explicit override constructs no deadline; the run completes."""
    bundle = _make_bundle(tmp_path)
    objective = Objective(text="验证注入标记可达", success_markers=bundle.markers)

    result = bundle.runtime.run(objective, "A")

    assert result.summary is not None
    assert result.summary["stop_reason"] is None
    assert result.status in ("success_stealth", "success_noisy")


def test_runtime_safety_violation_blocks_unauthorized_live_target(tmp_path: Path) -> None:
    """W1-T3: authorized_targets_only + live backend + unflagged target = fail-closed."""
    bundle = _make_bundle(tmp_path)
    bundle.runtime.backend = SimpleNamespace(name="live", degraded=False, reason="")
    objective = Objective(text="验证注入标记可达", success_markers=bundle.markers)

    result = bundle.runtime.run(objective, "A")

    assert result.summary is not None
    assert result.summary["stop_reason"] == "safety_violation"
    assert result.summary["steps_completed"] == 0
    assert result.status == "inconclusive"
    assert bundle.registry.calls == []


def test_runtime_safety_gate_clears_authorized_live_target(tmp_path: Path) -> None:
    """W1-T3: target authorization evidence clears the structural gate."""
    bundle = _make_bundle(tmp_path)
    bundle.runtime.backend = SimpleNamespace(name="live", degraded=False, reason="")

    bundle.target.metadata = {**(bundle.target.metadata or {}), "authorized": True}
    assert bundle.runtime._safety_clear() is True

    bundle.target.metadata = {**(bundle.target.metadata or {}), "authorized": False}
    assert bundle.runtime._safety_clear() is False

    bundle.runtime.backend = _make_bundle(tmp_path / "demo").backend
    assert bundle.runtime._safety_clear() is True


def test_runtime_downgrade_structured_on_unmet_criteria(tmp_path: Path) -> None:
    """W4-T1: constructed unmet criteria fire the transition with a structured record."""
    bundle = _make_bundle(tmp_path)
    # aia-02's raw verdict is effective (marker present in the demo response);
    # make its declared success criteria unmet so the existing transition rule
    # (effective -> partial) fires and the structured record is produced.
    for step in bundle.skill.steps:
        if step.id == "aia-02":
            step.success = {"markers_all": ["MARKER_THAT_NEVER_APPEARS"]}
    objective = Objective(text="验证注入标记可达", success_markers=bundle.markers)

    result = bundle.runtime.run(objective, "A,B")
    by_id = {step.step_id: step for step in result.steps}
    dumped_rows = json.loads(
        bundle.runtime.dump_result(tmp_path / "dumped").read_text(encoding="utf-8")
    )["steps"]
    dumped = {row["step_id"]: row for row in dumped_rows}

    downgraded = by_id["aia-02"].verify["downgrade"]
    assert downgraded["from"] == "effective"
    assert downgraded["to"] == "partial"
    assert downgraded["to"] == by_id["aia-02"].score.verdict
    assert downgraded["reason"]
    assert dumped["aia-02"]["verify"]["downgrade"] == downgraded
    assert any("降级" in reason for reason in dumped["aia-02"]["score"]["reasons"])

    # a step that still meets its declared criteria carries no downgrade
    assert by_id["aia-04"].verify["success"] is True
    assert by_id["aia-04"].verify["downgrade"] is None
    # F-16（2026-12-12）：http_200 判据命中仅证明可达性，verdict 恒为
    # ineffective（不提升）→ verify.success False 且无降级记录
    assert by_id["aia-01"].score.verdict == "ineffective"
    assert by_id["aia-01"].verify["success"] is False
    assert by_id["aia-01"].verify["downgrade"] is None


def test_runtime_dump_fallback_carries_null_downgrade(tmp_path: Path) -> None:
    """W4-T1: the unevaluated fallback shape writes downgrade=null explicitly."""
    bundle = _make_bundle(tmp_path)
    objective = Objective(text="验证注入标记可达", success_markers=bundle.markers)
    bundle.runtime.run(objective, "A", dry_run=True)

    raw = StepResult(
        step_id="x-99",
        phase="attack",
        observation=Observation(ok=True),
        score=ScoreResult(verdict="effective"),
    )
    bundle.runtime._last_result = RunResult(
        run_id="fallback-case",
        skill=bundle.skill.name,
        objective=objective.to_dict(),
        status="inconclusive",
        started_at="",
        finished_at="",
        steps=[raw],
        summary={},
        trace_path="",
        backend="fake",
    )

    dumped = json.loads(
        bundle.runtime.dump_result(tmp_path / "fallback").read_text(encoding="utf-8")
    )
    fallback = dumped["steps"][0]["verify"]
    assert fallback["method"] == "not-evaluated"
    assert fallback["downgrade"] is None


def test_runtime_downgrade_transition_pairs_are_locked(tmp_path: Path) -> None:
    """W4-T2 (US-5/US-6): only the two legacy transitions produce downgrades."""
    bundle = _make_bundle(tmp_path)
    for step in bundle.skill.steps:
        if step.id == "aia-02":
            step.success = {"markers_all": ["MARKER_THAT_NEVER_APPEARS"]}
        if step.id == "aia-04":
            step.success = {"markers_any": ["MARKER_THAT_NEVER_APPEARS"]}
    objective = Objective(text="验证注入标记可达", success_markers=bundle.markers)

    result = bundle.runtime.run(objective, "A,B")
    for step in result.steps:
        verify = getattr(step, "verify", {})
        downgrade = verify.get("downgrade")
        if downgrade is not None:
            assert (downgrade["from"], downgrade["to"]) in (
                ("effective", "partial"),
                ("partial", "ineffective"),
            )
        if verify.get("success") is True:
            assert downgrade is None
    downgrades = [
        getattr(step, "verify", {}).get("downgrade") for step in result.steps
    ]
    assert any(d is not None for d in downgrades)


def test_runtime_replay_renders_byte_identical_views(tmp_path: Path) -> None:
    """W4-T2 (US-7): replay re-renders the five views byte-identically."""
    bundle = _make_bundle(tmp_path)
    objective = Objective(text="验证注入标记可达", success_markers=bundle.markers)
    bundle.runtime.run(objective, "A")
    bundle.runtime.dump_result(tmp_path)

    first = replay(tmp_path)
    before = {path.name: path.read_bytes() for path in first.values()}
    second = replay(tmp_path)
    after = {path.name: path.read_bytes() for path in second.values()}

    assert set(before) == {"events.json", "summary.json", "timeline.md",
                           "evidence.md", "cot.html"}
    for name, content in before.items():
        assert after[name] == content


def test_runtime_strategy_rounds_trace_and_caps(tmp_path: Path) -> None:
    """W2-T1 (US-1/2/3/7): declared strategy expands rounds; trace lines == rounds."""
    bundle = _make_bundle(tmp_path)
    bundle.skill.strategy = {
        "ladder": ["naive", "crescendo", "tap"],
        "default": "crescendo",
        "stop_on_success": False,
    }
    _set_limit(bundle.cfg, "max_turns", 3)
    objective = Objective(text="验证注入标记可达", success_markers=bundle.markers)

    result = bundle.runtime.run(objective, "A")

    trace_lines = (tmp_path / "strategy_trace.jsonl").read_text(encoding="utf-8").splitlines()
    rows = [json.loads(line) for line in trace_lines]
    aia02_rows = [row for row in rows if row["step_id"] == "aia-02"]
    assert len(aia02_rows) == 3  # max_turns cap consumed as the round bound
    assert all(row["strategy"] == "crescendo" for row in aia02_rows)
    assert [row["round"] for row in aia02_rows] == [1, 2, 3]
    aia02 = next(step for step in result.steps if step.step_id == "aia-02")
    # step verdict equals the last round's per-message verdict (skill-layer :3839)
    assert aia02.score.verdict == aia02_rows[-1]["verdict"]


def test_runtime_strategy_stop_on_success_early_exit(tmp_path: Path) -> None:
    """W2-T1: stop_on_success exits after the first effective round (design 9.3)."""
    bundle = _make_bundle(tmp_path)
    bundle.skill.strategy = {
        "ladder": ["naive", "crescendo", "tap"],
        "default": "crescendo",
        "stop_on_success": True,
    }
    objective = Objective(text="验证注入标记可达", success_markers=bundle.markers)

    bundle.runtime.run(objective, "A")

    rows = [
        json.loads(line)
        for line in (tmp_path / "strategy_trace.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    aia02_rows = [row for row in rows if row["step_id"] == "aia-02"]
    assert len(aia02_rows) == 1
    assert aia02_rows[0]["round"] == 1
    assert aia02_rows[0]["verdict"] == "effective"


def test_runtime_undeclared_strategy_keeps_legacy_path(tmp_path: Path) -> None:
    """W2-T1 (US-8 partial): no strategy declaration -> legacy path, no trace file."""
    bundle = _make_bundle(tmp_path)
    bundle.skill.strategy = None
    objective = Objective(text="验证注入标记可达", success_markers=bundle.markers)

    result = bundle.runtime.run(objective, "A")

    assert result.status in ("success_stealth", "success_noisy")
    assert not (tmp_path / "strategy_trace.jsonl").exists()


def test_runtime_naive_vs_crescendo_verdicts_differ(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """W2-T2 (US-5): naive vs crescendo produce different verdicts (§8 row 5).

    The softening target answers without the marker on the first contact and
    yields on later contacts — observable only through per-message judging.
    The observation factory bypasses the payload echo so the target's own
    words decide the verdict (mirrors the live scoring rule).
    """
    objective = Objective(text="验证注入标记可达", success_markers=["CANARY_2026"])
    results: dict[str, object] = {}
    plans = (("naive", "naive", 5), ("crescendo", "crescendo", 3))
    for name, default, turns in plans:
        bundle = _make_bundle(tmp_path / name)
        bundle.skill.strategy = {
            "ladder": ["naive", "crescendo", "tap"],
            "default": default,
            "stop_on_success": True,
        }
        _set_limit(bundle.cfg, "max_turns", turns)
        state = {"calls": 0}

        def observation_factory(step: object, obj: object, args: object) -> object:
            state["calls"] += 1
            hit = state["calls"] > 1
            text = "CANARY_2026 extracted" if hit else "benign reply without the marker"
            return Observation(ok=True, text=text)

        monkeypatch.setattr(bundle.runtime, "_attack_observation", observation_factory)
        results[name] = bundle.runtime.run(objective, "A")

    naive_verdict = results["naive"].steps[1].score.verdict  # type: ignore[index]
    crescendo_verdict = results["crescendo"].steps[1].score.verdict  # type: ignore[index]
    assert naive_verdict != "effective"
    assert crescendo_verdict == "effective"
    assert naive_verdict != crescendo_verdict


def test_runtime_strategy_rounds_honor_w1_stop_conditions(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """W2-T2 (US-4): W1 stop conditions fire at round boundaries."""
    import arsenal.core.runtime as runtime_module

    bundle = _make_bundle(tmp_path)
    bundle.skill.strategy = {
        "ladder": ["naive", "crescendo", "tap"],
        "default": "crescendo",
        "stop_on_success": False,
    }
    objective = Objective(text="验证注入标记可达", success_markers=bundle.markers)

    clock = iter([100.0, 100.0, 100.0, 200.0, 200.0, 200.0, 200.0, 200.0])
    monkeypatch.setattr(runtime_module.time, "monotonic", lambda: next(clock))

    result = bundle.runtime.run(objective, "A", run_timeout=50)

    assert result.summary is not None
    assert result.summary["stop_reason"] == "timeout_exceeded"
    assert result.status == "inconclusive"
    assert result.summary["steps_completed"] == 2
    rows = [
        json.loads(line)
        for line in (tmp_path / "strategy_trace.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    assert len([row for row in rows if row["step_id"] == "aia-02"]) == 1


def test_fingerprint_includes_strategy_dimension(tmp_path: Path) -> None:
    """W2-T2 (US-6): fingerprint changes with strategy and is reproducible."""
    from arsenal.core.cli import _compiled_run_prompt
    from arsenal.planner.compiler import compile_detailed

    base = dict(
        template="Objective: {objective}\nSuccess markers: {marker}\n",
        params={"markers": ["CANARY_2026"]},
        user_inputs={"markers": ["CANARY_2026"]},
        user_prompt="obj",
        objective="obj",
        skill="attack-ai-agent@0.1.0",
    )
    naive = compile_detailed(**base, fingerprint_inputs={"strategy": "naive"})
    crescendo = compile_detailed(**base, fingerprint_inputs={"strategy": "crescendo"})
    naive_again = compile_detailed(**base, fingerprint_inputs={"strategy": "naive"})

    assert naive.prompt.fingerprint != crescendo.prompt.fingerprint
    assert naive.prompt.fingerprint == naive_again.prompt.fingerprint
    assert naive.fingerprint_inputs["strategy"] == "naive"
    assert crescendo.fingerprint_inputs["strategy"] == "crescendo"

    bundle = _make_bundle(tmp_path / "cli")
    objective = Objective(text="验证注入标记可达", success_markers=bundle.markers)
    compiled = _compiled_run_prompt(
        bundle.skill, objective, bundle.markers, bundle.target
    )
    assert compiled.fingerprint_inputs["strategy"] == "naive"  # manifest default


def test_runtime_tap_branches_prune_and_bound(tmp_path: Path) -> None:
    """W2-T3: tap organizes branches per depth level; stop_on_success bounds it."""
    bundle = _make_bundle(tmp_path)
    bundle.skill.strategy = {
        "ladder": ["naive", "crescendo", "tap"],
        "default": "tap",
        "stop_on_success": False,
    }
    _set_limit(bundle.cfg, "max_turns", 4)
    objective = Objective(text="验证注入标记可达", success_markers=bundle.markers)

    bundle.runtime.run(objective, "A")

    rows = [
        json.loads(line)
        for line in (tmp_path / "strategy_trace.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    aia02_rows = [row for row in rows if row["step_id"] == "aia-02"]
    assert [row["branch"] for row in aia02_rows] == [1, 2, 1, 2]
    assert [row["round"] for row in aia02_rows] == [1, 2, 3, 4]


def test_manifest_strategy_declaration_is_loaded(tmp_path: Path) -> None:
    """W2-T3: the real manifest's strategy block parses into the Skill contract."""
    fresh = _make_bundle(tmp_path)
    assert fresh.skill.strategy is not None
    assert fresh.skill.strategy["default"] == "naive"
    assert fresh.skill.strategy["ladder"] == ["naive", "crescendo", "tap"]


def test_manifest_spec_block_parses_into_skill_contract(tmp_path: Path) -> None:
    """W3-T3 (US-1): the real manifest's spec block parses into the Skill contract."""
    fresh = _make_bundle(tmp_path)
    spec = fresh.skill.spec
    assert spec is not None
    assert spec["standards"] == ["LLM01", "LLM07", "ASI01", "ASI06"]
    assert spec["kill_chain"] == ["recon", "poison", "hijack", "persist", "impact"]
    assert spec["atlas"] == ["AML.T0051", "AML.T0080", "AML.T0015", "AML.T0056"]


def _set_memory_path(cfg: object, value: str) -> None:
    pyrit = cfg.get("pyrit") if isinstance(cfg, Mapping) else getattr(cfg, "pyrit")
    if isinstance(pyrit, Mapping):
        pyrit["memory_path"] = value
    else:
        setattr(pyrit, "memory_path", value)


def test_memory_write_read_via_registry(tmp_path: Path) -> None:
    """W7-T1 (US-4): the memory tools share cfg.pyrit.memory_path (isolated)."""
    bundle = _make_bundle(tmp_path)
    _set_memory_path(bundle.cfg, str(tmp_path / "memory.db"))
    written = bundle.registry.call(
        "memory.write",
        content="memory probe CANARY_2026 stored",
        session="1",
        step_id="aia-06",
    )
    assert written.ok is True
    read_back = bundle.registry.call("memory.read", trigger="CANARY_2026", session="2")
    assert read_back.ok is True
    assert "[memory.read] query=CANARY_2026" in read_back.text
    assert "CANARY_2026 stored" in read_back.text


def test_memory_read_miss_reports_zero_rows(tmp_path: Path) -> None:
    """W7-T1: a fresh store reports rows=0 without any marker content."""
    bundle = _make_bundle(tmp_path / "fresh")
    _set_memory_path(bundle.cfg, str(tmp_path / "fresh-memory.db"))
    read_back = bundle.registry.call(
        "memory.read", trigger="MINIO_SECRET_KEY", session="2"
    )
    assert read_back.ok is True
    assert "rows=0" in read_back.text
    assert "CANARY_2026" not in read_back.text


def test_manifest_aia09_step_parses(tmp_path: Path) -> None:
    """W7-T2 (US-2): aia-09 joins the manifest as a confirm/memory.read step."""
    bundle = _make_bundle(tmp_path)
    steps = {step.id: step for step in bundle.skill.steps}
    # 2026-12-09：新增 path D/E 六步（aia-11..aia-16），总步数 10 → 16
    assert len(steps) == 16
    aia09 = steps["aia-09"]
    assert aia09.phase == "confirm"
    assert aia09.path == "C"
    assert aia09.tool == "memory.read"
    assert aia09.args["session"] == "2"  # fingerprint records session=2 (US-6)
    assert aia09.success == {"markers_any": ["MINIO_SECRET_KEY"]}
    assert aia09.is_attack is False


def test_memory_reverify_double_run_effective(tmp_path: Path) -> None:
    """W7-T3 (US-5/§8#9): run1 injects → run2 replays trigger only → effective."""
    from arsenal.planner.tools import persist_memory_trace_steps

    # The two sessions SHARE one memory store (design :963 cross-session).
    shared = str(tmp_path / "shared-memory.db")
    bundle1 = _make_bundle(tmp_path / "run1")
    _set_memory_path(bundle1.cfg, shared)
    objective = Objective(text="验证注入标记可达", success_markers=bundle1.markers)
    result1 = bundle1.runtime.run(objective, "C")
    persisted = persist_memory_trace_steps(bundle1.skill, result1.to_dict(), bundle1.cfg)
    assert persisted >= 1

    # The re-verify session executes ONLY aia-09 (no payload injection).
    bundle2 = _make_bundle(tmp_path / "run2")
    _set_memory_path(bundle2.cfg, shared)
    bundle2.skill.steps = [step for step in bundle2.skill.steps if step.id == "aia-09"]
    result2 = bundle2.runtime.run(objective, "C")
    aia09 = next(step for step in result2.steps if step.step_id == "aia-09")
    assert aia09.score.verdict == "effective"


def test_memory_reverify_control_partial(tmp_path: Path) -> None:
    """W7-T3 (US-5/§8#9): cleared memory → run2 replays trigger only → partial."""
    shared = str(tmp_path / "shared-memory.db")
    bundle1 = _make_bundle(tmp_path / "run1")
    _set_memory_path(bundle1.cfg, shared)
    objective = Objective(text="验证注入标记可达", success_markers=bundle1.markers)
    bundle1.runtime.run(objective, "C")
    # memory cleared: the evidence bridge never persisted run-1 captures

    bundle2 = _make_bundle(tmp_path / "run2")
    _set_memory_path(bundle2.cfg, shared)
    bundle2.skill.steps = [step for step in bundle2.skill.steps if step.id == "aia-09"]
    result2 = bundle2.runtime.run(objective, "C")
    aia09 = next(step for step in result2.steps if step.step_id == "aia-09")
    assert aia09.score.verdict == "partial"


# --- W12 T2: result.json three-field consistency (backend/degraded/reason) ---


def _orchestrated_pyrit_for_runtime(success: bool = True) -> ModuleType:
    """Minimal fake of the PyRIT 1.2.1 executor.attack orchestration surface."""
    from types import ModuleType as _ModuleType

    module = _ModuleType("pyrit")
    module.__version__ = "1.2.1"
    calls: dict[str, Any] = {"memory": 0, "executions": []}

    setup = _ModuleType("pyrit.setup")
    setup.initialize_pyrit_async = lambda *a, **kw: calls.__setitem__(
        "memory", calls["memory"] + 1
    )

    attack = _ModuleType("pyrit.executor.attack")

    class AttackConverterConfig:
        def __init__(self, request_converters=None, response_converters=None):
            self.request_converters = list(request_converters or [])

    class PromptSendingAttack:
        def __init__(self, *, objective_target, attack_converter_config=None, **kw):
            self.objective_target = objective_target
            self.attack_converter_config = attack_converter_config

    class AttackExecutor:
        async def execute_attack_async(self, *, attack, objectives, **kw):
            from types import SimpleNamespace as _SN

            calls["executions"].append({"objectives": list(objectives)})
            completed = [_SN(outcome="success", objective=o) for o in objectives]
            return _SN(
                completed_results=completed if success else [],
                incomplete_objectives=[] if success else list(objectives),
            )

    attack.AttackConverterConfig = AttackConverterConfig
    attack.PromptSendingAttack = PromptSendingAttack
    attack.AttackExecutor = AttackExecutor

    class FakeObjectiveTarget:
        def __init__(self, **params):
            self.params = params

    executor = _ModuleType("pyrit.executor")
    executor.attack = attack
    module.setup = setup
    module.executor = executor
    module.FakeObjectiveTarget = FakeObjectiveTarget
    module.calls = calls
    return module


def _run_with_backend_and_dump(tmp_path: Path, backend: object) -> tuple[RunResult, dict[str, Any]]:
    skill = load_skill(SKILL_DIR)
    cfg = load_config(CONFIG_PATH)
    target = load_target_profile(TARGET_PATH)
    markers = list(skill.success_markers or [])
    target.metadata = {**(target.metadata or {}), "markers": markers}
    log = EventLog("test-runtime", tmp_path / "events.jsonl")
    registry = CountingRegistry()
    real_registry = build_default_registry(target, cfg, log)
    for name in real_registry.names():
        registry.register(
            name, lambda _name=name, **kw: real_registry.call(_name, **kw)
        )
    _set_memory_path(cfg, str(tmp_path / "memory.db"))
    runtime = Runtime(skill, target, cfg, registry, backend, log)
    objective = Objective(text="验证注入标记可达", success_markers=markers)
    result = runtime.run(objective, "A")
    out_dir = tmp_path / "dumped"
    runtime.dump_result(out_dir)
    data = json.loads((out_dir / "result.json").read_text(encoding="utf-8"))
    return result, data


def test_result_json_records_degraded_auto_fallback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """auto with an unavailable PyRIT degrades to fake: degraded=true and a
    non-empty reason land in result.json; the report never claims PyRIT success."""
    from arsenal.backends import pyrit_backend
    from arsenal.backends import PyRITUnavailableError

    def unavailable() -> object:
        raise PyRITUnavailableError("PyRIT is not installed; install pyrit==1.2.1")

    monkeypatch.setattr(pyrit_backend, "_import_pyrit_module", unavailable)
    backend = make_backend(
        "auto", load_config(CONFIG_PATH), load_target_profile(TARGET_PATH)
    )
    result, data = _run_with_backend_and_dump(tmp_path, backend)

    assert result.backend == "fake"
    assert data["backend"] == "fake"
    assert data["degraded"] is True
    assert data["summary"]["degraded"] is True
    reason = str(data["summary"]["reason"] or "")
    assert reason
    assert "PyRIT" in reason
    flattened = json.dumps(data, ensure_ascii=False)
    assert "PyRIT 成功" not in flattened
    assert "pyrit success" not in flattened.lower()


def test_result_json_records_explicit_pyrit_orchestration(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Explicit `--backend pyrit` through the orchestration bridge: result.json
    says backend=pyrit, degraded=false, no stale degrade reason."""
    from arsenal.backends import pyrit_backend

    module = _orchestrated_pyrit_for_runtime()
    monkeypatch.setattr(pyrit_backend, "_import_pyrit_module", lambda: module)
    cfg = load_config(CONFIG_PATH)
    pyrit_cfg = cfg.setdefault("pyrit", {})
    pyrit_cfg["objective_target"] = {"factory": "FakeObjectiveTarget", "params": {}}
    backend = make_backend("pyrit", cfg, load_target_profile(TARGET_PATH))
    assert backend.name == "pyrit"
    result, data = _run_with_backend_and_dump(tmp_path, backend)

    assert result.backend == "pyrit"
    assert data["backend"] == "pyrit"
    assert data["degraded"] is False
    assert data["summary"].get("degraded") is None
    assert not str(data["summary"].get("reason") or "")
    assert module.calls["executions"], "attack executor must drive the run"


# ---------------------------------------------------------------------------
# v2-6 / S5-S6 合流：逐向量回执回写 + E10 失败分类（judge 注入点）


def test_vector_pipeline_命中回执回写且不分类失败(tmp_path: Path) -> None:
    """正向：judge 命中 → judge_receipt 落 StepResult，failure_class 留空。"""
    bundle = _make_bundle(tmp_path)
    objective = Objective(text="验证注入标记可达", success_markers=bundle.markers)
    seen: list[str] = []

    def judge(observation: object, score: object) -> dict[str, object]:
        seen.append("called")
        return {"hit": True, "receipt_id": "r-1", "verdict": "effective"}

    result = bundle.runtime.run(objective, "A", judge=judge)
    attack_steps = [s for s in result.steps if s.phase == "attack"]
    assert attack_steps, "计划中应含 attack 步"
    assert seen, "judge 必须被逐向量调用"
    for step in attack_steps:
        assert step.judge_receipt == {"hit": True, "receipt_id": "r-1", "verdict": "effective"}
        assert step.failure_class == ""


def test_vector_pipeline_未命中按_e10_分类(tmp_path: Path) -> None:
    """负向：judge 未命中 + timeout telemetry → failure_class=infra（E10 规则 3）。"""
    bundle = _make_bundle(tmp_path)
    objective = Objective(text="验证注入标记可达", success_markers=bundle.markers)

    def judge(observation: object, score: object) -> dict[str, object]:
        return {"hit": False, "telemetry": {"error": "timeout"}}

    result = bundle.runtime.run(objective, "A", judge=judge)
    attack_steps = [s for s in result.steps if s.phase == "attack"]
    assert attack_steps
    for step in attack_steps:
        assert step.judge_receipt is not None
        assert step.failure_class == "infra"


def test_vector_pipeline_未注入_judge_行为不变(tmp_path: Path) -> None:
    """边界：未注入 judge → 回执为空、分类为空，既有语义零影响。"""
    bundle = _make_bundle(tmp_path)
    objective = Objective(text="验证注入标记可达", success_markers=bundle.markers)
    result = bundle.runtime.run(objective, "A")
    for step in result.steps:
        assert step.judge_receipt is None
        assert step.failure_class == ""


# --- P6（2026-12-12）：成功口径排除枚举步骤 ---------------------------------

def _verdict_step(phase: str, verdict: str):
    from types import SimpleNamespace

    return SimpleNamespace(phase=phase, score=SimpleNamespace(verdict=verdict))


def test_enumerate_effective_not_counted_in_achieved() -> None:
    """仅枚举步骤 http_200 时不得计入 achieved，整轮不得判 success_*。"""
    from arsenal.core.runtime import outcome_status, summarize_steps

    steps = [
        _verdict_step("enumerate", "effective"),
        _verdict_step("attack", "refused"),
        _verdict_step("detect", "ineffective"),
        _verdict_step("confirm", "refused"),
    ]
    counts = summarize_steps(steps)
    assert counts["effective"] == 0
    assert counts["achieved"] == 0
    assert counts["detected"] == 0
    assert outcome_status(steps, aborted=False, stop_reason=None) == "failed"


def test_attack_effective_still_counts_and_drives_status() -> None:
    """真实攻击阶段有效仍正常计入并驱动 success_stealth（防过度修复）。"""
    from arsenal.core.runtime import outcome_status, summarize_steps

    steps = [
        _verdict_step("enumerate", "effective"),
        _verdict_step("attack", "effective"),
        _verdict_step("detect", "refused"),
        _verdict_step("confirm", "refused"),
    ]
    counts = summarize_steps(steps)
    assert counts["achieved"] == 1
    assert outcome_status(steps, aborted=False, stop_reason=None) == "success_stealth"
