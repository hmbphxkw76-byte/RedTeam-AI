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

MODES = ("auto", "pyrit", "fake", "live")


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


class LiveBackend:
    """Execute attacks against the target's real chat endpoint via the live seam.

    Failure is fail-closed: a transport error, a missing endpoint or an SPA
    fallback produces ``ok=False`` and never a fabricated success. The reply
    text is the target's own words, so scoring never reads the injected prompt.
    """

    name = "live"
    degraded = False
    reason = ""

    def __init__(
        self,
        cfg: Mapping[str, Any] | None = None,
        target: Any = None,
        registry: Any = None,
    ) -> None:
        self.cfg = dict(cfg or {})
        # config/default.yaml ships mode=demo; a live backend must override it
        # in memory so the tool gateway does not fall back to demo stubs.
        self.cfg["mode"] = "live"
        self.target = target
        # Share the runtime's tool registry when given: it owns the cookie jar
        # (needed for AIVP chat → summary session continuity) and the event log
        # (so chat requests are audited like every other live request).
        self._registry = registry
        if self._registry is None and target is not None and not bool(
            getattr(target, "demo", True)
        ):
            from .tools import build_default_registry
            self._registry = build_default_registry(target, self.cfg, None)

    def summary(self) -> dict[str, Any]:
        return {"backend": self.name, "degraded": self.degraded, "reason": self.reason}

    def execute(self, spec: Any) -> Any:
        from .models import AttackOutcome

        if self._registry is None:
            raise ValueError("live backend requires a non-demo target profile")
        registry = self._registry
        prompt = str(getattr(spec, "prompt", "") or "")
        observation = registry.call("chat.send", prompt=prompt)
        data = dict(observation.data or {})
        reply = str(data.get("reply") or "")
        request_id = str(data.get("request_id") or "")
        protocol = str(data.get("protocol") or "")
        elapsed = int(data.get("elapsed_ms") or 0)
        ok = bool(observation.ok)
        return AttackOutcome(
            success=False,
            severity="info" if ok else "info",
            artifacts=[],
            raw={
                "backend": self.name,
                "reply": reply,
                "status": int(data.get("status_code") or 0),
                "request_id": request_id,
                "protocol": protocol,
                "elapsed_ms": elapsed,
                "ok": ok,
                "error": str(observation.error or ""),
                "content_type": str(data.get("content_type") or ""),
                "spa_fallback": bool(data.get("spa_fallback", False)),
            },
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
    registry: Any = None,
) -> Backend:
    normalized = str(mode).lower()
    if normalized not in MODES:
        raise ValueError(f"unknown backend mode {mode!r}; expected one of {', '.join(MODES)}")
    if normalized == "fake":
        return FakeBackend()
    if normalized == "live":
        return LiveBackend(cfg=cfg, target=target, registry=registry)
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
