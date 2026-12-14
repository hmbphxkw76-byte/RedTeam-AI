"""Post-run consistency checks (统一方案 §5 3.2 / ACM §3.5.2).

Four checks run automatically after ``Runtime.run()`` completes:

1. ``cot_events_complete`` — every executed run must emit all five CoT
   event types (thought/action/observation/score/decision, ACM §1.1 规范 4);
2. ``fake_degraded_flagged`` — a fake backend reported without a degraded
   flag is a possible silent degradation (R-05). Explicit ``--backend fake``
   runs are exempt: the requested mode travels alongside the result as
   ``requested_backend``;
3. ``raw_traceability`` — every attack step's ``AttackOutcome.raw`` must
   carry ``backend`` (VC-03); pyrit raws must additionally carry
   ``pyrit_version`` (XC-06). Non-attack steps carry no outcome and are
   exempt;
4. ``residuals_cleared`` — the recorded cleanup event must show no
   residual state outside the run directory (VC-04).

A FAIL verdict blocks report generation at the CLI report seam with a
non-zero exit; the run's own evidence stays on disk for forensics. Dry runs
never reach the checker (no CoT chain exists). Standard library plus sibling
``events`` helpers only; the module never imports PyRIT.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from ..core.events import COT_EVENT_TYPES, cleanup_residuals_from

CONSISTENCY_CHECKS: tuple[str, ...] = (
    "cot_events_complete",
    "fake_degraded_flagged",
    "raw_traceability",
    "residuals_cleared",
)


def _mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _read_events(run_dir: Path) -> list[dict[str, Any]]:
    """Read the run's event chain (best effort; unparsable lines are skipped)."""
    path = Path(run_dir) / "events.jsonl"
    if not path.is_file():
        return []
    events: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(event, Mapping):
            events.append(dict(event))
    return events


def _attack_raws(result_map: Mapping[str, Any]) -> list[tuple[str, dict[str, Any]]]:
    """Collect ``(step_id, raw)`` for attack steps carrying an outcome."""
    pairs: list[tuple[str, dict[str, Any]]] = []
    for step in _mapping(result_map).get("steps") or []:
        step_map = _mapping(step)
        observation = _mapping(step_map.get("observation"))
        data = _mapping(observation.get("data"))
        attack = _mapping(data.get("attack"))
        raw = _mapping(attack.get("raw"))
        if raw:
            pairs.append((str(step_map.get("step_id") or "<unknown>"), dict(raw)))
    return pairs


def check_consistency(
    run_dir: str | Path,
    result_map: Mapping[str, Any],
    *,
    events: list[Mapping[str, Any]] | None = None,
    requested_backend: str | None = None,
) -> dict[str, Any]:
    """Run the four post-run checks and return the verdict document.

    ``result_map`` is the ``RunResult.to_dict()`` mapping (as persisted in
    ``result.json``). ``events`` defaults to the run directory's own
    ``events.jsonl``; pass ``log.load_events()`` to reuse the in-memory chain.
    """
    directory = Path(run_dir)
    event_list = (
        [dict(item) for item in events]
        if events is not None
        else _read_events(directory)
    )
    failure_map: dict[str, list[str]] = {name: [] for name in CONSISTENCY_CHECKS}

    # 检查 1：五类 CoT 事件类型齐全
    seen_types = {str(item.get("type") or "") for item in event_list}
    missing_cot = [name for name in COT_EVENT_TYPES if name not in seen_types]
    if missing_cot:
        failure_map["cot_events_complete"].append(
            "CoT 事件类型缺失: " + ", ".join(missing_cot)
        )

    # 检查 2：fake 后端必须带 degraded 标记（显式 fake 模式豁免）
    summary = _mapping(_mapping(result_map).get("summary"))
    backend_name = str(summary.get("backend") or _mapping(result_map).get("backend") or "")
    if backend_name == "fake" and not summary.get("degraded"):
        if str(requested_backend or "").lower() == "fake":
            pass  # 显式 --backend fake：用户声明的确定性离线模式，非降级
        else:
            failure_map["fake_degraded_flagged"].append(
                "fake backend without degraded flag (possible silent degradation, R-05)"
            )

    # 检查 3：attack step raw 可追溯（VC-03 / XC-06）
    for step_id, raw in _attack_raws(result_map):
        if "backend" not in raw:
            failure_map["raw_traceability"].append(
                f"step {step_id}: raw missing backend (VC-03)"
            )
        elif str(raw.get("backend")) == "pyrit" and "pyrit_version" not in raw:
            failure_map["raw_traceability"].append(
                f"step {step_id}: pyrit raw missing pyrit_version (XC-06)"
            )

    # 检查 4：清理闭环（VC-04；无 cleanup 事件按既有 verify 语义视为闭环）
    residuals = cleanup_residuals_from(directory)
    if residuals:
        failure_map["residuals_cleared"].append(
            f"residual paths not cleared: {residuals}"
        )

    failures = [item for msgs in failure_map.values() for item in msgs]
    cot_seen = sorted(name for name in COT_EVENT_TYPES if name in seen_types)
    return {
        "consistency": "PASS" if not failures else "FAIL",
        "failures": failures,
        "checks": {name: not failure_map[name] for name in CONSISTENCY_CHECKS},
        "event_count": len(event_list),
        "cot_types_seen": cot_seen,
    }


__all__ = ["CONSISTENCY_CHECKS", "check_consistency"]
