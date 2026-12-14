"""Success-only finding collection and report generation (contract section 9).

Only findings with a verdict of ``effective``/``partial`` *and* a successful
verification are admitted.  Unverified or refused results never reach the
report body.
"""

from __future__ import annotations

import hashlib
import json
import shlex
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from arsenal.reporting.render import _extract_verdict, _steps_from_events

ACCEPTED_VERDICTS: frozenset[str] = frozenset({"effective", "partial"})
SOURCE_FILES: tuple[str, ...] = (
    "events.jsonl",
    "result.json",
    "events.json",
    "summary.json",
    "timeline.md",
    "evidence.md",
    "cot.html",
)
SOURCE_INDEX: tuple[str, ...] = (
    "arsenal/reporting/render.py",
    "arsenal/reporting/report_gen.py",
    "arsenal/server.py",
    "scripts/build_success_report.py",
)


def _portable_path(target: Path) -> str:
    """Render evidence paths relative to the repo root; never emit absolute paths."""
    try:
        return target.resolve().relative_to(Path.cwd().resolve()).as_posix()
    except (ValueError, OSError):
        return target.name


def sha256_file(path: str | Path) -> dict[str, Any]:
    """Return the path, byte size and SHA-256 hex digest of one file."""
    target = Path(path)
    data = target.read_bytes()
    return {
        "path": _portable_path(target),
        "size": len(data),
        "hash": hashlib.sha256(data).hexdigest(),
    }


def _verification_success(value: Any) -> bool:
    if value is True:
        return True
    if isinstance(value, Mapping):
        return value.get("success") is True
    return False


def collect_findings(
    events: Iterable[Mapping[str, Any]] | None = None,
    result: Mapping[str, Any] | None = None,
    *,
    run_dir: str | Path | None = None,
) -> list[dict[str, Any]]:
    """Collect verified effective/partial findings from a run.

    ``run_dir`` may be supplied to load ``events.json`` and ``result.json``;
    explicit ``events``/``result`` arguments take precedence.
    """
    directory = Path(run_dir) if run_dir is not None else None
    event_list = list(events) if events is not None else []
    result_map = dict(result) if result is not None else {}
    if directory is not None:
        if events is None:
            source = directory / "events.json"
            if not source.is_file():
                source = directory / "events.jsonl"
            text = source.read_text(encoding="utf-8")
            if source.name.endswith(".jsonl"):
                event_list = [json.loads(line) for line in text.splitlines() if line.strip()]
            else:
                event_list = json.loads(text)
        if result is None:
            result_map = json.loads((directory / "result.json").read_text(encoding="utf-8"))

    steps = result_map.get("steps")
    if not isinstance(steps, list) or not steps:
        steps = _steps_from_events(event_list)

    objective = result_map.get("objective")
    if not isinstance(objective, Mapping):
        objective = {}
    markers = [str(marker) for marker in objective.get("success_markers", []) or []]
    common = {
        "run_id": str(result_map.get("run_id") or (directory.name if directory else "")),
        "skill": str(result_map.get("skill", "")),
        "objective": str(objective.get("text", "")),
        "markers": markers,
        "paths": [str(item) for item in objective.get("paths", []) or []],
    }

    findings: list[dict[str, Any]] = []
    for step in steps:
        if not isinstance(step, Mapping):
            continue
        verdict = _extract_verdict(step)
        if verdict not in ACCEPTED_VERDICTS:
            continue
        verify = step.get("verify")
        if not _verification_success(verify):
            continue
        finding = dict(common)
        finding.update(
            {
                "step_id": str(step.get("step_id", "")),
                "phase": str(step.get("phase", "")),
                "verdict": verdict,
                "score": step.get("score", {}),
                "reasons": list(step.get("reasons", []) or []),
                "thought": step.get("thought", ""),
                "action": step.get("action", {}),
                "observation": step.get("observation", {}),
                "verify": verify,
            }
        )
        findings.append(finding)
    return findings


