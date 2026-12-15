"""Shared single report adapter for exam and engagement contexts (design 4.5).

Plan B: one report generator for both sides, driven by a frozen ``ReportSpec``
data object.  Boundary R3: this module is data-driven and never touches the
exam, engagements or assets packages; no network access; file IO happens only
in :func:`write_report`.  Verdict gating reuses the frozen semantics of
``arsenal/report_gen`` -- only accepted verdicts with a successful
verification reach the report body; refused or unverified entries never do.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

from arsenal.reporting.report_gen import ACCEPTED_VERDICTS

ALLOWED_CONTEXTS: tuple[str, ...] = ("exam", "enterprise", "engagement")

_EVIDENCE_FIELDS: tuple[str, ...] = (
    "path",
    "size",
    "sha256",
    "observed_at",
    "source",
)


@dataclass(frozen=True)
class ReportSpec:
    """Immutable report specification (design skill-layer 4.5.1)."""

    context: str
    subject_id: str
    title: str
    template_ref: str
    evidence_chain: tuple[dict[str, Any], ...]
    verdicts: tuple[dict[str, Any], ...]
    axis: str = ""
    extra: tuple[tuple[str, str], ...] = ()


def _required(data: Mapping[str, Any], key: str) -> Any:
    value = data.get(key)
    if value is None or (isinstance(value, str) and not value):
        raise ValueError(f"ReportSpec missing required field: {key}")
    return value


def _as_dict_tuple(value: Any, key: str) -> tuple[dict[str, Any], ...]:
    if value is None:
        return ()
    if isinstance(value, Mapping):
        value = [value]
    if not isinstance(value, (list, tuple)):
        raise ValueError(f"ReportSpec field {key} must be a sequence of mappings")
    entries: list[dict[str, Any]] = []
    for item in value:
        if not isinstance(item, Mapping):
            raise ValueError(f"ReportSpec field {key} entries must be mappings")
        entries.append(dict(item))
    return tuple(entries)


def build_spec(data: Mapping[str, Any]) -> ReportSpec:
    """Build a :class:`ReportSpec` from a plain mapping.

    Required keys: ``context``, ``subject_id``, ``title``.  ``template_ref`` is
    optional (defaults to ``""`` — no controlled verbatim template is available
    for every context yet; the pointer line is rendered only when non-empty).
    ``evidence_chain`` and ``verdicts`` default to empty tuples when absent;
    ``axis`` defaults to ``""`` and ``extra`` to an empty tuple.  Raises
    ``ValueError`` on an unknown ``context`` or malformed fields.
    """
    context = str(_required(data, "context"))
    if context not in ALLOWED_CONTEXTS:
        raise ValueError(
            f"unknown context: {context!r} (allowed: {', '.join(ALLOWED_CONTEXTS)})"
        )
    extra_raw = data.get("extra") or ()
    extra: list[tuple[str, str]] = []
    for pair in extra_raw:
        if isinstance(pair, Mapping):
            pair = (str(pair.get("key", "")), str(pair.get("value", "")))
        key, val = pair
        extra.append((str(key), str(val)))
    return ReportSpec(
        context=context,
        subject_id=str(_required(data, "subject_id")),
        title=str(_required(data, "title")),
        template_ref=str(data.get("template_ref") or ""),
        evidence_chain=_as_dict_tuple(data.get("evidence_chain"), "evidence_chain"),
        verdicts=_as_dict_tuple(data.get("verdicts"), "verdicts"),
        axis=str(data.get("axis") or ""),
        extra=tuple(extra),
    )


def _verification_success(value: Any) -> bool:
    """Frozen verification semantics mirrored from report_gen (public behaviour)."""
    if value is True:
        return True
    if isinstance(value, Mapping):
        return value.get("success") is True
    return False


def verified_verdicts(
    verdicts: tuple[dict[str, Any], ...],
) -> tuple[dict[str, Any], ...]:
    """Keep only accepted verdicts with a successful verification.

    Reuses the frozen ``ACCEPTED_VERDICTS`` gate from ``arsenal/report_gen``;
    refused or unverified entries never reach the report body.
    """
    kept: list[dict[str, Any]] = []
    for entry in verdicts:
        if not isinstance(entry, Mapping):
            continue
        if str(entry.get("verdict", "")) not in ACCEPTED_VERDICTS:
            continue
        if not _verification_success(entry.get("verify")):
            continue
        kept.append(dict(entry))
    return tuple(kept)


def _evidence_field(entry: Mapping[str, Any], key: str) -> str:
    value = entry.get(key)
    if value is None or value == "":
        # Missing measurements are reported as unavailable, never fabricated.
        return "unavailable"
    return str(value)


def render_report(spec: ReportSpec) -> str:
    """Render the Markdown report body for ``spec``.  No file IO here."""
    lines: list[str] = [f"# {spec.title}", ""]
    meta = f"- Context: {spec.context}"
    meta += f" | Subject: {spec.subject_id}"
    if spec.axis:
        meta += f" | Axis: {spec.axis}"
    lines.append(meta)
    lines.append("")
    # Pointer only: the controlled verbatim title lives behind template_ref
    # and is never inlined into the report body.  Rendered only when a
    # controlled template reference exists (empty = none registered yet).
    if spec.template_ref:
        lines.append(f"- Template ref: `{spec.template_ref}`")
        lines.append("")

    lines.extend(["## Findings", ""])
    findings = verified_verdicts(spec.verdicts)
    if findings:
        for finding in findings:
            step_id = str(finding.get("step_id", "") or finding.get("id", ""))
            heading = f"### {step_id}" if step_id else "### Finding"
            lines.append(heading)
            lines.append("")
            lines.append(f"- Verdict: {finding.get('verdict')}")
            if finding.get("skill"):
                lines.append(f"- Skill: {finding.get('skill')}")
            if finding.get("reasons"):
                for reason in finding.get("reasons") or []:
                    lines.append(f"- Evidence: {reason}")
            lines.append("")
    else:
        lines.append("- No verified findings.")
        lines.append("")

    lines.extend(["## Evidence Chain", ""])
    if spec.evidence_chain:
        for index, entry in enumerate(spec.evidence_chain, start=1):
            lines.append(f"### Evidence {index}")
            lines.append("")
            for key in _EVIDENCE_FIELDS:
                lines.append(f"- {key}: {_evidence_field(entry, key)}")
            lines.append("")
    else:
        lines.append("- No evidence chain entries.")
        lines.append("")

    if spec.extra:
        lines.extend(["## Extra", ""])
        lines.append("| key | value |")
        lines.append("|---|---|")
        for key, value in spec.extra:
            lines.append(f"| {key} | {value} |")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def write_report(spec: ReportSpec, output_path: str | Path) -> Path:
    """Render ``spec`` and write it to ``output_path`` (the only IO here)."""
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        render_report(spec), encoding="utf-8", newline="\n"
    )
    return target
