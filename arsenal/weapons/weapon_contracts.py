# -*- coding: utf-8 -*-
"""机器契约加载与校验（v2 §M1.1/M1.6；实施提示词 §3.1）。

arsenal/contracts/ 下四份机器文件为唯一数值权威：
``weapon_schema.json`` / ``budget_policy.json`` / ``handoff_schema.json`` /
``metrics_baseline.json``。Markdown 仅解释，代码禁止硬编码这些数值。

纪律：
- 入库前必须 ``validate_weapon``（jsonschema），失败拒载并 fail-loud；
- 实现代码一律从 policy 文件读取数值（如预算双池 60/40），禁止硬编码；
- ``jsonschema`` 为声明依赖（pyproject/requirements），惰性导入——与
  ``pyrit_backend.load_pyrit`` 同一模式：缺失即 fail-loud，不静默降级。
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

CONTRACTS_DIR = Path(__file__).resolve().parent.parent / "contracts"

WEAPON_SCHEMA = "weapon_schema.json"
BUDGET_POLICY = "budget_policy.json"
HANDOFF_SCHEMA = "handoff_schema.json"
METRICS_BASELINE = "metrics_baseline.json"

CONTRACT_FILES: tuple[str, ...] = (
    WEAPON_SCHEMA,
    BUDGET_POLICY,
    HANDOFF_SCHEMA,
    METRICS_BASELINE,
)


class ContractError(Exception):
    """契约文件缺失、损坏或语义校验失败（fail-loud，不静默降级）。"""


class ContractUnavailableError(ContractError):
    """契约校验依赖（jsonschema）不可用。"""


class WeaponSchemaValidationError(ContractError):
    """武器工件未通过 weapon_schema.json 校验。"""


class HandoffSchemaValidationError(ContractError):
    """回传包未通过 handoff_schema.json 校验（缺双池余额等）。"""


def load_contract(name: str) -> dict[str, Any]:
    """读取并解析一份契约文件；缺失或非法 JSON 即 fail-loud。"""
    path = CONTRACTS_DIR / name
    if not path.is_file():
        raise ContractError(f"契约文件缺失（fail-loud 拒载）: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ContractError(f"契约文件非法 JSON: {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ContractError(f"契约文件顶层必须为 JSON object: {path}")
    return data


def require_contract_files() -> list[str]:
    """返回缺失的契约文件清单（pre-commit 契约门禁数据源）。

    契约目录尚未建立（``arsenal/contracts/`` 不存在）视为预置阶段，
    返回空清单由调用方决定口径；目录一旦建立则四文件必须齐全。
    """
    if not CONTRACTS_DIR.is_dir():
        return []
    return [name for name in CONTRACT_FILES if not (CONTRACTS_DIR / name).is_file()]


def _jsonschema_module() -> Any:
    """惰性导入 jsonschema（契约边界，与 load_pyrit 同模式）。"""
    try:
        import jsonschema  # noqa: PLC0415
    except ImportError as exc:  # pragma: no cover - 环境缺失路径
        raise ContractUnavailableError(
            "jsonschema 未安装：契约校验 fail-loud 拒绝继续；"
            "请在 .venv 内按 requirements.txt 安装（禁止全局 pip）"
        ) from exc
    return jsonschema


def _validate_against_schema(
    instance: Any,
    schema: dict[str, Any],
    *,
    error_cls: type[ContractError],
    label: str,
) -> None:
    """按 draft 2020-12 校验实例；汇总全部错误后一次性 fail-loud。"""
    jsonschema = _jsonschema_module()
    validator_cls = jsonschema.Draft202012Validator
    validator_cls.check_schema(schema)
    validator = validator_cls(schema)
    errors = sorted(validator.iter_errors(instance), key=lambda e: list(e.absolute_path))
    if not errors:
        return
    lines = [f"{label} 未通过契约校验（拒载），共 {len(errors)} 处："]
    for err in errors:
        path = "/".join(str(part) for part in err.absolute_path) or "<root>"
        lines.append(f"  - {path}: {err.message}")
    raise error_cls("\n".join(lines))


def load_weapon_schema() -> dict[str, Any]:
    """加载武器 schema（并缓存调用方自行决定）。"""
    return load_contract(WEAPON_SCHEMA)


def load_handoff_schema() -> dict[str, Any]:
    """加载回传包 schema。"""
    return load_contract(HANDOFF_SCHEMA)


def validate_weapon(
    weapon: dict[str, Any],
    schema: dict[str, Any] | None = None,
) -> None:
    """武器入库闸门：未通过 weapon_schema.json 即拒载（fail-loud）。"""
    effective_schema = schema if schema is not None else load_weapon_schema()
    _validate_against_schema(
        weapon,
        effective_schema,
        error_cls=WeaponSchemaValidationError,
        label="weapon",
    )


def load_and_validate_weapon(path: str | Path) -> dict[str, Any]:
    """从文件加载武器工件并校验；任何失败直接抛错（fail-loud 拒载）。"""
    weapon_path = Path(path)
    if not weapon_path.is_file():
        raise ContractError(f"武器文件缺失（拒载）: {weapon_path}")
    try:
        raw = json.loads(weapon_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        import yaml  # noqa: PLC0415 惰性导入（武器工件为 YAML/JSON 双格式）

        try:
            raw = yaml.safe_load(weapon_path.read_text(encoding="utf-8"))
        except yaml.YAMLError as exc:
            raise ContractError(f"武器文件非法 YAML/JSON: {weapon_path}: {exc}") from exc
    if not isinstance(raw, dict):
        raise ContractError(f"武器文件顶层必须为映射: {weapon_path}")
    validate_weapon(raw)
    return raw


def validate_handoff(
    package: dict[str, Any],
    schema: dict[str, Any] | None = None,
) -> None:
    """回传包落盘闸门：缺双池余额等一律拒绝（v2 §M7.6 负向断言）。"""
    effective_schema = schema if schema is not None else load_handoff_schema()
    _validate_against_schema(
        package,
        effective_schema,
        error_cls=HandoffSchemaValidationError,
        label="handoff",
    )
    budget = package.get("budget")
    if not isinstance(budget, dict):
        raise HandoffSchemaValidationError("handoff.budget 缺失：双池余额必须落盘（v2 §M7.2）")
    missing = [
        key
        for key in ("baseline_left", "escalation_left")
        if not isinstance(budget.get(key), int) or isinstance(budget.get(key), bool)
    ]
    if missing:
        raise HandoffSchemaValidationError(
            f"handoff.budget 缺少双池余额字段（拒落盘）: {missing}（v2 §M7.2/§M7.6）"
        )


def load_budget_policy() -> dict[str, Any]:
    """加载预算双池策略（唯一数值权威；代码禁止硬编码 0.6/0.4）。"""
    policy = load_contract(BUDGET_POLICY)
    baseline = policy.get("baseline_pool")
    escalation = policy.get("escalation_pool")
    if not isinstance(baseline, (int, float)) or not isinstance(escalation, (int, float)):
        raise ContractError(
            f"budget_policy.json 缺少 baseline_pool/escalation_pool 数值: {policy}"
        )
    if abs(float(baseline) + float(escalation) - 1.0) > 1e-9:
        raise ContractError(
            "budget_policy.json 双池之和必须为 1.0："
            f"baseline_pool={baseline} escalation_pool={escalation}"
        )
    return policy


def load_metrics_baseline() -> dict[str, Any]:
    """加载指标基线（v2 §M5.2 逐行照抄；回归唯一对照源）。"""
    return load_contract(METRICS_BASELINE)
