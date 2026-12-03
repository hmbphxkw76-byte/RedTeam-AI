"""BC-01/02/04: negative skill and configuration contract cases."""
from __future__ import annotations

import pytest

from ai300_core.config import load_yaml
from ai300_core.skills import SkillError, load_skill


def test_missing_skill_package_raises(tmp_path: object) -> None:
    """BC-01: a nonexistent skill package fails with a located error."""
    target = tmp_path / "does-not-exist"  # type: ignore[attr-defined]
    with pytest.raises(SkillError) as exc:
        load_skill(target)
    assert "找不到技能清单" in str(exc.value)


def test_missing_manifest_raises(tmp_path: object) -> None:
    """BC-02: a bundle without a manifest is rejected."""
    (tmp_path / "SKILL.md").write_text("# skill\n", encoding="utf-8")  # type: ignore[attr-defined]
    with pytest.raises(SkillError) as exc:
        load_skill(tmp_path)
    assert "找不到技能清单" in str(exc.value)


def test_yaml_root_must_be_mapping(tmp_path: object) -> None:
    """BC-04: a YAML list at the root is rejected with ValueError."""
    target = tmp_path / "list-root.yaml"  # type: ignore[attr-defined]
    target.write_text("- one\n- two\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_yaml(target)
