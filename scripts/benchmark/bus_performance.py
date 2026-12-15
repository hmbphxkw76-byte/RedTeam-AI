"""Bus 性能基准（蓝图 S-3 / ST-12）.

3 类基准（JSON 报告可解析，V-21）：
- command_inmemory：InMemoryTransport Command 通道延迟（p50/p95/p99，目标 p99 <1ms）
- command_file    ：FileTransport Command 通道延迟（对照组）
- event_bus       ：BusRouter 事件分发吞吐（events/s，目标 ≥1000）

数值口径：延迟为进程内墙钟毫秒；吞吐 = 事件数 / 窗口秒数。
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Any

from arsenal.bus.events import BusEvent
from arsenal.bus.router import BusRouter
from arsenal.bus.transport import FileTransport, InMemoryTransport


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = (len(ordered) - 1) * pct
    lo = int(idx)
    hi = min(lo + 1, len(ordered) - 1)
    frac = idx - lo
    return ordered[lo] * (1.0 - frac) + ordered[hi] * frac


def bench_command_inmemory(rounds: int = 2000) -> dict[str, float]:
    """Command 通道内存实现延迟（TaskRequest→TaskResponse 往返）."""
    from arsenal.bus.delegate import TaskRequest, TaskResponse

    transport = InMemoryTransport()
    latencies: list[float] = []
    for i in range(rounds):
        request = TaskRequest.create(
            from_agent="bench-agent",
            to_agent="bench-target",
            task_type="bench.echo",
            payload_ref=f"ref://{i}",
            budget_ref="ref://b",
            scope_ref="ref://s",
            deadline_ts="2026-12-15T23:59:59Z",
        )
        transport.set_response(
            TaskResponse(request_id=request.request_id, status="completed")
        )
        t0 = time.perf_counter()
        transport.send_request(request)
        transport.resolve_response(request.request_id)
        latencies.append((time.perf_counter() - t0) * 1000.0)
    return {
        "p50_ms": _percentile(latencies, 0.50),
        "p95_ms": _percentile(latencies, 0.95),
        "p99_ms": _percentile(latencies, 0.99),
        "rounds": rounds,
    }


def bench_command_file(rounds: int = 500) -> dict[str, float]:
    """Command 通道文件实现延迟（对照组，落盘工件化）."""
    import json as _json

    from arsenal.bus.delegate import TaskRequest, TaskResponse

    import tempfile

    transport = FileTransport(tempfile.mkdtemp(prefix="bus-bench-"))
    latencies: list[float] = []
    for i in range(rounds):
        request = TaskRequest.create(
            from_agent="bench-agent",
            to_agent="bench-target",
            task_type="bench.echo",
            payload_ref=f"ref://{i}",
            budget_ref="ref://b",
            scope_ref="ref://s",
            deadline_ts="2026-12-15T23:59:59Z",
        )
        # FileTransport 工件化：响应先落盘（模拟目标 Agent 写回）
        resp_path = transport._run_dir / f"response-{request.request_id}.json"
        resp_path.write_text(
            _json.dumps(
                {
                    "request_id": request.request_id,
                    "status": "completed",
                    "result_ref": "",
                    "consumed_budget": 0.0,
                    "gate_receipts": [],
                    "error_class": "",
                }
            ),
            encoding="utf-8",
        )
        t0 = time.perf_counter()
        transport.send_request(request)
        transport.resolve_response(request.request_id)
        latencies.append((time.perf_counter() - t0) * 1000.0)
    return {
        "p50_ms": _percentile(latencies, 0.50),
        "p95_ms": _percentile(latencies, 0.95),
        "p99_ms": _percentile(latencies, 0.99),
        "rounds": rounds,
    }


def bench_event_bus(events: int = 5000) -> dict[str, float]:
    """事件分发吞吐（BusRouter 前缀路由）."""
    router = BusRouter()
    router.subscribe("agent", lambda e: None)
    start = time.perf_counter()
    for i in range(events):
        router.route_silent(
            BusEvent.build(
                event_type="agent.cycle",
                source_agent="recon-agent",
                payload_ref=f"ref://{i}",
            )
        )
    elapsed = time.perf_counter() - start
    return {
        "events": events,
        "elapsed_s": elapsed,
        "throughput_events_per_s": events / elapsed if elapsed > 0 else 0.0,
    }


def run_all() -> dict[str, Any]:
    """执行 3 类基准并汇总 JSON 报告."""
    return {
        "tool": "bus_performance",
        "benchmarks": {
            "command_inmemory": bench_command_inmemory(),
            "command_file": bench_command_file(),
            "event_bus": bench_event_bus(),
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Bus 性能基准（3 类，JSON 报告）")
    parser.add_argument("--json", action="store_true", help="输出 JSON 报告")
    parser.add_argument("--out", default="", help="JSON 报告落盘路径（可选）")
    args = parser.parse_args(argv)

    report = run_all()
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        bm = report["benchmarks"]
        print(f"command_inmemory p99 = {bm['command_inmemory']['p99_ms']:.4f} ms")
        print(f"command_file     p99 = {bm['command_file']['p99_ms']:.4f} ms")
        print(
            f"event_bus throughput = {bm['event_bus']['throughput_events_per_s']:.0f} events/s"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
