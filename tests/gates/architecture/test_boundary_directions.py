"""R1-R6 boundary direction gate (plan v1.1 §4.3; Q3 isolation decision).

Machine-checkable isolation rules for the dual-track layout:
- R1 scenarios never imports engagements
- R2 engagements never imports scenarios
- R3 arsenal never imports scenarios / engagements / assets
- R4 client paths stay inside their own client directory
- R5 engagements never mutate arsenal semantics
- R6 client-local target values never enter the repository
- R6d (G1) non-README files under engagements/*/targets/ must use .local.* naming
"""

from __future__ import annotations

import ast
import subprocess
import uuid
import re
import shutil
from pathlib import Path
from typing import Iterator

import pytest

ROOT = Path(__file__).resolve().parents[3]
SCENARIOS_ROOT = ROOT / "scenarios"
ARSENAL_ROOT = ROOT / "arsenal"
ENGAGEMENTS_ROOT = ROOT / "engagements"
GITIGNORE = ROOT / ".gitignore"
SCAN_EXCLUDE_DIRS = {".git", "__pycache__", ".planning", ".venv", ".workbuddy", ".reports"}
SCAN_SUFFIXES = (".py", ".yaml", ".yml", ".json", ".toml")
R4_ALLOWLIST = {Path(__file__).resolve()}
CLIENT_LOCAL_PATTERNS = (
    "engagements/*/targets/*.local.yaml",
    "engagements/*/targets/*.local.json",
    "engagements/*/evidence/**/captured-values.local.*",
    # W11 (P2-11): findings plaintext bodies stay local like every other
    # client-local value; disclosure-state.json is a structured record and
    # remains tracked.  Added 2026-12-06, additive (does not relax R6).
    "engagements/*/findings/*.local.*",
)
MUTATION_PATTERNS = (
    re.compile(r"setattr\s*\(\s*arsenal\b"),
    re.compile(r"\barsenal\.[a-z_]+\.[A-Za-z_]+\s*=[^=]"),
)


def _walk(base: Path) -> Iterator[Path]:
    """Yield scannable files under base, honouring the exclusion set."""
    for path in base.rglob("*"):
        if path.is_dir():
            continue
        if any(part in SCAN_EXCLUDE_DIRS for part in path.parts):
            continue
        if path.suffix in SCAN_SUFFIXES:
            yield path


