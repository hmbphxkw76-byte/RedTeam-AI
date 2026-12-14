"""W15 seam: alignment verification (review finding #1 closure, report-only).

Read-only: parses the two planning documents' P-xx tables and asserts the
frozen four-point correspondence. Inputs are never mutated; the verifier
never gates CI.

The real planning documents are gitignored working artifacts — tests use
synthetic 48-row fixtures so the suite is CI-safe, and the real-document
positive run skips when the artifacts are absent locally (the §8 row 13
positive acceptance is the operator CLI command, recorded at close-out).
"""

from __future__ import annotations

from pathlib import Path

import pytest

from arsenal.governance.alignment_check import verify_alignment

_REPO_ROOT = Path(__file__).resolve().parents[1]
SOLUTION = _REPO_ROOT / ".planning" / "documents" / "offensive-chain-final-solution.md"
MATRIX = (
    _REPO_ROOT
    / ".planning"
    / "documents"
    / "offensive-chain-verification-governance.md"
)

# Synthetic scope layout: 14 unassessed solution rows + work-order-less P-23
# = the 15 uncovered governance rows (the frozen correspondence).
_UNASSESSED_IDS = [f"P-{index:02d}" for index in range(24, 38)]
_UNCOVERED_IDS = ["P-23"] + _UNASSESSED_IDS


def _synthetic_tables(
    directory: Path,
    *,
    solution_status_overrides: dict[str, str] | None = None,
    matrix_row_overrides: dict[str, str] | None = None,
) -> tuple[Path, Path]:
    """Write a synthetic solution/matrix pair mirroring the real formats."""
    directory.mkdir(parents=True, exist_ok=True)
    overrides = solution_status_overrides or {}
    solution_lines = [
        "| 编号 | 原则（§9.8） | 设计落点（原文摘要） | 实现状态 | 证据指针 |",
        "|---|---|---|---|---|",
    ]
    for index in range(1, 49):
        pid = f"P-{index:02d}"
        status = overrides.get(pid, "未评估" if pid in _UNASSESSED_IDS else "已实现")
        solution_lines.append(f"| {pid} | 原则 {pid} | 落点摘要 | {status} | 指针 |")
    solution_path = directory / "solution.md"
    solution_path.write_text("\n".join(solution_lines) + "\n", encoding="utf-8")

    matrix_lines = [
        "| 编号 | 原则 | 断言 | 机读形态 | 状态 | 工单 |",
        "|---|---|---|---|---|---|",
    ]
    for index in range(1, 49):
        pid = f"P-{index:02d}"
        if pid in _UNCOVERED_IDS:
            status, work_order = "未覆盖登记", "—"
        elif pid in {"P-01", "P-02"}:
            status, work_order = "待实施", "W6"
        else:
            status, work_order = "现可用", "—"
        matrix_lines.append(
            f"| {pid} | 原则 {pid} | 断言 {pid} | 机读 {pid} | {status} | {work_order} |"
        )
    matrix_path = directory / "matrix.md"
    for pid, replacement in (matrix_row_overrides or {}).items():
        matrix_lines = [
            replacement if line.startswith(f"| {pid} |") else line
            for line in matrix_lines
        ]
    matrix_path.write_text("\n".join(matrix_lines) + "\n", encoding="utf-8")
    return solution_path, matrix_path


def test_alignment_passes_on_synthetic_pair(tmp_path: Path) -> None:
    """W15-T1 (US-3/4/5/6): the synthetic 48-row pair passes all assertions."""
    solution, matrix = _synthetic_tables(tmp_path)
    report = verify_alignment(solution, matrix)
    assert report["rows"] == 48
    assert report["alignment"] == "PASS"
    assert report["failures"] == []


def test_alignment_passes_on_real_documents() -> None:
    """W15-T1: the real pair passes when the planning artifacts exist locally."""
    if not (SOLUTION.is_file() and MATRIX.is_file()):
        pytest.skip("planning documents are gitignored working artifacts")
    report = verify_alignment(SOLUTION, MATRIX)
    assert report["rows"] == 48
    assert report["alignment"] == "PASS"
    assert report["failures"] == []


