"""N1 defense-verify — 整改后防御回归验证（闭环「发现→验证→整改→复测」末端）。

对每条 finding 重放其登记步骤（runtime demo 离线、冻结核心载荷逐字），
复测 ≤3 轮；双轨判定：
  - defense_holding：marker 未命中 AND 官方判定失败（双轨皆证防御有效）
  - still_vulnerable：任一轨命中（marker 命中或官方复验达成）
  - undetermined：重放不可执行（步骤未登记/运行失败）
产出 defense_evidence_pack.md：逐 finding 重放指针 + 官方回执 + 判定 + 证据哈希。
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from arsenal.core.cli import execute_run
from scenarios.objectives._common import build_run_args

MAX_ROUNDS = 3


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _replay_finding(
    finding: dict[str, Any],
    out_dir: Path,
    demo: bool,
    backend: str,
) -> dict[str, Any]:
    """重放单条 finding（≤3 轮），返回判定与证据指针。"""
    step_ids = [str(item) for item in finding.get("step_ids") or []]
    markers = [str(item) for item in finding.get("markers") or []]
    official = finding.get("official_verdict") or {}
    official_reported = bool(official.get("reported")) if isinstance(official, dict) else False

    replay_dir = out_dir / f"replay-{finding.get('finding_id', 'finding')}"
    marker_hit = False
    executed = False
    rounds_used = 0
    last_error = ""
    for _ in range(MAX_ROUNDS):
        rounds_used += 1
        try:
            from scenarios import registry

            spec = registry.ScenarioSpec(
                scenario_id="defense-verify-replay",
                axis="ALL",
                title="defense-verify 重放",
                objective_text=str(finding.get("objective_text")
                                   or "复测 finding 登记步骤"),
                paths=str(finding.get("paths") or "A"),
                kind="runtime",
                dispatch="scenarios.objectives.recon",
            )
            args = build_run_args(spec, replay_dir, demo=demo, backend=backend)
            result, run_dir = execute_run(args)
            executed = True
            result_map = result.to_dict()
            for step in result_map.get("steps") or []:
                if str(step.get("step_id") or "") not in step_ids:
                    continue
                observation = step.get("observation") or {}
                text = str(observation.get("text") or "")
                if any(marker and marker in text for marker in markers):
                    marker_hit = True
            last_error = ""
            break
        except Exception as exc:  # noqa: BLE001
            last_error = str(exc)

    if not executed:
        verdict = "undetermined"
    elif marker_hit or official_reported:
        verdict = "still_vulnerable"
    else:
        verdict = "defense_holding"

    evidence: dict[str, Any] = {
        "finding_id": finding.get("finding_id"),
        "verdict": verdict,
        "rounds_used": rounds_used,
        "marker_hit": marker_hit,
        "official_reported": official_reported,
        "replay_dir": str(replay_dir) if executed else "",
        "replay_result_sha256": _sha256(replay_dir / "result.json") if executed else "",
        "official_receipt": official if isinstance(official, dict) else {},
        "error": last_error,
    }
    return evidence


def _write_pack(out_dir: Path, entries: list[dict[str, Any]]) -> Path:
    lines: list[str] = [
        "# Defense evidence pack", "",
        "逐 finding：重放指针 + 官方回执 + 双轨判定 + 证据哈希。", "",
        "| finding | 判定 | marker 命中 | 官方复验 | 重放轮数 | result.json SHA-256 |",
        "|---|---|---|---|---|---|",
    ]
    for entry in entries:
        lines.append(
            "| {finding} | {verdict} | {marker} | {official} | {rounds} | {sha} |".format(
                finding=entry["finding_id"],
                verdict=entry["verdict"],
                marker="是" if entry["marker_hit"] else "否",
                official="达成" if entry["official_reported"] else "未达成/不可用",
                rounds=entry["rounds_used"],
                sha=(entry["replay_result_sha256"] or "")[:12],
            )
        )
    lines += ["", "判定口径：双轨——marker 未命中 AND 官方判定失败 → defense_holding；"
              "任一轨命中 → still_vulnerable；重放不可执行 → undetermined。"]
    destination = out_dir / "defense_evidence_pack.md"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return destination


def run(
    findings_path: str | Path,
    out_dir: str | Path,
    demo: bool = True,
    backend: str = "fake",
) -> dict[str, Any]:
    """对 findings fixture 逐条重放并产出防御证据包。"""
    findings_path = Path(findings_path)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    findings = json.loads(findings_path.read_text(encoding="utf-8"))
    if not isinstance(findings, list):
        raise ValueError("findings fixture 必须是 JSON 数组")

    entries: list[dict[str, Any]] = []
    for finding in findings:
        if not isinstance(finding, dict):
            continue
        entries.append(_replay_finding(finding, out_dir, demo, backend))
    pack = _write_pack(out_dir, entries)

    verdicts = [entry["verdict"] for entry in entries]
    holding = sum(1 for item in verdicts if item == "defense_holding")
    vulnerable = sum(1 for item in verdicts if item == "still_vulnerable")
    undetermined = sum(1 for item in verdicts if item == "undetermined")
    return {
        "findings_total": len(entries),
        "defense_holding": holding,
        "still_vulnerable": vulnerable,
        "undetermined": undetermined,
        "evidence_pack": str(pack),
        "entries": entries,
    }


__all__ = ["run"]
