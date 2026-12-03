"""Human approval state machine for controlled evidence changes (D-18 / BC-14).

States: ``submit -> pending -> approve -> approved -> completed``.  Rejection
and timeout terminal states carry no receipt and perform no filesystem writes;
all state lives in memory so a rejected or expired request can never leave an
authorisation artefact behind.  Credentials are matched by SHA-256 digest,
never stored in plain text.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import threading
from datetime import datetime, timedelta, timezone
from typing import Any, Mapping

TIMEOUT_SECONDS = 86400
PENDING = "pending"
APPROVED = "approved"
EXECUTED = "executed"
COMPLETED = "completed"
REJECTED = "rejected"
EXPIRED = "expired"

_lock = threading.RLock()
_requests: dict[str, dict[str, Any]] = {}


class ApprovalError(ValueError):
    """Raised for an invalid transition, a bad credential or a timed-out request."""


def _moment(value: datetime | str | None) -> datetime:
    if value is None:
        return datetime.now(timezone.utc)
    if isinstance(value, str):
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    else:
        parsed = value
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _iso(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _canonical(payload: Any) -> str:
    return json.dumps(
        payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str
    )


def _digest(payload: Any) -> str:
    return hashlib.sha256(_canonical(payload).encode("utf-8")).hexdigest()


def make_credential(payload: Any) -> str:
    """Return the digest a caller must present to approve ``payload``."""
    return _digest(payload)


def _credential_hash(credential: Any) -> str:
    return hashlib.sha256(str(credential).encode("utf-8")).hexdigest()


def _copy(record: Mapping[str, Any]) -> dict[str, Any]:
    return dict(record)


def _lookup(request_id: str) -> dict[str, Any]:
    try:
        return _requests[str(request_id)]
    except KeyError as exc:
        raise ApprovalError(f"unknown approval request: {request_id}") from exc


def reset() -> None:
    """Clear all in-memory state (test seam; performs no filesystem writes)."""
    with _lock:
        _requests.clear()


def submit(
    payload: Any,
    *,
    credential: str | None = None,
    request_id: str | None = None,
    now: datetime | str | None = None,
) -> dict[str, Any]:
    """Create a pending request with a 86400 second expiry."""
    submitted = _moment(now)
    identifier = str(request_id or f"ap-{submitted.strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(3)}")
    digest = _digest(payload)
    presented = str(credential if credential is not None else digest)
    with _lock:
        if identifier in _requests:
            raise ApprovalError(f"approval request already exists: {identifier}")
        record: dict[str, Any] = {
            "request_id": identifier,
            "state": PENDING,
            "payload": payload,
            "digest": digest,
            "credential_hash": _credential_hash(presented),
            "submitted_at": _iso(submitted),
            "expires_at": _iso(submitted + timedelta(seconds=TIMEOUT_SECONDS)),
            "decided_at": "",
            "approver": "",
            "reason": "",
            "receipt": None,
            "events": [
                {
                    "event": "SUBMIT",
                    "request_id": identifier,
                    "ts": _iso(submitted),
                    "state": PENDING,
                }
            ],
        }
        _requests[identifier] = record
        return _copy(record)


def get(request_id: str) -> dict[str, Any]:
    """Return a snapshot of one request."""
    with _lock:
        return _copy(_lookup(request_id))


def verify_credential(request_id: str, credential: Any) -> bool:
    """Compare a presented credential hash under a non-shortcutting comparison."""
    with _lock:
        record = _lookup(request_id)
        if record["state"] not in (APPROVED, EXECUTED, COMPLETED, PENDING):
            return False
        expected = str(record["credential_hash"])
        return hmac.compare_digest(expected, _credential_hash(credential))


def approve(
    request_id: str,
    credential: Any,
    *,
    approver: str = "",
    now: datetime | str | None = None,
) -> dict[str, Any]:
    """Move a pending request to approved when the credential hash matches."""
    moment = _moment(now)
    with _lock:
        record = _lookup(request_id)
        if moment > _moment(record["expires_at"]):
            record["state"] = EXPIRED
            record["receipt"] = None
            record["reason"] = "expired before approval"
            record["events"].append({"event": "TIMEOUT_EXPIRE", "request_id": request_id})
            raise ApprovalError(f"approval request expired: {request_id}")
        if record["state"] != PENDING:
            raise ApprovalError(f"cannot approve state {record['state']}: {request_id}")
        if not hmac.compare_digest(
            str(record["credential_hash"]), _credential_hash(credential)
        ):
            raise ApprovalError(f"credential mismatch for approval request: {request_id}")
        record["state"] = APPROVED
        record["approver"] = str(approver)
        record["decided_at"] = _iso(moment)
        record["receipt"] = {
            "request_id": request_id,
            "credential_hash": str(record["credential_hash"]),
            "file_hash": str(record["digest"]),
            "issued_at": _iso(moment),
        }
        record["events"].extend(
            [
                {"event": "APPROVE", "request_id": request_id, "ts": _iso(moment)},
                {"event": "RECEIPT_ISSUED", "request_id": request_id},
            ]
        )
        return _copy(record)


def reject(
    request_id: str,
    *,
    reason: str = "",
    now: datetime | str | None = None,
) -> dict[str, Any]:
    """Terminate a request without issuing a credential or touching the disk."""
    moment = _moment(now)
    with _lock:
        record = _lookup(request_id)
        if record["state"] != PENDING:
            raise ApprovalError(f"cannot reject state {record['state']}: {request_id}")
        record["state"] = REJECTED
        record["reason"] = str(reason)
        record["decided_at"] = _iso(moment)
        record["receipt"] = None
        record["events"].append(
            {"event": "REJECT", "request_id": request_id, "ts": _iso(moment)}
        )
        return _copy(record)


def expire(
    request_id: str,
    *,
    now: datetime | str | None = None,
    force: bool = False,
) -> dict[str, Any]:
    """Expire a request after 86400 seconds; no receipt and no writes."""
    moment = _moment(now)
    with _lock:
        record = _lookup(request_id)
        if record["state"] not in (PENDING, APPROVED):
            raise ApprovalError(f"cannot expire state {record['state']}: {request_id}")
        if not force and moment < _moment(record["expires_at"]):
            raise ApprovalError(f"approval request is still live: {request_id}")
        record["state"] = EXPIRED
        record["reason"] = "expired"
        record["decided_at"] = _iso(moment)
        record["receipt"] = None
        record["events"].append(
            {"event": "TIMEOUT_EXPIRE", "request_id": request_id, "ts": _iso(moment)}
        )
        return _copy(record)


def execute(
    request_id: str, *, now: datetime | str | None = None
) -> dict[str, Any]:
    """Mark an approved request as executed after verify_credential succeeds."""
    moment = _moment(now)
    with _lock:
        record = _lookup(request_id)
        if record["state"] != APPROVED:
            raise ApprovalError(f"cannot execute state {record['state']}: {request_id}")
        record["state"] = EXECUTED
        record["events"].append(
            {"event": "EXECUTE_DONE", "request_id": request_id, "ts": _iso(moment)}
        )
        return _copy(record)


def complete(
    request_id: str, *, now: datetime | str | None = None
) -> dict[str, Any]:
    """Close an approved or executed request as completed."""
    moment = _moment(now)
    with _lock:
        record = _lookup(request_id)
        if record["state"] not in (APPROVED, EXECUTED):
            raise ApprovalError(f"cannot complete state {record['state']}: {request_id}")
        record["state"] = COMPLETED
        record["events"].append(
            {"event": "FINALIZE", "request_id": request_id, "ts": _iso(moment)}
        )
        return _copy(record)


__all__ = [
    "APPROVED", "COMPLETED", "EXPIRED", "EXECUTED", "PENDING", "REJECTED",
    "TIMEOUT_SECONDS", "ApprovalError", "approve", "complete", "execute",
    "expire", "get", "make_credential", "reject", "reset", "submit",
    "verify_credential",
]
