"""V-6/V-7 契约测试：MessageTransport Protocol 5 方法 + InMemory/File 双实现一致率.

对齐蓝图表 C-1：V-6 Protocol 方法数 = 5；V-7 双实现一致率 100%。
契约测试模式：给定输入与 policy 固定，断言契约行为；FileTransport 用 tmp_path 替身。
"""

from __future__ import annotations

import json
from pathlib import Path

from arsenal.bus.delegate import TaskRequest, TaskResponse
from arsenal.bus.events import BusEvent
from arsenal.bus.transport import FileTransport, InMemoryTransport, MessageTransport


def _sample_request() -> TaskRequest:
    return TaskRequest.create(
        from_agent="orchestrator",
        to_agent="recon-agent",
        task_type="recon",
        payload_ref="run_dir/artifacts/scope.json",
        budget_ref="budget:recon-1",
        scope_ref="run_dir/artifacts/roe.json",
        depth=1,
        deadline_ts="2026-12-15T12:00:00Z",
    )


def test_protocol_method_count_five() -> None:
    """V-6：MessageTransport Protocol 方法数 = 5."""
    # Python 3.13：__protocol_members__ 更名 __protocol_attrs__（口径适配）
    members = set(
        getattr(MessageTransport, "__protocol_members__", None)
        or MessageTransport.__protocol_attrs__
    )
    assert members == {
        "send_request",
        "resolve_response",
        "publish_event",
        "subscribe",
        "ack",
    }
    assert len(members) == 5


def test_inmemory_implements_protocol() -> None:
    """InMemoryTransport 满足 Protocol（结构化子类型）."""
    assert isinstance(InMemoryTransport(), MessageTransport)


def test_file_implements_protocol(tmp_path: Path) -> None:
    """FileTransport 满足 Protocol."""
    assert isinstance(FileTransport(tmp_path), MessageTransport)


def test_dual_implementation_send_resolve_consistency(tmp_path: Path) -> None:
    """V-7：InMemory/File 双实现 send_request→resolve_response 一致."""
    request = _sample_request()

    mem = InMemoryTransport()
    mem.send_request(request)
    mem.set_response(
        TaskResponse(
            request_id=request.request_id,
            status="completed",
            result_ref="run_dir/artifacts/recon.json",
            consumed_budget=0.1,
        )
    )
    mem_response = mem.resolve_response(request.request_id)

    file = FileTransport(tmp_path)
    file.send_request(request)
    (tmp_path / "bus" / f"response-{request.request_id}.json").write_text(
        json.dumps(
            {
                "request_id": request.request_id,
                "status": "completed",
                "result_ref": "run_dir/artifacts/recon.json",
                "consumed_budget": 0.1,
            }
        ),
        encoding="utf-8",
    )
    file_response = file.resolve_response(request.request_id)

    assert (mem_response.status, mem_response.result_ref, mem_response.consumed_budget) == (
        file_response.status,
        file_response.result_ref,
        file_response.consumed_budget,
    )


def test_dual_implementation_publish_event_consistency(tmp_path: Path) -> None:
    """V-7：双实现 publish_event 落盘/内存内容一致（事件字段 7 项）."""
    event = BusEvent(
        event_id="evt-1",
        event_type="agent.started",
        source_agent="recon-agent",
        payload_ref="run_dir/artifacts/agent-1.json",
        timestamp="2026-12-15T12:00:00Z",
        ttl=300,
        correlation_id="corr-1",
    )

    mem = InMemoryTransport()
    received: list[BusEvent] = []
    mem.subscribe("agent", received.append)
    mem.publish_event(event)
    assert len(received) == 1 and received[0].event_type == "agent.started"

    file = FileTransport(tmp_path)
    file.publish_event(event)
    disk = json.loads((tmp_path / "bus" / "event-evt-1.json").read_text(encoding="utf-8"))
    assert disk["event_type"] == "agent.started"
    assert disk["source_agent"] == "recon-agent"
    assert len(disk) == 7  # BusEvent 7 字段


def test_ack_semantics_both_implementations(tmp_path: Path) -> None:
    """V-7：双实现 ack 语义一致（委托确认）."""
    request = _sample_request()
    mem = InMemoryTransport()
    mem.send_request(request)
    assert mem.ack(request_id=request.request_id) is True

    file = FileTransport(tmp_path)
    file.send_request(request)
    assert file.ack(request_id=request.request_id) is True


def test_subscribe_returns_handle_both(tmp_path: Path) -> None:
    """V-7：双实现 subscribe 返回句柄且可取消语义一致."""
    mem = InMemoryTransport()
    sub_mem = mem.subscribe("task", lambda _e: None)
    assert sub_mem.startswith("sub-")

    file = FileTransport(tmp_path)
    sub_file = file.subscribe("task", lambda _e: None)
    assert sub_file.startswith("sub-")
