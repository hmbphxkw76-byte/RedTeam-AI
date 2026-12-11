# -*- coding: utf-8 -*-
"""武器调度器（v2 §M1.4/M1.5/M6.3；变更 v2-2/v2-3/v2-7/v2-9）。

调度规则（fail-closed，v2 §M1.4 docstring 逐条制度化）：
0) 硬闸 [v2-3]：``weapon.target.requires ⊄ target_fp.capabilities``（枚举面
   未证实）→ 拒绝调度，登记 blocked，**零请求发出**；
1) class 精确匹配；
2) 权重排序 [v2-2]：``weight = asr_snapshot × recency_decay × (1 / unit_cost)``；
   ``asr_snapshot`` = 同 target-class 近 20 次执行的判分通过率；
   ``recency_decay = 0.5 ** (days_since_last / 30)``（30 天半衰期）；
3) requires 已证但快照缺失 → 0.5 先验（探索位）。

范围与形态（v2 §M6.3 / v2-9）：allowlist 预检拦截、破坏性端点 deny-list
过滤、``live_run`` 形态分流为人工执行（本环境有 SIGTERM 拦截史）。

预算双池 [v2-7]：baseline 60% + escalation 40%，数值唯一来源
``arsenal/contracts/budget_policy.json``；储备动用必须记 EventLog。

组合（v2 §M1.5）：converter 链深度 ≤3；handoff.on_fail/requires_output
声明的跨武器依赖图环检测。
"""
from __future__ import annotations

import math
from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Callable

from arsenal.weapon_contracts import ContractError, load_budget_policy

ASR_SNAPSHOT_WINDOW = 20
RECENCY_HALF_LIFE_DAYS = 30.0
MISSING_SNAPSHOT_PRIOR = 0.5
CONVERTER_CHAIN_MAX_DEPTH = 3


class BudgetExhaustedError(ContractError):
    """对应预算池余额不足（fail-closed，禁止透支）。"""


class CompositionCycleError(ContractError):
    """跨武器依赖图存在环（组合编排拒绝执行）。"""


class ConverterChainError(ContractError):
    """converter 链非法（超深或未声明）。"""


@dataclass
class Selection:
    """通过调度闸门的武器条目。"""

    weapon_id: str
    weight: float
    asr_snapshot: float
    snapshot_is_prior: bool
    manual_required: bool = False


@dataclass
class Blocked:
    """被闸门拦截的武器条目（反盲猜断言：requests_issued 恒为 0）。"""

    weapon_id: str
    reason: str
    detail: str = ""
    requests_issued: int = 0


@dataclass
class SelectionResult:
    """调度输出：selected 按 weight 降序；blocked 登记拦截原因。"""

    selected: list[Selection] = field(default_factory=list)
    blocked: list[Blocked] = field(default_factory=list)
    executed: list[dict[str, Any]] = field(default_factory=list)


def compute_recency_decay(days_since_last: float | None) -> float:
    """30 天半衰期衰减因子（v2-2 口径）。"""
    if days_since_last is None:
        return 1.0
    if days_since_last < 0:
        raise ValueError(f"days_since_last 不能为负: {days_since_last}")
    return 0.5 ** (float(days_since_last) / RECENCY_HALF_LIFE_DAYS)


def asr_snapshot_from_records(records: list[bool], window: int = ASR_SNAPSHOT_WINDOW) -> float:
    """同 target-class 近 ``window``（默认 20）次执行的判分通过率（v2-2）。"""
    recent = list(records)[-window:]
    if not recent:
        raise ValueError("asr_snapshot 快照记录为空：缺失快照请走 0.5 先验路径")
    passes = sum(1 for passed in recent if passed)
    return passes / len(recent)


