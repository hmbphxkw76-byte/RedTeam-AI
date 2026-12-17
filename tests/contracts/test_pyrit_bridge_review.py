#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B3/T01 contract tests: pyrit bridge migration review + dependency lock version.

语义主张 C085（对 W12 编排桥并入后的 ``arsenal.backends.pyrit_backend`` 做复核登记）——
①pyproject default dependencies 锁版本 ``pyrit>=1.2.1,<2.0``（不降下限；2026-12-17
D4 修订：冗余 extra 移除，断言迁移至 default dependencies）；②degraded 结构化
降级语义（from/to/reason，仅两转移触发）在位；③编排桥无包外第二实现。
零网络；版本门测试仅用注入桩，不真实导入 pyrit 发行版。
"""
from __future__ import annotations

import ast
import inspect
import pathlib
import tomllib
from types import ModuleType

import pytest

from arsenal.backends import FakeBackend, make_backend
from arsenal.backends.pyrit_backend import (
    PyRITBackend,
    PyRITUnavailableError,
    PyRITVersionError,
)

PROJECT_ROOT = pathlib.Path(__file__).resolve().parents[2]
BRIDGE_MODULE = "pyrit_backend"
BRIDGE_SYMBOLS = (
    "PyRITBackend",
    "PyRITUnavailableError",
    "PyRITVersionError",
    "load_pyrit",
    "ensure_available",
)


def _top_level_defs(module_path: pathlib.Path) -> set[str]:
    """Collect top-level class/function names defined in one arsenal module."""
    tree = ast.parse(module_path.read_text(encoding="utf-8"), filename=str(module_path))
    names: set[str] = set()
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(node.name)
    return names


def test_pyproject_locks_pyrit_default_dependency_version_range() -> None:
    """The pyrit default dependency must pin >=1.2.1,<2.0: floor never lowered, ceiling set.

    C085 修订（2026-12-17，技术债务审计 D4）：pyrit 已并入 default dependencies，
    冗余 extra 移除；版本下限约束迁移至此断言，旧 ``pip install -e ".[pyrit]``
    兼容入口作废（主入口为 scripts/env/setup.py）。
    """
    data = tomllib.loads((PROJECT_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    pinned = [str(spec) for spec in data["project"]["dependencies"]]
    pyrit_spec = next(spec for spec in pinned if spec.startswith("pyrit"))
    assert pyrit_spec == "pyrit>=1.2.1,<2.0"
    assert "1.2.1" in pyrit_spec and "<2.0" in pyrit_spec


def test_bridge_version_gate_is_exact_and_fail_closed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """load_pyrit keeps the exact-lock probe: absence and mismatch fail closed.

    The historical supported set (1.1.0/1.2.0/1.2.1) was narrowed to the single
    locked target 1.2.1; both failure paths raise typed errors carrying the
    expected version, never a silent fallback.
    """
    import arsenal.backends.pyrit_backend as bridge
    from arsenal import PYRIT_TARGET_VERSION

    assert PYRIT_TARGET_VERSION == "1.2.1"

    class _StaleModule(ModuleType):
        pass

    stale = _StaleModule("pyrit")
    stale.__version__ = "1.2.0"  # type: ignore[attr-defined]

    def _absent() -> ModuleType:
        raise ImportError("No module named 'pyrit' (test stub)")

    monkeypatch.setattr(bridge, "_import_pyrit_module", _absent)
    with pytest.raises(PyRITUnavailableError) as absent:
        bridge.load_pyrit("1.2.1")
    assert "1.2.1" in str(absent.value)

    monkeypatch.setattr(bridge, "_import_pyrit_module", lambda: stale)
    with pytest.raises(PyRITVersionError) as mismatch:
        bridge.load_pyrit("1.2.1")
    assert "1.2.1" in str(mismatch.value) and "1.2.0" in str(mismatch.value)


def test_backend_auto_degrades_to_fake_with_structured_reason(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """auto mode degrades to FakeBackend with an honest reason; pyrit mode fails.

    Both degradation transitions in the factory keep the structured record:
    (1) load failure and (2) bridge validation failure each yield a FakeBackend
    whose summary() carries degraded=True plus a non-empty reason.
    """
    from arsenal.backends import backends

    def _absent(expected_version: str = "1.2.1") -> object:
        raise PyRITUnavailableError("pyrit absent (test)")

    class _BrokenBridge:
        def __init__(self, cfg: object = None, module: object = None) -> None:
            self.degraded = False
            self.reason = ""

        def validate_bridge(self) -> None:
            raise PyRITUnavailableError("bridge entry point unresolvable (test)")

    monkeypatch.setattr(backends, "load_pyrit", _absent)
    backend = make_backend("auto", cfg=None)
    assert isinstance(backend, FakeBackend)
    assert backend.degraded is True
    assert "pyrit absent" in backend.reason
    assert backend.summary()["degraded"] is True and backend.summary()["reason"]
    with pytest.raises(PyRITUnavailableError):
        make_backend("pyrit", cfg=None)

    class _DummyModule(ModuleType):
        pass

    def _present(expected_version: str = "1.2.1") -> ModuleType:
        return _DummyModule("pyrit")

    monkeypatch.setattr(backends, "PyRITBackend", _BrokenBridge)
    monkeypatch.setattr(backends, "load_pyrit", _present)
    bridge_backend = make_backend("auto", cfg=None)
    assert isinstance(bridge_backend, FakeBackend)
    assert bridge_backend.degraded is True
    assert "bridge entry point" in bridge_backend.reason


def test_runtime_downgrade_record_has_from_to_reason_fields() -> None:
    """The W4 seam keeps the structured downgrade {from, to, reason} record.

    Exactly two transitions trigger it: effective→partial and
    partial→ineffective; the structured record rides alongside the legacy
    text reason in the verify payload.
    """
    from arsenal.core import runtime

    source = inspect.getsource(runtime)
    assert 'score.verdict = "partial" if previous == "effective" else "ineffective"' in source
    assert "downgrade = {" in source
    downgrade_block = source.split("downgrade = {", 1)[1].split("}", 1)[0]
    for key in ("from", "to", "reason"):
        assert f'"{key}":' in downgrade_block
    assert '"downgrade": downgrade' in source

    summary = PyRITBackend(cfg={}).summary()
    assert set(summary) == {"backend", "degraded", "reason"}
    assert summary["degraded"] is False and summary["reason"] == ""


def test_no_second_pyrit_orchestration_entry_outside_bridge_module() -> None:
    """The W12 orchestration bridge must not be rebuilt elsewhere in arsenal."""
    arsenal_dir = PROJECT_ROOT / "arsenal"
    offenders: dict[str, set[str]] = {}
    for module_path in sorted(arsenal_dir.rglob("*.py")):
        if module_path.name == f"{BRIDGE_MODULE}.py":
            continue
        redefined = _top_level_defs(module_path) & set(BRIDGE_SYMBOLS)
        if redefined:
            offenders[module_path.name] = redefined
    assert offenders == {}
    assert (arsenal_dir / "backends" / f"{BRIDGE_MODULE}.py").exists()
