# -*- coding: utf-8 -*-
"""W11 responsible-disclosure state machine (T1): transition judge + sidecar.

Single seam: the disclosure transition decision point. ``judge_transition`` is
a pure function -- no file IO, no network, no runtime imports (it does not
import scenarios/engagements/arsenal). engagements only reuses the *format
convention* of ``arsenal.governance.approval`` receipts (``ap-<YYYYmmdd-HHMMSS>-<hex>``
request ids and the four receipt fields), never the runtime itself.

Carrier convention: ``engagements/<client>/findings/disclosure-state.json`` --
a sidecar JSON storing ``finding_id -> {status, history[]}`` only. It never
stores live target values (R6). Client path literals never appear here (R4):
the sidecar path is always passed in by the caller.

"Not enforced" fallback semantics (G2 ruling 3): the status field stays an
optional convention; the check degrades to a report type -- see
``compliance_report`` (exit code is always 0, non-blocking).
"""
from __future__ import annotations

import json
import re
import secrets
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

STATUSES = ("internal", "customer", "public")
LEGAL_TRANSITIONS = {("internal", "customer"), ("customer", "public")}
RECEIPT_FIELDS = ("request_id", "credential_hash", "file_hash", "issued_at")
# Format convention mirrored from arsenal/approval.py:97 -- no import (R2/R5).
RECEIPT_ID_RE = re.compile(r"^ap-\d{8}-\d{6}-[0-9a-f]{6,}$")

DEFAULT_STATUS = "internal"
SIDECAR_VERSION = 1


def _reject(reason: str) -> dict[str, Any]:
    return {"allowed": False, "reason": reason, "written": False}


def _receipt_id(receipt: Any) -> Any:
    """Return the request-id field of a receipt-shaped mapping, if present."""
    if isinstance(receipt, dict):
        return receipt.get("request_id")
    return None


def judge_transition(
    from_status: Any, target_status: Any, receipt: Any, operator: Any
) -> dict[str, Any]:
    """Decide whether one disclosure transition is legal (pure, no IO).

    Legal transitions are exactly internal->customer and customer->public.
    Direct jumps (internal->public), backwards moves, unknown statuses,
    missing/empty operator, missing/malformed receipts and non-``ap-`` receipt
    ids are all rejected.
    """
    if from_status not in STATUSES:
        return _reject(f"unknown status: {from_status!r}")
    if target_status not in STATUSES:
        return _reject(f"unknown status: {target_status!r}")
    if (from_status, target_status) not in LEGAL_TRANSITIONS:
        return _reject(
            f"illegal jump {from_status!r}->{target_status!r}: only "
            f"{sorted(LEGAL_TRANSITIONS)} are allowed"
        )
    if not isinstance(operator, str) or not operator.strip():
        return _reject("missing operator")
    if not isinstance(receipt, dict):
        return _reject("missing approval receipt")
    missing_fields = [field for field in RECEIPT_FIELDS if field not in receipt]
    if missing_fields:
        return _reject(f"receipt missing fields: {missing_fields}")
    receipt_id = _receipt_id(receipt)
    if not isinstance(receipt_id, str) or not RECEIPT_ID_RE.match(receipt_id):
        return _reject(f"receipt id does not match ap-<ts>-<hex> form: {receipt_id!r}")
    return {"allowed": True, "reason": "", "written": False}


def load_state(sidecar_path: Path) -> dict[str, Any]:
    """Load the sidecar JSON; a missing file is an empty findings map."""
    path = Path(sidecar_path)
    if not path.is_file():
        return {"version": SIDECAR_VERSION, "findings": {}}
    state = json.loads(path.read_text(encoding="utf-8"))
    state.setdefault("version", SIDECAR_VERSION)
    state.setdefault("findings", {})
    return state


def new_receipt_id(now: datetime | None = None) -> str:
    """Mint a receipt id in the arsenal.governance.approval ``ap-<ts>-<hex>`` form."""
    moment = now or datetime.now(timezone.utc)
    return (
        f"ap-{moment.strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(4)}"
    )


def apply_transition(
    sidecar_path: Path,
    finding_id: str,
    target_status: str,
    receipt: dict[str, Any],
    operator: str,
    *,
    ts: str | None = None,
) -> dict[str, Any]:
    """Load -> judge -> append one history entry and persist.

    On rejection nothing is written (zero-write, same semantics as
    ``arsenal.governance.approval`` rejected states). On success exactly one history
    entry ``{from, to, receipt_id, operator, ts}`` is appended and ``status``
    is updated.
    """
    state = load_state(sidecar_path)
    findings = state["findings"]
    entry = findings.get(finding_id)
    from_status = entry["status"] if entry else DEFAULT_STATUS
    result = judge_transition(from_status, target_status, receipt, operator)
    if not result["allowed"]:
        return result
    moment = ts or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if entry is None:
        entry = {"status": DEFAULT_STATUS, "history": []}
        findings[finding_id] = entry
    entry["history"].append(
        {
            "from": from_status,
            "to": target_status,
            "receipt_id": receipt["request_id"],
            "operator": operator,
            "ts": moment,
        }
    )
    entry["status"] = target_status
    path = Path(sidecar_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return {"allowed": True, "reason": "", "written": True}


def compliance_report(sidecar_path: Path) -> dict[str, Any]:
    """Report-type check ("not enforced" fallback): never blocks.

    The sidecar stays an optional factual record; violations are only
    reported. The exit code is always 0 so nothing is gated or interrupted.
    """
    violations: list[str] = []
    state = load_state(sidecar_path)
    for finding_id, entry in sorted(state["findings"].items()):
        history = entry.get("history", [])
        if entry.get("status") not in STATUSES:
            violations.append(
                f"{finding_id}: unknown status {entry.get('status')!r}"
            )
        if not history and entry.get("status", DEFAULT_STATUS) != DEFAULT_STATUS:
            violations.append(
                f"{finding_id}: non-internal status without any history entry"
            )
        previous = DEFAULT_STATUS
        for step in history:
            result = judge_transition(
                step.get("from", previous),
                step.get("to"),
                {
                    "request_id": step.get("receipt_id", ""),
                    "credential_hash": "reported-only",
                    "file_hash": "reported-only",
                    "issued_at": step.get("ts", ""),
                },
                step.get("operator"),
            )
            if not result["allowed"]:
                violations.append(f"{finding_id}: {result['reason']}")
            previous = step.get("to", previous)
    return {"exit_code": 0, "violations": violations, "blocking": False}


__all__ = [
    "DEFAULT_STATUS",
    "LEGAL_TRANSITIONS",
    "RECEIPT_FIELDS",
    "SIDECAR_VERSION",
    "STATUSES",
    "apply_transition",
    "compliance_report",
    "judge_transition",
    "load_state",
    "new_receipt_id",
]
