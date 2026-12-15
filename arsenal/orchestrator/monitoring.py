"""Agent 编排只读监控（蓝图 S-11 / ST-13）.

5 个只读指标（render_metrics 纯函数，聚合脱敏不暴露 payload）：
- agent.status        四态计数（idle/running/completed/failed）
- delegation.chain    TaskRequest→TaskResponse 时延序列（ms）
- budget.consumption  双池余额 + Agent 级消耗
- bus.latency         Command p50/p95/p99 + Event 吞吐
- shared.state.keys   键清单 + 读写计数

零网络纪律（C-2）：无 HTTP 服务、无 /metrics 端点；JSON 文件输出为可选副作用。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

METRIC_NAMES: tuple[str, ...] = (
    "agent.status",
    "delegation.chain",
    "budget.consumption",
    "bus.latency",
    "shared.state.keys",
)


@dataclass(frozen=True)
class AgentStatusSnapshot:
    """agent.status 指标输入（四态计数）."""

    idle: int = 0
    running: int = 0
    completed: int = 0
    failed: int = 0


@dataclass(frozen=True)
class DelegationChainSample:
    """delegation.chain 指标输入（单条委托时延）."""

    request_id: str
    latency_ms: float


@dataclass(frozen=True)
class BudgetConsumptionSnapshot:
    """budget.consumption 指标输入（双池 + Agent 级）."""

    tool_pool_balance: float = 0.0
    llm_pool_balance: float = 0.0
    agent_consumed: dict[str, float] = field(default_factory=dict)


@dataclass(frozen=True)
class BusLatencySnapshot:
    """bus.latency 指标输入（Command 分位 + Event 吞吐）."""

    command_latencies_ms: tuple[float, ...] = ()
    event_count: int = 0
    window_seconds: float = 1.0


@dataclass(frozen=True)
class SharedStateSnapshot:
    """shared.state.keys 指标输入（键清单 + 读写计数）."""

    keys: tuple[str, ...] = ()
    read_count: int = 0
    write_count: int = 0


def _percentile(sorted_values: list[float], pct: float) -> float:
    """分位数（线性插值，纯函数）."""
    if not sorted_values:
        return 0.0
    idx = (len(sorted_values) - 1) * pct
    lo = int(idx)
    hi = min(lo + 1, len(sorted_values) - 1)
    frac = idx - lo
    return sorted_values[lo] * (1.0 - frac) + sorted_values[hi] * frac


def render_metrics(
    agent_status: AgentStatusSnapshot | None = None,
    delegation_chain: tuple[DelegationChainSample, ...] = (),
    budget: BudgetConsumptionSnapshot | None = None,
    bus_latency: BusLatencySnapshot | None = None,
    shared_state: SharedStateSnapshot | None = None,
) -> dict[str, Any]:
    """渲染 5 指标（纯函数：同输入恒等输出，零 IO 零网络）.

    脱敏口径：只出聚合计数与时延分位；payload 只出 ref 不出内容。
    """
    agent_status = agent_status or AgentStatusSnapshot()
    budget = budget or BudgetConsumptionSnapshot()
    bus_latency = bus_latency or BusLatencySnapshot()
    shared_state = shared_state or SharedStateSnapshot()

    latencies = sorted(bus_latency.command_latencies_ms)
    chain_latencies = sorted(s.latency_ms for s in delegation_chain)

    return {
        "agent.status": {
            "idle": agent_status.idle,
            "running": agent_status.running,
            "completed": agent_status.completed,
            "failed": agent_status.failed,
        },
        "delegation.chain": {
            "count": len(chain_latencies),
            "p50_ms": _percentile(chain_latencies, 0.50),
            "p95_ms": _percentile(chain_latencies, 0.95),
        },
        "budget.consumption": {
            "tool_pool_balance": budget.tool_pool_balance,
            "llm_pool_balance": budget.llm_pool_balance,
            "agent_consumed": dict(budget.agent_consumed),
        },
        "bus.latency": {
            "command_p50_ms": _percentile(latencies, 0.50),
            "command_p95_ms": _percentile(latencies, 0.95),
            "command_p99_ms": _percentile(latencies, 0.99),
            "event_throughput_per_s": (
                bus_latency.event_count / bus_latency.window_seconds
                if bus_latency.window_seconds > 0
                else 0.0
            ),
        },
        "shared.state.keys": {
            "key_count": len(shared_state.keys),
            "read_count": shared_state.read_count,
            "write_count": shared_state.write_count,
        },
    }


def write_metrics_json(metrics: dict[str, Any], path: str) -> None:
    """可选 JSON 文件输出（唯一 IO 副作用，调用方显式触发）."""
    import json

    with open(path, "w", encoding="utf-8") as fp:
        json.dump(metrics, fp, ensure_ascii=False, indent=2)
