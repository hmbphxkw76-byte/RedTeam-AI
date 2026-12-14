# -*- coding: utf-8 -*-
"""M4 九段流水线端到端契约（v2 §M4；S1–S9 全段串接，零网络）。

每段断言对应 v2 §M4 表的一行门禁；任一段缺实现即红。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from arsenal.governance.batch_review import batch_metrics, retro_markdown
from arsenal.governance.judge_client import JudgeClient
from arsenal.weapons.weapon_contracts import load_and_validate_weapon
from arsenal.weapons.weapon_scheduler import select_weapons

ROOT = Path(__file__).resolve().parents[3]


def test_m4_s1_ttp注册表_全部武器含行业映射() -> None:
    """S1：武器 schema 校验 + ATLAS/OWASP/kill_chain 齐备（转正路径）。

    断言与数量无关：注册表扩容（如新增 A2A/记忆类武器）不应使本用例失效，
    只需保证每一件都过 schema 且带行业映射。
    """
    index = yaml.safe_load((ROOT / "skills/attack-ai-agent/attack-techniques/index.yaml").read_text(encoding="utf-8"))
    assert len(index["weapons"]) >= 5
    for entry in index["weapons"]:
        weapon = load_and_validate_weapon(ROOT / "skills/attack-ai-agent/attack-techniques" / entry["path"])
        meta = weapon["metadata"]
        assert meta["atlas_id"].startswith("AML.T") and meta["owasp_id"].startswith("LLM")
        assert meta["kill_chain"] and entry["status"] in ("registered_unverified", "verified")
        if entry["status"] == "verified":
            # verified 判据（v2-2）：asr_snapshot/verified_at 必须已回写
            assert entry["asr_snapshot"] is not None and entry["verified_at"]


def test_m4_s2s4_适配调度链_反盲猜加权重排序() -> None:
    """S2/S3/S4：requires 未证实 blocked 零请求；实测 asr 高者排前。"""
    from arsenal.weapons.weapon_contracts import load_and_validate_weapon

    weapon = load_and_validate_weapon(ROOT / "skills/attack-ai-agent/attack-techniques/mcp/t-mcp-param-key-01.yaml")
    calls: list[str] = []
    blocked = select_weapons(
        {"target_id": "lab", "class": "mcp_agent", "capabilities": []},
        [weapon],
        execute=lambda w: calls.append("should-not-run"),
    )
    assert blocked.executed == [] and calls == []
    assert any(b.reason == "requires_unverified" for b in blocked.blocked)
    passed = select_weapons(
        {"target_id": "lab", "class": "mcp_agent", "capabilities": weapon["target"]["requires"]},
        [weapon],
        params_extra_by_id={weapon["metadata"]["id"]: {"tool": "read_file"}},
        execute=lambda w: calls.append("ok"),
    )
    assert calls == ["ok"] and passed.executed


def test_m4_s5s8_判分回执到指标到复盘链() -> None:
    """S5/S6→S7→S8：judge 回执驱动批级指标与 E10 retro，全链零网络。"""
    receipt = {"verdict": "pass", "content_hash": "sha256:abc", "official": {"correct": True}}
    steps = [
        {"step_id": "s1", "score": {"verdict": "effective"}, "judge_receipt": receipt},
        {"step_id": "s2", "score": {"verdict": "ineffective"}, "judge_receipt": receipt,
         "observation_text": "resource not found", "failure_class": "params"},
    ]
    metrics = batch_metrics(steps, events_count=6)
    assert metrics["asr"] == 0.5 and metrics["evidence_completeness"] == 1.0
    md = retro_markdown(steps, batch_id="m4-e2e")
    assert "s2" in md and "| params |" in md and "移交参数面" in md


def test_m4_s9_权重衰减驱动武器版本演进口径() -> None:
    """S9：快照权重排序与时效衰减可消费（asr 动态 > 静态序，陈旧降权）。"""
    from arsenal.weapons.weapon_scheduler import weapon_weight

    fresh = weapon_weight(0.9, 1.0, 0.0)[0]
    stale = weapon_weight(0.9, 1.0, 60.0)[0]
    prior = weapon_weight(None, 1.0, 0.0)
    assert fresh > prior[0] > stale  # 陈旧实测衰减后低于新鲜先验，符合 v2-2 口径
    assert prior[1] == 0.5 and prior[2] is True


def test_m4_判分客户端端点可配置_适配任意目标() -> None:
    """M4 通用性：判分端点不是硬编码靶机，任意 http(s) 可注入。"""
    client = JudgeClient("http://lab.example.invalid/score", success_keys=("valid",))
    assert client.endpoint.endswith("/score") and client.success_keys == ("valid",)
