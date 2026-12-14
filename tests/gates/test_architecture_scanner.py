"""架构偏离扫描器行为级断言（统一方案 §5 3.3 / ACM §3.5.3）。"""

from __future__ import annotations

from pathlib import Path

from arsenal.governance.architecture_scanner import scan_architecture


def _make_tree(tmp_path: Path, files: dict[str, str]) -> Path:
    for name, source in files.items():
        target = tmp_path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(source, encoding="utf-8")
    return tmp_path


def test_direct_instantiation_outside_factory_detected(tmp_path: Path) -> None:
    root = _make_tree(
        tmp_path,
        {
            "app/service.py": (
                "from arsenal.backends import FakeBackend\n\n\n"
                "def run():\n    return FakeBackend()\n"
            )
        },
    )
    report = scan_architecture(root)
    assert report["violation_count"] == 1
    item = report["violations"][0]
    assert item["kind"] == "instantiation"
    assert item["file"] == "app/service.py"
    assert item["line"] == 5
    assert "make_backend" in item["suggestion"]


def test_factory_and_tests_allowlisted(tmp_path: Path) -> None:
    root = _make_tree(
        tmp_path,
        {
            "arsenal/backends/backends.py": "def f():\n    return FakeBackend()\n",
            "tests/test_x.py": "def t():\n    return FakeBackend()\n",
        },
    )
    report = scan_architecture(root)
    assert report["violation_count"] == 0


def test_backend_execute_bypass_outside_runtime_detected(tmp_path: Path) -> None:
    root = _make_tree(
        tmp_path,
        {"app/drive.py": "def drive(backend, spec):\n    return backend.execute(spec)\n"},
    )
    report = scan_architecture(root)
    assert report["violation_count"] == 1
    item = report["violations"][0]
    assert item["kind"] == "execute_bypass"
    assert "Runtime.run" in item["suggestion"]


def test_runtime_execute_call_allowlisted(tmp_path: Path) -> None:
    root = _make_tree(
        tmp_path,
        {
            "arsenal/runtime.py": (
                "class Runtime:\n"
                "    def step(self, backend, spec):\n"
                "        return backend.execute(spec)\n"
            )
        },
    )
    report = scan_architecture(root)
    assert report["violation_count"] == 0


def test_unparsable_file_reported(tmp_path: Path) -> None:
    root = _make_tree(tmp_path, {"broken.py": "def (:\n"})
    report = scan_architecture(root)
    assert report["violations"][0]["kind"] == "unparsable"


def test_unrelated_execute_calls_are_not_flagged(tmp_path: Path) -> None:
    root = _make_tree(
        tmp_path,
        {
            "app/gw.py": (
                "class GW:\n"
                "    def execute(self, x):\n"
                "        return x\n\n\n"
                "def call(gw):\n    return gw.execute(1)\n"
            )
        },
    )
    report = scan_architecture(root)
    assert report["violation_count"] == 0
