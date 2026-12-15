"""Agent Bus 通信总线（L2 层）.

导出面：事件契约（events）/ 委托契约（delegate）/ 共享状态契约（shared）；
transport（ST-4）、router（ST-4）、gates（ST-5）交付后并入导出面。
import 方向：L1→L2、L3→L2（单向）；本层禁止反向 import agents/orchestrator。
"""

from arsenal.bus.delegate import TaskRequest, TaskResponse
from arsenal.bus.events import BUS_EVENT_TYPES, BusEvent
from arsenal.bus.gates import GatesRunner, delegate_gates
from arsenal.bus.router import BusRouter
from arsenal.bus.shared import ContractError, SharedBoard, SharedEntry
from arsenal.bus.transport import FileTransport, InMemoryTransport, MessageTransport

__all__ = [
    "BUS_EVENT_TYPES",
    "BusEvent",
    "BusRouter",
    "ContractError",
    "FileTransport",
    "GatesRunner",
    "InMemoryTransport",
    "MessageTransport",
    "SharedBoard",
    "SharedEntry",
    "TaskRequest",
    "TaskResponse",
    "delegate_gates",
]
