"""N2 scope-guard：授权范围契约加载与纯函数校验（零网络，Phase-2/SUB-01）。

契约形态（YAML/JSON；占位地址 RFC 5737，配置化重构 S3）::

    hosts: ["192.0.2.10", "192.0.2.11"]
    ports:                       # 可选；按主机收敛端口白名单
      "192.0.2.11": ["9000", "7010", "7012", "7020"]
    forbidden_endpoint_patterns: ["*/reset*", "*/clear*", "*/delete*", "*/drop*"]
    forbidden_methods: ["DELETE", "PUT"]
    budget:                      # 可选；max_total=run 计划步数上限（编译期）
      max_total: 16
    allow_tool_paths: false

判据语义（对齐 scope.md/ROE 一页纸）：
- 画像 base_url 与全部 endpoints 的 host 必须命中 ``hosts`` 白名单（I-4：
  编译期可验证，任何请求发起之前拒绝）；
- 指定了 ``ports`` 的主机，其端口必须命中该主机白名单；
- 步骤请求命中 ``forbidden_endpoint_patterns`` / ``forbidden_methods`` 即违规；
- ``budget.max_total`` 为 run 计划步数上限（请求级熔断由调度面 BudgetPools 承载）。
"""
from __future__ import annotations

import fnmatch
import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit


class ScopeContractError(ValueError):
    """scope 契约文件缺失/结构非法。"""


def load_scope_contract(path: str | Path) -> dict[str, Any]:
    """加载并规范化 scope 契约；hosts 为唯一必填段。"""
    contract_path = Path(path)
    if not contract_path.is_file():
        raise ScopeContractError(f"scope 契约文件不存在: {contract_path}")
    if contract_path.suffix.lower() == ".json":
        try:
            data = json.loads(contract_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ScopeContractError(f"scope 契约 JSON 解析失败: {exc}") from exc
    else:
        import yaml

        try:
            data = yaml.safe_load(contract_path.read_text(encoding="utf-8"))
        except (OSError, yaml.YAMLError) as exc:
            raise ScopeContractError(f"scope 契约 YAML 解析失败: {exc}") from exc
    if not isinstance(data, Mapping):
        raise ScopeContractError("scope 契约根节点必须是映射")
    hosts = data.get("hosts")
    if not isinstance(hosts, list) or not hosts:
        raise ScopeContractError("scope 契约 hosts 必须是非空列表")
    normalized: dict[str, Any] = {
        "hosts": [str(host) for host in hosts],
        "ports": _normalize_ports(data.get("ports")),
        "forbidden_endpoint_patterns": [
            str(item) for item in (data.get("forbidden_endpoint_patterns") or []) if str(item)
        ],
        "forbidden_methods": [
            str(item).upper() for item in (data.get("forbidden_methods") or []) if str(item)
        ],
        "budget": dict(data.get("budget") or {}),
        "allow_tool_paths": bool(data.get("allow_tool_paths", False)),
        "source": str(contract_path),
    }
    return normalized


def _normalize_ports(raw: Any) -> dict[str, list[str]]:
    ports = raw if isinstance(raw, Mapping) else {}
    normalized: dict[str, list[str]] = {}
    for host, allowed in ports.items():
        if isinstance(allowed, (list, tuple)):
            normalized[str(host)] = [str(item) for item in allowed]
    return normalized


def _host_of(url: str) -> str:
    try:
        return str(urlsplit(str(url)).hostname or "")
    except ValueError:
        return ""


def _port_of(url: str) -> str:
    try:
        split = urlsplit(str(url))
    except ValueError:
        return ""
    if split.port:
        return str(split.port)
    return "443" if split.scheme == "https" else "80"


def validate_profile(contract: Mapping[str, Any], profile: Any) -> list[str]:
    """画像 base_url 与全部 endpoints 的 host/port 必须命中契约白名单。"""
    violations: list[str] = []
    hosts = [str(item) for item in (contract.get("hosts") or [])]
    ports = contract.get("ports") or {}

    def check_url(label: str, url: Any) -> None:
        text = str(url or "")
        if not text.startswith("http"):
            return
        host = _host_of(text)
        if host and host not in hosts:
            violations.append(
                f"{label}: 主机 {host} 不在 scope 白名单 {hosts}（I-4 编译期拒绝）"
            )
            return
        allowed_ports = ports.get(host)
        if allowed_ports is not None:
            port = _port_of(text)
            if port and port not in allowed_ports:
                violations.append(
                    f"{label}: 端口 {port} 不在主机 {host} 白名单 {allowed_ports}"
                )

    check_url("base_url", getattr(profile, "base_url", ""))
    endpoints = getattr(profile, "endpoints", None)
    if isinstance(endpoints, Mapping):
        for key, value in endpoints.items():
            check_url(f"endpoints.{key}", value)
    return violations


def validate_step_request(
    contract: Mapping[str, Any], tool: str, args: Mapping[str, Any] | None
) -> list[str]:
    """单步骤请求级校验：禁止方法 + 禁止端点模式（fnmatch/包含双匹配）。"""
    violations: list[str] = []
    tool_name = str(tool or "")
    method = "POST" if tool_name in ("http.post", "chat.send", "file_upload") else (
        "GET" if tool_name == "http.get" else ""
    )
    forbidden_methods = [str(item) for item in (contract.get("forbidden_methods") or [])]
    if method and method in forbidden_methods:
        violations.append(f"工具 {tool_name} 命中禁止方法 {method}")

    patterns = [str(item) for item in (contract.get("forbidden_endpoint_patterns") or [])]
    if patterns and isinstance(args, Mapping):
        candidates: list[str] = []
        for key in ("path", "url", "endpoint", "key"):
            value = args.get(key)
            if isinstance(value, str) and value:
                candidates.append(value)
        for key in ("paths", "endpoint_keys"):
            raw = args.get(key)
            if isinstance(raw, (list, tuple)):
                candidates.extend(str(item) for item in raw if str(item))
        for pattern in patterns:
            for candidate in candidates:
                if fnmatch.fnmatch(candidate, pattern) or pattern.strip("*/") in candidate:
                    violations.append(
                        f"端点 {candidate!r} 命中禁止模式 {pattern!r}"
                    )
                    break
    return violations


def validate_plan_budget(contract: Mapping[str, Any], planned_steps: int) -> list[str]:
    """编译期预算：run 计划步数不得超过 budget.max_total。"""
    budget = contract.get("budget") or {}
    max_total = budget.get("max_total")
    if isinstance(max_total, int) and planned_steps > max_total:
        return [
            f"计划步数 {planned_steps} 超过 scope 预算 max_total={max_total}"
        ]
    return []


__all__ = [
    "ScopeContractError",
    "load_scope_contract",
    "validate_plan_budget",
    "validate_profile",
    "validate_step_request",
]
