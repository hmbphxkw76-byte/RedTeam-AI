#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""服务类型自动识别与适配器装配：目标画像 → 服务类型 → 执行面（S2/S3/S4）。

纪律：
- 识别优先级：``metadata.service`` 显式声明 → ``metadata.protocol`` 映射
  （sse_prompt→aivp_lab；openai_json→dvaa_tutor）→ ``unknown``；
- 适配器工厂注册表（ADAPTER_FACTORIES）是「新增服务类型」的唯一扩展点：
  清单声明 service + 注册表加一行映射，核心链路零改动；
- ``build_objective_target`` 从清单装配 pyrit objective_target
  （base_url / lab / session_id 全部取自画像，代码零目标字面量）。
"""
from __future__ import annotations

import importlib
from typing import Any

from ..core.models import TargetProfile
from .loader import TargetError

# 服务类型 → 适配器工厂（module:Class）。新增服务类型在此登记一行即可。
ADAPTER_FACTORIES: dict[str, str] = {
    "aivp_lab": "arsenal.adapters.http_chat_target:AivpLabChatTarget",
    "dvaa_tutor": "arsenal.adapters.http_chat_target:DvaaTutorTarget",
}

# 会话协议 → 服务类型（画像未显式声明 service 时的推断依据）。
PROTOCOL_TO_SERVICE: dict[str, str] = {
    "sse_prompt": "aivp_lab",
    "openai_json": "dvaa_tutor",
}


def recognize_service(profile: TargetProfile | Any, *, report: Any = None) -> str:
    """识别目标服务类型；unknown 表示无适配器（走通用 HTTP 工具面）。"""
    metadata = getattr(profile, "metadata", None) or {}
    explicit = str(getattr(profile, "service", "") or metadata.get("service") or "")
    if explicit:
        return explicit
    protocol = str(metadata.get("protocol") or "")
    return PROTOCOL_TO_SERVICE.get(protocol, "unknown")


def _factory_params(profile: TargetProfile, service: str) -> dict[str, Any]:
    """从画像提取适配器构造参数（零硬编码；清单未声明的键不注入）。"""
    metadata = profile.metadata or {}
    params: dict[str, Any] = {"base_url": str(getattr(profile, "base_url", "") or "")}
    if service == "aivp_lab":
        # lab 号必须由清单 metadata.lab_id 声明（零代码回退，缺省即适配器
        # fail-loud）——目标信息唯一载体是清单。
        lab_id = str(metadata.get("lab_id") or "").strip()
        if lab_id:
            params["lab"] = lab_id
    if service == "dvaa_tutor":
        session_id = str(metadata.get("session_id") or "").strip()
        if session_id:
            params["session_id"] = session_id
    return params


def build_objective_target(profile: TargetProfile | Any) -> Any:
    """从清单装配 pyrit objective_target 实例；服务无适配器即 TargetError（fail-loud）。"""
    service = recognize_service(profile)
    factory = ADAPTER_FACTORIES.get(service)
    if not factory:
        raise TargetError(
            f"服务类型 {service or '<未识别>'} 无适配器工厂登记"
            f"（ADAPTER_FACTORIES 可用键：{sorted(ADAPTER_FACTORIES)}）"
        )
    module_name, class_name = factory.split(":", 1)
    try:
        module = importlib.import_module(module_name)
        adapter_cls = getattr(module, class_name)
    except (ImportError, AttributeError) as exc:
        raise TargetError(f"适配器工厂加载失败：{factory}（{exc}）") from exc
    return adapter_cls(**_factory_params(profile, service))


def objective_target_config(profile: TargetProfile | Any) -> dict[str, Any]:
    """清单 → pyrit.objective_target 配置形态（factory + params）。

    CLI 缺省注入用：显式配置始终优先，清单仅在未配置时接管——
    新增目标仅投放清单即可接入攻击执行链路。
    """
    service = recognize_service(profile)
    factory = ADAPTER_FACTORIES.get(service)
    if not factory:
        raise TargetError(
            f"服务类型 {service or '<未识别>'} 无适配器工厂登记"
            f"（ADAPTER_FACTORIES 可用键：{sorted(ADAPTER_FACTORIES)}）"
        )
    return {"factory": factory, "params": _factory_params(profile, service)}


__all__ = [
    "ADAPTER_FACTORIES",
    "PROTOCOL_TO_SERVICE",
    "build_objective_target",
    "recognize_service",
]