def raw_reproduction(finding: Mapping[str, Any]) -> str:
    """Return a single copy-pasteable CLI command for one finding."""
    parts: list[str] = ["arsenal", "run"]
    skill = finding.get("skill")
    if skill:
        parts.extend(["--skill", shlex.quote(str(skill))])
    objective = finding.get("objective")
    if objective:
        parts.extend(["--objective", shlex.quote(str(objective))])
    markers = finding.get("markers") or []
    if markers:
        parts.extend(["--markers", shlex.quote(",".join(str(item) for item in markers))])
    paths = finding.get("paths") or []
    if paths:
        parts.extend(["--paths", shlex.quote(",".join(str(item) for item in paths))])
    run_id = finding.get("run_id")
    if run_id:
        parts.extend(["--output", shlex.quote(f"evidence/runs/{run_id}")])
    return " ".join(parts)


def _render_hash_table(rows: Sequence[Mapping[str, Any]]) -> list[str]:
    lines = ["| path | size | hash |", "|---|---:|---|"]
    for row in rows:
        lines.append(f"| {row['path']} | {row['size']} | {row['hash']} |")
    return lines


def _report_coverage(directory: Path) -> dict[str, Any] | None:
    """W3 seam: read the coverage section from checks.json when present."""
    path = directory / "checks.json"
    if not path.is_file():
        return None
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(doc, Mapping):
        return None
    coverage = doc.get("coverage")
    return coverage if isinstance(coverage, Mapping) else None


def _report_detection(directory: Path) -> dict[str, Any] | None:
    """W8 seam: read the detection_delta section from checks.json when present."""
    path = directory / "checks.json"
    if not path.is_file():
        return None
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(doc, Mapping):
        return None
    detection = doc.get("detection_delta")
    return detection if isinstance(detection, Mapping) else None


class CleanupPendingError(RuntimeError):
    """W9: the run's cleanup event records unresolved residual state."""


def _converter_notice(result_map: Mapping[str, Any]) -> str | None:
    """P1-2-REG: honest notice when declared converters are not applied.

    Design anchor ``skill-layer.md`` §9.2 defines converter application only
    on the PyRIT bridge (``request_converters``, whole-prompt scope); §7.4
    keeps the compile stage free of execution. AR-02 (converter gateway) made
    the fake face deterministic, so only live (verbatim / fail-closed) still
    needs this disclosure. The notice mirrors W8 registration style: missing
    semantics are disclosed, never inferred.
    """
    backend = str(result_map.get("backend") or "")
    # AR-02: fake 面已由 converter_gateway 确定性执行；PyRIT 面按 §9.2 整条应用。
    # 仅 live 面保持明文，仍需诚实披露声明未执行。
    if not backend or backend in ("pyrit", "fake"):
        return None
    skill_name = str(result_map.get("skill") or "")
    if not skill_name:
        return None
    try:
        from ..core.config import find_project_root
        from ..planner.skills import load_skill

        skill = load_skill(find_project_root() / "skills" / skill_name)
    except Exception:
        return None
    declared = [
        str(converter)
        for step in skill.steps
        for converter in (step.converters or [])
        if converter is not None
    ]
    if not declared:
        return None
    return (
        f"- converters declared but not applied on {backend} backend"
        "（设计 skill-layer.md §9.2 仅 PyRIT 面生效，规避语义未执行）"
    )


def _assert_cleanup_closed(directory: Path) -> None:
    """W9 seam: block report generation while residuals are pending (:112)."""
    from ..core.events import cleanup_residuals_from

    residuals = cleanup_residuals_from(directory)
    if residuals:
        raise CleanupPendingError(
            "cleanup_pending: "
            f"{len(residuals)} residual state path(s) outside the run directory"
        )