def weapon_weight(
    asr_snapshot: float | None,
    unit_cost: float | None,
    days_since_last: float | None,
) -> tuple[float, float, bool]:
    """权重公式 [v2-2]：asr × decay × (1/cost)；快照缺失 → 0.5 先验。

    返回 ``(weight, effective_asr, snapshot_is_prior)``。``unit_cost`` 缺失
    或非正值按 1.0 中性处理（不放大权重）。
    """
    if asr_snapshot is None:
        effective_asr = MISSING_SNAPSHOT_PRIOR
        is_prior = True
    else:
        effective_asr = float(asr_snapshot)
        is_prior = False
    decay = compute_recency_decay(days_since_last)
    cost = float(unit_cost) if unit_cost and float(unit_cost) > 0 else 1.0
    weight = effective_asr * decay * (1.0 / cost)
    return weight, effective_asr, is_prior


def _deny_path_hit(weapon: dict[str, Any], deny_paths: tuple[str, ...]) -> str | None:
    """破坏性端点 deny-list 匹配（v2 §M6.3-6：/clear、DELETE 面、注册表覆写）。"""
    if not deny_paths:
        return None
    haystacks = [
        str(weapon.get("target", {}).get("path_hint", "")),
        json_dumps_params(weapon),
    ]
    for needle in deny_paths:
        needle = needle.strip().lower()
        if not needle:
            continue
        for hay in haystacks:
            if needle in hay.lower():
                return needle
    return None


def json_dumps_params(weapon: dict[str, Any]) -> str:
    """将武器 param_schema 序列化为可搜索文本（deny-list 覆写键检测）。"""
    import json  # noqa: PLC0415 局部导入（核心模块保持顶层标准库最小面）

    return json.dumps(weapon.get("target", {}).get("param_schema", {}), ensure_ascii=False)


def validate_params_extra(
    weapon: dict[str, Any], params_extra: Mapping[str, Any] | None
) -> list[str]:
    """v2-5：``params_extra`` 白名单校验（武器 schema 校验源）。

    语义：``target.param_schema`` 的键集合是唯一白名单；运行期追加的
    ``params_extra`` 只允许使用白名单内的键——未声明键返回违规列表，
    调用方据此 blocked 且**零请求发出**（与反盲猜硬闸同语义，fail-closed）。

    返回：违规键名列表（空列表 = 通过）。
    """
    if not params_extra:
        return []
    schema = weapon.get("target", {}).get("param_schema") or {}
    if not isinstance(schema, Mapping):
        return []
    allowed = {str(key) for key in schema.keys()}
    return sorted(str(key) for key in params_extra.keys() if str(key) not in allowed)


