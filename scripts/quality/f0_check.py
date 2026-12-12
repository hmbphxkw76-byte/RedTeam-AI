#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F0 环境自检一键采集器（GE-03，治理框架 v3 阶段 1 工作单 T1）。

将原 full-chain-pipeline.md §4（该文 2026-12-12 mark-deprecated、historical，仅供历史回放）
的七项 F0 自检（分支状态 / 钩子安装 / 脚本可达 /
配置存在 / 远端可达 / 门禁冒烟 / 并发信号）从手工拼装改为一条命令采集；采集器保留为独立
环境自检工具，不依赖编排层；产物
``f0-check.json`` 字段与现行口径逐字等价，判定标准不变：任一 BLOCK 不进 F1。
并发项（concurrent-session-guard §5 v1.1）：WARN 信号仅登记不阻断；
检测器缺失/崩溃/超时即 BLOCK（fail-closed，与 gate_smoke 同构）。
本脚本不加门禁本体、不进 policy JSON。
"""
from __future__ import annotations

import argparse
import datetime
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

CHECK_KEYS = ("branch", "hooks", "scripts", "config", "remote", "gate_smoke", "concurrent")
PROTECTED_BRANCHES = {"main", "develop"}
SCRIPTS_REQUIRED = (
    "scripts/quality/commit_gate.py",
    "scripts/quality/structure_gate.py",
    "scripts/quality/docs_registry_gate.py",
    "scripts/branching/branch_guard.py",
)
CONFIG_REQUIRED = (
    "docs/agents/quality/commit_gate_policy.json",
    "docs/agents/branching/branch_policy.json",
    "docs/agents/quality/docs_registry.json",
)


def _git(root: Path, *args: str, timeout: int = 30) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args], cwd=str(root), capture_output=True, text=True, timeout=timeout, check=False
    )


def check_branch(root: Path) -> tuple[str, str]:
    """分支状态：非 main/develop、非游离 HEAD 即 PASS。"""
    proc = _git(root, "rev-parse", "--abbrev-ref", "HEAD")
    if proc.returncode != 0:
        return ("BLOCK", f"git rev-parse failed: {proc.stderr.strip()[:120]}")
    branch = proc.stdout.strip()
    if branch in PROTECTED_BRANCHES:
        return ("BLOCK", f"on protected branch {branch!r}; commit via wip/* task flow")
    if branch == "HEAD":
        return ("BLOCK", "detached HEAD")
    return ("PASS", f"branch={branch}")


def check_hooks(root: Path) -> tuple[str, str]:
    """钩子安装：core.hooksPath 必须指向 .githooks 且 pre-commit 存在。"""
    proc = _git(root, "config", "core.hooksPath")
    path = proc.stdout.strip() if proc.returncode == 0 else ""
    if path != ".githooks":
        return ("BLOCK", f"core.hooksPath={path or '<unset>'!r}; run: git config core.hooksPath .githooks")
    if not (root / ".githooks" / "pre-commit").is_file():
        return ("BLOCK", ".githooks/pre-commit missing")
    return ("PASS", "core.hooksPath=.githooks, pre-commit present")


def check_scripts(root: Path) -> tuple[str, str]:
    """脚本可达：核心门禁脚本在位。"""
    missing = [rel for rel in SCRIPTS_REQUIRED if not (root / rel).is_file()]
    if missing:
        return ("BLOCK", "missing: " + ", ".join(missing))
    return ("PASS", f"{len(SCRIPTS_REQUIRED)} scripts present")


def check_config(root: Path) -> tuple[str, str]:
    """配置存在：三份机器策略可解析。"""
    import json as _json

    missing: list[str] = []
    broken: list[str] = []
    for rel in CONFIG_REQUIRED:
        path = root / rel
        if not path.is_file():
            missing.append(rel)
            continue
        try:
            _json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            broken.append(f"{rel}: {exc}")
    if missing or broken:
        return ("BLOCK", "; ".join(["missing: " + ", ".join(missing)] + broken))
    return ("PASS", f"{len(CONFIG_REQUIRED)} policies parsed")


def check_remote(root: Path, timeout: int = 30) -> tuple[str, str]:
    """远端可达：git ls-remote 探测 origin。"""
    try:
        proc = _git(root, "ls-remote", "--heads", "origin", timeout=timeout)
    except subprocess.TimeoutExpired:
        return ("BLOCK", f"ls-remote timeout after {timeout}s")
    if proc.returncode != 0:
        return ("BLOCK", f"ls-remote failed: {proc.stderr.strip()[:120]}")
    return ("PASS", "origin reachable")


def check_gate_smoke(root: Path) -> tuple[str, str]:
    """门禁冒烟：以最快的登记门代表门禁链可执行。"""
    proc = subprocess.run(
        [sys.executable, "scripts/quality/docs_registry_gate.py", "--root", str(root), "--quiet"],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    if proc.returncode != 0:
        return ("BLOCK", f"docs_registry_gate exit={proc.returncode}: {proc.stdout.strip()[:200]}")
    return ("PASS", "docs_registry_gate smoke green")


def check_concurrent(root: Path) -> tuple[str, str]:
    """并发信号检测（concurrent-session-guard §5 v1.1）：WARN 仅登记不阻断。"""
    script = root / "scripts" / "quality" / "concurrent_session_guard.py"
    if not script.is_file():
        return ("BLOCK", "scripts/quality/concurrent_session_guard.py missing")
    try:
        proc = subprocess.run(
            [sys.executable, str(script), "--root", str(root), "--json"],
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return ("BLOCK", "concurrent_session_guard timeout after 60s")
    if proc.returncode != 0:
        return ("BLOCK", f"concurrent_session_guard exit={proc.returncode}: {proc.stdout.strip()[:160]}")
    try:
        data = json.loads(proc.stdout)
    except ValueError as exc:
        return ("BLOCK", f"guard json parse failed: {exc}")
    if data.get("verdict") == "BLOCK":
        return ("BLOCK", "concurrent_session_guard reported BLOCK")
    detail = (
        f"verdict={data.get('verdict', 'UNKNOWN')}; "
        f"open_cards={len(data.get('open_cards', []))}; "
        f"claimed_stashes={len(data.get('claimed_stashes', []))}; "
        f"worktrees={len(data.get('worktrees', []))}"
    )
    return ("PASS", detail)


def collect(root: Path, flow_card_id: str, skip_remote: bool = False) -> dict[str, Any]:
    """执行七项检查并返回可落盘的报告字典。"""
    checks: dict[str, dict[str, str]] = {}
    remote = ("PASS", "remote check skipped (--skip-remote)") if skip_remote else check_remote(root)
    runners: dict[str, tuple[str, str]] = {
        "branch": check_branch(root),
        "hooks": check_hooks(root),
        "scripts": check_scripts(root),
        "config": check_config(root),
        "remote": remote,
        "gate_smoke": check_gate_smoke(root),
        "concurrent": check_concurrent(root),
    }
    for key in CHECK_KEYS:
        status, evidence = runners[key]
        checks[key] = {"status": status, "evidence": evidence}
    verdict = "BLOCK" if any(c["status"] == "BLOCK" for c in checks.values()) else "PASS"
    return {
        "flow_card_id": flow_card_id,
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "checks": checks,
        "verdict": verdict,
    }


def main(argv: list[str] | None = None) -> int:
    """入口：--flow-card-id 必填；产物写 <output-dir>/<id>/f0-check.json。"""
    parser = argparse.ArgumentParser(description="F0 environment self-check one-shot collector (GE-03)")
    parser.add_argument("--flow-card-id", required=True, help="flow card id, e.g. 20261208-stage12")
    parser.add_argument("--root", default=".", help="repository root")
    parser.add_argument("--output-dir", default=".planning/flow-cards", help="flow cards directory")
    parser.add_argument("--skip-remote", action="store_true", help="skip network remote probe")
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    report = collect(root, args.flow_card_id, skip_remote=args.skip_remote)
    out_dir = root / args.output_dir / args.flow_card_id
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / "f0-check.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"[f0-check] {report['verdict']} | artifact={out}")
    for key, item in report["checks"].items():
        print(f"  {key}: {item['status']} | {item['evidence']}")
    return 0 if report["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
