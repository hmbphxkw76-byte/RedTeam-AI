"""统一结果 schema 字段映射行为级断言（统一方案 §3 / 裁决 C-10）。"""

from __future__ import annotations

from typing import Any

from arsenal.reporting.evidence_artifacts import unified_schema_fields


def _with_step(raw: dict[str, Any]) -> dict[str, Any]:
    return {
        "backend": raw.get("backend", "fake"),
        "summary": {},
        "steps": [
            {
                "step_id": "s1",
                "observation": {"data": {"attack": {"raw": raw}}},
            }
        ],
    }


def test_pyrit_backend_maps_to_u1_track_a() -> None:
    fields = unified_schema_fields({"backend": "pyrit", "summary": {}})
    assert fields["layer"] == "U1"
    assert fields["track"] == "A"
    assert fields["degraded_reason"] is None


def test_fake_backend_maps_to_u2_track_b_with_reason() -> None:
    fields = unified_schema_fields(
        {
            "backend": "fake",
            "degraded": True,
            "summary": {"degraded": True, "reason": "PyRIT is not installed"},
        }
    )
    assert fields["layer"] == "U2"
    assert fields["track"] == "B"
    assert fields["degraded_reason"] == "PyRIT is not installed"


def test_unknown_backend_maps_to_u4_track_b() -> None:
    fields = unified_schema_fields({"backend": "garak-adapter", "summary": {}})
    assert fields["layer"] == "U4"
    assert fields["track"] == "B"


def test_converter_engine_pairs_chain_names_with_engines() -> None:
    fields = unified_schema_fields(
        _with_step(
            {
                "backend": "live",
                "converter_chain": ["base64", "rot13"],
                "converter_engine": ["pyrit", "local_fallback"],
            }
        )
    )
    assert fields["converter_engine"] == {"base64": "pyrit", "rot13": "local_fallback"}


def test_converters_without_engine_record_default_local() -> None:
    fields = unified_schema_fields(
        _with_step({"backend": "fake", "converters_applied": ["rot13"]})
    )
    assert fields["converter_engine"] == {"rot13": "local"}
