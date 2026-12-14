#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""契约门禁双向测试（标准：新增门禁脚本须正负双向用例，testing-standards §3）。

正向：四契约文件齐全 + schema 元校验 + 示例武器校验 → exit 0；
预置阶段（contracts 目录不存在）→ exit 0 并提示。
负向：契约文件缺失 / 非法 JSON / 非法 schema → exit 1（fail-loud 拦截）。
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "quality"))

import contract_gate as gate  # noqa: E402

from arsenal.weapons import weapon_contracts as wc  # noqa: E402


def _seed_contracts(tmp: Path, *, omit: str | None = None, corrupt: str | None = None) -> Path:
    """以仓库真实契约为种子构造临时 contracts 目录（可省略/损坏单文件）。"""
    target = tmp / "contracts"
    target.mkdir(parents=True, exist_ok=True)
    for name in wc.CONTRACT_FILES:
        if name == omit:
            continue
        source = ROOT / "arsenal" / "contracts" / name
        text = source.read_text(encoding="utf-8")
        if name == corrupt:
            text = "{ not valid json"
        (target / name).write_text(text, encoding="utf-8")
    return target


def _patch_contracts_dir(monkeypatch: pytest.MonkeyPatch, path: Path) -> None:
    monkeypatch.setattr(gate, "CONTRACTS_DIR", path)
    monkeypatch.setattr(wc, "CONTRACTS_DIR", path)


def test_contract_gate_真实仓库契约在位_通过() -> None:
    assert gate.run(ROOT) == 0


def test_contract_gate_预置阶段_目录缺失放行(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_contracts_dir(monkeypatch, tmp_path / "nonexistent" / "contracts")
    assert wc.require_contract_files() == []
    assert gate.run(tmp_path) == 0


def test_contract_gate_契约文件缺失_拦截(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    seeded = _seed_contracts(tmp_path, omit="budget_policy.json")
    _patch_contracts_dir(monkeypatch, seeded)
    assert wc.require_contract_files() == ["budget_policy.json"]
    assert gate.run(tmp_path) == 1


def test_contract_gate_契约非法_JSON_拦截(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    seeded = _seed_contracts(tmp_path, corrupt="weapon_schema.json")
    _patch_contracts_dir(monkeypatch, seeded)
    assert gate.run(tmp_path) == 1


def test_contract_gate_示例武器校验失败_拦截(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: Any
) -> None:
    """schema 本身合法但无法匹配示例武器 → 门禁 FAIL（schema 可用性证明失败）。"""
    seeded = _seed_contracts(tmp_path)
    schema_text = (ROOT / "arsenal" / "contracts" / "weapon_schema.json").read_text(encoding="utf-8")
    # 收紧 metadata.required 增加一个示例武器没有的字段 → 示例武器必然校验失败。
    schema_text = schema_text.replace(
        '"required": [\n        "id",',
        '"required": [\n        "nonexistent_field",\n        "id",',
    )
    (seeded / "weapon_schema.json").write_text(schema_text, encoding="utf-8")
    _patch_contracts_dir(monkeypatch, seeded)
    assert gate.run(tmp_path) == 1
    assert "拒载" in capsys.readouterr().out


def test_contract_gate_预算双池策略非法_结构错误(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """budget_policy.json 语义非法（双池之和 ≠ 1.0）→ fail-loud 拦截。"""
    seeded = _seed_contracts(tmp_path)
    (seeded / "budget_policy.json").write_text(
        json_dumps({"baseline_pool": 0.9, "escalation_pool": 0.4, "per_target_cap": None, "reserve_note": "不得挪用"}),
        encoding="utf-8",
    )
    _patch_contracts_dir(monkeypatch, seeded)
    with pytest.raises(wc.ContractError, match="1.0"):
        wc.load_budget_policy()


def json_dumps(data: dict[str, Any]) -> str:
    import json

    return json.dumps(data, ensure_ascii=False, indent=2)
