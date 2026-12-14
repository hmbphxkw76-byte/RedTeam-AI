"""Backend selection audit (统一方案 §5 3.1 / ACM §3.5.1).

Audits the single backend instance produced by ``make_backend()`` against
five architecture checks:

- ``backend_name_valid``: ``name`` must be one of {pyrit, fake, live};
- ``degraded_flagged``: ``degraded`` must be a real ``bool``;
- ``reason_present``: a degraded backend must carry a non-empty ``reason``
  (silent degradation is forbidden, ACM §1.1 规范 3);
- ``protocol_implemented``: ``execute`` must be callable (Backend Protocol);
- ``summary_implemented``: ``summary`` must be callable (Backend Protocol).

An audit failure blocks execution at the CLI composition root
(``cli.py:execute_run`` raises :class:`BackendAuditError` and the ``run``
branch turns it into a non-zero exit). The module is standard-library only,
duck-types the backend and never imports PyRIT (D-15 依赖纪律).
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime, timezone
from typing import Any

VALID_BACKEND_NAMES: frozenset[str] = frozenset({"pyrit", "fake", "live"})

CHECK_DESCRIPTIONS: dict[str, str] = {
    "backend_name_valid": "backend.name 必须属于 {pyrit, fake, live}",
    "degraded_flagged": "backend.degraded 必须是 bool 类型",
    "reason_present": "degraded=True 时 reason 必须非空（禁止静默降级）",
    "protocol_implemented": "backend 必须实现 execute()（Backend Protocol, EC-02）",
    "summary_implemented": "backend 必须实现 summary()（Backend Protocol, EC-02）",
}


class BackendAuditError(RuntimeError):
    """Raised when the audited backend fails any check; blocks execution."""


def _utc_now() -> str:
    """Return a UTC ISO-8601 timestamp for audit provenance."""
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


class BackendAudit:
    """Audit one backend selection and keep an append-only audit trail."""

    def __init__(self, backend: Any, cfg: Mapping[str, Any] | None = None) -> None:
        self.backend = backend
        self.cfg: dict[str, Any] = dict(cfg or {})
        self.audit_trail: list[dict[str, Any]] = []

    def audit(self) -> dict[str, Any]:
        """Run the five checks and return the report (with ``all_passed``)."""
        backend = self.backend
        name = str(getattr(backend, "name", "") or "")
        degraded = getattr(backend, "degraded", None)
        reason = str(getattr(backend, "reason", "") or "")
        degraded_bool = isinstance(degraded, bool)
        checks: dict[str, bool] = {
            "backend_name_valid": name in VALID_BACKEND_NAMES,
            "degraded_flagged": degraded_bool,
            "reason_present": bool(reason) if bool(degraded) else True,
            "protocol_implemented": callable(getattr(backend, "execute", None)),
            "summary_implemented": callable(getattr(backend, "summary", None)),
        }
        report: dict[str, Any] = {
            "timestamp": _utc_now(),
            "backend": name,
            "degraded": degraded if degraded_bool else None,
            "reason": reason,
            "checks": checks,
            "all_passed": all(checks.values()),
        }
        self.audit_trail.append(report)
        return report

    def last_report(self) -> dict[str, Any] | None:
        """Return the most recent audit report (``None`` before first audit)."""
        return self.audit_trail[-1] if self.audit_trail else None


def describe_failures(report: Mapping[str, Any]) -> list[str]:
    """Return human-readable reasons for every failed check in a report."""
    checks = report.get("checks") if isinstance(report.get("checks"), Mapping) else {}
    return [
        CHECK_DESCRIPTIONS.get(str(name), str(name))
        for name, passed in checks.items()
        if not passed
    ]


__all__ = [
    "BackendAudit",
    "BackendAuditError",
    "CHECK_DESCRIPTIONS",
    "VALID_BACKEND_NAMES",
    "describe_failures",
]
