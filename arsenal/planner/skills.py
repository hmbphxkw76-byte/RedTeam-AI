"""技能包加载、契约校验与步骤计划编译（不执行步骤）。"""
from __future__ import annotations

import json
import re
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from ..core.config import find_project_root, load_yaml
from ..core.models import PHASES, Skill, StepSpec

MANIFEST_NAMES = ("skill.manifest.yaml", "skill.manifest.yml", "skill.manifest.json")
STEP_ID_PATTERN = re.compile(r"^[a-z][a-z0-9-]*$")


class SkillError(ValueError):
    """技能包契约错误；消息包含技能包路径与 steps[i] 等定位信息。"""

    def __init__(
        self,
        message: str,
        *,
        location: str = "",
        path: str | Path | None = None,
    ) -> None:
        parts = [str(path)] if path is not None else []
        if location:
            parts.append(location)
        parts.append(message)
        self.location = location
        self.path = str(path) if path is not None else ""
        super().__init__("：".join(parts))


def _find_manifest(root: Path) -> Path:
    for name in MANIFEST_NAMES:
        candidate = root / name
        if candidate.is_file():
            return candidate
    raise SkillError("找不到技能清单", path=root)


def _read_manifest(path: Path, root: Path) -> dict[str, Any]:
    if path.suffix.lower() == ".json":
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise SkillError("技能清单根节点必须是映射", path=root, location=path.name)
        return data
    return load_yaml(path)


def load_skill(path: str | Path) -> Skill:
    """校验技能清单并返回 Skill 对象；任何契约错误都带定位信息。"""
    root = Path(path)
    manifest = _find_manifest(root)
    data = _read_manifest(manifest, root)

    if not data.get("name"):
        raise SkillError("技能 name 必填", path=root, location="name")

    phases = tuple(data.get("phases") or ())
    unknown_phases = [phase for phase in phases if phase not in PHASES]
    if unknown_phases:
        raise SkillError(f"非法 phase：{unknown_phases}", path=root, location="phases")

    raw_steps = data.get("steps")
    if not raw_steps or not isinstance(raw_steps, list):
        raise SkillError("steps 必须是非空列表", path=root, location="steps")

    seen: set[str] = set()
    steps: list[StepSpec] = []
    for index, raw in enumerate(raw_steps):
        location = f"steps[{index}]"
        if not isinstance(raw, dict):
            raise SkillError("step 必须是映射", path=root, location=location)
        step_id = str(raw.get("id") or "")
        if not step_id:
            raise SkillError("step id 必填", path=root, location=location)
        if not STEP_ID_PATTERN.fullmatch(step_id):
            raise SkillError(f"step id 非法：{step_id}", path=root, location=location)
        if step_id in seen:
            raise SkillError(f"step id 重复：{step_id}", path=root, location=location)
        seen.add(step_id)
        if raw.get("phase") not in PHASES:
            raise SkillError(f"非法 phase：{raw.get('phase')}", path=root, location=location)
        if not raw.get("tool"):
            raise SkillError("tool 必填", path=root, location=location)
        if not raw.get("path"):
            raise SkillError("path 必填", path=root, location=location)
        steps.append(StepSpec(**raw))

    paths = data.get("paths")
    if not isinstance(paths, dict):
        raise SkillError("paths 必须是映射", path=root, location="paths")

    return Skill(
        name=str(data["name"]),
        version=str(data.get("version") or "0.1.0"),
        phases=phases,
        paths=paths,
        steps=steps,
        success_markers=list(data.get("success_markers") or []),
        safety=data.get("safety"),
        strategy=data.get("strategy"),
        spec=data.get("spec"),
    )


def _normalize_paths(paths: Iterable[str] | str | None) -> set[str]:
    if paths is None:
        return set()
    if isinstance(paths, str):
        return {part.strip() for part in paths.split(",") if part.strip()}
    return {str(part) for part in paths}


def compile_plan(skill: Skill, paths: Iterable[str] | str | None) -> list[StepSpec]:
    """按 paths 过滤步骤，保持 manifest 中的原始顺序。

    空集语义 = 全量计划（demo / 编程缝缺省，D-05 教学态）；live 路径的
    强制与取值校验由 CLI 门禁在编译前完成（F-13/F-18，2026-12-12），
    未知路径在此 fail-loud（SkillError），不再静默过滤为 0 步。
    """
    selected = _normalize_paths(paths)
    unknown = sorted(item for item in selected if item not in skill.paths)
    if unknown:
        raise SkillError(
            f"未知路径: {','.join(unknown)}；可用: {','.join(sorted(skill.paths))}",
            location="paths",
        )
    if not selected:
        return list(skill.steps)
    return [step for step in skill.steps if step.path in selected]


def list_skills(root: str | Path | None = None) -> list[Skill]:
    """列出根目录下所有含合法清单的技能包。"""
    base = Path(root) if root is not None else find_project_root() / "skills"
    if not base.is_dir():
        return []
    found: list[Skill] = []
    for child in sorted(base.iterdir()):
        if child.is_dir() and any((child / name).is_file() for name in MANIFEST_NAMES):
            found.append(load_skill(child))
    return found
