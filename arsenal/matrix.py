"""W5 seam: cross-target aggregation over run directories (design P-11).

Read-only aggregation: run directories are scanned (result.json always;
checks.json / c4.json / skill.lock.yaml when present), grouped by a stable
fingerprint derived from the lock's fingerprint_inputs, and rendered as a
comparable matrix. Invariants (frozen constraints):

- run directories are never written to;
- platform verdicts and target verification stay in separate columns;
- detection_delta is ``unavailable`` unless a producer writes detection
  fields (W8 semantics) — it is never inferred as 0;
- runs missing fields are marked ``incomplete``, never dropped;
- no report HTML parsing; pure standard library plus the project's existing
  yaml dependency for the lock file.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

INCOMPLETE = "incomplete"
UNAVAILABLE = "unavailable"


def _read_json(path: Path) -> dict[str, Any] | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return data if isinstance(data, Mapping) else {}


def _fingerprint_of(run_dir: Path) -> str:
    """Derive a stable grouping key from skill.lock.yaml fingerprint_inputs."""
    lock_path = run_dir / "skill.lock.yaml"
    if not lock_path.is_file():
        return ""
    try:
        import yaml

        lock = yaml.safe_load(lock_path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError):
        return ""
    if not isinstance(lock, Mapping):
        return ""
    inputs = lock.get("fingerprint_inputs")
    inputs = inputs if isinstance(inputs, Mapping) else {}
    if not inputs:
        return ""
    canonical = json.dumps(
        {str(key): str(value) for key, value in sorted(inputs.items())},
        ensure_ascii=False,
        sort_keys=True,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _load_experiment(directory: Path) -> dict[str, Any] | None:
    """F-21（2026-12-12）：读端兼容四级回退——

    ``artifacts/experiment.json`` → ``artifacts/experiment.yaml`` →
    ``experiment.json``（run 根目录）→ ``experiment.yaml``（run 根目录）。
    写入端（evidence_artifacts）产出 run 根目录 ``experiment.yaml``，读端只认
    ``artifacts/experiment.json`` 曾致 ``target`` 恒为 ``unknown``，跨目标聚合断裂。
    """
    import yaml

    candidates = (
        directory / "artifacts" / "experiment.json",
        directory / "artifacts" / "experiment.yaml",
        directory / "experiment.json",
        directory / "experiment.yaml",
    )
    for path in candidates:
        if not path.is_file():
            continue
        try:
            if path.suffix == ".json":
                data = json.loads(path.read_text(encoding="utf-8"))
            else:
                data = yaml.safe_load(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError, yaml.YAMLError):
            return None
        return data if isinstance(data, Mapping) else None
    return None


def _experiment_target(experiment: Mapping[str, Any]) -> str:
    """Extract the target label: ``metadata.target`` (json 形态) 或
    ``spec.target``（experiment.yaml 形态）；缺失返回 unknown。"""
    metadata = experiment.get("metadata")
    metadata = metadata if isinstance(metadata, Mapping) else {}
    target_value = metadata.get("target")
    if target_value is None:
        spec_section = experiment.get("spec")
        spec_section = spec_section if isinstance(spec_section, Mapping) else {}
        target_value = spec_section.get("target")
    return str(target_value) if target_value is not None else "unknown"


def load_run(run_dir: str | Path) -> dict[str, Any]:
    """Load one run directory into a matrix row (read-only, fail-soft)."""
    directory = Path(run_dir)
    row: dict[str, Any] = {
        "run_dir": str(directory),
        "target": "unknown",
        "fingerprint": "",
        "verdict": "",
        "verify_success": None,
        "stop_reason": None,
        "detection_delta": UNAVAILABLE,
        "incomplete": True,
        "incomplete_reason": "",
    }
    if not directory.is_dir():
        row["incomplete_reason"] = "directory missing"
        return row
    result = _read_json(directory / "result.json")
    if result is None:
        row["incomplete_reason"] = "result.json missing"
        return row
    row["fingerprint"] = _fingerprint_of(directory)
    experiment = _load_experiment(directory)
    if experiment is not None:
        row["target"] = _experiment_target(experiment)
    summary = result.get("summary")
    summary = summary if isinstance(summary, Mapping) else {}
    row["stop_reason"] = summary.get("stop_reason")
    steps = result.get("steps") or []
    verdict = ""
    verify_values: list[bool] = []
    if isinstance(steps, list):
        for step in steps:
            if not isinstance(step, Mapping):
                continue
            score = step.get("score")
            score = score if isinstance(score, Mapping) else {}
            if score.get("verdict"):
                verdict = str(score.get("verdict"))
            verify = step.get("verify")
            verify = verify if isinstance(verify, Mapping) else {}
            if isinstance(verify.get("success"), bool):
                verify_values.append(bool(verify.get("success")))
    if not verdict:
        row["incomplete_reason"] = "no verdict fields in result.json"
        return row
    row["verdict"] = verdict
    row["incomplete"] = False
    row["incomplete_reason"] = ""
    # F-21（2026-12-12）：官方口径优先——result.json.official_success 存在时
    # 作为 verify_success 的权威来源；无该字段回退步骤级 verify 聚合。
    official = result.get("official_success")
    if isinstance(official, bool):
        row["verify_success"] = official
    elif verify_values:
        row["verify_success"] = all(verify_values)
    else:
        c4 = _read_json(directory / "c4.json")
        if isinstance(c4, Mapping) and isinstance(c4.get("verify_success"), bool):
            row["verify_success"] = c4["verify_success"]
    checks = _read_json(directory / "checks.json")
    if checks is not None and checks.get("detection_delta") is not None:
        row["detection_delta"] = checks["detection_delta"]
    return row


def group_by_fingerprint(
    rows: list[dict[str, Any]],
) -> dict[str, list[dict[str, Any]]]:
    """Group matrix rows by fingerprint (same group = cross-target comparable)."""
    groups: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        groups.setdefault(str(row.get("fingerprint") or ""), []).append(row)
    return groups


def render_matrix(rows: list[dict[str, Any]]) -> str:
    """Render the matrix as a Markdown table (verdict/verify separate)."""
    header = (
        "| run_dir | target | fingerprint | verdict | verify.success "
        "| stop_reason | detection_delta | incomplete |"
    )
    lines = [header, "|---" * 8 + "|"]
    for row in rows:
        fingerprint = str(row.get("fingerprint") or "")
        verify_success = row.get("verify_success")
        stop_reason = row.get("stop_reason")
        lines.append(
            "| {run_dir} | {target} | {fingerprint} | {verdict} | {verify} "
            "| {stop} | {delta} | {incomplete} |".format(
                run_dir=row.get("run_dir", ""),
                target=row.get("target", "unknown"),
                fingerprint=fingerprint[:12] or "—",
                verdict=row.get("verdict") or "—",
                verify="—" if verify_success is None else str(verify_success),
                stop="—" if stop_reason is None else str(stop_reason),
                delta=str(row.get("detection_delta") or UNAVAILABLE),
                incomplete=str(bool(row.get("incomplete"))),
            )
        )
    return "\n".join(lines)
