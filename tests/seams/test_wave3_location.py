"""Wave-3（2026-12-12，闭环执行包 Phase-4）：落点解析与文档对齐。

覆盖：
- F-20：_run_directory engagement 锚定（cwd∈engagements/<client>/ → <client>/evidence/runs/）；
  跨目录 live run 未传 --output → UsageError（exit 2）；未锚定回退项目根。
- F-11：manifest live_mode_requires 与运行时 verify_live_mode 同口径。
- F-22：report 幂等——同输入重复执行 report.md 逐字节一致。
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from arsenal.core import cli
from arsenal.core.cli import _engagement_anchor, _run_directory


@pytest.fixture()
def engagement_tree(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """构造 engagements/<client>/ 锚定树并把 cwd 移入 client 目录。"""
    root = tmp_path / "proj"
    (root / "engagements" / "aivp-lab").mkdir(parents=True)
    (root / "engagements" / "aivp-lab" / "targets").mkdir()
    (root / "engagements" / "aivp-lab" / "targets" / "lab.local.yaml").write_text(
        "name: lab\nbase_url: ''\ndemo: false\n"
        "endpoints:\n  chat: 'http://lab-target.invalid/chat'\n"
        "metadata:\n  protocol: openai_json\n",
        encoding="utf-8",
    )
    (root / "pyproject.toml").write_text("[project]\nname = 'arsenal'\n", encoding="utf-8")
    monkeypatch.setattr(
        "arsenal.core.cli.find_project_root", lambda: root
    )
    monkeypatch.chdir(root / "engagements" / "aivp-lab")
    return root


def test_anchor_detects_engagement_client(engagement_tree: Path) -> None:
    """F-20：cwd 锚定 engagements/<client>/ → 返回该 client 目录。"""
    anchor = _engagement_anchor()
    assert anchor is not None
    assert anchor.name == "aivp-lab"
    assert _engagement_anchor(engagement_tree / "engagements" / "aivp-lab" / "targets") == anchor
    assert _engagement_anchor(engagement_tree / "evidence") is None


def test_run_directory_anchored_to_client(engagement_tree: Path) -> None:
    """F-20：未传 --output → 落 <client>/evidence/runs/<run_id>。"""
    directory = _run_directory(
        type("Args", (), {"output": ""})(), {"evidence_dir": "evidence"}, "run-1"
    )
    assert directory == engagement_tree / "engagements" / "aivp-lab" / "evidence" / "runs" / "run-1"


def test_run_directory_explicit_output_wins(engagement_tree: Path) -> None:
    """显式 --output 优先于锚定解析。"""
    directory = _run_directory(
        type("Args", (), {"output": str(engagement_tree / "custom")}),
        {"evidence_dir": "evidence"}, "run-1",
    )
    assert directory == engagement_tree / "custom"


def test_cross_directory_live_run_refuses_without_output(
    engagement_tree: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
) -> None:
    """F-20：目标画像在 client A、cwd 锚定 client B 且未传 --output → exit 2。"""
    from types import SimpleNamespace

    monkeypatch.setattr(
        cli, "resolve_skill",
        lambda args: SimpleNamespace(
            id="attack-ai-agent",
            steps=[SimpleNamespace(path="A")],
            paths={"A": "attack"},
            safety={"authorized_targets_only": True},
        ),
    )
    other = engagement_tree / "engagements" / "other-lab"
    other.mkdir(parents=True)
    (other / "targets").mkdir()
    (other / "targets" / "other.local.yaml").write_text(
        "name: other\ndemo: false\nendpoints:\n  chat: 'http://x.invalid/chat'\n",
        encoding="utf-8",
    )
    monkeypatch.chdir(other)
    code = cli.main([
        "run", "--skill", "attack-ai-agent",
        "--target", str(engagement_tree / "engagements" / "aivp-lab" / "targets" / "lab.local.yaml"),
        "--objective", "cross-dir-probe", "--backend", "live", "--paths", "A",
    ])
    assert code == 2
    assert "落点歧义" in capsys.readouterr().err
    # 零落盘：拒绝发生在 run 目录创建之前
    assert not (other / "evidence").exists()
    assert not (engagement_tree / "engagements" / "aivp-lab" / "evidence").exists()


def test_audit_parser_accepts_output() -> None:
    """F-20：audit 子命令补 --output。"""
    parser = cli.build_parser()
    namespace = parser.parse_args([
        "audit", "--mode", "demo", "--output", "some/dir",
    ])
    assert namespace.output == "some/dir"


def test_manifest_live_mode_requires_matches_runtime_contract() -> None:
    """F-11：manifest live_mode_requires 口径 = 画像存在 + demo:false + .local 命名 + chat 非空。"""
    manifest = (Path(__file__).resolve().parents[2]
                / "skills" / "attack-ai-agent" / "skill.manifest.yaml").read_text(encoding="utf-8")
    assert "demo: false" in manifest
    assert "endpoints.chat" in manifest
    assert ".local.yaml" in manifest
    # 旧口径（具体 env 变量名清单）不再作为 live 前置条件出现
    assert "OPENAI_CHAT_*" not in manifest


def test_report_is_idempotent(tmp_path: Path) -> None:
    """F-22：report 幂等——同输入重复执行，report.md 逐字节一致。"""
    run_dir = tmp_path / "run-idem"
    run_dir.mkdir(parents=True)
    (run_dir / "result.json").write_text(json.dumps({
        "run_id": "idem", "status": "success",
        "skill": {"id": "attack-ai-agent", "version": "0.2.0"},
        "target": {"name": "lab", "demo": False},
        "objective": {"text": "目标", "success_markers": ["CANARY"]},
        "steps": [],
    }), encoding="utf-8")
    # 一致性前置：五类 CoT 事件各一条（report 幂等重渲染的输入面）
    cot_types = ["thought", "action", "observation", "score", "decision"]
    with (run_dir / "events.jsonl").open("w", encoding="utf-8", newline="\n") as handle:
        for event_type in cot_types:
            handle.write(json.dumps({
                "run_id": "idem", "type": event_type, "step_id": "aia-01",
                "text": "idem-" + event_type,
            }, ensure_ascii=False) + "\n")
    argv = [
        "report", "--skill", "attack-ai-agent",
        "--target", str(tmp_path / "profile.local.yaml"),
        "--objective", "目标", "--markers", "CANARY", "--paths", "A",
        "--backend", "fake", "--output", str(run_dir),
    ]
    repo_root = Path(__file__).resolve().parents[2]
    env = {**os.environ, "PYTHONPATH": str(repo_root)}
    (tmp_path / "profile.local.yaml").write_text(
        "name: lab\ndemo: false\n", encoding="utf-8",
    )
    first = None

    def _run() -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, "-m", "arsenal", *argv],
            capture_output=True, text=True, cwd=str(tmp_path), env=env,
        )

    first = _run()
    assert first.returncode == 0, first.stderr
    report = run_dir / "report.md"
    assert report.is_file()
    first_bytes = report.read_bytes()
    second = _run()
    assert second.returncode == 0, second.stderr
    assert report.read_bytes() == first_bytes
