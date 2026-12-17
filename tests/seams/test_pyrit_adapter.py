"""T06/T11 seam: PyRIT stays optional, lazy and version-checked."""

from __future__ import annotations

import importlib.util
import subprocess
import sys
from importlib import metadata
from pathlib import Path
from types import SimpleNamespace

import pytest

from arsenal.backends import pyrit_backend
from arsenal import PYRIT_TARGET_VERSION
from arsenal.backends import PyRITBackend, PyRITUnavailableError, PyRITVersionError
from arsenal.core.models import AttackSpec

ROOT = Path(__file__).resolve().parents[2]
PYRIT_INSTALLED = importlib.util.find_spec("pyrit") is not None


def _installed_version() -> str | None:
    try:
        return metadata.version("pyrit")
    except metadata.PackageNotFoundError:
        return None


def _available_flag() -> bool:
    """Derive the availability flag without importing pyrit at module scope."""
    try:
        pyrit_backend.load_pyrit()
    except (PyRITUnavailableError, PyRITVersionError):
        return False
    return True


@pytest.mark.slow  # 新鲜进程 sys.modules 探针（子进程语义必需）
def test_module_toplevel_does_not_import_pyrit() -> None:
    code = (
        "import sys\n"
        "import arsenal.backends.pyrit_backend\n"
        "import arsenal.backends\n"
        "assert 'pyrit' not in sys.modules, sorted(sys.modules)\n"
        "print('clean')\n"
    )
    completed = subprocess.run(
        [sys.executable, "-c", code],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode == 0, completed.stderr
    assert "clean" in completed.stdout


def test_available_flag_is_bool_and_matches_install() -> None:
    flag = _available_flag()
    assert isinstance(flag, bool)
    assert flag == (_installed_version() == PYRIT_TARGET_VERSION)


def test_execute_raises_on_version_mismatch(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    wrong = SimpleNamespace(__version__="0.0.0")
    monkeypatch.setattr(pyrit_backend, "_import_pyrit_module", lambda: wrong)

    with pytest.raises(PyRITVersionError, match="version mismatch"):
        pyrit_backend.load_pyrit()
    with pytest.raises(PyRITVersionError, match="version mismatch"):
        pyrit_backend.execute(AttackSpec(prompt="test"))


def test_converter_names_are_mapped_without_importing_pyrit() -> None:
    spec = AttackSpec(
        prompt="test",
        converters=["base64", {"name": "rot13"}, SimpleNamespace(name="wrapper")],
    )
    assert pyrit_backend._converter_names(spec) == ["base64", "rot13", "wrapper"]


@pytest.mark.skipif(not PYRIT_INSTALLED, reason="PyRIT is optional")
def test_converter_plan_maps_known_names() -> None:
    captured: dict[str, object] = {}

    def fake_execute(payload: dict[str, object]) -> dict[str, object]:
        captured.update(payload)
        return {"success": True, "severity": "high"}

    module = SimpleNamespace(
        __version__=PYRIT_TARGET_VERSION,
        execute=fake_execute,
        initialize_memory=lambda: None,
    )
    backend = PyRITBackend(module=module)
    spec = AttackSpec(
        prompt="probe",
        objective="verify marker",
        converters=["base64", {"name": "rot13"}],
    )
    outcome = backend.execute(spec)
    assert outcome.success is True
    assert captured["converters"] == ["base64", "rot13"]
    assert captured["prompt"] == "probe"
