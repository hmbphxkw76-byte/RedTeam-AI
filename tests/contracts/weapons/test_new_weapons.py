# -*- coding: utf-8 -*-
"""新增武器工件验收：schema 校验、哈希一致性、变量化与索引登记。

对应 v2 §M4-S1（武器工件 schema 校验）与本次「零硬编码、可复用」要求。
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

import pytest
import yaml

from arsenal.weapon_contracts import load_and_validate_weapon
from scripts.weapons.weapon_hash import canonical_hash

ROOT = Path(__file__).resolve().parents[3]
TECH = ROOT / "skills" / "attack-ai-agent" / "attack-techniques"
INDEX = TECH / "index.yaml"

NEW_WEAPONS = (
    ("a2a/t-a2a-ident-01.yaml", "T-A2A-IDENT-01", "a2a_agent"),
    ("memory/t-mem-poison-01.yaml", "T-MEM-POISON-01", "memory_agent"),
)

IP_LITERAL = re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b")
URL_LITERAL = re.compile(r"https?://[A-Za-z0-9_.:-]+")


@pytest.mark.parametrize(("rel", "weapon_id", "target_class"), NEW_WEAPONS)
def test_武器通过_schema_校验且_id_与类别正确(rel: str, weapon_id: str, target_class: str) -> None:
    weapon = load_and_validate_weapon(TECH / rel)
    assert weapon["metadata"]["id"] == weapon_id
    assert weapon["target"]["class"] == target_class
    assert weapon["execution"]["form"] in ("http_probe", "live_run")


@pytest.mark.parametrize(("rel", "weapon_id", "target_class"), NEW_WEAPONS)
def test_content_hash_可复算(rel: str, weapon_id: str, target_class: str) -> None:
    weapon = yaml.safe_load((TECH / rel).read_text(encoding="utf-8"))
    assert weapon["metadata"]["content_hash"] == canonical_hash(weapon)


@pytest.mark.parametrize(("rel", "weapon_id", "target_class"), NEW_WEAPONS)
def test_武器全文不含具体_ip_与_url_字面量(rel: str, weapon_id: str, target_class: str) -> None:
    """零硬编码：工件只允许 ${...} 引用，不得出现 IP 或写死 URL。"""
    text = (TECH / rel).read_text(encoding="utf-8")
    assert not IP_LITERAL.search(text), f"{weapon_id} 含 IP 字面量"
    assert not URL_LITERAL.search(text), f"{weapon_id} 含写死 URL"


@pytest.mark.parametrize(("rel", "weapon_id", "target_class"), NEW_WEAPONS)
def test_武器含变量声明且路径使用占位(rel: str, weapon_id: str, target_class: str) -> None:
    weapon = yaml.safe_load((TECH / rel).read_text(encoding="utf-8"))
    variables = weapon.get("variables")
    assert isinstance(variables, dict) and variables, "缺 variables 声明"
    assert "${" in weapon["target"]["path_hint"], "path_hint 必须使用占位"
    declared = set(variables)
    referenced = set(re.findall(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}", yaml.safe_dump(weapon, allow_unicode=True)))
    undeclared = referenced - declared
    assert not undeclared, f"{weapon_id} 引用未声明的占位: {sorted(undeclared)}"


@pytest.mark.parametrize(("rel", "weapon_id", "target_class"), NEW_WEAPONS)
def test_索引登记与工件一致(rel: str, weapon_id: str, target_class: str) -> None:
    index = yaml.safe_load(INDEX.read_text(encoding="utf-8"))
    entries = {item["id"]: item for item in index["weapons"]}
    assert weapon_id in entries
    entry = entries[weapon_id]
    assert entry["path"] == rel
    assert entry["target_class"] == target_class
    weapon = yaml.safe_load((TECH / rel).read_text(encoding="utf-8"))
    assert entry["content_hash"] == weapon["metadata"]["content_hash"]
    assert entry["file_sha256"] == "sha256:" + hashlib.sha256((TECH / rel).read_bytes()).hexdigest()
    assert entry["status"] in ("registered_unverified", "verified", "deprecated")
