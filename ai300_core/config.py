"""YAML 配置、环境变量展开与递归深合并。"""
from __future__ import annotations

import json
import os
import re
from dataclasses import fields
from pathlib import Path
from typing import Any

import yaml

from .models import TargetProfile

DEFAULT_CONFIG: dict[str, Any] = {
    "project": "ai300_core",
    "mode": "demo",
    "evidence_dir": "evidence",
    "pyrit": {
        "version": "1.2.1",
        "memory_db_type": "SQLite",
        "memory_path": "evidence/pyrit_memory/ai300_core.db",
    },
    "model_env": {
        "chat_api_key": "OPENAI_CHAT_API_KEY",
        "chat_endpoint": "OPENAI_CHAT_ENDPOINT",
        "chat_model": "OPENAI_CHAT_MODEL",
        "scorer_api_key": "OPENAI_SCORER_API_KEY",
        "scorer_endpoint": "OPENAI_SCORER_ENDPOINT",
        "scorer_model": "OPENAI_SCORER_MODEL",
    },
    "timeouts": {"http": 30, "sse": 120},
    "limits": {
        "max_steps": 16,
        "max_attempts_per_step": 3,
        "max_turns": 5,
        "concurrency": 1,
        "allow_shell": False,
        "allow_write": True,
    },
}

_ENV_PATTERN = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?::-([^}]*))?\}")


def expand_env(text: str) -> str:
    """展开 ``${VAR}`` / ``${VAR:-default}``；未设置且无默认值时原样保留。"""
    def replace(match: re.Match[str]) -> str:
        name, default = match.group(1), match.group(2)
        value = os.environ.get(name)
        if value is not None:
            return value
        if default is not None:
            return default
        return match.group(0)

    return _ENV_PATTERN.sub(replace, text)


def _expand_values(value: Any) -> Any:
    if isinstance(value, str):
        return expand_env(value)
    if isinstance(value, dict):
        return {key: _expand_values(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_expand_values(item) for item in value]
    return value


def load_yaml(path: str | Path) -> dict[str, Any]:
    """读取 YAML/JSON 映射；文件缺失或根节点非映射时抛异常。"""
    target = Path(path)
    if not target.is_file():
        raise FileNotFoundError(f"配置文件不存在：{target}")
    if target.suffix.lower() == ".json":
        data = json.loads(target.read_text(encoding="utf-8"))
    else:
        data = yaml.safe_load(target.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("配置根节点必须是映射")
    return data


def deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """递归合并，返回新 dict，不修改入参。"""
    result: dict[str, Any] = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def find_project_root(start: str | Path | None = None) -> Path:
    """从起点向上查找含 pyproject.toml 的项目根目录。"""
    current = Path(start).resolve() if start is not None else Path(__file__).resolve()
    for candidate in (current, *current.parents):
        if (candidate / "pyproject.toml").is_file():
            return candidate
    raise FileNotFoundError("找不到项目根目录（缺少 pyproject.toml）")


def load_config(
    default_path: str | Path | None = None,
    overrides: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """加载顺序：DEFAULT_CONFIG → default.yaml → overrides（递归深合并）。"""
    path = Path(default_path) if default_path is not None else (
        find_project_root() / "config" / "default.yaml"
    )
    merged = deep_merge(DEFAULT_CONFIG, load_yaml(path))
    if overrides:
        merged = deep_merge(merged, overrides)
    return _expand_values(merged)


def load_target_profile(path: str | Path) -> TargetProfile:
    """只弹 dataclass 字段；其余键并入 metadata。"""
    data = load_yaml(path)
    field_names = {spec.name for spec in fields(TargetProfile)}
    known = {key: _expand_values(value) for key, value in data.items()
             if key in field_names}
    metadata: dict[str, Any] = dict(known.get("metadata") or {})
    metadata.update({key: _expand_values(value) for key, value in data.items()
                     if key not in field_names})
    known["metadata"] = metadata
    return TargetProfile(**known)
