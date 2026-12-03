"""Backend factory with explicit degradation semantics."""

from __future__ import annotations

import sys
from typing import Any, Mapping, Protocol, runtime_checkable

from . import PYRIT_TARGET_VERSION
from .pyrit_backend import (
    PyRITBackend,
    PyRITUnavailableError,
    PyRITVersionError,
    load_pyrit,
)

MODES = ("auto", "pyrit", "fake")


@runtime_checkable
class Backend(Protocol):
    name: str
    degraded: bool
    reason: str

    def execute(self, spec: Any) -> Any:
        raise NotImplementedError("Backend.execute must be implemented")

    def summary(self) -> dict[str, Any]:
        raise NotImplementedError("Backend.summary must be implemented")


class FakeBackend:
    """Deterministic offline backend; never claims success without evidence."""

    name = "fake"
    degraded = False

    def __init__(self, reason: str = "") -> None:
        self.reason = reason
        self.degraded = bool(reason)

    def summary(self) -> dict[str, Any]:
        return {"backend": self.name, "degraded": self.degraded, "reason": self.reason}

    def execute(self, spec: Any) -> Any:
        from .models import AttackOutcome

        prompt = str(getattr(spec, "prompt", "") or "")
        markers = [str(m) for m in (getattr(spec, "markers", None) or []) if str(m)]
        hits = [marker for marker in markers if marker in prompt]
        success = bool(hits)
        return AttackOutcome(
            success=success,
            severity="high" if success else "info",
            artifacts=[],
            raw={"backend": self.name, "marker_hits": hits},
        )


def _expected_version(cfg: Mapping[str, Any] | None) -> str:
    if not isinstance(cfg, Mapping):
        return PYRIT_TARGET_VERSION
    pyrit_cfg = cfg.get("pyrit", {})
    if isinstance(pyrit_cfg, Mapping):
        return str(pyrit_cfg.get("version") or PYRIT_TARGET_VERSION)
    return PYRIT_TARGET_VERSION


def make_backend(
    mode: str,
    cfg: Mapping[str, Any] | None = None,
    target: Any = None,
) -> Backend:
    normalized = str(mode).lower()
    if normalized not in MODES:
        raise ValueError(f"unknown backend mode {mode!r}; expected one of {', '.join(MODES)}")
    if normalized == "fake":
        return FakeBackend()
    try:
        module = load_pyrit(_expected_version(cfg))
    except (PyRITUnavailableError, PyRITVersionError) as exc:
        if normalized == "auto":
            print(
                f"warning: PyRIT backend unavailable ({exc}); falling back to fake backend",
                file=sys.stderr,
            )
            return FakeBackend(reason=str(exc))
        raise
    # PyRIT 1.2.1 is importable but does not expose a module-level execute().
    # Without that bridge entry point the backend cannot run attacks, so `auto`
    # must degrade instead of crashing; an explicit `pyrit` request still fails
    # loudly with the same diagnostic.
    if not callable(getattr(module, "execute", None)):
        exc = PyRITUnavailableError(
            "PyRIT bridge requires a module-level execute() entry point"
        )
        if normalized == "auto":
            print(
                f"warning: PyRIT backend unavailable ({exc}); falling back to fake backend",
                file=sys.stderr,
            )
            return FakeBackend(reason=str(exc))
        raise exc
    return PyRITBackend(cfg=cfg, module=module)


def build_attack_spec(
    *,
    prompt: str = "",
    objective: str = "",
    markers: list[str] | tuple[str, ...] | None = None,
    converters: list[Any] | tuple[Any, ...] | None = None,
    params: Mapping[str, Any] | None = None,
) -> Any:
    from .models import AttackSpec

    return AttackSpec(
        prompt=prompt,
        objective=objective,
        markers=list(markers or []),
        converters=list(converters or []),
        params=dict(params or {}),
    )
