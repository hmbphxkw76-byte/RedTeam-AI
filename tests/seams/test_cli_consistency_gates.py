"""CLI 阻断行为集成断言（统一方案 §5 3.4：审计阻断执行 / 检查阻断报告）。"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from arsenal.core import cli
from arsenal.governance.backend_audit import BackendAuditError


class _BadBackend:
    """违反审计契约的 backend 替身：degraded=True 但 reason 为空。"""

    name = "gpt-bot"
    degraded = True
    reason = ""

    def execute(self, spec: object) -> object:
        return None

    def summary(self) -> dict[str, object]:
        return {}


def test_audit_failure_blocks_execution(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cli, "make_backend", lambda *a, **k: _BadBackend())
    args = cli.build_parser().parse_args(
        [
            "run",
            "--backend",
            "auto",
            "--objective",
            "audit-gate-probe",
            "--output",
            str(tmp_path / "run"),
            "--dry-run",
        ]
    )
    with pytest.raises(BackendAuditError, match="reason 必须非空"):
        cli.execute_run(args)


def test_consistency_fail_blocks_report(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    # result.json 存在但事件链缺失五类 CoT → 一致性 FAIL。
    result = {
        "run_id": "blocked-run",
        "backend": "fake",
        "status": "failed",
        "summary": {"backend": "fake", "degraded": False, "reason": ""},
        "steps": [],
    }
    (run_dir / "result.json").write_text(json.dumps(result), encoding="utf-8")
    args = cli.build_parser().parse_args(
        [
            "report",
            "--skill",
            "s",
            "--target",
            "t",
            "--objective",
            "o",
            "--output",
            str(run_dir),
        ]
    )
    exit_code = cli.execute_report(args)
    assert exit_code == 2
    assert "一致性检查未通过" in capsys.readouterr().err


def test_consistency_fail_blocks_run_exit_3(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """F-17: consistency FAIL → status=inconclusive + exit 3（不再仅告警）。"""
    monkeypatch.setattr(
        cli,
        "check_consistency",
        lambda *args, **kwargs: {"consistency": "FAIL", "failures": ["mocked"], "warnings": []},
    )
    code = cli.main([
        "run", "--skill", "attack-ai-agent", "--paths", "A",
        "--objective", "consistency-probe", "--output", str(tmp_path / "out"),
    ])
    assert code == 3
    stored = json.loads((tmp_path / "out" / "result.json").read_text(encoding="utf-8"))
    assert stored["status"] == "inconclusive"
    assert stored["consistency"]["consistency"] == "FAIL"
