"""仓库级测试隔离基线（2026-12-13 UNIT-TESTS flaky 修复，ST-3）。

背景：全量 pytest 的顺序污染（每次命中不同用例）根因是测试间共享进程状态：
- 各测试模块导入期修改 sys.path（e2e 的 sys.path.insert 在收集阶段生效）；
- arsenal.backends.pyrit_backend._MEMORY_INITIALIZED 全局单次闩锁跨用例共享；
- 各测试文件的 fake HTTP server 管理不一：部分 fixture 正确关闭，部分
  永不 shutdown——daemon 线程累积，高负载/乱序下翻转时序竞态
  （2026-12-13 乱序种子 222 在 test_weapon_executor 暴露同类问题）。

本 conftest 提供三层隔离：
1. 会话级：tests/gates 常驻 sys.path——承接 e2e 的 dotted factory 字符串
   import 契约（"test_pyrit_bridge_e2e.EchoTarget"），替代各模块导入期副作用；
2. 每用例：autouse fixture 快照/恢复 sys.path 与环境变量；
3. 每用例：teardown 重置 pyrit memory 闩锁；关闭本用例期间创建的全部
   ThreadingHTTPServer 实例（全局追踪，覆盖所有测试文件）。
"""

from __future__ import annotations

import http.server
import os
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any

import pytest

# 会话级声明（conftest 导入先于任何测试模块收集，故此处插入即全局生效）。
# tests/gates 按门禁族拆分为 7 子目录（commit/structure/spec/architecture/
# pyrit/governance/retirement，2026-12-14 ST-5）：全部常驻 sys.path——承接
# e2e 的 dotted factory 字符串 import 契约（"test_pyrit_bridge_e2e.EchoTarget"），
# 替代各模块导入期副作用。
_GATES_DIR = Path(__file__).resolve().parent / "gates"
for _sub in ("commit", "structure", "spec", "architecture", "pyrit", "governance", "retirement"):
    _path = str(_GATES_DIR / _sub)
    if _path not in sys.path:
        sys.path.insert(0, _path)

# 全局 server 追踪：包装 ThreadingHTTPServer.__init__，记录每个实例，
# teardown 统一关闭——消除"部分 fixture 忘关 server"的线程累积。
_CREATED_SERVERS: list[http.server.ThreadingHTTPServer] = []
_orig_server_init = http.server.ThreadingHTTPServer.__init__


def _tracking_server_init(self: Any, *args: Any, **kwargs: Any) -> None:
    _orig_server_init(self, *args, **kwargs)
    _CREATED_SERVERS.append(self)


http.server.ThreadingHTTPServer.__init__ = _tracking_server_init  # type: ignore[method-assign]


def _reset_pyrit_memory_latch() -> None:
    """重置 pyrit memory 单次初始化闩锁（跨用例共享状态消除）。"""
    try:
        from arsenal.backends import pyrit_backend
    except Exception:  # arsenal 不可导入时无可重置对象
        return
    pyrit_backend._MEMORY_INITIALIZED = False


def _stop_leftover_live_servers() -> None:
    """关闭遗留 fake server（时序竞态放大器消除）。

    关闭测试运行期间创建的全部 ThreadingHTTPServer（与各文件自带 fixture
    的 shutdown 双保险并存，重复 shutdown 已做异常包裹）。
    """
    while _CREATED_SERVERS:
        server = _CREATED_SERVERS.pop()
        try:
            server.shutdown()
        except Exception:
            pass
        try:
            server.server_close()
        except Exception:
            pass


@pytest.fixture(scope="session", autouse=True)
def _ensure_temp_root_exists():
    """会话级防御：确保 pytest tmpdir 插件使用的临时根目录存在（2026-12-17 必治 CHG-1）。

    背景：2026-12-16 全量回归 3 次 628×ERROR at setup，根因确立为 pytest 内建
    环境变量 PYTEST_DEBUG_TEMPROOT（_pytest/tmpdir.py:155）指向的目录未预先
    存在 → tmp_path fixture 全体 setup 失败。测量命令设置该变量而未建目录即
    触发。本 fixture 在会话启动时确保该目录（或未设置时的系统 temp）存在，
    属纯增量防御，不改变任何测试语义；目录不可建时不吞没，交由 pytest 报错。
    """
    try:
        from_env = os.environ.get("PYTEST_DEBUG_TEMPROOT", "").strip()
        target = Path(from_env) if from_env else Path(tempfile.gettempdir())
        target.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass
    yield


@pytest.fixture(autouse=True)
def _isolate_process_state():
    """每用例隔离基线：sys.path / 环境变量快照恢复 + 全局状态重置。"""
    path_snapshot = list(sys.path)
    env_snapshot = dict(os.environ)
    # 并行测试隔离：将 evidence_dir 指向临时目录，消除共享 evidence/ 目录
    # 的残留竞态（audit demo 等 CLI 写入 evidence/audit/ 的文件会在并发
    # 用例的 residual 快照中被检出为残留）。
    _evidence_tmp = Path(tempfile.mkdtemp(prefix="evidence-"))
    os.environ["RT_EVIDENCE_DIR"] = str(_evidence_tmp)
    yield
    if sys.path != path_snapshot:
        sys.path[:] = path_snapshot
    if os.environ != env_snapshot:
        os.environ.clear()
        os.environ.update(env_snapshot)
    _reset_pyrit_memory_latch()
    _stop_leftover_live_servers()
    shutil.rmtree(_evidence_tmp, ignore_errors=True)


@pytest.fixture
def use_agents() -> bool:
    """Agent 层隔离开关（蓝图 S-9 / C-9）：默认 False，现有确定性测试行为不变。"""
    return False
