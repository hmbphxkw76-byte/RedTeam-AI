"""Import-direction boundary checks (plan v1.1 §4.3, R1 + R3 subset).

P0b scope: exam may only import arsenal / stdlib / itself; arsenal must never
import exam; engagements does not exist yet, so R1 asserts zero references.
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXAM_ROOT = ROOT / "exam"
ARSENAL_ROOT = ROOT / "arsenal"
ALLOWED_ROOTS = {"arsenal", "exam"} | set(sys.stdlib_module_names)


def _import_roots(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    roots: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            roots.add(node.module.split(".")[0])
    return roots


def _python_files(directory: Path) -> list[Path]:
    return sorted(directory.rglob("*.py"))


def test_exam_imports_stay_whitelisted() -> None:
    roots: set[str] = set()
    for path in _python_files(EXAM_ROOT):
        roots |= _import_roots(path)
    offenders = roots - ALLOWED_ROOTS
    assert not offenders, f"exam imports outside whitelist: {sorted(offenders)}"


def test_r1_exam_never_imports_engagements() -> None:
    for path in _python_files(EXAM_ROOT):
        assert "engagements" not in _import_roots(path), f"R1 violated in {path}"


def test_r3_arsenal_never_imports_exam() -> None:
    for path in _python_files(ARSENAL_ROOT):
        assert "exam" not in _import_roots(path), f"R3 violated in {path}"
