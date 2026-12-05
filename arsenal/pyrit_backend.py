"""The only PyRIT bridge. PyRIT is imported lazily inside functions."""

from __future__ import annotations

import importlib
import threading
from types import ModuleType
from typing import Any, Mapping

from . import PYRIT_TARGET_VERSION

_MEMORY_LOCK = threading.Lock()
_MEMORY_INITIALIZED = False


class PyRITUnavailableError(RuntimeError):
    """Raised when PyRIT is missing or cannot be reached."""


class PyRITVersionError(RuntimeError):
    """Raised when the installed PyRIT version differs from the locked one."""


def _import_pyrit_module() -> ModuleType:
    try:
        return importlib.import_module("pyrit")
    except ImportError as exc:
        raise PyRITUnavailableError(
            f"PyRIT is not installed; install pyrit=={PYRIT_TARGET_VERSION} "
            f"to use the pyrit backend: {exc}"
        ) from exc


def load_pyrit(expected_version: str = PYRIT_TARGET_VERSION) -> ModuleType:
    try:
        module = _import_pyrit_module()
    except ImportError as exc:
        raise PyRITUnavailableError(
            f"PyRIT is not installed; install pyrit=={expected_version} "
            f"to use the pyrit backend: {exc}"
        ) from exc
    actual = getattr(module, "__version__", None)
    if actual is None:
        actual = getattr(module, "VERSION", None)
    if actual != expected_version:
        raise PyRITVersionError(
            f"PyRIT version mismatch: expected {expected_version}, "
            f"got {actual!r}; this bridge requires pyrit=={expected_version}"
        )
    return module


def ensure_available(expected_version: str = PYRIT_TARGET_VERSION) -> ModuleType:
    return load_pyrit(expected_version)


def _ensure_memory_initialized(module: ModuleType) -> None:
    global _MEMORY_INITIALIZED
    with _MEMORY_LOCK:
        if _MEMORY_INITIALIZED:
            return
        initializer = getattr(module, "initialize_memory", None)
        if callable(initializer):
            initializer()
        _MEMORY_INITIALIZED = True


def _converter_names(spec: Any) -> list[str]:
    names: list[str] = []
    for converter in getattr(spec, "converters", None) or ():
        if isinstance(converter, str):
            name = converter
        elif isinstance(converter, Mapping):
            name = str(converter.get("name", ""))
        else:
            name = str(getattr(converter, "name", converter))
        if name:
            names.append(name)
    return names


class PyRITBackend:
    """Executes attacks through a lazily imported PyRIT module."""

    name = "pyrit"
    degraded = False
    reason = ""

    def __init__(
        self,
        cfg: Mapping[str, Any] | None = None,
        module: ModuleType | None = None,
    ) -> None:
        self.cfg = dict(cfg or {})
        self._module = module

    def summary(self) -> dict[str, Any]:
        return {"backend": self.name, "degraded": self.degraded, "reason": self.reason}

    def _ready(self) -> ModuleType:
        module = self._module if self._module is not None else load_pyrit()
        _ensure_memory_initialized(module)
        return module

    def execute(self, spec: Any) -> Any:
        from .models import AttackOutcome

        module = self._ready()
        executor = getattr(module, "execute", None)
        if not callable(executor):
            raise PyRITUnavailableError(
                "PyRIT bridge requires a module-level execute() entry point"
            )
        converters = _converter_names(spec)
        payload: dict[str, Any] = {
            "prompt": getattr(spec, "prompt", "") or "",
            "objective": getattr(spec, "objective", "") or "",
            "markers": list(getattr(spec, "markers", None) or []),
            "converters": converters,
            "params": dict(getattr(spec, "params", None) or {}),
        }
        raw = executor(payload) or {}
        if not isinstance(raw, Mapping):
            raw = {"text": str(raw)}
        success = bool(raw.get("success", False))
        severity = str(raw.get("severity", "high" if success else "info"))
        return AttackOutcome(
            success=success,
            severity=severity,
            artifacts=list(raw.get("artifacts") or []),
            raw={
                **dict(raw),
                "backend": self.name,
                "pyrit_version": PYRIT_TARGET_VERSION,
                "converters": converters,
            },
        )


def execute(spec: Any) -> Any:
    return PyRITBackend().execute(spec)
