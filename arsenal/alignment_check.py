"""W15 seam: alignment verification (review finding #1 closure, report-only).

Read-only: parses the two planning documents' P-xx tables and asserts the
frozen four-point correspondence (48 contiguous rows; the 未评估 ↔ 未覆盖登记
scope correspondence "14 + work-order-less P-23"; 待实施 rows citing work
orders that exist in the implementation plan §1–§4; uncovered rows carrying
no implementation evidence anchors). Inputs are never mutated; the verifier
never gates CI (frozen source explicitly excludes commit-gate integration).
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

_ROW_PATTERN = re.compile(r"^\|\s*(P-\d{2})\s*\|")
_ANCHOR_PATTERN = re.compile(r"(arsenal|scripts|skills|tests|config)/[^\s`|]+:\d+")
_TOKEN_WORK_ORDER = re.compile(r"W\d+")
# The implementation plan freezes fifteen work-order headings (§1–§4):
# W1…W15. Kept as a constant because the CLI signature carries only the two
# verified documents.
KNOWN_WORK_ORDERS = frozenset(f"W{index}" for index in range(1, 16))


def _parse_table(path: Path) -> list[dict[str, Any]]:
    """Parse P-xx table rows in file order (id, cells, source line number)."""
    entries: list[dict[str, Any]] = []
    for lineno, line in enumerate(
        path.read_text(encoding="utf-8").splitlines(), start=1
    ):
        match = _ROW_PATTERN.match(line)
        if not match:
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        entries.append({"id": match.group(1), "cells": cells, "line": lineno})
    return entries


def _mismatch_with_line(
    entries: list[dict[str, Any]], expected: list[str], label: str
) -> str:
    """Describe the first ordering/count deviation with source localization."""
    for index, want in enumerate(expected):
        got = entries[index]["id"] if index < len(entries) else "<missing>"
        if got != want:
            line = entries[index]["line"] if index < len(entries) else "?"
            return (
                f"{label} not 48 contiguous rows P-01..P-48 "
                f"(position {index + 1}: got {got}, want {want}, row={line})"
            )
    return (
        f"{label} not 48 contiguous rows P-01..P-48 "
        f"(length {len(entries)} vs {len(expected)})"
    )


def verify_alignment(
    solution_path: str | Path,
    matrix_path: str | Path,
    plan_work_orders: frozenset[str] = KNOWN_WORK_ORDERS,
) -> dict[str, Any]:
    """Run the four frozen assertions and return the machine-readable report."""
    solution = _parse_table(Path(solution_path))
    matrix = _parse_table(Path(matrix_path))
    failures: list[str] = []

    expected_ids = [f"P-{index:02d}" for index in range(1, 49)]
    solution_ids = [entry["id"] for entry in solution]
    matrix_ids = [entry["id"] for entry in matrix]
    if solution_ids != expected_ids:
        failures.append(_mismatch_with_line(solution, expected_ids, "principle table"))
    if matrix_ids != expected_ids:
        failures.append(_mismatch_with_line(matrix, expected_ids, "matrix"))

    unassessed = {
        entry["id"]
        for entry in solution
        if len(entry["cells"]) > 3 and entry["cells"][3] == "未评估"
    }
    uncovered = {
        entry["id"] for entry in matrix if "未覆盖登记" in entry["cells"]
    }
    expected_uncovered = unassessed | {"P-23"}
    if uncovered != expected_uncovered:
        only_solution = sorted(expected_uncovered - uncovered)
        only_matrix = sorted(uncovered - expected_uncovered)
        failures.append(
            "scope correspondence mismatch: solution 未评估 "
            f"{len(unassessed)} + P-23 vs matrix 未覆盖登记 {len(uncovered)}"
            f" (missing in matrix: {only_solution}; extra in matrix: {only_matrix})"
        )

    for entry in matrix:
        if "待实施" not in entry["cells"]:
            continue
        for token in _TOKEN_WORK_ORDER.findall(" ".join(entry["cells"])):
            if token not in plan_work_orders:
                failures.append(
                    f"row={entry['line']} id={entry['id']}: 待实施 work order "
                    f"{token} not found in implementation plan §1–§4"
                )

    for entry in matrix:
        if "未覆盖登记" in entry["cells"] and _ANCHOR_PATTERN.search(
            " ".join(entry["cells"])
        ):
            failures.append(
                f"row={entry['line']} id={entry['id']}: 未覆盖登记 row carries "
                "an implementation evidence anchor"
            )

    return {
        "rows": len(solution),
        "alignment": "PASS" if not failures else "FAIL",
        "failures": failures,
        "unassessed": len(unassessed),
        "uncovered": len(uncovered),
    }
