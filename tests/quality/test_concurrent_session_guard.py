# -*- coding: utf-8 -*-
"""concurrent_session_guard 检测器单元测试（B3，≥4 场景）。

覆盖：干净环境 CLEAN / 在途卡 WARN / 收口卡不告警 / 认领 stash 指纹警告 /
--strict 相交非零与不相交归零。全部基于临时 git 仓库 fixture，零真实仓库副作用。
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "quality" / "concurrent_session_guard.py"

# commit-gate（hook 上下文）运行 pytest 时会注入 GIT_* 环境变量；
# fixture 的临时仓库操作必须剥离，否则被劫持到提交仓库。
GIT_ENV_KEYS = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")


def sanitized_env() -> dict[str, str]:
    return {k: v for k, v in os.environ.items() if k not in GIT_ENV_KEYS}


def git(repo: Path, *args: object) -> str:
    argv = [str(a) for a in args]
    proc = subprocess.run(
        ["git", "-C", str(repo), "-c", "user.email=guard@test", "-c", "user.name=guard", *argv],
        capture_output=True, text=True, encoding="utf-8", errors="replace", env=sanitized_env(),
    )
    assert proc.returncode == 0, f"git {argv} failed: {proc.stderr}"
    return proc.stdout


@pytest.fixture()
def repo(tmp_path: Path) -> Path:
    git(tmp_path, "init", "-q", "--initial-branch=main")
    (tmp_path / "a.txt").write_text("base\n", encoding="utf-8")
    git(tmp_path, "add", "a.txt")
    git(tmp_path, "commit", "-q", "-m", "init")
    return tmp_path


def run_guard(root: Path, *extra: str) -> subprocess.CompletedProcess:
    """进程内执行 concurrent_session_guard CLI（替代子进程：省进程创建开销）。

    git fixture 仍走子进程（真实 git 进程语义）；脚本部分进程内化。
    """
    import contextlib
    import importlib.util
    import io

    spec = importlib.util.spec_from_file_location("concurrent_session_guard", SCRIPT)
    guard = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(guard)

    class _Completed:
        def __init__(self, code: object, out: str, err: str) -> None:
            self.returncode = code
            self.stdout = out
            self.stderr = err

    argv = ["concurrent_session_guard.py", "--root", str(root), *extra]
    out, err = io.StringIO(), io.StringIO()
    saved_argv = sys.argv
    sys.argv = argv
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = guard.main()
            except SystemExit as exc:  # argparse 用法错误 → 退出 2（与子进程一致）
                code = exc.code
    finally:
        sys.argv = saved_argv
    return _Completed(code, out.getvalue(), err.getvalue())


def test_clean_environment(repo: Path) -> None:
    proc = run_guard(repo, "--json")
    assert proc.returncode == 0
    data = json.loads(proc.stdout)
    assert data["verdict"] == "CLEAN"
    assert data["open_cards"] == []
    assert data["claimed_stashes"] == []


def test_open_flow_card_warns(repo: Path) -> None:
    cards = repo / ".planning" / "flow-cards"
    cards.mkdir(parents=True)
    (cards / "20260101-demo.md").write_text("## F0–F7 状态\n| F1 | PASS | ... |\n", encoding="utf-8")
    proc = run_guard(repo, "--json")
    assert proc.returncode == 0
    data = json.loads(proc.stdout)
    assert data["verdict"] == "WARN"
    assert [c["id"] for c in data["open_cards"]] == ["20260101-demo"]


def test_closed_card_not_warned(repo: Path) -> None:
    cards = repo / ".planning" / "flow-cards"
    cards.mkdir(parents=True)
    (cards / "20260101-done.md").write_text("- 结论：R1 完成，证据留 .planning/。\n", encoding="utf-8")
    proc = run_guard(repo, "--json")
    data = json.loads(proc.stdout)
    assert data["open_cards"] == []
    assert data["verdict"] == "CLEAN"


def test_claimed_stash_warns(repo: Path) -> None:
    (repo / "a.txt").write_text("changed\n", encoding="utf-8")
    git(repo, "stash", "push", "-m", "concurrent recon work (not demo) - restore after flow finish")
    proc = run_guard(repo, "--json")
    assert proc.returncode == 0
    data = json.loads(proc.stdout)
    assert len(data["claimed_stashes"]) == 1
    assert "restore after flow finish" in data["claimed_stashes"][0]["message"]


def test_strict_intersection_blocks_only_on_overlap(repo: Path) -> None:
    git(repo, "checkout", "-q", "-b", "feature/task-x")
    (repo / "b.txt").write_text("task file\n", encoding="utf-8")
    git(repo, "add", "b.txt")
    git(repo, "commit", "-q", "-m", "task work")
    git(repo, "checkout", "-q", "main")
    cards = repo / ".planning" / "flow-cards"
    cards.mkdir(parents=True)
    (cards / "20260101-inflight.md").write_text("分支：feature/task-x 在途\n", encoding="utf-8")
    (repo / "b.txt").write_text("local edit\n", encoding="utf-8")
    git(repo, "add", "b.txt")
    proc = run_guard(repo, "--strict")
    assert proc.returncode == 2
    git(repo, "reset", "-q")
    proc = run_guard(repo, "--strict")
    assert proc.returncode == 0