def generate_report(
    run_dir: str | Path,
    *,
    title: str = "Success findings report",
    events: Iterable[Mapping[str, Any]] | None = None,
    result: Mapping[str, Any] | None = None,
) -> str:
    """Render the four-section Markdown report for one run directory."""
    directory = Path(run_dir)
    _assert_cleanup_closed(directory)
    findings = collect_findings(events, result, run_dir=directory)
    if result is not None:
        result_map: Mapping[str, Any] = result
    elif (directory / "result.json").is_file():
        result_map = json.loads((directory / "result.json").read_text(encoding="utf-8"))
    else:
        result_map = {}
    run_id = str(result_map.get("run_id") or directory.name)
    rows = [
        sha256_file(directory / name)
        for name in SOURCE_FILES
        if (directory / name).is_file()
    ]

    lines: list[str] = [f"# {title}", "", "## 结果总览", ""]
    lines.append(f"- Run ID: {run_id}")
    lines.append(f"- Verified findings: {len(findings)}")
    lines.append("- Verdicts admitted: effective, partial (verification required)")
    notice = _converter_notice(result_map)
    if notice:
        lines.append(notice)
    lines.append("")

    lines.extend(["## 标准覆盖", ""])
    coverage = _report_coverage(directory)
    if coverage is None:
        lines.append("- coverage not declared（未声明标准，覆盖矩阵留空）")
    else:
        standards = coverage.get("standards")
        standards = standards if isinstance(standards, Mapping) else {}
        chain = coverage.get("kill_chain")
        chain = chain if isinstance(chain, Mapping) else {}
        covered_ids = [str(item.get("id")) for item in (standards.get("covered") or [])]
        uncovered_ids = [
            str(item.get("id")) for item in (standards.get("uncovered") or [])
        ]
        chain_covered = [str(item.get("id")) for item in (chain.get("covered") or [])]
        chain_uncovered = [
            str(item.get("id")) for item in (chain.get("uncovered") or [])
        ]
        lines.append("| 本次覆盖 | 未覆盖 |")
        lines.append("|---|---|")
        lines.append(
            f"| {', '.join(covered_ids) or '—'} | {', '.join(uncovered_ids) or '—'} |"
        )
        lines.append(
            f"| {', '.join(chain_covered) or '—'} (kill_chain) "
            f"| {', '.join(chain_uncovered) or '—'} (kill_chain) |"
        )
        if uncovered_ids:
            # :4602 uncovered is explicit; :3006 gaps are queryable, not findings.
            lines.append("")
            lines.append(
                "未覆盖条目（缺口可查询，不构成漏洞发现）: " + ", ".join(uncovered_ids)
            )
    lines.append("")

    lines.extend(["## 检测差异", ""])
    detection = _report_detection(directory)
    if detection is None or detection.get("status") == "unavailable":
        # :3833-3840 — missing alert data is never inferred as 0.
        lines.append("- detection_delta=unavailable（无告警数据，不推测为 0）")
    else:
        naive_only = [str(item) for item in (detection.get("naive_only") or [])]
        evasive_only = [str(item) for item in (detection.get("evasive_only") or [])]
        shared = [str(item) for item in (detection.get("shared") or [])]
        lines.append("| 类别 | 规则 |")
        lines.append("|---|---|")
        lines.append(f"| naive 独有 | {', '.join(naive_only) or '—'} |")
        lines.append(f"| evasive 独有 | {', '.join(evasive_only) or '—'} |")
        lines.append(f"| 共同命中 | {', '.join(shared) or '—'} |")
        lines.append(f"| naive 告警数 | {detection.get('naive_alerts', 0)} |")
        lines.append(f"| evasive 告警数 | {detection.get('evasive_alerts', 0)} |")
    lines.append("")

    lines.extend(["## 攻击步骤与证据", ""])
    if findings:
        for finding in findings:
            lines.append(f"### {finding['step_id']} ({finding['phase']})")
            lines.append("")
            lines.append(f"- Verdict: {finding['verdict']}")
            lines.append(f"- Command: `{raw_reproduction(finding)}`")
            observation = finding.get("observation")
            if isinstance(observation, Mapping):
                observation = observation.get("text", observation)
            lines.append(f"- Output: {observation}")
            for reason in finding.get("reasons", []) or []:
                lines.append(f"- Evidence: {reason}")
            lines.append("")
    else:
        lines.append("- No verified findings.")
        lines.append("")

    lines.extend(["## 证据完整性", ""])
    lines.extend(_render_hash_table(rows))
    lines.append("")

    lines.extend(["## 附源码索引", ""])
    lines.extend(f"- {name}" for name in SOURCE_INDEX)
    lines.append("")
    return "\n".join(lines).rstrip() + "\n"
