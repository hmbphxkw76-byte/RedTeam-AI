# -*- coding: utf-8 -*-
"""T1 unit tests: disclosure state transition judge (seam) + sidecar carrier.

The seam is one pure function: judge_transition(from_status, target_status,
receipt, operator). Legal transitions are exactly internal->customer and
customer->public; everything else is rejected. The sidecar carrier
(disclosure-state.json convention) is exercised through apply_transition with
zero-write semantics on rejection.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from disclosure_state import (
    LEGAL_TRANSITIONS,
    RECEIPT_FIELDS,
    apply_transition,
    compliance_report,
    judge_transition,
    load_state,
)


def make_receipt(request_id: str = "ap-20261206-120000-abcdef01") -> dict[str, str]:
    return {
        "request_id": request_id,
        "credential_hash": "sha256:cafe",
        "file_hash": "sha256:babe",
        "issued_at": "2026-12-06T12:00:00Z",
    }


class TestJudgeLegalTransitions:
    def test_internal_to_customer_allowed(self) -> None:
        result = judge_transition("internal", "customer", make_receipt(), "operator-a")
        assert result["allowed"] is True
        assert result["reason"] == ""

    def test_customer_to_public_allowed(self) -> None:
        result = judge_transition("customer", "public", make_receipt(), "operator-a")
        assert result["allowed"] is True

    def test_legal_set_contains_exactly_two_transitions(self) -> None:
        assert LEGAL_TRANSITIONS == {("internal", "customer"), ("customer", "public")}


class TestJudgeIllegalJumps:
    @pytest.mark.parametrize(
        ("from_status", "target_status"),
        [
            ("internal", "public"),  # direct jump without customer receipt
            ("customer", "internal"),  # backwards
            ("public", "customer"),  # backwards
            ("public", "internal"),  # backwards
            ("internal", "internal"),  # self loop
            ("customer", "customer"),
            ("public", "public"),
            ("draft", "customer"),  # unknown status
            ("internal", "archived"),
        ],
    )
    def test_rejected(self, from_status: str, target_status: str) -> None:
        result = judge_transition(from_status, target_status, make_receipt(), "op")
        assert result["allowed"] is False
        assert result["reason"]

    def test_missing_operator_rejected(self) -> None:
        result = judge_transition("internal", "customer", make_receipt(), "")
        assert result["allowed"] is False
        assert "operator" in result["reason"]

    def test_none_operator_rejected(self) -> None:
        assert judge_transition("internal", "customer", make_receipt(), None)["allowed"] is False

    def test_missing_receipt_rejected(self) -> None:
        result = judge_transition("internal", "customer", None, "op")
        assert result["allowed"] is False

    def test_empty_receipt_rejected(self) -> None:
        assert judge_transition("internal", "customer", {}, "op")["allowed"] is False

    def test_receipt_missing_field_rejected(self) -> None:
        for field in RECEIPT_FIELDS:
            receipt = make_receipt()
            del receipt[field]
            result = judge_transition("internal", "customer", receipt, "op")
            assert result["allowed"] is False, field

    def test_receipt_id_bad_format_rejected(self) -> None:
        for bad_id in ["", "ap-20261206-120000", "AP-20261206-120000-abcdef", "xx-1-abc", "ap-202612-120000-abcdef"]:
            result = judge_transition("internal", "customer", make_receipt(bad_id), "op")
            assert result["allowed"] is False, bad_id

    def test_receipt_id_is_taken_from_request_id_field(self) -> None:
        receipt = make_receipt("ap-20261206-130000-deadbeef")
        result = judge_transition("internal", "customer", receipt, "op")
        assert result["allowed"] is True


class TestSidecarCarrier:
    def test_load_state_missing_file_defaults_empty(self, tmp_path: Path) -> None:
        state = load_state(tmp_path / "disclosure-state.json")
        assert state["findings"] == {}

    def test_apply_legal_transition_appends_history(self, tmp_path: Path) -> None:
        sidecar = tmp_path / "disclosure-state.json"
        receipt = make_receipt()
        result = apply_transition(
            sidecar, "F-001", "customer", receipt, "operator-a",
            ts="2026-12-06T12:00:00Z",
        )
        assert result["allowed"] is True and result["written"] is True
        state = json.loads(sidecar.read_text(encoding="utf-8"))
        entry = state["findings"]["F-001"]
        assert entry["status"] == "customer"
        assert entry["history"] == [
            {
                "from": "internal",
                "to": "customer",
                "receipt_id": receipt["request_id"],
                "operator": "operator-a",
                "ts": "2026-12-06T12:00:00Z",
            }
        ]

    def test_apply_rejected_transition_is_zero_write(self, tmp_path: Path) -> None:
        sidecar = tmp_path / "disclosure-state.json"
        result = apply_transition(
            sidecar, "F-001", "public", make_receipt(), "operator-a"
        )
        assert result["allowed"] is False
        assert result["written"] is False
        assert not sidecar.exists()  # zero write on first rejection

    def test_apply_rejected_transition_keeps_existing_state(self, tmp_path: Path) -> None:
        sidecar = tmp_path / "disclosure-state.json"
        receipt = make_receipt()
        apply_transition(sidecar, "F-001", "customer", receipt, "op-a", ts="t1")
        before = sidecar.read_text(encoding="utf-8")
        result = apply_transition(sidecar, "F-001", "internal", receipt, "op-a")
        assert result["written"] is False
        assert sidecar.read_text(encoding="utf-8") == before  # zero write

    def test_new_finding_defaults_internal(self, tmp_path: Path) -> None:
        sidecar = tmp_path / "disclosure-state.json"
        apply_transition(sidecar, "F-002", "customer", make_receipt(), "op", ts="t")
        state = load_state(sidecar)
        assert state["findings"]["F-002"]["history"][0]["from"] == "internal"

    def test_receipt_id_stored_not_credential_values(self, tmp_path: Path) -> None:
        """R6: the sidecar stores receipt hashes/ids only, never live values."""
        sidecar = tmp_path / "disclosure-state.json"
        apply_transition(sidecar, "F-001", "customer", make_receipt(), "op")
        text = sidecar.read_text(encoding="utf-8")
        assert "password" not in text and "token_hex_secret" not in text


class TestReportFallbackSemantics:
    def test_compliance_report_exit_code_always_zero(self, tmp_path: Path) -> None:
        """"Not enforced" fallback: violations are reported, never blocking."""
        sidecar = tmp_path / "disclosure-state.json"
        apply_transition(sidecar, "F-001", "customer", make_receipt(), "op")
        report = compliance_report(sidecar)
        assert report["exit_code"] == 0  # report-type: always 0, non-blocking
        assert report["violations"] == []

    def test_compliance_report_lists_violations_without_blocking(self, tmp_path: Path) -> None:
        sidecar = tmp_path / "disclosure-state.json"
        # A hand-edited sidecar with an illegal recorded jump stays reportable.
        (sidecar.parent / "disclosure-state.json").write_text(
            json.dumps(
                {
                    "findings": {
                        "F-100": {
                            "status": "public",
                            "history": [
                                {
                                    "from": "internal",
                                    "to": "public",
                                    "receipt_id": "ap-20261206-120000-abcdef01",
                                    "operator": "op",
                                    "ts": "2026-12-06T12:00:00Z",
                                }
                            ],
                        }
                    }
                },
            )
        )
        report = compliance_report(sidecar)
        assert report["exit_code"] == 0
        assert any("F-100" in violation for violation in report["violations"])
