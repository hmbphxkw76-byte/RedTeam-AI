"""Report Agent（P0）：包装 report_gen（蓝图 S-5）.

act() 调用 L4 公开入口 generate_report；直接调用路径 fallback（C-1）。
"""

from __future__ import annotations

from typing import Any

from arsenal.agents.base import Agent, make_card, register_agent


class ReportAgent(Agent):
    SUBSCRIBED_EVENTS: tuple[str, ...] = ("agent.*",)


    """报告 Agent：包装 arsenal.reporting.report_gen.generate_report."""

    def __init__(self, registry=None, event_sink=None) -> None:
        super().__init__(
            make_card("report-agent", "report", ("report", "aggregate")),
            registry=registry,
            event_sink=event_sink,
        )

    def act(self, decision: Any) -> Any:
        """调用 L4 执行体 generate_report（公开入口白名单，C-17）."""
        payload = decision.get("observation", {}) if isinstance(decision, dict) else {}
        run_dir = str(payload.get("run_dir", ""))
        if not run_dir:
            return {"status": "skipped", "reason": "no run_dir in observation"}
        # L4 公开入口：generate_report（包装调用，语义零修改）
        from arsenal.reporting.report_gen import generate_report

        result = generate_report(run_dir)
        self.result = {"run_dir": run_dir, "report": str(result)[:120]}
        return self.result


def build(registry=None, event_sink=None) -> ReportAgent:
    return ReportAgent(registry=registry, event_sink=event_sink)

register_agent(ReportAgent)
