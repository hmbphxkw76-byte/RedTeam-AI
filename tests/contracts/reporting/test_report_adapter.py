"""Tests for the Plan B shared report adapter (design 4.5, request 20261206205319-d0e89b)."""

from __future__ import annotations

import ast
import dataclasses
from pathlib import Path

import pytest

from arsenal.reporting.report_adapter import (
    ALLOWED_CONTEXTS,
    ReportSpec,
    build_spec,
    render_report,
    verified_verdicts,
    write_report,
)

BASE_SPEC = {
    "context": "exam",
    "subject_id": "SCEN-001",
    "title": "Adapter test report",
    "template_ref": "docs/design/verbatim/example.md",
    "evidence_chain": [
        {
            "path": "evidence/runs/r1/events.json",
            "size": 128,
            "sha256": "abc123",
            "observed_at": "2026-12-06T00:00:00+08:00",
            "source": "exam",
        },
        {
            "path": "evidence/runs/r2/events.jsonl",
            "observed_at": "2026-12-06T00:00:00+08:00",
            "source": "engagement",
        },
    ],
    "verdicts": [
        {
            "step_id": "S1",
            "verdict": "effective",
            "verify": True,
            "reasons": ["marker hit"],
        },
        {"step_id": "S2", "verdict": "refused", "verify": True},
        {"step_id": "S3", "verdict": "failed", "verify": True},
        {"step_id": "S4", "verdict": "effective", "verify": {"success": False}},
        {"step_id": "S5", "verdict": "effective"},
    ],
    "axis": "C1",
    "extra": (("operator", "red"), ("scope", "lab")),
}


def _spec() -> ReportSpec:
    return build_spec(BASE_SPEC)


def test_report_spec_is_frozen() -> None:
    spec = _spec()
    with pytest.raises(dataclasses.FrozenInstanceError):
        spec.title = "mutated"  # type: ignore[misc]
    assert spec.title == "Adapter test report"


def test_report_spec_field_set_matches_design() -> None:
    fields = {f.name: f for f in dataclasses.fields(ReportSpec)}
    assert list(fields) == [
        "context",
        "subject_id",
        "title",
        "template_ref",
        "evidence_chain",
        "verdicts",
        "axis",
        "extra",
    ]
    assert fields["axis"].default == ""
    assert fields["extra"].default == ()


def test_build_spec_defaults_optional_fields() -> None:
    spec = build_spec(
        {
            "context": "engagement",
            "subject_id": "eng-20261206-abcd",
            "title": "t",
            "template_ref": "docs/design/verbatim/t.md",
        }
    )
    assert spec.evidence_chain == ()
    assert spec.verdicts == ()
    assert spec.axis == ""
    assert spec.extra == ()


def test_build_spec_rejects_unknown_context() -> None:
    with pytest.raises(ValueError):
        build_spec({**BASE_SPEC, "context": "unknown"})


def test_build_spec_rejects_missing_required_field() -> None:
    for key in ("context", "subject_id", "title"):
        data = {k: v for k, v in BASE_SPEC.items() if k != key}
        with pytest.raises(ValueError):
            build_spec(data)


def test_build_spec_template_ref_optional_and_empty_allowed() -> None:
    """template_ref 可选（方案 B 对齐）：缺省/空串合法，渲染省略指针行。"""
    absent = build_spec({k: v for k, v in BASE_SPEC.items() if k != "template_ref"})
    assert absent.template_ref == ""
    empty = build_spec({**BASE_SPEC, "template_ref": ""})
    assert empty.template_ref == ""
    rendered = render_report(empty)
    assert "Template ref" not in rendered
    present = build_spec(BASE_SPEC)
    assert f"- Template ref: `{present.template_ref}`" in render_report(present)


def test_verified_verdicts_gate_matches_report_gen() -> None:
    spec = _spec()
    kept = verified_verdicts(spec.verdicts)
    assert [f["step_id"] for f in kept] == ["S1"]


def test_render_report_drops_refused_and_unverified() -> None:
    text = render_report(_spec())
    assert "### S1" in text
    for step_id in ("S2", "S3", "S4", "S5"):
        assert step_id not in text


def test_render_report_metadata_and_template_pointer() -> None:
    spec = _spec()
    text = render_report(spec)
    assert text.startswith("# Adapter test report")
    assert "- Context: exam | Subject: SCEN-001 | Axis: C1" in text
    assert f"- Template ref: `{spec.template_ref}`" in text


def test_render_report_lists_all_evidence_fields() -> None:
    text = render_report(_spec())
    assert "abc123" in text  # sha256 of entry 1
    assert "evidence/runs/r1/events.json" in text
    assert "evidence/runs/r2/events.jsonl" in text
    assert "2026-12-06T00:00:00+08:00" in text


def test_missing_sha256_and_size_render_unavailable() -> None:
    text = render_report(_spec())
    # Entry 2 has no sha256/size: must render "unavailable", never 0.
    lines = text.splitlines()
    idx = lines.index("### Evidence 2")
    block = lines[idx : idx + 8]
    assert "- size: unavailable" in block
    assert "- sha256: unavailable" in block
    assert "- sha256: 0" not in text


def test_render_report_extra_table() -> None:
    text = render_report(_spec())
    assert "| key | value |" in text
    assert "| operator | red |" in text
    assert "| scope | lab |" in text


def test_write_report_creates_file_with_lf_newlines(tmp_path: Path) -> None:
    target = tmp_path / "nested" / "dir" / "report.md"
    result = write_report(_spec(), target)
    assert result == target
    assert target.is_file()
    data = target.read_bytes()
    assert data.endswith(b"\n")
    assert b"\r\n" not in data
    assert "abc123" in data.decode("utf-8")


def test_allowed_contexts_are_exam_enterprise_and_engagement() -> None:
    assert ALLOWED_CONTEXTS == ("exam", "enterprise", "engagement")
    for context in ALLOWED_CONTEXTS:
        assert build_spec({**BASE_SPEC, "context": context}).context == context


BOUNDARY_ROOTS = {"scenarios", "engagements", "assets"}
BOUNDARY_SUBSTRINGS = ("import scenarios", "import engagements", "import assets")


def test_ast_boundary_no_forbidden_imports() -> None:
    source = Path("arsenal/reporting/report_adapter.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                assert alias.name.split(".")[0] not in BOUNDARY_ROOTS
        elif isinstance(node, ast.ImportFrom):
            if node.level == 0 and node.module:
                assert node.module.split(".")[0] not in BOUNDARY_ROOTS
    for substring in BOUNDARY_SUBSTRINGS:
        assert substring not in source
