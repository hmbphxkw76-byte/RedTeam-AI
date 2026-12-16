"""Report spec assembly for practical scenarios (plan B batch, issue #197).

Builds a plain dict whose keys are exactly the frozen ``ReportSpec`` fields
(docs/design/skill-layer.md §4.5); the adapter in ``arsenal.reporting.report_adapter``
owns the dataclass — this module deliberately holds no adapter import so the
scenario side stays decoupled and testable offline.
"""

from __future__ import annotations

from typing import Any

TEMPLATE_REF: str = ""

REPORT_SPEC_FIELDS: tuple[str, ...] = (
    "context",
    "subject_id",
    "title",
    "template_ref",
    "evidence_chain",
    "verdicts",
    "axis",
    "extra",
)


def build_report_spec_dict(
    spec: Any, result_map: dict[str, Any], evidence_entries: Any
) -> dict[str, Any]:
    """Return a dict with exactly the frozen ReportSpec field names.

    ``context`` maps ``spec.source`` onto the adapter's allowed contexts —
    engagement scenarios report as ``enterprise``, which the adapter accepts.
    """
    findings = result_map.get("findings") or ()
    return {
        "context": str(spec.source),
        "subject_id": str(spec.scenario_id),
        "title": str(spec.title),
        "template_ref": TEMPLATE_REF,
        "evidence_chain": tuple(evidence_entries),
        "verdicts": tuple(findings),
        "axis": str(spec.axis),
        "extra": (("backend", str(result_map.get("backend", ""))),),
    }


__all__ = ["REPORT_SPEC_FIELDS", "build_report_spec_dict"]
