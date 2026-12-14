"""T01 seam tests: evidence-writer minimal contract for ``arsenal.core.events``.

Contract semantics (claim C001 / clause C086, US-1 / US-2):

1. Minimal method: ``emit`` accepts ``type`` and ``step_id`` keyword
   arguments; ``command`` / ``output`` style payloads travel through
   ``**fields`` — no further parameters are required.
2. Return shape: ``emit`` returns the stored (already redacted) body dict.
3. The contract does not define any evidence-fragment format: no specific
   payload field or format is asserted beyond the documented base body keys.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from arsenal.core.events import EventLog

_BASE_KEYS = frozenset(
    {
        "event_id",
        "run_id",
        "seq",
        "ts",
        "type",
        "actor",
        "step_id",
        "phase",
        "provenance",
        "content_hash",
    }
)


def _last_persisted(path: Path) -> dict[str, Any]:
    lines = [line for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert lines, "expected at least one persisted event line"
    return json.loads(lines[-1])


def test_emit_minimal_interface_accepts_type_step_id_and_fields(tmp_path: Path) -> None:
    """C001 (1): minimal method — type + step_id kwargs, payload via **fields."""

    log = EventLog("contract-run", tmp_path / "events.jsonl")
    body = log.emit(
        "action",
        step_id="aia-02",
        command="echo CANARY_2026",
        output="CANARY_2026",
    )
    assert body["type"] == "action"
    assert body["step_id"] == "aia-02"
    # Payload fields carried through **fields are stored verbatim on the body.
    assert body["command"] == "echo CANARY_2026"
    assert body["output"] == "CANARY_2026"


def test_emit_returns_stored_redacted_body(tmp_path: Path) -> None:
    """C001 (2): return value is the stored body, already redacted."""

    log = EventLog("contract-run", tmp_path / "events.jsonl")
    body = log.emit(
        "observation",
        step_id="aia-03",
        api_key="SECRET_VAL",
    )
    assert isinstance(body, dict)
    # Sensitive keys are masked in the returned body (first 4 chars survive).
    assert body["api_key"] == "SECR"
    # The returned body equals the persisted JSONL line byte-for-byte in
    # content: same event, same redaction, same content hash.
    persisted = _last_persisted(tmp_path / "events.jsonl")
    assert persisted == body


def test_emit_contract_does_not_define_fragment_format(tmp_path: Path) -> None:
    """C001 (3): no evidence-fragment format is mandated.

    ``emit`` stores arbitrary **fields as-is and adds no format-defining
    keys beyond the documented base body; the contract therefore stays
    agnostic to any specific evidence-fragment shape.
    """

    log = EventLog("contract-run", tmp_path / "events.jsonl")
    body = log.emit("thought", step_id="aia-01", text="free-form note")
    extra_keys = set(body) - _BASE_KEYS
    assert extra_keys == {"text"}  # only what the caller supplied
    # Body keys are a superset of the base set and nothing more.
    assert _BASE_KEYS <= set(body)


def test_emit_return_body_round_trips_step_id(tmp_path: Path) -> None:
    """C086 regression guard: the assertion hinges on step_id round-trip.

    The step_id passed to ``emit`` must survive unchanged in the returned
    body AND in the persisted event chain, so downstream evidence checks
    can rely on the stored value.
    """

    log = EventLog("contract-run", tmp_path / "events.jsonl")
    body = log.emit("decision", step_id="aia-07", verdict="effective")
    assert body["step_id"] == "aia-07"
    persisted = _last_persisted(tmp_path / "events.jsonl")
    assert persisted["step_id"] == body["step_id"] == "aia-07"


def test_emit_roundtrip_assertion_catches_missing_step_id(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """C001 negative: the guard assertion fails when step_id is stripped.

    The monkeypatch wraps the real ``emit`` and drops ``step_id`` from the
    returned body, so the round-trip property (C086) is broken; the guard
    assertion must then fail, proving the assertion itself has teeth.
    """

    log = EventLog("contract-run", tmp_path / "events.jsonl")
    original_emit = log.emit

    def _strip_step_id(event_type: str, **fields: Any) -> dict[str, Any]:
        body = dict(original_emit(event_type, **fields))
        body.pop("step_id", None)  # break the step_id round-trip property
        return body

    monkeypatch.setattr(log, "emit", _strip_step_id)
    body = log.emit("observation", step_id="aia-03")
    # The tampering took effect: the returned body no longer carries step_id.
    assert "step_id" not in body
    # Same round-trip assertion as in the guard test above — now it must fail
    # (``.get`` keeps this an AssertionError even when the key is absent).
    with pytest.raises(AssertionError):
        assert body.get("step_id") == "aia-03"
