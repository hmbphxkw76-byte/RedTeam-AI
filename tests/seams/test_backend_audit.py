"""BackendAudit 五项检查行为级断言（统一方案 §5 3.1 / ACM §3.5.1）。"""

from __future__ import annotations

from typing import Any

from arsenal.governance.backend_audit import BackendAudit, BackendAuditError, describe_failures
from arsenal.backends import FakeBackend


class _BareBackend:
    """最小 backend 替身：仅携带审计所需的属性。"""

    def __init__(
        self, name: str, degraded: Any, reason: str = "", *, with_protocol: bool = True
    ) -> None:
        self.name = name
        self.degraded = degraded
        self.reason = reason
        if with_protocol:
            self.execute = lambda spec: None  # type: ignore[method-assign]
            self.summary = lambda: {}  # type: ignore[method-assign]


def test_valid_backend_passes_all_five_checks() -> None:
    report = BackendAudit(FakeBackend()).audit()
    assert report["all_passed"] is True
    assert report["backend"] == "fake"
    assert all(report["checks"].values())
    assert len(report["checks"]) == 5


def test_degraded_with_reason_passes_reason_present() -> None:
    report = BackendAudit(FakeBackend(reason="PyRIT is not installed")).audit()
    assert report["all_passed"] is True
    assert report["degraded"] is True
    assert report["checks"]["reason_present"] is True


def test_degraded_without_reason_fails_reason_present() -> None:
    report = BackendAudit(_BareBackend("fake", True, "")).audit()
    assert report["all_passed"] is False
    assert report["checks"]["reason_present"] is False
    failures = describe_failures(report)
    assert failures == ["degraded=True 时 reason 必须非空（禁止静默降级）"]


def test_unknown_name_and_missing_protocol_fail() -> None:
    report = BackendAudit(_BareBackend("gpt-bot", False, with_protocol=False)).audit()
    assert report["checks"]["backend_name_valid"] is False
    assert report["checks"]["protocol_implemented"] is False
    assert report["checks"]["summary_implemented"] is False
    assert report["all_passed"] is False


def test_non_bool_degraded_fails_degraded_flagged() -> None:
    report = BackendAudit(_BareBackend("fake", "yes")).audit()
    assert report["checks"]["degraded_flagged"] is False
    assert report["degraded"] is None


def test_audit_trail_appends_every_run() -> None:
    audit = BackendAudit(FakeBackend())
    audit.audit()
    audit.audit()
    assert len(audit.audit_trail) == 2
    assert audit.last_report() is audit.audit_trail[-1]


def test_error_type_is_importable_for_cli_gate() -> None:
    # CLI 阻断 seam 依赖的异常类型存在且可实例化（fail-closed 契约）。
    assert issubclass(BackendAuditError, RuntimeError)
