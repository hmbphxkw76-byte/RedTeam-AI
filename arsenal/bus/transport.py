"""Agent Bus 传输契约（MessageTransport Protocol，5 方法）.

对齐蓝图 §8.1/S-3：send_request / resolve_response / publish_event / subscribe / ack。
Protocol 注入模式（C-2）：核心逻辑零 IO，IO 经 transport 兑现；
InMemoryTransport 内存替身（测试用），FileTransport 落盘 <run_dir>/bus/。
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Protocol, runtime_checkable

from arsenal.bus.events import BusEvent
from arsenal.bus.delegate import TaskRequest, TaskResponse


@runtime_checkable
class MessageTransport(Protocol):
    """总线传输协议（5 方法，蓝图 §8.1）."""

    def send_request(self, request: TaskRequest) -> None:
        """同步发送委托请求（Command Bus）."""
        ...

    def resolve_response(self, request_id: str) -> TaskResponse:
        """解析委托响应（同步直达或落盘读取）."""
        ...

    def publish_event(self, event: BusEvent) -> None:
        """发布事件（Event Bus 异步广播）."""
        ...

    def subscribe(self, event_prefix: str, handler: Callable[[BusEvent], None]) -> str:
        """订阅事件前缀，返回订阅句柄."""
        ...

    def ack(self, request_id: str | None = None, subscription_id: str | None = None) -> bool:
        """确认送达（委托或订阅）."""
        ...


class InMemoryTransport:
    """内存实现（测试替身，零外部依赖，蓝图 §9.2④）."""

    def __init__(self) -> None:
        self._requests: dict[str, TaskRequest] = {}
        self._responses: dict[str, TaskResponse] = {}
        self._events: list[BusEvent] = []
        self._subscriptions: dict[str, tuple[str, Callable[[BusEvent], None]]] = {}
        self._acks: set[str] = set()
        self._next_sub = 0

    def send_request(self, request: TaskRequest) -> None:
        request.validate()
        self._requests[request.request_id] = request

    def resolve_response(self, request_id: str) -> TaskResponse:
        if request_id not in self._responses:
            raise KeyError(f"response 不存在：{request_id}")
        return self._responses[request_id]

    def set_response(self, response: TaskResponse) -> None:
        """测试替身写入响应（生产路径由目标 Agent 写入）."""
        self._responses[response.request_id] = response

    def publish_event(self, event: BusEvent) -> None:
        event.validate()
        self._events.append(event)
        for _prefix, handler in self._subscriptions.values():
            handler(event)

    def subscribe(self, event_prefix: str, handler: Callable[[BusEvent], None]) -> str:
        self._next_sub += 1
        sub_id = f"sub-{self._next_sub}"
        self._subscriptions[sub_id] = (event_prefix, handler)
        return sub_id

    def ack(self, request_id: str | None = None, subscription_id: str | None = None) -> bool:
        if request_id is not None:
            self._acks.add(request_id)
            return request_id in self._requests
        if subscription_id is not None:
            return subscription_id in self._subscriptions
        return False

    def events_of(self, prefix: str) -> list[BusEvent]:
        """测试辅助：按前缀取事件."""
        return [e for e in self._events if e.event_type.split(".", 1)[0] == prefix]


class FileTransport:
    """落盘实现：<run_dir>/bus/ 工件化（蓝图 §8.4④，对齐 run_dir 工件化先例）."""

    def __init__(self, run_dir: str | Path) -> None:
        self._run_dir = Path(run_dir) / "bus"
        self._run_dir.mkdir(parents=True, exist_ok=True)
        self._subscriptions: dict[str, tuple[str, Callable[[BusEvent], None]]] = {}
        self._next_sub = 0

    def send_request(self, request: TaskRequest) -> None:
        request.validate()
        path = self._run_dir / f"request-{request.request_id}.json"
        path.write_text(
            __import__("json").dumps(
                {
                    "request_id": request.request_id,
                    "from_agent": request.from_agent,
                    "to_agent": request.to_agent,
                    "task_type": request.task_type,
                    "payload_ref": request.payload_ref,
                    "budget_ref": request.budget_ref,
                    "scope_ref": request.scope_ref,
                    "depth": request.depth,
                    "deadline_ts": request.deadline_ts,
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

    def resolve_response(self, request_id: str) -> TaskResponse:
        import json

        path = self._run_dir / f"response-{request_id}.json"
        if not path.exists():
            raise KeyError(f"response 不存在：{request_id}")
        data = json.loads(path.read_text(encoding="utf-8"))
        return TaskResponse(
            request_id=data["request_id"],
            status=data["status"],
            result_ref=data.get("result_ref", ""),
            consumed_budget=float(data.get("consumed_budget", 0.0)),
            gate_receipts=tuple(data.get("gate_receipts", [])),
            error_class=data.get("error_class", ""),
        )

    def publish_event(self, event: BusEvent) -> None:
        event.validate()
        import json

        path = self._run_dir / f"event-{event.event_id}.json"
        path.write_text(
            json.dumps(
                {
                    "event_id": event.event_id,
                    "event_type": event.event_type,
                    "source_agent": event.source_agent,
                    "payload_ref": event.payload_ref,
                    "timestamp": event.timestamp,
                    "ttl": event.ttl,
                    "correlation_id": event.correlation_id,
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

    def subscribe(self, event_prefix: str, handler: Callable[[BusEvent], None]) -> str:
        self._next_sub += 1
        sub_id = f"sub-{self._next_sub}"
        self._subscriptions[sub_id] = (event_prefix, handler)
        return sub_id

    def ack(self, request_id: str | None = None, subscription_id: str | None = None) -> bool:
        if request_id is not None:
            return (self._run_dir / f"request-{request_id}.json").exists()
        if subscription_id is not None:
            return subscription_id in self._subscriptions
        return False
