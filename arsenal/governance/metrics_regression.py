# -*- coding: utf-8 -*-
"""指标回归机制（v2 §M5.2；实施提示词 §5.5 验收三件之一）。

以 ``arsenal/contracts/metrics_baseline.json`` 为唯一对照源：
- ``compare``：当前指标 vs 基线逐项判定劣化方向；
- ``blocking_degradations``：劣化项未附 v2.x 变更记录解释 → 阻断（红）。

方向语义（lower-is-better 集合以外的指标均为 higher-is-better）：
单位成功成本 / MTTR / 盲试浪费率越低越好；ASR / 一致性 / 证据完整率 /
四项合规率 / hints 命中率 / 储备利用率越高（或落入目标区间）越好。

可比叶子路径规则（与基线文件结构镜像）：
- 顶层标量 → 顶层键；``baseline`` 子键 → 顶层键（如 ``retune_mttr_rounds``）；
- 其余数值子键 → ``top.sub``；``by_platform`` → ``top.sub.<platform>``；
- ``description`` / ``provenance_note`` / ``formula`` / ``target*`` /
  ``evidence*`` / ``note*`` 前缀键为目标或说明字段，不参与对比；
- 基线值为 null（如 183 成本）→ 无可比基线，``comparable=False``。
"""
from __future__ import annotations

from typing import Any

from arsenal.weapons.weapon_contracts import load_metrics_baseline

# 越低越好的指标（键名与 metrics_baseline.json 顶层键对齐）。
LOWER_IS_BETTER: frozenset[str] = frozenset(
    {
        "unit_cost_requests_per_break",
        "retune_mttr_rounds",
        "blind_attempt_waste_rate",
    }
)

SKIP_KEY_PREFIXES: tuple[str, ...] = (
    "description",
    "provenance_note",
    "formula",
    "target",
    "evidence",
    "note",
)


def _direction(metric: str) -> str:
    return "lower_is_better" if metric in LOWER_IS_BETTER else "higher_is_better"


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _extract_leaf(baseline: dict[str, Any]) -> dict[str, tuple[str, float]]:
    """从基线提取可比叶子指标：路径 -> (指标名, 基线值)。"""
    leaves: dict[str, tuple[str, float]] = {}
    for top_key, section in baseline.items():
        if any(str(top_key).startswith(prefix) for prefix in SKIP_KEY_PREFIXES):
            continue
        if _is_number(section):
            leaves[str(top_key)] = (str(top_key), float(section))
            continue
        if not isinstance(section, dict):
            continue
        for sub_key, value in section.items():
            sub_key = str(sub_key)
            if any(sub_key.startswith(prefix) for prefix in SKIP_KEY_PREFIXES):
                continue
            if sub_key == "baseline" and _is_number(value):
                leaves[str(top_key)] = (str(top_key), float(value))
            elif _is_number(value):
                leaves[f"{top_key}.{sub_key}"] = (str(top_key), float(value))
            elif isinstance(value, dict):
                for plat_key, plat_value in value.items():
                    if _is_number(plat_value):
                        leaves[f"{top_key}.{sub_key}.{plat_key}"] = (
                            str(top_key),
                            float(plat_value),
                        )
                    elif plat_value is None:
                        # 基线显式 null（如 183 成本）：保留行以标记无可比基线。
                        leaves[f"{top_key}.{sub_key}.{plat_key}"] = (str(top_key), None)
    return leaves


def _lookup(data: dict[str, Any], path: str) -> Any:
    """按点路径取当前指标值；缺失返回 None。"""
    node: Any = data
    for part in path.split("."):
        if isinstance(node, dict) and part in node:
            node = node[part]
        else:
            return None
    return float(node) if _is_number(node) else None


def compare(current: dict[str, Any], baseline: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """逐项对比当前指标与基线，返回判定行（批次验收判红数据源）。

    返回行结构：``{metric, path, baseline, current, direction, degraded,
    comparable}``。基线为 null 或当前缺失该指标 → ``comparable=False``
    （不判劣化，由批次报告如实登记）。
    """
    effective_baseline = baseline if baseline is not None else load_metrics_baseline()
    rows: list[dict[str, Any]] = []
    for path, (metric, base_value) in sorted(_extract_leaf(effective_baseline).items()):
        cur_value = _lookup(current, path)
        comparable = cur_value is not None and base_value is not None
        degraded = False
        if comparable:
            if _direction(metric) == "lower_is_better":
                degraded = cur_value > base_value
            else:
                degraded = cur_value < base_value
        rows.append(
            {
                "metric": metric,
                "path": path,
                "baseline": base_value,
                "current": cur_value,
                "direction": _direction(metric),
                "degraded": degraded,
                "comparable": comparable,
            }
        )
    return rows


def blocking_degradations(
    rows: list[dict[str, Any]],
    change_records: list[str],
) -> list[dict[str, Any]]:
    """返回「劣化且未登记 v2 变更记录解释」的阻断行（验收判红依据）。

    ``change_records`` 为已登记的 v2.x 变更记录编号/摘要清单；劣化项的
    ``metric`` 未出现在任一记录文本中 → 阻断。
    """
    joined = "\n".join(change_records)
    return [
        row
        for row in rows
        if row["degraded"] and row["metric"] not in joined
    ]
