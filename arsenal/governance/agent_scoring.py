"""Agent 级评分（蓝图 S-13 / ST-23）.

AgentScore frozen dataclass 三维度：
- decision_effectiveness    observe→reason→act 循环效率 = 有效决策数 / 总循环数
- delegation_latency        TaskRequest→TaskResponse 时延（ms）
- shared_state_contribution 写入 key 数 + 读取命中数

独立模块零 IO（C-2）：数据由调用方注入；与现有 scoring.py 的 score() /
score_observation() 零共享状态、零修改（C-1）——Agent 级与步骤级评分边界隔离。
"""

from __future__ import annotations

from dataclasses import dataclass

from arsenal.bus.delegate import TaskRequest, TaskResponse


@dataclass(frozen=True)
class AgentScore:
    """Agent 级评分契约（3 字段，蓝图 S-13）."""

    decision_effectiveness: float
    delegation_latency: float
    shared_state_contribution: float

    def validate(self) -> None:
        """逐字段校验（蓝图 §8 契约）."""
        if not 0.0 <= self.decision_effectiveness <= 1.0:
            raise ValueError("decision_effectiveness 须落在 [0,1]")
        if self.delegation_latency < 0:
            raise ValueError("delegation_latency 须非负")
        if self.shared_state_contribution < 0:
            raise ValueError("shared_state_contribution 须非负")


def score_agent(
    task_responses: tuple[TaskResponse, ...],
    total_cycles: int,
    delegation_latencies_ms: tuple[float, ...],
    shared_writes: int,
    shared_read_hits: int,
) -> AgentScore:
    """Agent 级评分（纯函数零 IO）.

    参数全部由调用方注入（TaskResponse + gate_receipts + Shared State 读写计数）。
    - decision_effectiveness = 有效决策数（status=completed）/ 总循环数
    - delegation_latency = TaskRequest→TaskResponse 时延均值（ms）
    - shared_state_contribution = 写入 key 数 + 读取命中数（归一化 [0,1]）
    """
    if total_cycles < 0:
        raise ValueError("total_cycles 须非负")
    if not delegation_latencies_ms:
        raise ValueError("delegation_latencies_ms 不得为空（无委托即无评分）")

    completed = sum(1 for r in task_responses if r.status == "completed")
    effectiveness = completed / total_cycles if total_cycles else 0.0

    latencies = sorted(delegation_latencies_ms)
    mid = len(latencies) // 2
    latency = (
        latencies[mid]
        if len(latencies) % 2 == 1
        else (latencies[mid - 1] + latencies[mid]) / 2.0
    )

    contribution = min(shared_writes + shared_read_hits, 100) / 100.0

    score = AgentScore(
        decision_effectiveness=effectiveness,
        delegation_latency=latency,
        shared_state_contribution=contribution,
    )
    score.validate()
    return score
