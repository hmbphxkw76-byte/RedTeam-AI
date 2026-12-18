#!/usr/bin/env python3
"""CI/CD 测试基线校验门（G1–G8）。

依据：docs/agents/quality/ci-test-baseline.md §4、§6。
任一校验失败即 exit 1（CI 红），全 PASS exit 0。

用法：
    python scripts/quality/ci_test_baseline_gate.py --root .
    python scripts/quality/ci_test_baseline_gate.py --root . --json docs/agents/reports/ci-test-baseline-report.json
    # G7/G8 注入实测值（CI 可选）：
    python scripts/quality/ci_test_baseline_gate.py --root . --collect-count 1888 \
        --coverage-json .planning/merge-verify/coverage-after.json \
        --full-suite-seconds 72 --daily-seconds 97
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

# canonical 命令表（与 ci-test-baseline.md §2 一一对应；workflow 文件名 → 命令）
CANONICAL = {
    "release.yml": "python -m pytest -n auto --dist=loadfile",
    "governance-reports.yml": 'python -m pytest -m "not slow"',
    "skill-alignment-gate.yml": "python -m pytest tests/skill-alignment -q",
}

REQUIRED_MARKERS = ("slow", "integration")
REQUIRED_DEPS = ("pytest-xdist", "pytest-timeout")
REGISTRY_REL = "docs/agents/quality/docs_registry.json"
BASELINE_DOC_REL = "docs/agents/quality/ci-test-baseline.md"

# G7 覆盖等价基线（2026-12-18 参数化合并后实测；口径见 ci-test-baseline.md §6）
BASELINE_COLLECT_COUNT = 1888          # 合并后可收集场景数（合并前 1886）
BASELINE_FUNC_DEFS = 1596              # 合并后测试函数定义数（合并前 1639）
BASELINE_STMT_COVERAGE_PCT = 87.7352   # 语句覆盖率 %
BASELINE_BRANCH_COVERAGE_PCT = 75.7642  # 分支覆盖率 %
COVERAGE_EQUIV_TOLERANCE_PP = 0.5      # 覆盖率允许漂移上限（百分点）

# G8 性能预算线（ci-test-baseline.md §6；超线即红）
BUDGET_FULL_SUITE_SECONDS = 60         # 全量并行回归预算
BUDGET_DAILY_SUBSET_SECONDS = 180      # 日常子集（not slow）预算


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def check_g1_workflows(root: Path) -> list[str]:
    """G1：workflow pytest 调用与 canonical 表逐字一致。"""
    problems: list[str] = []
    wf_dir = root / ".github" / "workflows"
    for name, canonical in CANONICAL.items():
        path = wf_dir / name
        if not path.is_file():
            problems.append(f"G1: workflow 缺失：{name}")
            continue
        text = _read(path)
        if canonical not in text:
            problems.append(f"G1: {name} 缺少 canonical 命令：{canonical}")
    # 其他 workflow 不得出现未登记的 pytest 运行调用
    for path in sorted(wf_dir.glob("*.yml")):
        if path.name in CANONICAL:
            continue
        for line in _read(path).splitlines():
            stripped = line.strip()
            if stripped.startswith("run:") and "python -m pytest" in stripped:
                problems.append(
                    f"G1: {path.name} 含未登记的 pytest 调用：{stripped[:80]}"
                )
    return problems


def check_g2_markers(root: Path) -> list[str]:
    """G2：pyproject markers 与规范 §3 一致。"""
    problems: list[str] = []
    text = _read(root / "pyproject.toml")
    m = re.search(r"^markers\s*=\s*\[(.*?)\]", text, re.S | re.M)
    if not m:
        return ["G2: pyproject.toml 缺少 markers 注册表"]
    block = m.group(1)
    for marker in REQUIRED_MARKERS:
        if f'"{marker}' not in block:
            problems.append(f"G2: markers 缺少 {marker}")
    return problems


def check_g3_registry(root: Path) -> list[str]:
    """G3：基线文档已登记且 docs_registry_gate PASS。"""
    problems: list[str] = []
    registry = root / REGISTRY_REL
    if registry.is_file():
        data = json.loads(_read(registry))
        paths = {d["path"] for d in data.get("documents", [])}
        if BASELINE_DOC_REL not in paths:
            problems.append(f"G3: {BASELINE_DOC_REL} 未登记于 docs_registry.json")
    else:
        problems.append(f"G3: registry 缺失：{REGISTRY_REL}")
    readme = _read(root / "docs" / "README.md")
    if "ci-test-baseline.md" not in readme:
        problems.append("G3: docs/README.md §4 缺少 ci-test-baseline 主题行")
    gate = root / "scripts" / "quality" / "docs_registry_gate.py"
    if gate.is_file():
        proc = subprocess.run(
            [sys.executable, str(gate), "--root", str(root)],
            capture_output=True, text=True,
        )
        if proc.returncode != 0:
            problems.append(f"G3: docs_registry_gate 失败：{proc.stdout[-300:]}")
    else:
        problems.append("G3: docs_registry_gate.py 缺失")
    return problems


def check_g4_deps(root: Path) -> list[str]:
    """G4：requirements.txt 与 constraints 双文件声明并行/超时依赖。"""
    problems: list[str] = []
    for rel in ("requirements.txt", "config/requirements.constraints"):
        path = root / rel
        if not path.is_file():
            problems.append(f"G4: 依赖文件缺失：{rel}")
            continue
        text = _read(path)
        for dep in REQUIRED_DEPS:
            if dep not in text:
                problems.append(f"G4: {rel} 缺少 {dep}")
    return problems


def check_g5_doc(root: Path) -> list[str]:
    """G5：基线规范文档存在。"""
    path = root / BASELINE_DOC_REL
    if not path.is_file():
        return [f"G5: 基线文档缺失：{BASELINE_DOC_REL}"]
    text = _read(path)
    for section in ("Canonical 命令表", "用例分层", "固化机制", "变更程序"):
        if section not in text:
            return [f"G5: 基线文档缺少章节：{section}"]
    return []


def check_g6_self() -> list[str]:
    """G6：校验器自检（--help 可执行即装置可用；避免递归自调用）。"""
    here = Path(__file__).resolve()
    proc = subprocess.run(
        [sys.executable, str(here), "--help"], capture_output=True, text=True
    )
    if proc.returncode != 0:
        return [f"G6: 自检失败：{proc.stdout[-300:]}"]
    return []


def check_g7_coverage_equivalence(
    root: Path,
    collect_count: int | None,
    coverage_json: str | None,
) -> list[str]:
    """G7：合并用例覆盖等价。

    - 未注入实测数据时：校验规范文档 §6 声明了等价性口径与合并规程（装置就绪）。
    - 注入 collect-count / coverage-json 时：比对场景数与覆盖率漂移 ≤ 0.5pp。
    """
    problems: list[str] = []
    doc_text = _read(root / BASELINE_DOC_REL)
    for required in ("用例合并规程", "覆盖等价"):
        if required not in doc_text:
            problems.append(f"G7: 基线文档缺少「{required}」声明（§6 合并规程）")

    if collect_count is not None:
        drift = abs(collect_count - BASELINE_COLLECT_COUNT)
        # 场景数允许小幅波动（BC 兼容别名等），但不得超过 5
        if drift > 5:
            problems.append(
                f"G7: 收集场景数 {collect_count} 偏离基线 {BASELINE_COLLECT_COUNT} 达 {drift}（上限 5）"
            )

    if coverage_json:
        path = Path(coverage_json)
        if not path.is_absolute():
            path = root / path
        if not path.is_file():
            problems.append(f"G7: 覆盖率报告缺失：{coverage_json}")
        else:
            totals = json.loads(_read(path)).get("totals", {})
            for key, baseline, label in (
                ("percent_statements_covered", BASELINE_STMT_COVERAGE_PCT, "语句"),
                ("percent_branches_covered", BASELINE_BRANCH_COVERAGE_PCT, "分支"),
            ):
                actual = totals.get(key)
                if actual is None:
                    problems.append(f"G7: 覆盖率报告缺少 {key}")
                    continue
                drift = abs(float(actual) - baseline)
                if drift > COVERAGE_EQUIV_TOLERANCE_PP:
                    problems.append(
                        f"G7: {label}覆盖率漂移 {drift:.4f}pp 超上限 "
                        f"{COVERAGE_EQUIV_TOLERANCE_PP}pp（基线 {baseline}，实测 {actual}）"
                    )
    return problems


def check_g8_performance_budget(
    full_suite_seconds: float | None,
    daily_seconds: float | None,
) -> list[str]:
    """G8：性能预算线。注入实测秒数时超线即红；未注入时校验预算常量就绪。"""
    problems: list[str] = []
    if BUDGET_FULL_SUITE_SECONDS <= 0 or BUDGET_DAILY_SUBSET_SECONDS <= 0:
        problems.append("G8: 性能预算常量未配置")
    if full_suite_seconds is not None and full_suite_seconds > BUDGET_FULL_SUITE_SECONDS:
        problems.append(
            f"G8: 全量回归 {full_suite_seconds:.1f}s 超预算 {BUDGET_FULL_SUITE_SECONDS}s"
        )
    if daily_seconds is not None and daily_seconds > BUDGET_DAILY_SUBSET_SECONDS:
        problems.append(
            f"G8: 日常子集 {daily_seconds:.1f}s 超预算 {BUDGET_DAILY_SUBSET_SECONDS}s"
        )
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="CI/CD 测试基线校验门（G1–G8）")
    parser.add_argument("--root", default=".", help="仓库根目录")
    parser.add_argument("--json", default=None, help="可选 JSON 报告落盘路径")
    parser.add_argument("--check-self", action="store_true",
                        help="仅执行 G6 自检（供 G6 递归调用）")
    parser.add_argument("--collect-count", type=int, default=None,
                        help="G7：注入实测收集场景数")
    parser.add_argument("--coverage-json", default=None,
                        help="G7：注入 coverage JSON 报告路径")
    parser.add_argument("--full-suite-seconds", type=float, default=None,
                        help="G8：注入实测全量回归秒数")
    parser.add_argument("--daily-seconds", type=float, default=None,
                        help="G8：注入实测日常子集秒数")
    args = parser.parse_args(argv)

    if args.check_self:
        problems = check_g6_self()
        _report(problems, args.json)
        return 1 if problems else 0

    root = Path(args.root).resolve()
    checks = {
        "G1 workflow canonical 一致": check_g1_workflows(root),
        "G2 markers 一致": check_g2_markers(root),
        "G3 文档登记 + registry 门": check_g3_registry(root),
        "G4 依赖双文件声明": check_g4_deps(root),
        "G5 基线文档存在": check_g5_doc(root),
        "G6 校验器自检": check_g6_self(),
        "G7 合并用例覆盖等价": check_g7_coverage_equivalence(
            root, args.collect_count, args.coverage_json),
        "G8 性能预算线": check_g8_performance_budget(
            args.full_suite_seconds, args.daily_seconds),
    }
    problems = {name: items for name, items in checks.items() if items}
    _report(problems, args.json, root)
    return 1 if problems else 0


def _report(problems: dict[str, list[str]], json_path: str | None, root: Path = Path(".")) -> None:
    if json_path:
        payload = {
            "root": str(root),
            "passed": not problems,
            "failures": {k: v for k, v in problems.items()},
        }
        out = Path(json_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    if problems:
        print("CI-TEST-BASELINE: FAIL")
        for name, items in problems.items():
            for item in items:
                print(f"  [{name}] {item}")
    else:
        print("CI-TEST-BASELINE: PASS (G1-G8)")


if __name__ == "__main__":
    raise SystemExit(main())
