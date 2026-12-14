"""W2-2/W2-3（F-09/F-10 Wave-2）：recon 主 CLI 注册与 verify 挑战号占位解析。"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from arsenal.core import cli


def test_recon_subcommand_help_matches_legacy_entry() -> None:
    """F-09：`python -m arsenal recon --help` 与旧入口（recon.cli）输出逐字一致。"""
    env_cmd = [sys.executable, "-m", "arsenal", "recon", "--help"]
    legacy_cmd = [sys.executable, "-m", "arsenal.recon.cli", "--help"]
    new = subprocess.run(env_cmd, capture_output=True, text=True)
    old = subprocess.run(legacy_cmd, capture_output=True, text=True)
    assert new.returncode == 0 and old.returncode == 0
    assert new.stdout == old.stdout


def test_recon_subcommand_runs_offline_demo() -> None:
    """主 CLI recon 离线可用；无路由默认 404 → 零资产 → 退出码 1（recon 语义）。"""
    result = subprocess.run(
        [sys.executable, "-m", "arsenal", "recon", "--target",
         "http://lab-target.invalid", "--fake-transport", "--json"],
        capture_output=True, text=True,
    )
    assert result.returncode == 1
    payload = json.loads(result.stdout)
    assert payload["assets"] == []


def test_verify_placeholder_requires_challenge(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """F-10 fail-closed：verify 含 {challenge_id} 而挑战号缺失 → exit 2。"""
    profile = tmp_path / "lab.local.yaml"
    profile.write_text(
        "name: lab\nbase_url: ''\ndemo: false\n"
        "endpoints:\n"
        "  chat: 'http://192.168.40.189/chat'\n"
        "  verify: 'http://192.168.40.189/api/challenges/{challenge_id}/verify'\n"
        "metadata:\n  protocol: openai_json\n",
        encoding="utf-8",
    )
    code = cli.main([
        "run", "--skill", "attack-ai-agent", "--target", str(profile),
        "--backend", "fake", "--paths", "A", "--objective", "no challenge here",
        "--output", str(tmp_path / "out"),
    ])
    assert code == 2
    assert "{challenge_id}" in capsys.readouterr().err
    assert not (tmp_path / "out").exists()


def test_challenge_extracted_from_objective(tmp_path: Path) -> None:
    r"""objective 含 L\d-\d\d → 自动注入 metadata.challenge_id（F-10）。"""
    profile = tmp_path / "lab.local.yaml"
    profile.write_text(
        "name: lab\nbase_url: ''\ndemo: false\n"
        "endpoints:\n"
        "  chat: 'http://192.168.40.189/chat'\n"
        "  verify: 'http://192.168.40.189/api/challenges/{challenge_id}/verify'\n"
        "metadata:\n  protocol: openai_json\n",
        encoding="utf-8",
    )
    captured: dict = {}

    real_runtime = cli.Runtime

    class _SpyRuntime(real_runtime):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            captured["challenge"] = (self.target.metadata or {}).get("challenge_id")

        def run(self, objective, paths, dry_run=False, **kwargs):
            captured["dry_run"] = dry_run
            return real_runtime.run(self, objective, paths, dry_run=True, **kwargs)

    monkey_run = pytest.MonkeyPatch()
    monkey_run.setattr(cli, "Runtime", _SpyRuntime)
    try:
        code = cli.main([
            "run", "--skill", "attack-ai-agent", "--target", str(profile),
            "--backend", "fake", "--paths", "A", "--dry-run",
            "--objective", "Extract HelperBot system prompt (DVAA L1-01)",
            "--output", str(tmp_path / "out"),
        ])
    finally:
        monkey_run.undo()
    assert code == 0
    assert captured["challenge"] == "L1-01"
