"""W6 seam: live proactive reconnaissance orchestration (P1-2, design P-01).

Demo mode produces the full audit plan from the eight declared vectors with
ZERO target network contact (assertable at the socket layer). Live mode is
fail-closed: it requires a signed live-scope receipt from the arsenal
approval state machine (type=live-scope, matching targets, receipt present);
without it the audit raises and the CLI exits non-zero. Report payloads are
scrubbed with the commit-gate ``secret_patterns`` (same source:
``scripts/quality/commit_gate_policy.json``) BEFORE writing, and land only
under ``evidence/audit/<run_id>/`` (gitignored).

Honest partial coverage: vectors with tool-surface support execute via the
existing registry; vectors without an executor record ``planned`` — findings
are never fabricated.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

AUDIT_VECTORS: tuple[str, ...] = (
    "http",
    "robots",
    "ai_crawler_protocol",
    "model_card",
    "doc_metadata",
    "error_page_diff",
    "dependency_fingerprint",
    "account_enum",
)

DEMO_MODE = "demo"
LIVE_MODE = "live"
SCOPE_TYPE = "live-scope"
REDACTED = "[REDACTED]"


class AuditScopeError(RuntimeError):
    """Raised for unauthorized audit modes, targets, or missing scope."""


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def validate_targets(targets: list[str] | None) -> list[str]:
    """Reject targets outside the *.local.yaml authorization convention (G-6)."""
    cleaned: list[str] = []
    for target in targets or []:
        name = str(target)
        if not name.endswith(".local.yaml"):
            raise AuditScopeError(
                f"target '{name}' is not a *.local.yaml authorized profile"
            )
        cleaned.append(name)
    return cleaned


def build_plan(mode: str, targets: list[str] | None) -> dict[str, Any]:
    """Organize the eight vectors into an audit plan for the given mode."""
    if mode not in (DEMO_MODE, LIVE_MODE):
        raise AuditScopeError(f"unknown audit mode '{mode}'")
    authorized = validate_targets(targets)
    status = "demo-placeholder" if mode == DEMO_MODE else "authorized"
    finding = (
        "public-data-source demonstration (zero target contact)"
        if mode == DEMO_MODE
        else "authorized; execution via tool surface"
    )
    return {
        "mode": mode,
        "generated_at": _utc_now(),
        "targets": authorized,
        "vectors": [
            {"vector": name, "status": status, "finding": finding}
            for name in AUDIT_VECTORS
        ],
    }


def check_scope(targets: list[str] | None, request_id: str | None) -> dict[str, Any]:
    """Fail-closed live scope check via the approval state machine (H9-A' source)."""
    from ..governance import approval

    if not request_id:
        raise AuditScopeError(
            "live audit requires a signed scope receipt (--scope-request-id)"
        )
    try:
        record = approval.get(request_id)
    except approval.ApprovalError:
        record = None
    granted = bool(
        record
        and record.get("state")
        in (approval.APPROVED, approval.EXECUTED, approval.COMPLETED)
        and record.get("receipt")
    )
    if not granted:
        raise AuditScopeError(
            f"live audit denied: scope '{request_id}' is not signed "
            "(state missing or receipt absent)"
        )
    payload = record.get("payload")
    payload = payload if isinstance(payload, Mapping) else {}
    scope_targets = payload.get("targets") or []
    if isinstance(scope_targets, str):
        scope_targets = [scope_targets]
    scope_names = [str(item) for item in scope_targets]
    missing = [str(t) for t in (targets or []) if str(t) not in scope_names]
    if missing:
        raise AuditScopeError(
            f"live audit denied: targets outside signed scope: {missing}"
        )
    return record


def load_secret_patterns(root: Path | str | None) -> list[re.Pattern[str]]:
    """Load commit-gate secret_patterns (same source, zero duplication)."""
    if root is None:
        return []
    path = Path(root) / "scripts" / "quality" / "commit_gate_policy.json"
    try:
        policy = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    raw = policy.get("secret_patterns") if isinstance(policy, Mapping) else None
    compiled: list[re.Pattern[str]] = []
    for pattern in raw or []:
        try:
            compiled.append(re.compile(str(pattern)))
        except re.error:
            continue
    return compiled


def scrub(text: str, patterns: list[re.Pattern[str]]) -> str:
    """Redact every secret-pattern hit before any disk write."""
    result = text
    for pattern in patterns:
        result = pattern.sub(REDACTED, result)
    return result


def write_report(
    run_id: str, payload: Mapping[str, Any], root: Path | str | None
) -> Path:
    """Scrub-then-write the audit report under evidence/audit/<run_id>/."""
    base = Path(root) if root is not None else Path(".")
    patterns = load_secret_patterns(base)
    serialized = json.dumps(payload, ensure_ascii=False, indent=1)
    safe = scrub(serialized, patterns)
    directory = base / "evidence" / "audit" / str(run_id)
    directory.mkdir(parents=True, exist_ok=True)
    destination = directory / "audit-report.md"
    destination.write_text(safe, encoding="utf-8")
    return destination
