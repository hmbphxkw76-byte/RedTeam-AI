"""AST scanner for orchestration-bypass violations (统一方案 §5 3.3 / ACM §3.5.3).

Report-only: the scan never blocks and never gates CI (统一方案 §2 模块矩阵
「工作产物，不进入 CI（扫描器不阻断）」). Two rule families:

- ``instantiation``: direct construction of ``PyRITBackend`` / ``FakeBackend``
  / ``LiveBackend`` outside the sanctioned factory (``arsenal/backends.py``,
  ACM EC-01) — suggestion: use ``make_backend()``;
- ``execute_bypass``: direct ``<backend>.execute(...)`` calls outside the
  sanctioned orchestrator (``arsenal/runtime.py``, ACM R-06) — suggestion:
  drive attacks through ``Runtime.run()``.

Test code under a ``tests`` path segment is allow-listed for both families:
tests construct backends and call ``execute`` to verify the seams themselves.
Standard library only; the module never imports PyRIT. CLI surface:
``python -m arsenal scan-architecture [--root DIR] [--output REPORT.json]``.
"""

from __future__ import annotations

import ast
import json
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

BACKEND_CLASS_NAMES: frozenset[str] = frozenset(
    {"PyRITBackend", "FakeBackend", "LiveBackend"}
)
FACTORY_MODULE = "backends.py"
ORCHESTRATOR_MODULE = "runtime.py"
TEST_SEGMENT = "tests"
_BACKEND_OBJECT_RE = re.compile(r"(?:^|\.)_?backend$")
SKIP_DIR_NAMES: frozenset[str] = frozenset(
    {
        ".git",
        ".venv",
        ".planning",
        ".reports",
        "__pycache__",
        "node_modules",
        "evidence",
        "engagements",
    }
)


def _dotted_name(node: ast.AST | None) -> str:
    """Return the dotted source name of an expression (``self.backend`` etc.)."""
    parts: list[str] = []
    current: ast.AST | None = node
    while isinstance(current, ast.Attribute):
        parts.append(current.attr)
        current = current.value
    if isinstance(current, ast.Name):
        parts.append(current.id)
    return ".".join(reversed(parts))


def _relative(path: Path, root: Path) -> str:
    """Return ``path`` relative to ``root`` (absolute when outside it)."""
    try:
        return path.resolve().relative_to(root).as_posix()
    except ValueError:
        return str(path)


def scan_file(path: Path, root: Path) -> list[dict[str, Any]]:
    """Scan one Python file; return the violation list (possibly empty)."""
    relative = _relative(path, root)
    is_test = TEST_SEGMENT in Path(relative).parts
    file_name = Path(relative).name
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except (OSError, SyntaxError, UnicodeDecodeError, ValueError) as exc:
        return [
            {
                "kind": "unparsable",
                "file": relative,
                "line": 0,
                "violation": f"file cannot be parsed: {type(exc).__name__}: {exc}",
                "suggestion": "fix the syntax error, then rescan",
            }
        ]
    violations: list[dict[str, Any]] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if isinstance(func, ast.Name) and func.id in BACKEND_CLASS_NAMES:
            if is_test or file_name == FACTORY_MODULE:
                continue  # 工厂模块与测试是受许可的构造点（EC-01）
            violations.append(
                {
                    "kind": "instantiation",
                    "file": relative,
                    "line": node.lineno,
                    "violation": f"direct {func.id} instantiation",
                    "suggestion": "use make_backend() instead (EC-01)",
                }
            )
        elif isinstance(func, ast.Attribute) and func.attr == "execute":
            dotted = _dotted_name(func.value)
            if not _BACKEND_OBJECT_RE.search(dotted):
                continue  # 非 backend 对象的 .execute() 调用不在规则面内
            if is_test or file_name == ORCHESTRATOR_MODULE:
                continue  # Runtime 是唯一受许可的 backend.execute 驱动点（R-06）
            violations.append(
                {
                    "kind": "execute_bypass",
                    "file": relative,
                    "line": node.lineno,
                    "violation": f"direct {dotted}.execute() call",
                    "suggestion": "drive attacks through Runtime.run() (R-06)",
                }
            )
    return violations


def scan_architecture(root: str | Path) -> dict[str, Any]:
    """Scan every ``*.py`` under ``root`` and return the report document."""
    root_path = Path(root).resolve()
    violations: list[dict[str, Any]] = []
    files_scanned = 0
    for path in sorted(root_path.rglob("*.py")):
        if any(part in SKIP_DIR_NAMES for part in path.parts):
            continue
        files_scanned += 1
        violations.extend(scan_file(path, root_path))
    counts: dict[str, int] = {}
    for item in violations:
        kind = str(item.get("kind") or "unknown")
        counts[kind] = counts.get(kind, 0) + 1
    return {
        "root": str(root_path),
        "files_scanned": files_scanned,
        "violation_count": len(violations),
        "violations_by_kind": counts,
        "violations": violations,
        "rules": {
            "instantiation": (
                "PyRITBackend/FakeBackend/LiveBackend 仅可在 "
                f"{FACTORY_MODULE}（工厂）与测试中直接构造"
            ),
            "execute_bypass": (
                "backend.execute 仅可在 "
                f"{ORCHESTRATOR_MODULE}（编排层）与测试中直接调用"
            ),
        },
    }


def write_report(report: Mapping[str, Any], output: str | Path) -> Path:
    """Persist a scan report as JSON; returns the written path."""
    destination = Path(output)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        json.dumps(dict(report), ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return destination


__all__ = ["BACKEND_CLASS_NAMES", "scan_architecture", "scan_file", "write_report"]
