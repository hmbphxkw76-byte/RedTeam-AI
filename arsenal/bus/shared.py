"""Agent Bus 共享状态契约（Shared State 黑板）.

SharedEntry frozen dataclass 6 字段，对齐蓝图 §8.3：
- 写方唯一：同 key 新写入的 written_by 必须与既有 entry 一致，否则 ContractError；
- content_hash 防篡改：复用 canonical_json 确定性哈希（EventLog 先例，S-4）；
- 键前缀读权限分级：inventory:*/evasion:* 公开读、budget:* 仅 orchestrator、
  defense:* 仅 report-agent（defense 域 Agent 唯一写）；
- 写频率阈值从 policy 读取（C-13 禁止硬编码）。
落盘 <run_dir>/shared/<key>.json；测试替身内存 dict（核心逻辑零 IO，存储注入）。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable

from arsenal.core.events import canonical_json


class ContractError(Exception):
    """共享状态契约违反（写方唯一 / 越权读写 / 脏写）."""


# 写方唯一：各键前缀的唯一写方 agent_id（蓝图 §8.3 键空间分级）
KEY_WRITE_OWNERS: dict[str, str] = {
    "inventory": "recon-agent",
    "evasion": "weapon-agent",
    "budget": "orchestrator",
    "defense": "defense-agent",
}

# 读权限分级：前缀 → 允许读的 role（None = 公开读）
KEY_READ_ROLES: dict[str, str | None] = {
    "inventory": None,
    "evasion": None,
    "budget": "orchestrator",
    "defense": "report-agent",
}

# 写频率阈值 policy 键名（C-13 数值权威外置）
WRITE_RATE_LIMIT_KEY = "shared_state_write_rate_limit_per_minute"
DEFAULT_WRITE_RATE_LIMIT = 60


@dataclass(frozen=True)
class SharedEntry:
    """黑板条目契约（6 字段，蓝图 §8.3）."""

    key: str
    value: Any
    written_by: str
    content_hash: str
    timestamp: str
    ttl: int = field(default=3600)

    def validate(self) -> None:
        """逐字段校验（蓝图 §8.3）."""
        if not self.key:
            raise ValueError("key 必填")
        if not self.written_by:
            raise ValueError("written_by 必填")
        if not self.content_hash:
            raise ValueError("content_hash 必填")
        if self.ttl < 0:
            raise ValueError("ttl 须非负")


def compute_content_hash(value: Any) -> str:
    """确定性哈希：复用 canonical_json（EventLog 先例，S-4）."""
    return canonical_json(value)


class SharedBoard:
    """黑板存储：写方唯一 + content_hash 校验 + 键前缀读权限分级.

    store 为注入存储（内存 dict 替身或落盘适配器），核心逻辑零 IO。
    """

    def __init__(
        self,
        store: dict[str, SharedEntry] | None = None,
        *,
        write_rate_limit: int | None = None,
        clock: Callable[[], str] | None = None,
    ) -> None:
        self._store: dict[str, SharedEntry] = store if store is not None else {}
        self._write_rate_limit = (
            write_rate_limit if write_rate_limit is not None else DEFAULT_WRITE_RATE_LIMIT
        )
        self._clock = clock or _default_clock
        self._write_stamps: list[float] = []

    def write(
        self,
        key: str,
        value: Any,
        written_by: str,
        *,
        timestamp: str = "",
        ttl: int = 3600,
    ) -> SharedEntry:
        """写入条目：写方唯一 + content_hash 校验 + 写频率阈值（policy 读取）."""
        prefix = key.split(":", 1)[0]
        owner = KEY_WRITE_OWNERS.get(prefix)
        if owner is not None and written_by != owner:
            raise ContractError(
                f"key {key} 唯一写方为 {owner}，{written_by} 越权写"
            )
        existing = self._store.get(key)
        if existing is not None:
            if existing.written_by != written_by:
                # 写方唯一违反 → ContractError（蓝图 §8.3）
                raise ContractError(
                    f"key {key} 已由 {existing.written_by} 写入，{written_by} 不得改写"
                )
            if existing.content_hash != compute_content_hash(existing.value):
                # 脏写检测：既有条目 content_hash 与 value 不匹配 → 篡改（防篡改）
                raise ContractError(f"key {key} content_hash 校验失败（脏写/篡改）")
        entry = SharedEntry(
            key=key,
            value=value,
            written_by=written_by,
            content_hash=compute_content_hash(value),
            timestamp=timestamp or self._clock(),
            ttl=ttl,
        )
        entry.validate()
        self._rate_limit_check()
        self._store[key] = entry
        return entry

    def read(self, key: str, reader: str = "") -> SharedEntry:
        """读取条目：键前缀读权限分级，越权读拒绝 + 抛 ContractError."""
        entry = self._store.get(key)
        if entry is None:
            raise KeyError(f"key 不存在：{key}")
        prefix = key.split(":", 1)[0]
        allowed = KEY_READ_ROLES.get(prefix)
        if allowed is not None and reader != allowed:
            # 越权读 → 拒绝（蓝图 §8.3；审计事件由调用方记录）
            raise ContractError(
                f"key {key} 仅 {allowed} 可读，{reader or '<anonymous>'} 越权读"
            )
        return entry

    def keys(self) -> tuple[str, ...]:
        return tuple(sorted(self._store))

    def _rate_limit_check(self) -> None:
        """写频率阈值：滑动 60s 窗口（阈值从 policy 读取，C-13）."""
        import time

        now = time.monotonic()
        self._write_stamps = [t for t in self._write_stamps if now - t < 60.0]
        if len(self._write_stamps) >= self._write_rate_limit:
            raise ContractError(
                f"写频率超阈值 {self._write_rate_limit}/min（policy 读取）"
            )
        self._write_stamps.append(now)


def _default_clock() -> str:
    import time

    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