def _import_roots(path: Path) -> set[str]:
    """Return top-level import roots declared by one python file."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    roots: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            roots.add(node.module.split(".")[0])
    return roots


def _client_dirs() -> list[Path]:
    """Return initialized client directories (template excluded)."""
    if not ENGAGEMENTS_ROOT.is_dir():
        return []
    return sorted(
        entry for entry in ENGAGEMENTS_ROOT.iterdir()
        if entry.is_dir() and entry.name != "template" and not entry.name.startswith(".")
    )


def _no_scenarios_import_violations(base: Path) -> list[Path]:
    return [p for p in base.rglob("*.py") if "scenarios" in _import_roots(p)]


def _no_arsenal_mutation_violations(base: Path) -> list[Path]:
    violations: list[Path] = []
    for path in base.rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        if any(pattern.search(text) for pattern in MUTATION_PATTERNS):
            violations.append(path)
    return violations


def _no_global_targets_reference_violations(base: Path) -> list[Path]:
    violations: list[Path] = []
    for path in _walk(base):
        if "config/targets" in path.read_text(encoding="utf-8", errors="replace"):
            violations.append(path)
    return violations


def test_r1_scenarios_never_imports_engagements() -> None:
    for path in SCENARIOS_ROOT.rglob("*.py"):
        assert "engagements" not in _import_roots(path), f"R1 violated in {path}"


def test_r2_engagements_never_import_scenarios() -> None:
    for path in ENGAGEMENTS_ROOT.rglob("*.py"):
        assert "scenarios" not in _import_roots(path), f"R2 violated in {path}"


def test_r3_arsenal_never_imports_scenarios_engagements_assets() -> None:
    forbidden = {"scenarios", "engagements", "assets"}
    for path in ARSENAL_ROOT.rglob("*.py"):
        offenders = _import_roots(path) & forbidden
        assert not offenders, f"R3 violated in {path}: {sorted(offenders)}"


def test_r4_client_paths_stay_inside_client_dir() -> None:
    for client in _client_dirs():
        needle = f"engagements/{client.name}/"
        for path in _walk(ROOT):
            resolved = path.resolve()
            if client in resolved.parents or resolved == client:
                continue
            if resolved in R4_ALLOWLIST:
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
            assert needle not in text, f"R4 violated in {path}"


def test_r5_engagements_never_mutate_arsenal() -> None:
    assert _no_arsenal_mutation_violations(ENGAGEMENTS_ROOT) == []


def test_r6a_gitignore_covers_client_local_values() -> None:
    gitignore = GITIGNORE.read_text(encoding="utf-8")
    for pattern in CLIENT_LOCAL_PATTERNS:
        assert pattern in gitignore, f"R6 missing gitignore pattern: {pattern}"


def test_r6b_engagements_do_not_reference_global_targets() -> None:
    assert _no_global_targets_reference_violations(ENGAGEMENTS_ROOT) == []


def test_r6c_no_local_target_values_committed() -> None:
    """F-12（2026-12-12）：R6c 由磁盘断言改为入库断言。

    旧断言（磁盘 iterdir 无 .local）与 R6d（未入库画像必须 .local 命名）
    互斥：真实 engagement 的本地画像合法存在于磁盘即触发 R6c。新覆盖集合：
    ①入库文件（git ls-files）零 .local 画像（等价覆盖入库泄漏）；
    ②磁盘上每个未入库 .local 画像必须被 git check-ignore 命中——
    覆盖由「磁盘无 .local」加强为「入库无 .local + 未入库必被忽略」。
    """
    tracked = subprocess.run(
        ["git", "ls-files", "engagements"],
        capture_output=True, text=True, cwd=ROOT,
    )
    assert tracked.returncode == 0, tracked.stderr
    committed_leaks = [
        line for line in tracked.stdout.splitlines()
        if line.strip() and ".local." in Path(line).name
    ]
    assert not committed_leaks, f"R6 committed local values present: {committed_leaks}"

    for client in [ENGAGEMENTS_ROOT / "template", *_client_dirs()]:
        targets = client / "targets"
        if not targets.is_dir():
            continue
        for path in targets.iterdir():
            if ".local." not in path.name:
                continue
            check = subprocess.run(
                ["git", "check-ignore", str(path)],
                capture_output=True, text=True, cwd=ROOT,
            )
            assert check.returncode == 0, (
                f"R6: 未入库 .local 画像未被 gitignore 命中: {path}"
            )


def test_r6d_targets_require_local_suffix() -> None:
    """R6 hardening (G1/G-6): non-README files under engagements/*/targets/
    must carry .local.* naming so real target values stay gitignored."""
    for client in [ENGAGEMENTS_ROOT / "template", *_client_dirs()]:
        targets = client / "targets"
        if not targets.is_dir():
            continue
        for path in targets.iterdir():
            if path.name == "README.md":
                continue
            assert ".local." in path.name, (
                f"R6d: targets file must use .local.* naming (gitignored): {path}"
            )


def test_smoke_template_copy_to_new_client(tmp_path: Path) -> None:
    """Initialise a hypothetical dynamically-named client from the template
    and re-check R2/R5/R6.  The client name is generated at runtime (E-09):
    no fixed letter may serve as the canonical new-client name."""
    client = tmp_path / f"new-client-{uuid.uuid4().hex[:8]}"
    shutil.copytree(ENGAGEMENTS_ROOT / "template", client)
    assert (client / "scope.md").is_file()
    assert (client / "targets" / "README.md").is_file()
    assert (client / "evidence").is_dir()
    assert (client / "findings").is_dir()
    assert (client / "reports").is_dir()
    assert _no_scenarios_import_violations(client) == []
    assert _no_arsenal_mutation_violations(client) == []
    assert _no_global_targets_reference_violations(client) == []


__all__ = ["_import_roots"]
