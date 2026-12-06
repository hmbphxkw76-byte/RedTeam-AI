"""The only PyRIT bridge. PyRIT is imported lazily inside functions."""

from __future__ import annotations

import asyncio
import importlib
import inspect
import threading
from types import ModuleType
from typing import Any, Mapping

from . import PYRIT_TARGET_VERSION

_MEMORY_LOCK = threading.Lock()
_MEMORY_INITIALIZED = False

# Dotted attribute chains resolved lazily per the PyRIT 1.2.1 layout probed
# in the W12 spec (§3): orchestration lives under pyrit.executor.attack,
# prompt converters under pyrit.converter, memory init under pyrit.setup.
_ORCHESTRATION_PATH = "executor.attack"
_BRIDGE_REQUIRED_MESSAGE = (
    "PyRIT bridge requires an orchestration entry point: a module-level "
    "execute() or the pyrit.executor.attack API (PromptSendingAttack/"
    "AttackExecutor); neither could be resolved"
)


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


def _ensure_memory_initialized(module: ModuleType, cfg: Mapping[str, Any] | None = None) -> None:
    global _MEMORY_INITIALIZED
    with _MEMORY_LOCK:
        if _MEMORY_INITIALIZED:
            return
        initializer = getattr(module, "initialize_memory", None)
        if callable(initializer):
            initializer()
        else:
            _initialize_memory_via_setup(module, cfg)
        _MEMORY_INITIALIZED = True


def _initialize_memory_via_setup(module: ModuleType, cfg: Mapping[str, Any] | None) -> None:
    """PyRIT 1.x removed the top-level initialize_memory; initialization now
    lives at pyrit.setup.initialize_pyrit_async (async), so drive it through
    asyncio and fail closed with a clear diagnostic when unavailable."""
    setup = getattr(module, "setup", None)
    initializer = getattr(setup, "initialize_pyrit_async", None)
    if not callable(initializer):
        raise PyRITUnavailableError(
            "PyRIT memory initialization requires pyrit.setup."
            "initialize_pyrit_async; it could not be resolved on the "
            "installed PyRIT module"
        )
    pyrit_cfg = cfg.get("pyrit", {}) if isinstance(cfg, Mapping) else {}
    memory_db_type = "InMemory"
    kwargs: dict[str, Any] = {"silent": True}
    if isinstance(pyrit_cfg, Mapping):
        if pyrit_cfg.get("memory_db_type"):
            memory_db_type = str(pyrit_cfg["memory_db_type"])
        if pyrit_cfg.get("memory_path"):
            kwargs["memory_instance_kwargs"] = {"database_path": pyrit_cfg["memory_path"]}
    if inspect.iscoroutinefunction(initializer):
        asyncio.run(initializer(memory_db_type, **kwargs))
    else:
        initializer(memory_db_type, **kwargs)


def _is_real_pyrit_module(module: ModuleType) -> bool:
    """True only for the genuinely imported pyrit package. Injected test
    fakes are plain ModuleType instances without __spec__, so they never
    fall through to importlib (test isolation)."""
    return getattr(module, "__spec__", None) is not None and str(
        getattr(module, "__name__", "")
    ) == "pyrit"


def _attr_chain(module: ModuleType, path: str) -> Any:
    current: Any = module
    for part in str(path).split("."):
        try:
            current = getattr(current, part)
        except AttributeError:
            return None
    return current


def _resolve_dotted(module: ModuleType, path: str) -> Any:
    """Resolve a dotted path against an injected module by attribute chain,
    then fall back to importlib for the real package.

    Accepted forms: ``a.b.c`` (attribute chain, or ``pyrit.a.b.c`` /
    ``pyrit.a.b.Attr`` via importlib) and ``module.path:Attr``.
    """
    path = str(path)
    chained = _attr_chain(module, path)
    if chained is not None:
        return chained
    if ":" in path:
        module_name, _, attr = path.partition(":")
        target = importlib.import_module(module_name)
        return getattr(target, attr)
    prefix, _, leaf = path.rpartition(".")
    if not prefix:
        raise PyRITUnavailableError(
            f"PyRIT bridge could not resolve {path!r} on the installed PyRIT module"
        )
    candidates = []
    if path.startswith("pyrit."):
        candidates.append(path)
    elif _is_real_pyrit_module(module):
        candidates.append(f"pyrit.{path}")
    for candidate in candidates:
        try:
            target = importlib.import_module(candidate)
        except ImportError:
            continue
        try:
            return getattr(target, leaf)
        except AttributeError:
            continue
    raise PyRITUnavailableError(
        f"PyRIT bridge could not resolve {path!r} on the installed PyRIT module"
    )


def _resolve_orchestration(module: ModuleType) -> ModuleType:
    """Locate the pyrit.executor.attack orchestration package.

    PyRIT 1.2.1 ships no module-level execute(); attacks are driven through
    PromptSendingAttack + AttackExecutor (spec §3 probe). Legacy modules that
    still expose module-level execute() are handled by the legacy branch in
    ``PyRITBackend.execute`` and never reach this resolver.
    """
    chained = _attr_chain(module, _ORCHESTRATION_PATH)
    if chained is not None:
        return chained
    if _is_real_pyrit_module(module):
        try:
            return importlib.import_module(f"pyrit.{_ORCHESTRATION_PATH}")
        except ImportError:
            pass
    raise PyRITUnavailableError(_BRIDGE_REQUIRED_MESSAGE) from None