def test_alignment_detects_row_count_mismatch(tmp_path: Path) -> None:
    """W15-T1 (US-3): a dropped row fails with the matrix localization."""
    solution, matrix = _synthetic_tables(tmp_path)
    lines = matrix.read_text(encoding="utf-8").splitlines()
    kept = [line for line in lines if not line.startswith("| P-07 |")]
    matrix.write_text("\n".join(kept) + "\n", encoding="utf-8")
    report = verify_alignment(solution, matrix)
    assert report["alignment"] == "FAIL"
    assert any("matrix" in failure for failure in report["failures"])


def test_alignment_detects_numbering_gap(tmp_path: Path) -> None:
    """W15-T1 (US-3): a renumbered row breaks continuity with localization."""
    solution, matrix = _synthetic_tables(tmp_path)
    replacement = matrix.read_text(encoding="utf-8").replace(
        "| P-07 |", "| P-06 |", 1
    )
    matrix.write_text(replacement, encoding="utf-8")
    report = verify_alignment(solution, matrix)
    assert report["alignment"] == "FAIL"
    assert any("P-06" in failure and "row=" in failure for failure in report["failures"])


def test_alignment_detects_scope_correspondence_break(tmp_path: Path) -> None:
    """W15-T1 (US-4): breaking the 未评估↔未覆盖登记 correspondence fails."""
    solution, matrix = _synthetic_tables(
        tmp_path, solution_status_overrides={"P-24": "已实现"}
    )
    report = verify_alignment(solution, matrix)
    assert report["alignment"] == "FAIL"
    assert any("scope" in failure for failure in report["failures"])


def test_alignment_detects_missing_work_order(tmp_path: Path) -> None:
    """W15-T1 (US-5): a 待实施 row citing an unknown work order fails."""
    solution, matrix = _synthetic_tables(
        tmp_path,
        matrix_row_overrides={
            "P-02": "| P-02 | 原则 P-02 | 断言 P-02 | 机读 P-02 | 待实施 | W99 |"
        },
    )
    report = verify_alignment(solution, matrix)
    assert report["alignment"] == "FAIL"
    assert any("W99" in failure for failure in report["failures"])


def test_alignment_detects_evidence_pointer_on_uncovered(tmp_path: Path) -> None:
    """W15-T1 (US-6): an 未覆盖登记 row with an implementation anchor fails."""
    solution, matrix = _synthetic_tables(
        tmp_path,
        matrix_row_overrides={
            "P-23": "| P-23 | 原则 P-23 | 断言 P-23 | 机读 P-23 | 未覆盖登记 | `arsenal/rag.py:12` |"
        },
    )
    report = verify_alignment(solution, matrix)
    assert report["alignment"] == "FAIL"
    assert any("P-23" in failure for failure in report["failures"])


def test_cli_verify_alignment_end_to_end(tmp_path: Path) -> None:
    """W15-T2 (US-7/§8#13): positive 0 / negative non-0 with localization."""
    import os
    import subprocess
    import sys

    env = {key: value for key, value in os.environ.items() if key != "PYTHONPATH"}
    solution, matrix = _synthetic_tables(tmp_path / "positive")
    positive = subprocess.run(
        [
            sys.executable,
            "-m",
            "arsenal",
            "verify-alignment",
            "--principle-table",
            str(solution),
            "--matrix",
            str(matrix),
        ],
        capture_output=True,
        text=True,
        env=env,
    )
    assert positive.returncode == 0, positive.stderr
    assert "rows=48 alignment=PASS" in positive.stdout

    negative_solution, negative_matrix = _synthetic_tables(tmp_path / "negative")
    replacement = negative_matrix.read_text(encoding="utf-8").replace(
        "| P-07 |", "| P-06 |", 1
    )
    negative_matrix.write_text(replacement, encoding="utf-8")
    negative = subprocess.run(
        [
            sys.executable,
            "-m",
            "arsenal",
            "verify-alignment",
            "--principle-table",
            str(negative_solution),
            "--matrix",
            str(negative_matrix),
        ],
        capture_output=True,
        text=True,
        env=env,
    )
    assert negative.returncode != 0
    assert "row=" in negative.stdout


def test_original_documents_never_mutated(tmp_path: Path) -> None:
    """W15-T2 (US-7): the verifier never writes to its inputs."""
    solution, matrix = _synthetic_tables(tmp_path / "inputs")
    before = (solution.read_bytes(), matrix.read_bytes())
    verify_alignment(solution, matrix)
    after = (solution.read_bytes(), matrix.read_bytes())
    assert before == after
