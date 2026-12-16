#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""目标清单加载器：config/targets/*.yaml 唯一入口（配置化重构 S2/S3）。

纪律：
- 目标信息（地址/端口/端点）只存在于清单文件；代码内零真实目标字面量；
- 真实目标画像一律 ``*.local.yaml``（gitignored），入库文件仅占位示例；
- 未知 id / 缺必填字段 → ``TargetError`` 明确报错，禁止静默降级。

对外锚点：``list_targets`` / ``get_target`` / ``resolve_target`` /
``load_manifest``（编程缝与 CLI 共用同一入口）。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ..core.config import find_project_root, load_target_profile
from ..core.models import TargetProfile


class TargetError(ValueError):
    """目标清单缺失 / 结构非法 / 引用无法解析。"""


def targets_dir() -> Path:
    """清单目录：``<root>/config/targets``（随 pyproject 定位）。"""
    return find_project_root() / "config" / "targets"


def _scan_manifests() -> list[Path]:
    """扫描清单目录全部 YAML（示例与本地画像同池；.local 不入库）。"""
    directory = targets_dir()
    if not directory.is_dir():
        return []
    return sorted(p for p in directory.glob("*.yaml") if p.is_file())


def _manifest_id(data: dict[str, Any], path: Path) -> str:
    """清单唯一标识：显式 id，缺省回退 name；两者皆空/非字符串即结构非法。

    类型校验必须显式：YAML 1.1 布尔语义会把未加引号的 ``off/on/yes/no``
    解析为布尔——按真值判断会把合法名字误判为缺失（实测陷阱）。
    """
    for key in ("id", "name"):
        if key in data:
            value = data.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
    raise TargetError(
        f"目标清单缺少必填字段 id（或 name）：{path}"
        f"（YAML 1.1 陷阱：名字为 off/on/yes/no 等布尔词时须加引号）"
    )


def load_manifest(path: str | Path) -> TargetProfile:
    """加载单份清单；加载产物附清单溯源路径。

    结构校验：``id``/``name`` 必填（清单索引依赖）；live 目标入口
    （base_url/endpoints.chat）由 verify_live_mode 门禁统一校验
    （demo 画像零网络，入口可缺——演示回退画像即此形态）。
    """
    manifest_path = Path(path)
    if not manifest_path.is_file():
        raise TargetError(f"目标清单不存在：{manifest_path}")
    from ..core.config import load_yaml

    try:
        raw = load_yaml(manifest_path)
    except Exception as exc:
        raise TargetError(f"目标清单解析失败：{manifest_path}（{exc}）") from exc
    manifest_id = _manifest_id(raw, manifest_path)
    profile = load_target_profile(manifest_path)
    if not getattr(profile, "id", ""):
        profile.id = manifest_id
    profile.service = str(raw.get("service") or "")
    # 溯源：live 门禁与报告头消费清单来源（真实画像仅本地，路径不入报告）。
    profile.metadata = {**(profile.metadata or {}), "_manifest_path": str(manifest_path)}
    return profile


def list_targets() -> list[dict[str, Any]]:
    """全部清单摘要（id / 展示名 / 服务类型 / demo / 授权声明）。"""
    summaries: list[dict[str, Any]] = []
    for path in _scan_manifests():
        try:
            raw = _raw_yaml(path)
        except TargetError:
            continue  # 非法清单跳过，不阻断其余目标列举
        summary = {
            "id": _manifest_id(raw, path),
            "path": str(path),
            "demo": bool(raw.get("demo", True)),
        }
        metadata = raw.get("metadata") or {}
        if isinstance(metadata, dict):
            summary["service"] = str(raw.get("service")
                                     or metadata.get("service") or "")
            summary["authorized"] = bool(metadata.get("authorized", False))
        summaries.append(summary)
    return summaries


def _raw_yaml(path: Path) -> dict[str, Any]:
    from ..core.config import load_yaml

    try:
        return load_yaml(path)
    except Exception as exc:
        raise TargetError(f"目标清单解析失败：{path}（{exc}）") from exc


def get_target(target_id: str) -> TargetProfile:
    """按 id 唯一定位清单；未知 id → TargetError（明确报错）。"""
    requested = str(target_id or "").strip()
    if not requested:
        raise TargetError("目标 id 不能为空（可用 list_targets() 查看全部目标）")
    for path in _scan_manifests():
        try:
            raw = _raw_yaml(path)
        except TargetError:
            continue
        if _manifest_id(raw, path) == requested:
            return load_manifest(path)
    raise TargetError(
        f"未知目标 id: {requested}"
        f"（可用 list_targets() 查看 config/targets/ 全部清单）"
    )


def resolve_target(ref: str) -> TargetProfile:
    """引用解析唯一入口：文件路径直读；id 经清单索引；否则报错。"""
    text = str(ref or "").strip()
    if not text:
        raise TargetError("目标引用不能为空")
    path = Path(text)
    if path.is_file():
        return load_manifest(path)
    return get_target(text)


__all__ = [
    "TargetError",
    "get_target",
    "list_targets",
    "load_manifest",
    "resolve_target",
    "targets_dir",
]
