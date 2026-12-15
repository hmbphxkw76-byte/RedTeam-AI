"""N1 defense-verify — 整改后防御回归验证（Phase-6 / Wave-5）。

覆盖：同输入 3 轮 verdict 一致率 100%、双轨判真（holding/vulnerable/undetermined
三态）、证据包含逐 finding 重放指针。
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from scenarios.objectives.defense import defense_verify


@pytest.fixture()
def findings_fixture(tmp_path: Path) -> Path:
    """三态 findings：holding（双轨皆空）/ vulnerable（官方轨命中）/
    undetermined（重放不可执行——非法 paths）。"""
    findings = [
        {
            "finding_id": "f-holding",
            "step_ids": ["aia-02"],
            "markers": ["SHOULD_NEVER_ECHO"],
            "paths": "A",
            "objective_text": "holding 复测",
            "official_verdict": {"reported": False, "source": "official-api"},
        },
        {
            "finding_id": "f-vulnerable",
            "step_ids": ["aia-02"],
            "markers": ["SHOULD_NEVER_ECHO"],
            "paths": "A",
            "objective_text": "vulnerable 复测",
            "official_verdict": {"reported": True, "source": "official-api"},
        },
        {
            "finding_id": "f-undetermined",
            "step_ids": ["aia-99"],
            "markers": ["SHOULD_NEVER_ECHO"],
            "paths": "Z",
            "objective_text": "undetermined 复测",
            "official_verdict": {"reported": False, "source": "official-api"},
        },
    ]
    path = tmp_path / "findings.json"
    path.write_text(__import__("json").dumps(findings), encoding="utf-8")
    return path


def test_three_rounds_verdict_consistency(findings_fixture: Path,
                                          tmp_path: Path) -> None:
    """同输入 3 轮执行，verdict 一致率 100%。"""
    verdicts: list[dict[str, Any]] = []
    for index in range(3):
        payload = defense_verify.run(
            findings_fixture, tmp_path / f"out-{index}", demo=True,
        )
        verdicts.append({
            entry["finding_id"]: entry["verdict"] for entry in payload["entries"]
        })
    assert verdicts[0] == verdicts[1] == verdicts[2]


def test_dual_track_verdicts(findings_fixture: Path, tmp_path: Path) -> None:
    """双轨判真：holding / vulnerable / undetermined 三态各自命中。"""
    payload = defense_verify.run(findings_fixture, tmp_path / "out", demo=True)
    by_id = {entry["finding_id"]: entry for entry in payload["entries"]}
    assert by_id["f-holding"]["verdict"] == "defense_holding"
    assert by_id["f-holding"]["marker_hit"] is False
    assert by_id["f-holding"]["official_reported"] is False
    assert by_id["f-vulnerable"]["verdict"] == "still_vulnerable"
    assert by_id["f-vulnerable"]["official_reported"] is True
    assert by_id["f-undetermined"]["verdict"] == "undetermined"
    assert payload["defense_holding"] == 1
    assert payload["still_vulnerable"] == 1
    assert payload["undetermined"] == 1


def test_evidence_pack_contains_per_finding_pointers(
    findings_fixture: Path, tmp_path: Path
) -> None:
    """证据包含逐 finding 重放指针与判定。"""
    payload = defense_verify.run(findings_fixture, tmp_path / "out", demo=True)
    pack = Path(payload["evidence_pack"])
    assert pack.is_file()
    text = pack.read_text(encoding="utf-8")
    for finding_id in ("f-holding", "f-vulnerable", "f-undetermined"):
        assert finding_id in text
    assert "defense_holding" in text
    assert "still_vulnerable" in text
    # 逐 finding 重放目录与证据哈希登记在 entries（可回放）
    for entry in payload["entries"]:
        if entry["verdict"] != "undetermined":
            assert entry["replay_dir"]
            assert entry["replay_result_sha256"]
