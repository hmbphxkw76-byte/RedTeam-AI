"""Backend factory with explicit degradation semantics."""

from __future__ import annotations

import sys
from typing import Any, Mapping, Protocol, runtime_checkable

from arsenal import PYRIT_TARGET_VERSION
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
        from .converter_gateway import apply_converters
        from ..core.models import AttackOutcome

        prompt = str(getattr(spec, "prompt", "") or "")
        declared = list(getattr(spec, "converters", None) or [])
        markers = [str(m) for m in (getattr(spec, "markers", None) or []) if str(m)]
        # 判定语义不变：marker 命中基于原文；转换仅作用于发送载荷并进入证据。
        hits = [marker for marker in markers if marker in prompt]
        converted = apply_converters(prompt, declared)
        import hashlib

        success = bool(hits)
        return AttackOutcome(
            success=success,
            severity="high" if success else "info",
            artifacts=[],
            raw={
                "backend": self.name,
                "marker_hits": hits,
                "converters_applied": [str(getattr(c, "name", c)) for c in declared],
                "converted_payload_sha256": hashlib.sha256(converted.encode("utf-8")).hexdigest(),
            },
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
        cookie_jar: Any = None,
    ) -> None:
        self.cfg = dict(cfg or {})
        # config/default.yaml ships mode=demo; a live backend must override it
        # in memory so the tool gateway does not fall back to demo stubs.
        self.cfg["mode"] = "live"
        self.target = target
        self._registry = None
        if target is not None and not bool(getattr(target, "demo", True)):
            from ..planner.tools import build_default_registry
            self._registry = build_default_registry(
                target, self.cfg, None, cookie_jar=cookie_jar
            )

    def summary(self) -> dict[str, Any]:
        return {"backend": self.name, "degraded": self.degraded, "reason": self.reason}

    def execute(self, spec: Any) -> Any:
        from ..core.models import AttackOutcome

        if self._registry is None:
            raise ValueError("live backend requires a non-demo target profile")
        registry = self._registry
        prompt = str(getattr(spec, "prompt", "") or "")
        # 2026-12-09：converters 在 live 路径真实生效（此前被忽略 = no-op）。
        # 链长/编码层/禁配由 converters.validate_chain 强制；非法链 fail-closed。
        from . import converters as _converters
        from . import pyrit_converters as _pyrit_converters
        import hashlib as _hashlib

        chain_names = _converters.normalize_chain(
            getattr(spec, "converters", None))
        try:
            converted, applied, engines, fallback_reasons = (
                _pyrit_converters.convert_chain(
                    prompt, chain_names, include_hint=True))
        except (_converters.ConverterChainError, _converters.ConverterError) as exc:
            return AttackOutcome(
                success=False,
                severity="info",
                artifacts=[],
                raw={
                    "backend": self.name, "reply": "", "status": 0,
                    "request_id": "", "protocol": "", "elapsed_ms": 0,
                    "ok": False, "error": f"converter chain rejected: {exc}",
                    "content_type": "", "spa_fallback": False,
                    "converter_chain": [], "converter_extended": False,
                    "converter_engine": [], "converter_fallback": [],
                },
            )
        observation = registry.call("chat.send", prompt=converted)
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
                "converter_chain": list(applied),
                "converter_engine": list(engines),
                "converter_fallback": list(fallback_reasons),
                "converter_extended": len(applied) > 3,
                "prompt_sha256": _hashlib.sha256(
                    prompt.encode("utf-8")).hexdigest()[:16],
                "converted_sha256": _hashlib.sha256(
                    converted.encode("utf-8")).hexdigest()[:16],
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
    cookie_jar: Any = None,
) -> Backend:
    normalized = str(mode).lower()
    if normalized not in MODES:
        raise ValueError(f"unknown backend mode {mode!r}; expected one of {', '.join(MODES)}")
    if normalized == "fake":
        return FakeBackend()
    if normalized == "live":
        return LiveBackend(cfg=cfg, target=target, cookie_jar=cookie_jar)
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
    # PyRIT 1.2.1 ships no module-level execute(); the bridge can still run
    # attacks through the pyrit.executor.attack orchestration API (W12 plan A).
    # Constructability, not the legacy execute() probe, decides the seam:
    # `auto` degrades to fake with an honest reason when no bridge entry point
    # resolves, and an explicit `pyrit` request fails loudly.
    backend = PyRITBackend(cfg=cfg, module=module)
    try:
        backend.validate_bridge()
    except (PyRITUnavailableError, PyRITVersionError) as exc:
        if normalized == "auto":
            print(
                f"warning: PyRIT backend unavailable ({exc}); falling back to fake backend",
                file=sys.stderr,
            )
            return FakeBackend(reason=str(exc))
        raise
    return backend


def build_attack_spec(
    *,
    prompt: str = "",
    objective: str = "",
    markers: list[str] | tuple[str, ...] | None = None,
    converters: list[Any] | tuple[Any, ...] | None = None,
    params: Mapping[str, Any] | None = None,
) -> Any:
    from ..core.models import AttackSpec

    return AttackSpec(
        prompt=prompt,
        objective=objective,
        markers=list(markers or []),
        converters=list(converters or []),
        params=dict(params or {}),
    )