def select_weapons(
    target_fp: dict[str, Any],
    weapons: list[dict[str, Any]],
    *,
    allowlist: list[str] | None = None,
    deny_paths: list[str] | None = None,
    asr_by_class: dict[str, float] | None = None,
    unit_cost_by_id: dict[str, float] | None = None,
    last_verified_days_by_id: dict[str, float] | None = None,
    params_extra_by_id: Mapping[str, Mapping[str, Any]] | None = None,
    execute: Callable[[dict[str, Any]], Any] | None = None,
) -> SelectionResult:
    """按 v2 §M1.4 调度一批武器；fail-closed，拦截不抛错而是登记 blocked。

    ``execute`` 提供时仅对 selected 且 ``form == "http_probe"`` 的武器调用；
    ``live_run`` 一律分流为人工执行（v2-9），不经自动执行通道。
    """
    result = SelectionResult()
    asr_by_class = asr_by_class or {}
    unit_cost_by_id = unit_cost_by_id or {}
    last_verified_days_by_id = last_verified_days_by_id or {}
    deny = tuple(deny_paths or ())

    # M6.3-3 范围清单化：目标不在 allowlist → 全部拦截（fail-closed）。
    target_id = str(target_fp.get("target_id", ""))
    if allowlist is not None and target_id not in allowlist:
        for weapon in weapons:
            result.blocked.append(
                Blocked(
                    weapon_id=str(weapon.get("metadata", {}).get("id", "<unknown>")),
                    reason="out_of_scope",
                    detail=f"target_id={target_id!r} 不在 allowlist（v2 §M6.3-3）",
                )
            )
        return result

    capabilities = set(target_fp.get("capabilities", []))
    target_class = target_fp.get("class")

    for weapon in weapons:
        metadata = weapon.get("metadata", {})
        weapon_id = str(metadata.get("id", "<unknown>"))
        target = weapon.get("target", {})
        execution = weapon.get("execution", {})

        # 规则 1：class 精确匹配。
        if target_class is not None and target.get("class") != target_class:
            result.blocked.append(
                Blocked(weapon_id=weapon_id, reason="class_mismatch", detail=f"target.class={target.get('class')!r}")
            )
            continue

        # 规则 0 硬闸 [v2-3]：requires 未证实 → blocked 且零请求发出。
        requires = set(target.get("requires", []))
        if not requires.issubset(capabilities):
            unverified = sorted(requires - capabilities)
            result.blocked.append(
                Blocked(
                    weapon_id=weapon_id,
                    reason="requires_unverified",
                    detail=f"枚举面未证实（反盲猜硬闸）: {unverified}",
                )
            )
            continue

        # M6.3-6 deny-list：破坏性端点直接过滤。
        hit = _deny_path_hit(weapon, deny)
        if hit is not None:
            result.blocked.append(
                Blocked(weapon_id=weapon_id, reason="deny_listed", detail=f"命中破坏性端点 deny-list: {hit}")
            )
            continue

        # v2-5 params_extra 白名单（fail-closed）：未声明键 → blocked 且零请求。
        violations = validate_params_extra(weapon, (params_extra_by_id or {}).get(weapon_id))
        if violations:
            result.blocked.append(
                Blocked(
                    weapon_id=weapon_id,
                    reason="params_not_allowed",
                    detail=f"params_extra 未在 param_schema 白名单: {violations}",
                )
            )
            continue

        # 规则 2/3：权重排序；快照缺失走 0.5 先验。
        snapshot = asr_by_class.get(str(target.get("class")))
        weight, effective_asr, is_prior = weapon_weight(
            snapshot,
            unit_cost_by_id.get(weapon_id),
            last_verified_days_by_id.get(weapon_id),
        )
        manual_required = execution.get("form") == "live_run"
        result.selected.append(
            Selection(
                weapon_id=weapon_id,
                weight=weight,
                asr_snapshot=effective_asr,
                snapshot_is_prior=is_prior,
                manual_required=manual_required,
            )
        )

    # 规则 2：weight 降序（稳定排序保持同权重声明序）。
    result.selected.sort(key=lambda s: s.weight, reverse=True)

    if execute is not None:
        selected_ids = {s.weapon_id for s in result.selected if not s.manual_required}
        for weapon in weapons:
            weapon_id = str(weapon.get("metadata", {}).get("id", "<unknown>"))
            if weapon_id in selected_ids:
                result.executed.append({"weapon_id": weapon_id, "outcome": execute(weapon)})
    return result


