# -*- coding: utf-8 -*-
"""T2 acceptance tests: illegal-jump rejection, legal chain, R4 leak scan,
report-type fallback semantics and no-exfiltration lock for W11.

Freeze acceptance clauses (see .planning/spec-pipeline/w11/input-freeze.md):
1. illegal status jumps are rejected (e.g. internal->public without a customer
   receipt) with zero writes;
2. tests/gates/architecture/test_boundary_directions.py stays green (R4/R6 no regression);
3. the legal chain internal->customer->public leaves one history entry per
   transition and correct statuses;
4. no auto-exfiltration anywhere in the diff.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

from disclosure_state import (
    apply_transition,
    compliance_report,
    judge_transition,
    load_state,
)


def _receipt(request_id: str = "ap-20261206-120000-abcdef01") -> dict[str, str]:
    return {
        "request_id": request_id,
        "credential_hash": "sha256:cafe",
        "file_hash": "sha256:babe",
        "issued_at": "2026-12-06T12:00:00Z",
    }


def _load_boundary_gate() -> object:
    """Load tests/gates/architecture/test_boundary_directions.py as a module for R4 reuse."""
    spec = importlib.util.spec_from_file_location(
        "boundary_directions_gate",
        Path(__file__).resolve().parents[1] / "gates" / "architecture" / "test_boundary_directions.py",
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class TestAcceptanceIllegalJumps:
    """Freeze clause 1: illegal jumps rejected, zero writes."""

    def test_internal_to_public_without_customer_receipt_rejected(self, tmp_path: Path) -> None:
        sidecar = tmp_path / "disclosure-state.json"
        result = apply_transition(sidecar, "F-001", "public", _receipt(), "op-a")
        assert result["allowed"] is False
        assert result["written"] is False
        assert not sidecar.exists()

    def test_backwards_customer_to_internal_rejected(self, tmp_path: Path) -> None:
        sidecar = tmp_path / "disclosure-state.json"
        apply_transition(sidecar, "F-001", "customer", _receipt(), "op-a", ts="t1")
        before = sidecar.read_text(encoding="utf-8")
        result = apply_transition(sidecar, "F-001", "internal", _receipt(), "op-a")
        assert result["allowed"] is False and result["written"] is False
        assert sidecar.read_text(encoding="utf-8") == before

    def test_backwards_public_to_customer_rejected(self, tmp_path: Path) -> None:
        sidecar = tmp_path / "disclosure-state.json"
        apply_transition(sidecar, "F-001", "customer", _receipt(), "op-a", ts="t1")
        apply_transition(sidecar, "F-001", "public", _receipt(), "op-a", ts="t2")
        before = sidecar.read_text(encoding="utf-8")
        result = apply_transition(sidecar, "F-001", "customer", _receipt(), "op-a")
        assert result["allowed"] is False and result["written"] is False
        assert sidecar.read_text(encoding="utf-8") == before

    def test_empty_receipt_rejected(self) -> None:
        assert judge_transition("internal", "customer", {}, "op-a")["allowed"] is False
        assert judge_transition("internal", "customer", None, "op-a")["allowed"] is False

    def test_empty_operator_rejected(self) -> None:
        assert judge_transition("internal", "customer", _receipt(), "")["allowed"] is False


class TestAcceptanceLegalChain:
    """Freeze clause 3: legal chain leaves one history entry per transition."""

    def test_full_chain_internal_customer_public(self, tmp_path: Path) -> None:
        sidecar = tmp_path / "disclosure-state.json"
        r1 = _receipt("ap-20261206-120000-abcdef01")
        r2 = _receipt("ap-20261206-130000-deadbeef")
        assert apply_transition(
            sidecar, "F-001", "customer", r1, "op-a", ts="2026-12-06T12:00:00Z"
        )["allowed"] is True
        assert apply_transition(
            sidecar, "F-001", "public", r2, "op-b", ts="2026-12-06T13:00:00Z"
        )["allowed"] is True
        state = load_state(sidecar)
        entry = state["findings"]["F-001"]
        assert entry["status"] == "public"
        assert len(entry["history"]) == 2
        assert entry["history"][0] == {
            "from": "internal",
            "to": "customer",
            "receipt_id": "ap-20261206-120000-abcdef01",
            "operator": "op-a",
            "ts": "2026-12-06T12:00:00Z",
        }
        assert entry["history"][1]["from"] == "customer"
        assert entry["history"][1]["to"] == "public"


class TestAcceptanceR4ZeroLeak:
    """Freeze clause 2/R4: the sidecar carries finding ids only; the R4 scan
    over the repository reports zero client-path leaks."""

    def test_sidecar_contains_finding_ids_only(self, tmp_path: Path) -> None:
        sidecar = tmp_path / "disclosure-state.json"
        apply_transition(sidecar, "F-001", "customer", _receipt(), "op-a", ts="t1")
        apply_transition(sidecar, "F-001", "public", _receipt(), "op-b", ts="t2")
        state = load_state(sidecar)
        assert set(state.keys()) <= {"version", "findings"}
        for finding_id, entry in state["findings"].items():
            assert set(entry.keys()) == {"status", "history"}
            for step in entry["history"]:
                assert set(step.keys()) == {
                    "from", "to", "receipt_id", "operator", "ts",
                }
        # No client path literals anywhere in the sidecar payload (R4).
        text = json.dumps(state)
        assert "engagements/" not in text
        assert "targets/" not in text and "scope.md" not in text

    def test_repo_wide_r4_scan_reports_zero_violations(self) -> None:
        gate = _load_boundary_gate()
        for client in gate._client_dirs():
            needle = f"engagements/{client.name}/"
            for path in gate._walk(gate.ROOT):
                resolved = path.resolve()
                if client in resolved.parents or resolved == client:
                    continue
                if resolved in gate.R4_ALLOWLIST:
                    continue
                text = path.read_text(encoding="utf-8", errors="replace")
                assert needle not in text, f"R4 violated in {path}"


class TestAcceptanceFallbackSemantics:
    """G2 ruling 3: "not enforced" fallback = report type, exit code always 0."""

    def test_report_type_check_never_blocks(self, tmp_path: Path) -> None:
        sidecar = tmp_path / "disclosure-state.json"
        apply_transition(sidecar, "F-001", "customer", _receipt(), "op-a", ts="t1")
        report = compliance_report(sidecar)
        assert report["exit_code"] == 0 and report["blocking"] is False
        assert report["violations"] == []


class TestAcceptanceNoExfiltration:
    """Freeze clause 4: no network / outbound calls in the new module."""

    def test_judge_module_imports_nothing_network_related(self) -> None:
        source = (
            Path(__file__).resolve().parent / "disclosure_state.py"
        ).read_text(encoding="utf-8")
        forbidden = ("socket", "urllib", "http", "requests", "subprocess", "smtplib")
        for name in forbidden:
            assert f"import {name}" not in source, name
            assert f"from {name}" not in source, name
