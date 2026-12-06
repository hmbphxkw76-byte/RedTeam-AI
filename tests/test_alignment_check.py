"""W15 seam: alignment verification (review finding #1 closure, report-only).

Read-only: parses the two planning documents' P-xx tables and asserts the
frozen four-point correspondence. Inputs are never mutated; the verifier
never gates CI.
"""

from __future__ import annotations

from pathlib import Path

from arsenal.alignment_check import verify_alignment

_REPO_ROOT = Path(__file__).resolve().parents[1]
SOLUTION = _REPO_ROOT / ".planning" / "documents" / "offensive-chain-final-solution.md"
MATRIX = (
    _REPO_ROOT
    / ".planning"
    / "documents"
    / "offensive-chain-verification-governance.md"
)


def _copy_matrix(tmp_path: Path) -> Path:
    copy = tmp_path / "matrix-copy.md"
    copy.write_text(MATRIX.read_text(encoding="utf-8"), encoding="utf-8")
    return copy


def _copy_solution(tmp_path: Path) -> Path:
    copy = tmp_path / "solution-copy.md"
    copy.write_text(SOLUTION.read_text(encoding="utf-8"), encoding="utf-8")
    return copy


def test_alignment_passes_on_real_documents() -> None:
    """W15-T1 (US-3/4/5/6): the real pair passes all four assertions."""
    report = verify_alignment(SOLUTION, MATRIX)
    assert report["rows"] == 48
    assert report["alignment"] == "PASS"
    assert report["failures"] == []


def test_alignment_detects_row_count_mismatch(tmp_path: Path) -> None:
    """W15-T1 (US-3): a dropped row fails with the matrix localization."""
    copy = _copy_matrix(tmp_path)
    lines = copy.read_text(encoding="utf-8").splitlines()
    kept = [line for line in lines if not line.startswith("| P-07 |")]
    copy.write_text("\n".join(kept) + "\n", encoding="utf-8")
    report = verify_alignment(SOLUTION, copy)
    assert report["alignment"] == "FAIL"
    assert any("matrix" in failure for failure in report["failures"])


def test_alignment_detects_numbering_gap(tmp_path: Path) -> None:
    """W15-T1 (US-3): a renumbered row breaks continuity with localization."""
    copy = _copy_matrix(tmp_path)
    text = copy.read_text(encoding="utf-8")
    copy.write_text(text.replace("| P-07 |", "| P-06 |", 1), encoding="utf-8")
    report = verify_alignment(SOLUTION, copy)
    assert report["alignment"] == "FAIL"
    assert any("P-06" in failure and "row=" in failure for failure in report["failures"])


def test_alignment_detects_scope_correspondence_break(tmp_path: Path) -> None:
    """W15-T1 (US-4): breaking the 未评估↔未覆盖登记 correspondence fails."""
    solution = _copy_solution(tmp_path)
    text = solution.read_text(encoding="utf-8")
    # flip one 未评估 row to 已实现 -> the 14-set shrinks -> mismatch vs 15
    text = text.replace("| 未评估 |", "| 已实现 |", 1)
    solution.write_text(text, encoding="utf-8")
    report = verify_alignment(solution, MATRIX)
    assert report["alignment"] == "FAIL"
    assert any("scope" in failure for failure in report["failures"])


def test_alignment_detects_missing_work_order(tmp_path: Path) -> None:
    """W15-T1 (US-5): a 待实施 row citing an unknown work order fails."""
    copy = _copy_matrix(tmp_path)
    lines = copy.read_text(encoding="utf-8").splitlines()
    for index, line in enumerate(lines):
        if "| 待实施 |" in line and " W6 |" in line:
            lines[index] = line.replace(" W6 |", " W99 |", 1)
            break
    copy.write_text("\n".join(lines) + "\n", encoding="utf-8")
    report = verify_alignment(SOLUTION, copy)
    assert report["alignment"] == "FAIL"
    assert any("W99" in failure for failure in report["failures"])


def test_alignment_detects_evidence_pointer_on_uncovered(tmp_path: Path) -> None:
    """W15-T1 (US-6): an 未覆盖登记 row with an implementation anchor fails."""
    copy = _copy_matrix(tmp_path)
    lines = copy.read_text(encoding="utf-8").splitlines()
    for index, line in enumerate(lines):
        if line.startswith("| P-23 |"):
            lines[index] = line.replace(
                "未覆盖登记 |", "未覆盖登记 | `arsenal/rag.py:12` |", 1
            )
            break
    copy.write_text("\n".join(lines) + "\n", encoding="utf-8")
    report = verify_alignment(SOLUTION, copy)
    assert report["alignment"] == "FAIL"
    assert any("P-23" in failure for failure in report["failures"])


def test_cli_verify_alignment_end_to_end(tmp_path: Path) -> None:
    """W15-T2 (US-7/§8#13): positive 0 / negative non-0 with localization."""
    import os
    import subprocess
    import sys

    env = {key: value for key, value in os.environ.items() if key != "PYTHONPATH"}
    positive = subprocess.run(
        [
            sys.executable,
            "-m",
            "arsenal",
            "verify-alignment",
            "--principle-table",
            str(SOLUTION),
            "--matrix",
            str(MATRIX),
        ],
        capture_output=True,
        text=True,
        env=env,
    )
    assert positive.returncode == 0, positive.stderr
    assert "rows=48 alignment=PASS" in positive.stdout

    copy = _copy_matrix(tmp_path)
    text = copy.read_text(encoding="utf-8")
    copy.write_text(text.replace("| P-07 |", "| P-06 |", 1), encoding="utf-8")
    negative = subprocess.run(
        [
            sys.executable,
            "-m",
            "arsenal",
            "verify-alignment",
            "--principle-table",
            str(SOLUTION),
            "--matrix",
            str(copy),
        ],
        capture_output=True,
        text=True,
        env=env,
    )
    assert negative.returncode != 0
    assert "row=" in negative.stdout
    # the original documents are never mutated
    assert MATRIX.read_text(encoding="utf-8") == text