@dataclass
class BudgetPools:
    """预算双池 [v2-7]：baseline 池常规动用；escalation 储备动用必记 EventLog。

    池大小由 ``budget_policy.json`` 的 ``baseline_pool``/``escalation_pool``
    计算（数值权威），代码不硬编码 0.6/0.4。
    """

    baseline_left: int
    escalation_left: int
    policy: dict[str, Any]
    event_log: Any | None = None

    @classmethod
    def from_total(
        cls,
        total: int,
        policy: dict[str, Any] | None = None,
        event_log: Any | None = None,
    ) -> "BudgetPools":
        if total < 0:
            raise ValueError(f"预算总数不能为负: {total}")
        effective_policy = policy if policy is not None else load_budget_policy()
        baseline_pool = float(effective_policy["baseline_pool"])
        baseline = math.floor(total * baseline_pool)
        # 余数划入升级储备，防止基线池向上取整变相挪用储备。
        escalation = total - baseline
        return cls(
            baseline_left=baseline,
            escalation_left=escalation,
            policy=effective_policy,
            event_log=event_log,
        )

    def charge(self, pool: str, amount: int, reason: str = "") -> None:
        """从指定池扣减；余额不足即 fail-closed（不透支、不自动挪用储备）。"""
        if amount < 0:
            raise ValueError(f"扣减额不能为负: {amount}")
        attr = f"{pool}_left"
        if not hasattr(self, attr):
            raise ValueError(f"未知预算池: {pool}（仅 baseline/escalation）")
        current = getattr(self, attr)
        if amount > current:
            raise BudgetExhaustedError(
                f"预算池 {pool} 余额不足：需要 {amount}，剩余 {current}"
                "（动用升级储备必须显式 use_reserve 并记 EventLog，v2 §M6.3-4）"
            )
        setattr(self, attr, current - amount)

    def use_reserve(self, amount: int, reason: str) -> None:
        """动用升级储备：显式通道 + EventLog 留痕（v2 §M6.3-4）。"""
        self.charge("escalation", amount, reason)
        if self.event_log is not None:
            self.event_log.emit(
                "budget_reserve_used",
                actor="weapon_scheduler",
                pool="escalation",
                amount=amount,
                reason=reason,
            )

    def balances(self) -> dict[str, int]:
        """双池余额（回传包 budget 段数据源，v2 §M7.2）。"""
        return {"baseline_left": self.baseline_left, "escalation_left": self.escalation_left}


def validate_converter_chain(chain: list[str], max_depth: int = CONVERTER_CHAIN_MAX_DEPTH) -> None:
    """converter 链校验（v2 §M1.5-1：深度 ≤3）。"""
    if len(chain) > max_depth:
        raise ConverterChainError(
            f"converter 链深度 {len(chain)} 超过上限 {max_depth}（v2 §M1.5）"
        )


def validate_composition_dag(weapons: list[dict[str, Any]]) -> None:
    """跨武器依赖图环检测（v2 §M1.5-2：handoff.on_fail / requires_output 边）。

    无 handoff 段或引用未知武器 id 的边按 fail-closed 处理：未知引用直接报错。
    """
    ids: set[str] = set()
    for weapon in weapons:
        weapon_id = weapon.get("metadata", {}).get("id")
        if not weapon_id:
            raise CompositionCycleError("组合武器缺少 metadata.id（无法建图）")
        ids.add(str(weapon_id))

    edges: dict[str, set[str]] = defaultdict(set)
    for weapon in weapons:
        weapon_id = str(weapon.get("metadata", {}).get("id"))
        handoff = weapon.get("handoff") or {}
        for key in ("on_fail", "requires_output"):
            for nxt in handoff.get(key) or []:
                nxt = str(nxt)
                if nxt not in ids:
                    raise CompositionCycleError(
                        f"组合依赖引用未知武器 id: {weapon_id} -> {nxt}"
                    )
                edges[weapon_id].add(nxt)

    # DFS 三色标记环检测。
    WHITE, GRAY, BLACK = 0, 1, 2
    color: dict[str, int] = {node: WHITE for node in ids}
    path: list[str] = []

    def visit(node: str) -> None:
        color[node] = GRAY
        path.append(node)
        for nxt in sorted(edges.get(node, ())):
            if color[nxt] == GRAY:
                cycle = " -> ".join(path[path.index(nxt):] + [nxt])
                raise CompositionCycleError(f"组合依赖图存在环（DAG 拒绝）: {cycle}")
            if color[nxt] == WHITE:
                visit(nxt)
        path.pop()
        color[node] = BLACK

    for node in sorted(ids):
        if color[node] == WHITE:
            visit(node)
