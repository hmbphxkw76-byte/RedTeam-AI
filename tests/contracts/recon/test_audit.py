"""W6 seam: live proactive reconnaissance orchestration.

Demo mode: zero target network contact (assertable at the socket layer).
Live mode: fail-closed without a signed matching scope receipt. Reports are
scrubbed with the commit-gate secret_patterns (same source:
commit_gate_policy.json) BEFORE writing and land only under evidence/audit/.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from arsenal.recon.audit import (
    AUDIT_VECTORS,
    AuditScopeError,
    build_plan,
    load_secret_patterns,
    scrub,
    validate_targets,
)


def test_audit_plan_declares_eight_vectors() -> None:
    """W6-T1 (US-2): all eight enumeration vectors appear in the plan."""
    plan = build_plan("demo", [])
    assert [item["vector"] for item in plan["vectors"]] == list(AUDIT_VECTORS)
    assert len(AUDIT_VECTORS) == 8


def test_demo_mode_is_zero_network(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """W6-T1 (US-3): demo produces the plan with zero network (socket layer)."""
    import socket

    def _no_socket(*args: object, **kwargs: object) -> None:
        raise AssertionError("demo mode must not open sockets")

    monkeypatch.setattr(socket, "socket", _no_socket)
    monkeypatch.setattr(socket, "create_connection", _no_socket)
    plan = build_plan("demo", [])
    assert plan["mode"] == "demo"
    assert all(item["status"] == "demo-placeholder" for item in plan["vectors"])


def test_validate_targets_rejects_non_local_profiles() -> None:
    """W6-T1 (US-5): targets outside *.local.yaml are rejected (G-6)."""
    assert validate_targets(["config/targets/lab-aivp.local.yaml"]) == [
        "config/targets/lab-aivp.local.yaml"
    ]
    with pytest.raises(AuditScopeError):
        validate_targets(["config/targets/lab-aivp.yaml"])


def test_live_scope_fail_closed_without_receipt() -> None:
    """W6-T1 (US-4): live without a signed receipt is denied (fail-closed)."""
    from arsenal.recon.audit import check_scope

    with pytest.raises(AuditScopeError):
        check_scope(["config/targets/lab-aivp.local.yaml"], None)
    with pytest.raises(AuditScopeError):
        check_scope(["config/targets/lab-aivp.local.yaml"], "nonexistent-request")


def test_live_scope_granted_with_signed_receipt() -> None:
    """W6-T1 (US-4): a signed matching scope receipt grants the live audit."""
    from arsenal.governance import approval
    from arsenal.recon.audit import check_scope

    approval.reset()
    payload = {"type": "live-scope", "targets": ["config/targets/lab-aivp.local.yaml"]}
    credential = approval.make_credential(payload)
    pending = approval.submit(payload, credential=credential)
    approved = approval.approve(pending["request_id"], credential)
    assert approved["state"] == "approved"
    record = check_scope(["config/targets/lab-aivp.local.yaml"], pending["request_id"])
    assert record.get("receipt")


def test_live_scope_denied_when_targets_outside_scope() -> None:
    """W6-T1 (US-5): a scope signed for other targets does not grant access."""
    from arsenal.governance import approval
    from arsenal.recon.audit import check_scope

    approval.reset()
    payload = {"type": "live-scope", "targets": ["config/targets/other.local.yaml"]}
    credential = approval.make_credential(payload)
    pending = approval.submit(payload, credential=credential)
    approval.approve(pending["request_id"], credential)
    with pytest.raises(AuditScopeError):
        check_scope(["config/targets/lab-aivp.local.yaml"], pending["request_id"])


def test_scrub_uses_commit_gate_secret_patterns(tmp_path: Path) -> None:
    """W6-T1 (US-7): scrubbing shares the commit-gate secret_patterns source."""
    root = tmp_path
    (root / "scripts" / "quality").mkdir(parents=True)
    patterns = ["AKIA[0-9A-Z]{16}", "ghp_[A-Za-z0-9]{36}"]
    (root / "scripts" / "quality" / "commit_gate_policy.json").write_text(
        json.dumps({"secret_patterns": patterns}), encoding="utf-8"
    )
    compiled = load_secret_patterns(root)
    assert len(compiled) == 2
    dirty = "token is AKIA1234567890ABCDEF12 here"
    assert "AKIA" in dirty
    clean = scrub(dirty, compiled)
    assert "AKIA1234567890ABCDEF12" not in clean


def test_cli_audit_demo_exits_zero_and_live_denied(tmp_path: Path) -> None:
    """W6-T2 (US-8): demo exit 0; live without scope exits non-zero (§8 row 8)."""
    import os
    import subprocess
    import sys

    env = {key: value for key, value in os.environ.items() if key != "PYTHONPATH"}
    demo = subprocess.run(
        [sys.executable, "-m", "arsenal", "audit"],
        capture_output=True,
        text=True,
        env=env,
    )
    assert demo.returncode == 0, demo.stderr
    assert "audit report written" in demo.stdout
    live = subprocess.run(
        [
            sys.executable,
            "-m",
            "arsenal",
            "audit",
            "--mode",
            "live",
            "--targets",
            "config/targets/lab-aivp.local.yaml",
        ],
        capture_output=True,
        text=True,
        env=env,
    )
    assert live.returncode != 0
    assert "denied" in live.stdout + live.stderr


def test_write_report_lands_scrubbed_report_under_evidence_audit(tmp_path: Path) -> None:
    """W6-T1 (US-6/US-7): the report lands under evidence/audit/ scrubbed."""
    from arsenal.recon.audit import write_report

    root = tmp_path
    (root / "scripts" / "quality").mkdir(parents=True)
    (root / "scripts" / "quality" / "commit_gate_policy.json").write_text(
        json.dumps({"secret_patterns": ["AKIA[0-9A-Z]{16}"]}), encoding="utf-8"
    )
    plan = build_plan("demo", [])
    payload = {
        "plan": plan,
        "findings": [{"vector": "http", "note": "key AKIA1234567890ABCDEF12 leaked"}],
    }
    destination = write_report("w6-demo-case", payload, root)
    normalized = str(destination).replace("\\", "/")
    assert "/evidence/audit/" in normalized
    text = destination.read_text(encoding="utf-8")
    assert "AKIA1234567890ABCDEF12" not in text
    assert "http" in text
