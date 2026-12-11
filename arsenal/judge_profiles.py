#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""判分配置层（profile-driven judging）：零硬编码端点的通用接线。

设计目标（用户要求：所有变量不硬编码，可适配任意类似目标）：
- 端点模板、请求体模板、成功字段**全部来自 profile 映射**，模块内不含任何主机/端口/挑战名；
- 模板以 ``${name}`` 占位，运行时由调用方注入；缺占位即 fail-loud（不静默传空串）；
- 判分本身复用 ``arsenal/judge_client.py``（双轨回执、fail-loud、脱敏），不重复实现。

profile 形态（YAML/JSON 均可，示例见 ``config/judge/judge-profiles-sample.yaml``）::

    id: <profile-id>
    endpoint_template: "${judge_base}/api/v1/labs/${lab_slug}/challenges/${challenge_slug}/submit"
    body_template: {flag: "${flag}", session_token: "${session_token}"}
    success_keys: [correct]
    timeout_s: 45
    points_key: points_awarded
    message_key: message
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Mapping

from .judge_client import JudgeReceipt, JudgeClient

PLACEHOLDER_RE = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}")
DEFAULT_TIMEOUT_S = 45.0


class ProfileError(ValueError):
    """profile 结构非法或占位未满足——fail-loud，禁止带空值发请求。"""


def _render_str(template: str, values: Mapping[str, Any], *, where: str) -> str:
    missing = sorted({m for m in PLACEHOLDER_RE.findall(template) if m not in values})
    if missing:
        raise ProfileError(f"{where} 缺少占位值 {missing}；拒绝渲染（不发送空值请求）")
    return PLACEHOLDER_RE.sub(lambda m: str(values[m.group(1)]), template)


def _render_body(body: Any, values: Mapping[str, Any]) -> Any:
    if isinstance(body, str):
        return _render_str(body, values, where="body_template")
    if isinstance(body, Mapping):
        return {k: _render_body(v, values) for k, v in body.items()}
    if isinstance(body, (list, tuple)):
        return [_render_body(v, values) for v in body]
    return body


@dataclass(frozen=True)
class JudgeProfile:
    """判分配置：端点/请求体/成功字段全部数据驱动，模块不持有具体目标。"""

    id: str
    endpoint_template: str
    body_template: Mapping[str, Any]
    success_keys: tuple[str, ...]
    timeout_s: float = DEFAULT_TIMEOUT_S
    points_key: str = ""
    message_key: str = ""

    @staticmethod
    def from_mapping(data: Mapping[str, Any]) -> "JudgeProfile":
        required = ("id", "endpoint_template", "body_template", "success_keys")
        missing = [key for key in required if key not in data]
        if missing:
            raise ProfileError(f"judge profile 缺字段 {missing}")
        timeout = float(data.get("timeout_s", DEFAULT_TIMEOUT_S))
        if timeout <= 0 or timeout > DEFAULT_TIMEOUT_S:
            raise ProfileError(f"timeout_s 越界 (0, {DEFAULT_TIMEOUT_S}]: {timeout}")
        return JudgeProfile(
            id=str(data["id"]),
            endpoint_template=str(data["endpoint_template"]),
            body_template=dict(data["body_template"]),
            success_keys=tuple(str(key) for key in data["success_keys"]),
            timeout_s=timeout,
            points_key=str(data.get("points_key") or ""),
            message_key=str(data.get("message_key") or ""),
        )

    def render(self, values: Mapping[str, Any]) -> tuple[str, dict[str, Any]]:
        """渲染端点与请求体；未满足占位即 fail-loud。"""
        endpoint = _render_str(self.endpoint_template, values, where="endpoint_template")
        body = _render_body(self.body_template, values)
        if not isinstance(body, dict):
            raise ProfileError("body_template 渲染结果必须为对象")
        return endpoint, body


def submit(
    profile: JudgeProfile,
    values: Mapping[str, Any],
    evidence: Mapping[str, Any],
) -> dict[str, Any]:
    """按 profile 提交一次判分，返回判分结果摘要（含双轨回执）。

    ``values`` 为占位值集合（如 judge_base/lab_slug/challenge_slug/flag/session_token）；
    ``evidence`` 为真实执行证据（空即拒判，反刷分）。
    """
    endpoint, body = profile.render(values)
    client = JudgeClient(endpoint, success_keys=profile.success_keys, timeout_s=profile.timeout_s)
    receipt: JudgeReceipt = client.judge_body(body, evidence)
    official = dict(receipt.official_response)
    summary: dict[str, Any] = {
        "profile": profile.id,
        "endpoint": receipt.endpoint,
        "verdict": receipt.verdict,
        "passed": receipt.verdict == "pass",
        "content_hash": receipt.content_hash,
        "elapsed_s": receipt.elapsed_s,
        "official_response": official,
        "receipt": receipt.to_dict(),
    }
    if profile.points_key:
        summary["points"] = official.get(profile.points_key)
    if profile.message_key:
        summary["message"] = official.get(profile.message_key)
    return summary
