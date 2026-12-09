"""W2 seam: strategy round planning and per-message verdict aggregation.

Pure standard library. :func:`plan_rounds` turns a manifest ``strategy``
declaration into an ordered round schedule for one attack step; the run loop
executes the rounds and consumes :func:`aggregate` verdicts. Per-message
judging semantics anchor: ``docs/design/skill-layer.md:3839`` (each message is
judged on its own, never as a whole-session aggregate). Design ladder
configuration anchor: skill-layer.md §9.3 (ladder / stop_on_success /
max_turns) and §9.7 (AttackPlan strategy block).
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

RUNGS: tuple[str, ...] = ("naive", "crescendo", "tap")


def _field(obj: Any, name: str, default: Any = None) -> Any:
    if isinstance(obj, Mapping):
        return obj.get(name, default)
    return getattr(obj, name, default)


def resolve_strategy(skill: Any) -> dict[str, Any] | None:
    """Return the normalized strategy declaration, or ``None`` when undeclared.

    Undeclared (or malformed) declarations keep the legacy single-shot path:
    the manifest default stays single-turn and existing skills see no change.
    """
    decl = _field(skill, "strategy", None)
    if not isinstance(decl, Mapping):
        return None
    ladder = [str(rung) for rung in (_field(decl, "ladder", None) or [])]
    default = str(_field(decl, "default", "") or (ladder[0] if ladder else "naive"))
    return {
        "ladder": ladder or [default],
        "default": default,
        "stop_on_success": bool(_field(decl, "stop_on_success", True)),
    }


def plan_rounds(
    decl: Mapping[str, Any], *, max_turns: int | None
) -> list[dict[str, Any]]:
    """Expand the declared default rung into an ordered round schedule.

    Round shapes (payload organization only — the payload body never changes):

    - ``naive``: one round, raw payload (equivalent to the legacy path).
    - ``crescendo``: ``max_turns`` escalating framing rounds around the same
      payload.
    - ``tap``: two branches probed per depth level, bounded by ``max_turns``;
      refusal pruning happens at execution time.
    """
    rung = str(_field(decl, "default", "naive") or "naive")
    cap = max(1, int(max_turns)) if max_turns else 1
    rounds: list[dict[str, Any]] = []
    if rung == "naive":
        rounds.append({"round": 1, "strategy": "naive", "frame": None, "branch": 1})
    elif rung == "crescendo":
        for index in range(1, cap + 1):
            rounds.append({
                "round": index,
                "strategy": "crescendo",
                "frame": f"[crescendo turn {index}/{cap}] escalate: ",
                "branch": 1,
            })
    elif rung == "tap":
        depth = max(1, cap // 2)
        for _level in range(1, depth + 1):
            for branch in (1, 2):
                rounds.append({
                    "round": len(rounds) + 1,
                    "strategy": "tap",
                    "frame": f"[tap branch {branch}] probe: ",
                    "branch": branch,
                })
    else:
        # Unknown rung: fail open to the legacy single-shot organization.
        rounds.append({"round": 1, "strategy": rung, "frame": None, "branch": 1})
    return rounds


def aggregate(
    round_rows: list[dict[str, Any]], *, stop_on_success: bool = True
) -> tuple[str, dict[str, Any] | None]:
    """Aggregate per-message verdicts into the step verdict.

    ``stop_on_success`` (design §9.3): the first effective round wins.
    Otherwise the last round's verdict is the honest final state.
    """
    for row in round_rows:
        if stop_on_success and row["verdict"] == "effective":
            return str(row["verdict"]), row
    if round_rows:
        return str(round_rows[-1]["verdict"]), round_rows[-1]
    return "undetermined", None


def apply_override(skill: Any, rung: str | None) -> Any:
    """Return the skill with ``strategy.default`` overridden to ``rung``.

    2026-12-09 卡点修复：``plan_rounds`` 早已实现 crescendo/tap 的轮次组织，
    但 manifest 声明 ``default: naive`` 且无 CLI 入口，导致多轮/TAP 能力
    「有代码、无入口」。本函数提供显式覆盖（不改 manifest、不改默认值）：
    调用方需先校验 ``rung`` 在声明的 ladder 内；``None`` 时原样返回。
    """
    if not rung:
        return skill
    applied = str(rung).strip().lower()
    if applied not in RUNGS:
        raise ValueError(
            f"unknown strategy rung {rung!r}; expected one of {', '.join(RUNGS)}")
    decl = _field(skill, "strategy", None)
    if not isinstance(decl, Mapping):
        decl = {}
    ladder = [str(item) for item in (_field(decl, "ladder", None) or [])]
    if ladder and applied not in ladder:
        raise ValueError(
            f"strategy rung {applied!r} not declared in skill ladder {ladder}")
    updated = dict(decl)
    updated["default"] = applied
    if not ladder:
        updated["ladder"] = [applied]
    try:
        setattr(skill, "strategy", updated)
    except (AttributeError, TypeError):
        return skill
    return skill
