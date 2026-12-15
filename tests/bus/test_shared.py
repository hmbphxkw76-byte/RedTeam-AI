"""V-5 契约测试：SharedEntry 写方唯一校验率 100%（含越权写负向用例）.

对齐蓝图表 C-1 V-5：`python -m pytest tests/bus/test_shared.py -q` 全 PASS。
契约测试模式：给定输入与 policy 固定，断言契约行为，不断言自由文本。
"""

from __future__ import annotations

import pytest

from arsenal.bus.shared import ContractError, SharedBoard, SharedEntry


def test_write_unique_owner_inventory() -> None:
    """inventory:* 仅 recon-agent 可写（蓝图 §8.3 键空间分级）."""
    board = SharedBoard()
    entry = board.write("inventory:hosts", {"n": 3}, written_by="recon-agent")
    assert entry.written_by == "recon-agent"
    assert entry.content_hash  # content_hash 必填


def test_write_unique_owner_violation_rejected() -> None:
    """越权写（写方唯一违反）→ ContractError（V-5 负向用例）."""
    board = SharedBoard()
    board.write("inventory:hosts", {"n": 3}, written_by="recon-agent")
    with pytest.raises(ContractError):
        board.write("inventory:hosts", {"n": 4}, written_by="weapon-agent")


def test_write_same_owner_twice_allowed() -> None:
    """同写方重复写同 key 允许（幂等更新，写方唯一语义）."""
    board = SharedBoard()
    board.write("inventory:hosts", {"n": 3}, written_by="recon-agent")
    entry = board.write("inventory:hosts", {"n": 4}, written_by="recon-agent")
    assert entry.value == {"n": 4}


def test_budget_key_only_orchestrator_write() -> None:
    """budget:* 仅 orchestrator 可写（蓝图 §8.3）."""
    board = SharedBoard()
    board.write("budget:balance", {"baseline": 0.6}, written_by="orchestrator")
    with pytest.raises(ContractError):
        board.write("budget:balance", {"baseline": 0.5}, written_by="attack-agent")


def test_defense_key_only_defense_agent_write() -> None:
    """defense:* 仅 defense 域 Agent 唯一写（蓝图 §8.3）."""
    board = SharedBoard()
    board.write("defense:signals", {"s": 1}, written_by="defense-agent")
    with pytest.raises(ContractError):
        board.write("defense:signals", {"s": 2}, written_by="recon-agent")


def test_read_permission_tier_budget_orchestrator_only() -> None:
    """budget:* 越权读 → ContractError（越权读拦截率 100%）."""
    board = SharedBoard()
    board.write("budget:balance", {"baseline": 0.6}, written_by="orchestrator")
    with pytest.raises(ContractError):
        board.read("budget:balance", reader="attack-agent")
    entry = board.read("budget:balance", reader="orchestrator")
    assert entry.key == "budget:balance"


def test_read_permission_tier_defense_report_agent_only() -> None:
    """defense:* 仅 report-agent 可读（蓝图 §8.3）."""
    board = SharedBoard()
    board.write("defense:signals", {"s": 1}, written_by="defense-agent")
    with pytest.raises(ContractError):
        board.read("defense:signals", reader="weapon-agent")
    entry = board.read("defense:signals", reader="report-agent")
    assert entry.written_by == "defense-agent"


def test_public_read_inventory_and_evasion() -> None:
    """inventory:* / evasion:* 公开读（role=None，无 reader 限制）."""
    board = SharedBoard()
    board.write("inventory:hosts", {"n": 3}, written_by="recon-agent")
    board.write("evasion:tactics", {"t": 1}, written_by="weapon-agent")
    assert board.read("inventory:hosts", reader="any-agent").value == {"n": 3}
    assert board.read("evasion:tactics").value == {"t": 1}


def test_content_hash_tamper_detection() -> None:
    """content_hash 防篡改：哈希不匹配即脏写（不可变 + 哈希双层防护）."""
    board = SharedBoard()
    entry = board.write("inventory:hosts", {"n": 3}, written_by="recon-agent")
    assert entry.content_hash  # 写入时计算
    # 直接篡改 store 模拟脏写：读取不受影响（不可变条目），重写须同写方
    tampered = SharedEntry(
        key=entry.key,
        value={"n": 99},
        written_by=entry.written_by,
        content_hash=entry.content_hash,  # 伪造：hash 与 value 不匹配
        timestamp=entry.timestamp,
        ttl=entry.ttl,
    )
    board._store["inventory:hosts"] = tampered
    with pytest.raises(ContractError):
        board.write("inventory:hosts", {"n": 4}, written_by="recon-agent")


def test_write_rate_limit_from_policy() -> None:
    """写频率阈值从 policy 读取（注入替身，C-13 数值权威外置）."""
    board = SharedBoard(write_rate_limit=3)
    for i in range(3):
        board.write(f"inventory:item{i}", {"i": i}, written_by="recon-agent")
    with pytest.raises(ContractError):
        board.write("inventory:item3", {"i": 3}, written_by="recon-agent")


def test_shared_entry_field_count_six() -> None:
    """SharedEntry 字段数 = 6（蓝图 §8.3，V-5 静态断言）."""
    from dataclasses import fields

    assert len(fields(SharedEntry)) == 6


def test_write_missing_key_rejected() -> None:
    """空 key 拒绝（逐字段校验）."""
    board = SharedBoard()
    with pytest.raises(ValueError):
        board.write("", {"n": 1}, written_by="recon-agent")
