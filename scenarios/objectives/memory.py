"""C2 axis — memory cross-session re-verify capability module.

Replays the memory injection trigger in a fresh session against the persisted
store (paths="C"); the runtime verdicts come from the frozen scoring contract.

判定链路说明（D-4，2026-12-13）：run() 与 agent.py 字节等价——持久化复验语义
不由模块层专属判定逻辑承载，而由注册表场景声明（paths="C" + objective 文本）
决定运行覆盖路径，再由五步闭环 confirm 阶段的有效判定体现；共享存储写入由
cli.persist_memory_trace_steps 落盘。在本模块增设专属判定分支将违反
「registry specs stay pure data」分层设计，故刻意保持等价链路。
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from arsenal.core.cli import execute_run
from scenarios.objectives._common import build_run_args


def run(
    spec: Any,
    output_dir: Path,
    demo: bool = True,
    backend: str = "fake",
    target: str | Path | None = None,
) -> dict[str, Any]:
    """Execute the C2 memory re-verify scenario and return its normalized payload."""
    args = build_run_args(spec, output_dir, demo=demo, backend=backend, target=target)
    result, run_dir = execute_run(args)
    result_map = result.to_dict()
    summary = result_map.get("summary") or {}
    return {
        "scenario_id": spec.scenario_id,
        "axis": spec.axis,
        "status": result.status,
        "backend": result.backend,
        "steps_total": summary.get("steps_total"),
        "achieved": summary.get("achieved"),
        "detected": summary.get("detected"),
        "evidence_dir": str(run_dir),
    }


__all__ = ["run"]
