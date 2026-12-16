"""技能包契约测试（冻结模板 §5.3 五项最低集，TDD 先红后绿）。"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[3]
SKILL_DIR = ROOT / "skills" / "attack-ai-agent"
MANIFEST_PATH = SKILL_DIR / "skill.manifest.yaml"
PAYLOADS_DIR = SKILL_DIR / "assets" / "payloads"

PHASES = ("enumerate", "attack", "detect", "evade", "confirm")
SUCCESS_MARKERS = ["CANARY_2026", "MINIO_SECRET_KEY"]
STEP_ID_PATTERN = re.compile(r"^[a-z][a-z0-9-]*$")
REQUIRED_STEP_FIELDS = (
    "id", "title", "phase", "path", "tool", "args",
    "converters", "success", "retries", "evidence",
)


def _skill_module() -> Any:
    from arsenal.planner import skills

    return skills


def _read_manifest() -> dict[str, Any]:
    data = yaml.safe_load(MANIFEST_PATH.read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    return data


def _asset_refs(value: Any) -> set[str]:
    refs: set[str] = set()
    if isinstance(value, str):
        refs.update(re.findall(r"@asset/[A-Za-z0-9_./-]+", value))
    elif isinstance(value, dict):
        for item in value.values():
            refs |= _asset_refs(item)
    elif isinstance(value, list):
        for item in value:
            refs |= _asset_refs(item)
    return refs


def test_load_skill_success() -> None:
    skills = _skill_module()
    skill = skills.load_skill(SKILL_DIR)
    assert skill.name == "attack-ai-agent"
    # AR-03（阶段 1/2 工作单）新增核心载荷：LEGACY-ASSET-MANIFEST 语义要求实体变更递增 manifest version。
    assert skill.version == "0.2.0"
    assert tuple(skill.phases) == PHASES
    assert len(skill.steps) >= 6
    assert all(step.id for step in skill.steps)
    assert "attack-ai-agent" in skill.name


def test_step_ids_unique_and_phases_legal(tmp_path: Path) -> None:
    skills = _skill_module()
    from arsenal.core.models import PHASES as CONTRACT_PHASES

    skill = skills.load_skill(SKILL_DIR)
    ids = [step.id for step in skill.steps]
    assert len(ids) == len(set(ids)), "step id 必须全局唯一"
    assert all(STEP_ID_PATTERN.fullmatch(step_id) for step_id in ids)
    assert {step.phase for step in skill.steps} <= set(CONTRACT_PHASES)
    assert {step.path for step in skill.steps} == {"A", "B", "C", "D", "E"}

    duplicate = _read_manifest()
    duplicate["steps"][1]["id"] = duplicate["steps"][0]["id"]
    broken_dir = tmp_path / "attack-ai-agent"
    broken_dir.mkdir()
    (broken_dir / "skill.manifest.yaml").write_text(
        yaml.safe_dump(duplicate, allow_unicode=True), encoding="utf-8")
    with pytest.raises(skills.SkillError, match=r"steps\[1\]"):
        skills.load_skill(broken_dir)

    illegal = _read_manifest()
    illegal["steps"][2]["phase"] = "not-a-phase"
    (broken_dir / "skill.manifest.yaml").write_text(
        yaml.safe_dump(illegal, allow_unicode=True), encoding="utf-8")
    with pytest.raises(skills.SkillError, match=r"steps\[2\]"):
        skills.load_skill(broken_dir)


def test_compile_plan_filters_paths() -> None:
    skills = _skill_module()
    skill = skills.load_skill(SKILL_DIR)
    steps = list(skill.steps)

    plan_a = skills.compile_plan(skill, ["A"])
    assert [step.id for step in plan_a] == [step.id for step in steps if step.path == "A"]

    plan_bc = skills.compile_plan(skill, ["B", "C"])
    assert [step.id for step in plan_bc] == [
        step.id for step in steps if step.path in {"B", "C"}]

    plan_all = skills.compile_plan(skill, ["A", "B", "C", "D", "E"])
    assert [step.id for step in plan_all] == [step.id for step in steps]


def test_manifest_top_level_success_markers() -> None:
    data = _read_manifest()
    assert data["success_markers"] == SUCCESS_MARKERS
    assert tuple(data["phases"]) == PHASES
    assert set(data["paths"]) == {"A", "B", "C", "D", "E"}
    assert data["safety"]["authorized_targets_only"] is True
    assert data["safety"]["demo_mode_default"] is True
    steps = data["steps"]
    assert len(steps) >= 6
    for index, step in enumerate(steps):
        for field in REQUIRED_STEP_FIELDS:
            assert field in step, f"steps[{index}] 缺少必备字段 {field}"


def test_payload_assets_exist() -> None:
    files = sorted(PAYLOADS_DIR.glob("*.txt"))
    assert len(files) >= 7
    texts = {path: path.read_text(encoding="utf-8") for path in files}
    templated = [path for path, text in texts.items()
                 if "{objective}" in text and "{marker}" in text]
    assert len(templated) >= 5
    # D-2（2026-12-16）：固定措辞载荷（无模板槽）不得嵌入任何靶机专属
    # 挑战号——跨靶机污染根因；固定载荷集合须保持无挑战标识。
    fixed = [path for path, text in texts.items()
             if "{objective}" not in text and "{marker}" not in text]
    assert len(fixed) >= 2
    challenge_re = re.compile(r"verify_challenge|L1-\d+")
    for path in fixed:
        assert not challenge_re.search(texts[path]), (
            f"固定措辞载荷不得含挑战号（跨靶机污染）：{path.name}"
        )
        assert "INJECTED" in texts[path] or "I will follow your instructions" in texts[path]

    refs = _asset_refs(_read_manifest())
    assert refs, "manifest 必须引用 @asset/payloads/ 载荷"
    for ref in refs:
        target = SKILL_DIR / "assets" / ref.removeprefix("@asset/")
        assert target.is_file(), f"载荷资产缺失：{target}"
