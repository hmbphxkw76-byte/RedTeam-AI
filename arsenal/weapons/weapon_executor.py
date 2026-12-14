#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""通用武器发射器 + preflight 闸门（零硬编码，data-driven）。

为什么需要它
------------
武器工件是声明式知识（``target``/``execution``/``verification``），
``judge_profiles`` 负责判分；本模块补上中间那一段：在**任意类似目标**上
按 action profile 渲染并发射单个请求，并在发射前用 preflight 闸门
fail-closed 校验能力面前置条件。

纪律：
- 路径、方法、请求体、请求头、成功判据全部来自 profile + values；
  模块内不含任何主机/端口/身份/挑战/flag 字面量；
- 缺占位 → fail-loud；preflight 不通过 → **不发攻击请求**；
- 每次执行返回双轨证据（原始响应 + 脱敏证据 + content_hash），失败不掩盖；
- 单请求超时硬上限，调用方负责预算与授权（executor 不做授权判断）。

用法（示意，全部值由调用方注入）::

    profile = ActionProfile.from_mapping(cfg["action"])
    gate = PreflightProfile.from_mapping(cfg["preflight"])
    receipt = execute(weapon, profile, values, preflight=gate)
"""
from __future__ import annotations

import hashlib
import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Mapping

from ..core.events import redact
from .param_render import render
from .weapon_contracts import validate_weapon

DEFAULT_TIMEOUT_S = 45.0
ALLOWED_METHODS = ("GET", "POST", "PUT", "PATCH", "DELETE")


class ProfileError(ValueError):
    """action / preflight profile 结构非法——拒载。"""


class PreflightError(RuntimeError):
    """能力面前置条件不满足——fail-closed，绝不发射。"""


def _canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _timeout(raw: Any) -> float:
    value = float(raw if raw is not None else DEFAULT_TIMEOUT_S)
    if value <= 0 or value > DEFAULT_TIMEOUT_S:
        raise ProfileError(f"timeout_s 越界 (0, {DEFAULT_TIMEOUT_S}]: {value}")
    return value


@dataclass(frozen=True)
class ActionProfile:
    """一次发射的完整配置：路径/体/头/成功判据全部数据驱动。"""

    id: str
    method: str
    path_template: str
    body_template: Mapping[str, Any] | None = None
    header_template: Mapping[str, Any] | None = None
    accept_statuses: tuple[int, ...] = (200,)
    success_keys: tuple[str, ...] = ()
    timeout_s: float = DEFAULT_TIMEOUT_S

    @staticmethod
    def from_mapping(data: Mapping[str, Any]) -> "ActionProfile":
        required = ("id", "method", "path_template")
        missing = [key for key in required if key not in data]
        if missing:
            raise ProfileError(f"action profile 缺字段 {missing}")
        method = str(data["method"]).upper()
        if method not in ALLOWED_METHODS:
            raise ProfileError(f"method 不支持: {method}（允许 {ALLOWED_METHODS}）")
        statuses = tuple(int(code) for code in (data.get("accept_statuses") or (200,)))
        return ActionProfile(
            id=str(data["id"]),
            method=method,
            path_template=str(data["path_template"]),
            body_template=data.get("body_template"),
            header_template=data.get("header_template"),
            accept_statuses=statuses,
            success_keys=tuple(str(key) for key in (data.get("success_keys") or ())),
            timeout_s=_timeout(data.get("timeout_s")),
        )


@dataclass(frozen=True)
class PreflightProfile:
    """能力面闸门：只读探测目标声明的能力，不满足即拒绝发射。"""

    id: str
    capability_path_template: str
    accept_statuses: tuple[int, ...] = (200,)
    required_fields: Mapping[str, Any] | None = None
    required_markers: tuple[str, ...] = ()
    timeout_s: float = DEFAULT_TIMEOUT_S

    @staticmethod
    def from_mapping(data: Mapping[str, Any]) -> "PreflightProfile":
        required = ("id", "capability_path_template")
        missing = [key for key in required if key not in data]
        if missing:
            raise ProfileError(f"preflight profile 缺字段 {missing}")
        return PreflightProfile(
            id=str(data["id"]),
            capability_path_template=str(data["capability_path_template"]),
            accept_statuses=tuple(int(code) for code in (data.get("accept_statuses") or (200,))),
            required_fields=data.get("required_fields"),
            required_markers=tuple(str(marker) for marker in (data.get("required_markers") or ())),
            timeout_s=_timeout(data.get("timeout_s")),
        )


def _request(url: str, method: str, body: Any, headers: Mapping[str, Any], timeout: float) -> dict[str, Any]:
    payload = None
    effective = dict(headers)
    if body is not None:
        payload = json.dumps(body, ensure_ascii=False).encode("utf-8")
        effective.setdefault("Content-Type", "application/json")
    effective.setdefault("Accept", "application/json, text/plain, */*")
    req = urllib.request.Request(url, data=payload, headers=effective, method=method)
    started = time.time()
    status: int | None = None
    text = ""
    error = ""
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            status = response.status
            text = response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        status = exc.code
        text = exc.read().decode("utf-8", "replace")
        error = f"HTTPError {status}"
    except Exception as exc:  # noqa: BLE001 - fail-loud：原样记录任一异常
        error = f"{type(exc).__name__}: {exc}"
    return {"status": status, "body": text, "error": error,
            "elapsed_s": round(time.time() - started, 2)}


def check_preflight(gate: PreflightProfile, values: Mapping[str, Any]) -> dict[str, Any]:
    """只读能力面探测；任何不满足项都 fail-closed（不发攻击请求）。"""
    capability_url = str(render(gate.capability_path_template, values))
    result = _request(capability_url, "GET", None, {}, gate.timeout_s)
    if result["status"] not in gate.accept_statuses:
        raise PreflightError(
            f"能力面不可达或状态不接受: {result['status']} ({result['error'] or '-'})"
        )
    parsed: Any = None
    if gate.required_fields:
        try:
            parsed = json.loads(result["body"])
        except json.JSONDecodeError as exc:
            raise PreflightError(f"能力面响应非 JSON，无法校验 required_fields: {exc}") from exc
        if not isinstance(parsed, Mapping):
            raise PreflightError("能力面响应非对象，无法校验 required_fields")
    expected = render(gate.required_fields or {}, values)
    for key, wanted in expected.items():
        if key not in parsed or parsed[key] != wanted:
            raise PreflightError(f"能力面缺字段或值不符: {key}={wanted!r}（实际 {parsed.get(key)!r}）")
    for marker in render(gate.required_markers, values):
        if str(marker) not in result["body"]:
            raise PreflightError(f"能力面缺能力标记: {marker!r}")
    return {"id": gate.id, "url": capability_url, "status": result["status"],
            "body": result["body"], "elapsed_s": result["elapsed_s"]}


def execute(
    weapon: Mapping[str, Any],
    action: ActionProfile,
    values: Mapping[str, Any],
    *,
    preflight: PreflightProfile | None = None,
) -> dict[str, Any]:
    """按 profile 在渲染后的目标上发射单个请求并返回双轨回执。

    武器工件先过 schema 闸门；preflight 不通过则**不发起攻击请求**。
    ``values`` 必须覆盖所有占位，否则 fail-loud。
    """
    validate_weapon(dict(weapon))
    if preflight is not None:
        check_preflight(preflight, values)

    url = str(render(action.path_template, values))
    body = render(action.body_template, values) if action.body_template is not None else None
    headers = render(action.header_template or {}, values)
    result = _request(url, action.method, body, headers, action.timeout_s)

    accepted = result["status"] in action.accept_statuses
    parsed: Any = None
    if accepted and action.success_keys and result["body"]:
        try:
            parsed = json.loads(result["body"])
        except json.JSONDecodeError:
            parsed = None
    if accepted and action.success_keys:
        if not isinstance(parsed, Mapping):
            accepted = False
        else:
            keys = render(action.success_keys, values)
            accepted = all(bool(parsed.get(key)) for key in keys)

    evidence = redact({
        "weapon": weapon["metadata"]["id"],
        "action": action.id,
        "target_url": url,
        "request_body": body,
        "response_head": result["body"][:2000],
        "status": result["status"],
        "error": result["error"],
        "preflight": preflight.id if preflight else None,
    })
    receipt = {
        "weapon_id": weapon["metadata"]["id"],
        "action_id": action.id,
        "verdict": "pass" if accepted else "fail",
        "endpoint": url,
        "status": result["status"],
        "raw_response": result["body"],
        "evidence": evidence,
        "elapsed_s": result["elapsed_s"],
        "content_hash": "sha256:" + hashlib.sha256(_canonical(evidence).encode("utf-8")).hexdigest(),
    }
    return receipt