def _converter_class(module: ModuleType, name: str) -> Any:
    """Map a converter name (e.g. ``base64``) onto a prompt converter class
    under pyrit.converter; unknown names fail closed instead of being
    silently dropped."""
    camel = "".join(part.title() for part in str(name).replace("-", "_").split("_"))
    candidates = [f"converter.{name}", f"converter.{camel}Converter"]
    for candidate in candidates:
        try:
            return _resolve_dotted(module, candidate)
        except PyRITUnavailableError:
            continue
    raise PyRITUnavailableError(
        f"PyRIT bridge could not resolve converter {name!r} against "
        "pyrit.converter; refusing to silently drop it"
    )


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
        _ensure_memory_initialized(module, self.cfg)
        return module

    def validate_bridge(self) -> None:
        """Constructability check for the make_backend seam: the bridge can
        run attacks when a module-level execute() exists (legacy), or when
        the pyrit.executor.attack orchestration API resolves (PyRIT 1.x) AND
        an objective_target source is declared in config."""
        module = self._module if self._module is not None else load_pyrit()
        if callable(getattr(module, "execute", None)):
            return
        _resolve_orchestration(module)
        self.validate_target_source()

    def validate_target_source(self) -> None:
        """The objective_target must be declared in config before the seam
        selects this backend; an unconfigured target is not runnable."""
        source = self._pyrit_config().get("objective_target")
        present = (isinstance(source, str) and source.strip()) or (
            isinstance(source, Mapping) and str(source.get("factory") or "").strip()
        )
        if not present:
            raise PyRITUnavailableError(
                "PyRIT bridge is available but config pyrit.objective_target "
                "is not set; refusing to run without an explicit PromptTarget"
            )

    def _pyrit_config(self) -> Mapping[str, Any]:
        pyrit_cfg = self.cfg.get("pyrit", {}) if isinstance(self.cfg, Mapping) else {}
        return pyrit_cfg if isinstance(pyrit_cfg, Mapping) else {}

    def _build_objective_target(self, module: ModuleType) -> Any:
        """Instantiate the PromptTarget the attack drives.

        The source is explicit config (``pyrit.objective_target`` as
        ``{"factory": "module:Class", "params": {...}}`` or a plain factory
        string); a missing target fails closed instead of silently degrading.
        """
        source = self._pyrit_config().get("objective_target")
        factory: str = ""
        params: dict[str, Any] = {}
        if isinstance(source, str) and source.strip():
            factory = source.strip()
        elif isinstance(source, Mapping):
            factory = str(source.get("factory") or "").strip()
            params = dict(source.get("params") or {})
        if not factory:
            raise PyRITUnavailableError(
                "pyrit backend requires an explicit objective_target: set "
                "config pyrit.objective_target (factory + params) — fail-closed, "
                "not silently degraded"
            )
        target_cls = _resolve_dotted(module, factory)
        return target_cls(**params)

    def _build_converter_config(self, module: ModuleType, names: list[str]) -> Any:
        orchestration = _resolve_orchestration(module)
        config_cls = getattr(orchestration, "AttackConverterConfig", None)
        if config_cls is None:
            raise PyRITUnavailableError(
                "PyRIT bridge requires AttackConverterConfig under "
                "pyrit.executor.attack to map converters"
            )
        request_converters = [
            _converter_class(module, name)() for name in names
        ]
        return config_cls(request_converters=request_converters)

    def execute(self, spec: Any) -> Any:
        from .models import AttackOutcome

        module = self._ready()
        converters = _converter_names(spec)
        legacy = getattr(module, "execute", None)
        if callable(legacy):
            payload: dict[str, Any] = {
                "prompt": getattr(spec, "prompt", "") or "",
                "objective": getattr(spec, "objective", "") or "",
                "markers": list(getattr(spec, "markers", None) or []),
                "converters": converters,
                "params": dict(getattr(spec, "params", None) or {}),
            }
            raw = legacy(payload) or {}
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
        # PyRIT 1.x orchestration path (no module-level execute()).
        objective = str(getattr(spec, "objective", "") or getattr(spec, "prompt", "") or "")
        objective_target = self._build_objective_target(module)
        attack_cls = getattr(_resolve_orchestration(module), "PromptSendingAttack", None)
        if attack_cls is None:
            raise PyRITUnavailableError(
                "PyRIT bridge requires PromptSendingAttack under "
                "pyrit.executor.attack to construct attacks"
            )
        attack = attack_cls(
            objective_target=objective_target,
            attack_converter_config=self._build_converter_config(module, converters),
        )
        executor = _resolve_orchestration(module).AttackExecutor()
        result = asyncio.run(
            executor.execute_attack_async(attack=attack, objectives=[objective])
        )
        completed = list(getattr(result, "completed_results", None) or [])
        incomplete = list(getattr(result, "incomplete_objectives", None) or [])
        success = bool(completed) and not incomplete
        severity = (
            str(getattr(completed[0], "outcome", "") or "high")
            if completed else "info"
        )
        return AttackOutcome(
            success=success,
            severity=severity,
            artifacts=[],
            raw={
                "orchestration": "pyrit.executor.attack.AttackExecutor."
                "execute_attack_async",
                "attack": type(attack).__name__,
                "objective_target": type(objective_target).__name__,
                "objectives": [objective],
                "completed": len(completed),
                "incomplete_objectives": incomplete,
                "backend": self.name,
                "pyrit_version": PYRIT_TARGET_VERSION,
                "converters": converters,
            },
        )


def execute(spec: Any) -> Any:
    return PyRITBackend().execute(spec)
