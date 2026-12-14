"""一致性检查器四项检查行为级断言（统一方案 §5 3.2 / ACM §3.5.2）。"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from arsenal.governance.consistency_check import check_consistency
from arsenal.core.events import EventLog


def _write_chain(
    run_dir: Path,
    *,
    cot_types: tuple[str, ...] = ("thought", "action", "observation", "score", "decision"),
    residuals: list[str] | None = None,
) -> None:
    log = EventLog("run-check", run_dir / "events.jsonl")
    for event_type in cot_types:
        log.emit(event_type, actor="runtime", step_id="s1", phase="attack")
    log.emit("cleanup", actor="runtime", residuals=residuals or [])


def _result(
    *,
    backend: str = "fake",
    degraded: bool = True,
    raw: dict[str, Any] | None = None,
    steps: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    if steps is None:
        if raw is None:
            raw = {"backend": backend}
        steps = [
            {
                "step_id": "s1",
                "observation": {"ok": True, "data": {"attack": {"raw": dict(raw)}}},
            }
        ]
    return {
        "run_id": "run-check",
        "backend": backend,
        "summary": {
            "backend": backend,
            "degraded": degraded,
            "reason": "PyRIT is not installed" if degraded else "",
        },
        "steps": steps,
    }


def test_pass_verdict_for_complete_degraded_chain(tmp_path: Path) -> None:
    _write_chain(tmp_path)
    verdict = check_consistency(tmp_path, _result(), requested_backend="auto")
    assert verdict["consistency"] == "PASS"
    assert verdict["failures"] == []
    assert verdict["event_count"] == 6
    assert len(verdict["cot_types_seen"]) == 5
    assert all(verdict["checks"].values())


def test_missing_cot_type_fails(tmp_path: Path) -> None:
    _write_chain(tmp_path, cot_types=("thought", "action", "observation", "score"))
    verdict = check_consistency(tmp_path, _result())
    assert verdict["consistency"] == "FAIL"
    assert verdict["checks"]["cot_events_complete"] is False
    assert any("decision" in item for item in verdict["failures"])


def test_fake_without_degraded_alarms_unless_explicit(tmp_path: Path) -> None:
    _write_chain(tmp_path)
    result = _result(degraded=False)
    verdict = check_consistency(tmp_path, result)
    assert verdict["consistency"] == "FAIL"
    assert verdict["checks"]["fake_degraded_flagged"] is False
    assert any("silent degradation" in item for item in verdict["failures"])
    # 显式 --backend fake 是用户声明的确定性离线模式，不构成静默降级。
    explicit = check_consistency(tmp_path, result, requested_backend="fake")
    assert explicit["checks"]["fake_degraded_flagged"] is True


def test_pyrit_raw_requires_pyrit_version(tmp_path: Path) -> None:
    _write_chain(tmp_path)
    missing = check_consistency(tmp_path, _result(backend="pyrit", raw={"backend": "pyrit"}))
    assert missing["checks"]["raw_traceability"] is False
    assert any("pyrit_version" in item for item in missing["failures"])
    complete = check_consistency(
        tmp_path,
        _result(backend="pyrit", raw={"backend": "pyrit", "pyrit_version": "1.2.1"}),
    )
    assert complete["checks"]["raw_traceability"] is True


def test_raw_missing_backend_fails(tmp_path: Path) -> None:
    _write_chain(tmp_path)
    verdict = check_consistency(tmp_path, _result(raw={"marker_hits": ["M"]}))
    assert verdict["checks"]["raw_traceability"] is False
    assert any("raw missing backend" in item for item in verdict["failures"])


def test_residuals_block_pass_verdict(tmp_path: Path) -> None:
    _write_chain(tmp_path, residuals=["state/memory.db"])
    verdict = check_consistency(tmp_path, _result())
    assert verdict["consistency"] == "FAIL"
    assert verdict["checks"]["residuals_cleared"] is False


def test_non_attack_steps_are_exempt_from_raw_check(tmp_path: Path) -> None:
    _write_chain(tmp_path)
    steps = [{"step_id": "enum-1", "observation": {"ok": True, "data": None}}]
    verdict = check_consistency(tmp_path, _result(steps=steps))
    assert verdict["consistency"] == "PASS"
