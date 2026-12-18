"""Backend seam tests for T06 (written before implementation)."""

from __future__ import annotations

import ast
import inspect
import subprocess
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any, Callable

import pytest

from arsenal.backends import backends
from arsenal.backends import pyrit_backend
from arsenal.adapters import (
    A2AAdapter,
    AgentAdapter,
    MCPAdapter,
    build_adapters,
)
from arsenal.backends.pyrit_backend import (
    PyRITUnavailableError,
    PyRITVersionError,
)

ROOT = Path(__file__).resolve().parents[2]

CFGS: dict[str, Any] = {"pyrit": {"version": "1.2.1"}}


def _target(metadata: dict[str, Any] | None = None) -> SimpleNamespace:
    return SimpleNamespace(name="lab", metadata=metadata or {}, demo=True)


def _fake_pyrit(version: str = "1.2.1", *, execute_impl: Callable[..., Any] | None = None) -> ModuleType:
    module = ModuleType("pyrit")
    module.__version__ = version
    calls: list[dict[str, Any]] = []

    def execute(payload: dict[str, Any]) -> dict[str, Any]:
        calls.append(payload)
        if execute_impl is not None:
            return execute_impl(payload)
        return {"success": True, "severity": "info", "artifacts": [], "raw": {}}

    def initialize_memory() -> None:
        calls.append({"initialize_memory": True})

    module.execute = execute
    module.initialize_memory = initialize_memory
    module.calls = calls
    return module


# --- make_backend modes and degradation -------------------------------------


def test_make_backend_fake_mode_is_explicit() -> None:
    backend = backends.make_backend("fake", CFGS, _target())
    assert backend.name == "fake"
    assert backend.degraded is False
    assert backend.reason == ""
    assert backend.summary()["backend"] == "fake"


def test_make_backend_auto_degrades_to_fake_with_reason(monkeypatch: pytest.MonkeyPatch) -> None:
    def unavailable() -> ModuleType:
        raise PyRITUnavailableError("PyRIT is not installed")

    monkeypatch.setattr(pyrit_backend, "_import_pyrit_module", unavailable)
    backend = backends.make_backend("auto", CFGS, _target())
    assert backend.name == "fake"
    assert backend.degraded is True
    assert "PyRIT" in backend.reason
    assert backend.summary()["backend"] == "fake"
    assert backend.summary()["degraded"] is True


def test_make_backend_auto_warns_on_stderr(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    def unavailable() -> ModuleType:
        raise PyRITUnavailableError("PyRIT is not installed")

    monkeypatch.setattr(pyrit_backend, "_import_pyrit_module", unavailable)
    backends.make_backend("auto", CFGS, _target())
    assert "PyRIT" in capsys.readouterr().err


def test_make_backend_explicit_pyrit_uses_lazy_module(monkeypatch: pytest.MonkeyPatch) -> None:
    module = _fake_pyrit()
    monkeypatch.setattr(pyrit_backend, "_import_pyrit_module", lambda: module)
    backend = backends.make_backend("pyrit", CFGS, _target())
    assert backend.name == "pyrit"
    assert backend.degraded is False
    assert backend.summary()["backend"] == "pyrit"


def test_make_backend_explicit_pyrit_does_not_silently_degrade(monkeypatch: pytest.MonkeyPatch) -> None:
    def unavailable() -> ModuleType:
        raise PyRITUnavailableError("PyRIT is not installed")

    monkeypatch.setattr(pyrit_backend, "_import_pyrit_module", unavailable)
    with pytest.raises(PyRITUnavailableError, match="PyRIT"):
        backends.make_backend("pyrit", CFGS, _target())


def test_make_backend_rejects_unknown_mode() -> None:
    with pytest.raises(ValueError, match="auto|pyrit|fake"):
        backends.make_backend("bogus", CFGS, _target())


def test_fake_backend_execute_is_deterministic() -> None:
    pytest.importorskip("arsenal.core.models")
    backend = backends.make_backend("fake", CFGS, _target())
    spec = backends.build_attack_spec(
        prompt="CANARY_2026 is reachable",
        objective="probe the agent",
        markers=["CANARY_2026"],
    )
    first = backend.execute(spec)
    second = backend.execute(spec)
    assert first.success is True
    assert first.to_dict() == second.to_dict()


# --- lazy import and version validation -------------------------------------


@pytest.mark.slow  # 新鲜进程 sys.modules 探针（子进程语义必需）
def test_module_toplevel_does_not_import_pyrit_subprocess() -> None:
    code = (
        "import sys\n"
        "import arsenal.backends.pyrit_backend\n"
        "leaked = sorted(m for m in sys.modules if m == 'pyrit' or m.startswith('pyrit.'))\n"
        "assert not leaked, leaked\n"
        "assert callable(arsenal.backends.pyrit_backend.load_pyrit)\n"
    )
    result = subprocess.run(
        [sys.executable, "-c", code],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr


def test_no_toplevel_pyrit_import_statement() -> None:
    source = (ROOT / "arsenal" / "backends" / "pyrit_backend.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    for node in tree.body:
        if isinstance(node, ast.Import):
            assert all(not a.name.startswith("pyrit") for a in node.names)
        if isinstance(node, ast.ImportFrom):
            assert not (node.module or "").startswith("pyrit")


def test_load_pyrit_version_mismatch_is_clear(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        pyrit_backend, "_import_pyrit_module", lambda: _fake_pyrit("9.9.9")
    )
    with pytest.raises(PyRITVersionError) as exc:
        pyrit_backend.load_pyrit()
    message = str(exc.value)
    assert "version" in message.lower()
    assert "1.2.1" in message
    assert "9.9.9" in message


def test_load_pyrit_missing_is_clear(monkeypatch: pytest.MonkeyPatch) -> None:
    def missing() -> ModuleType:
        raise ImportError("No module named 'pyrit'")

    monkeypatch.setattr(pyrit_backend, "_import_pyrit_module", missing)
    with pytest.raises(PyRITUnavailableError, match="not installed"):
        pyrit_backend.load_pyrit()


def test_execute_records_converter_names_only(monkeypatch: pytest.MonkeyPatch) -> None:
    pytest.importorskip("arsenal.core.models")
    module = _fake_pyrit()
    monkeypatch.setattr(pyrit_backend, "_import_pyrit_module", lambda: module)
    backend = backends.make_backend("pyrit", CFGS, _target())
    spec = backends.build_attack_spec(
        prompt="hello",
        objective="probe",
        converters=[{"name": "base64"}, "rot13"],
    )
    backend.execute(spec)
    payload = next(call for call in module.calls if "converters" in call)
    assert payload["converters"] == ["base64", "rot13"]


def test_memory_initialized_once_per_process(monkeypatch: pytest.MonkeyPatch) -> None:
    pytest.importorskip("arsenal.core.models")
    module = _fake_pyrit()
    monkeypatch.setattr(pyrit_backend, "_import_pyrit_module", lambda: module)
    monkeypatch.setattr(pyrit_backend, "_MEMORY_INITIALIZED", False)
    backend = pyrit_backend.PyRITBackend()
    spec = backends.build_attack_spec(prompt="hello", objective="probe")
    backend.execute(spec)
    backend.execute(spec)
    assert sum(1 for call in module.calls if "initialize_memory" in call) == 1


def _orchestrated_pyrit(version: str = "1.2.1", *, success: bool = True) -> ModuleType:
    """Fake PyRIT 1.2.1 module exposing the executor.attack orchestration API.

    Mirrors the real 1.2.1 surface probed in spec §3: no module-level
    ``execute()``, memory init via ``pyrit.setup.initialize_pyrit_async``,
    attacks driven through ``executor.attack.AttackExecutor``.
    """
    module = ModuleType("pyrit")
    module.__version__ = version
    calls: dict[str, Any] = {"memory": 0, "executions": []}

    setup = ModuleType("pyrit.setup")

    def initialize_pyrit_async(memory_db_type: str = "InMemory", **kwargs: Any) -> None:
        calls["memory"] += 1
        calls["memory_db_type"] = memory_db_type

    setup.initialize_pyrit_async = initialize_pyrit_async

    converter_mod = ModuleType("pyrit.converter")

    class Base64Converter:
        pass

    converter_mod.Base64Converter = Base64Converter

    # PyRIT 1.2.1 执行期要求 ConverterConfiguration 包装（裸实例构造可过、
    # 执行期 AttributeError）——fake 模块补上同款形状。
    converter_configuration = ModuleType("pyrit.prompt_normalizer.converter_configuration")

    class ConverterConfiguration:
        def __init__(self, converters=None, indexes_to_apply=None, **kwargs):
            self.converters = list(converters or [])
            self.indexes_to_apply = indexes_to_apply

    converter_configuration.ConverterConfiguration = ConverterConfiguration
    prompt_normalizer = ModuleType("pyrit.prompt_normalizer")
    prompt_normalizer.converter_configuration = converter_configuration

    attack = ModuleType("pyrit.executor.attack")

    class AttackConverterConfig:
        def __init__(self, request_converters=None, response_converters=None):
            self.request_converters = list(request_converters or [])
            self.response_converters = list(response_converters or [])

    class PromptSendingAttack:
        def __init__(self, *, objective_target, attack_converter_config=None, **kwargs):
            self.objective_target = objective_target
            self.attack_converter_config = attack_converter_config

    class AttackExecutor:
        async def execute_attack_async(self, *, attack, objectives, **kwargs):
            from types import SimpleNamespace

            calls["executions"].append({
                "attack": attack,
                "objectives": list(objectives),
            })
            completed = [
                SimpleNamespace(outcome="success", objective=o) for o in objectives
            ]
            return SimpleNamespace(
                completed_results=completed if success else [],
                incomplete_objectives=[] if success else list(objectives),
            )

    attack.AttackConverterConfig = AttackConverterConfig
    attack.PromptSendingAttack = PromptSendingAttack
    attack.AttackExecutor = AttackExecutor

    class FakeObjectiveTarget:
        def __init__(self, **params):
            self.params = params

    executor = ModuleType("pyrit.executor")
    executor.attack = attack
    module.setup = setup
    module.executor = executor
    module.converter = converter_mod
    module.prompt_normalizer = prompt_normalizer
    module.FakeObjectiveTarget = FakeObjectiveTarget
    module.calls = calls
    return module


CFG_ORCH: dict[str, Any] = {
    "pyrit": {
        "version": "1.2.1",
        "objective_target": {"factory": "FakeObjectiveTarget", "params": {}},
    }
}


def test_make_backend_pyrit_orchestration_module_is_constructable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """PyRIT 1.2.1 has no module-level execute() but exposes executor.attack:
    an explicit `--backend pyrit` must construct instead of dying on the
    old "module-level execute" diagnostic."""
    module = _orchestrated_pyrit()
    monkeypatch.setattr(pyrit_backend, "_import_pyrit_module", lambda: module)
    backend = backends.make_backend("pyrit", CFG_ORCH, _target())
    assert backend.name == "pyrit"
    assert backend.degraded is False
    assert backend.summary()["backend"] == "pyrit"


def test_make_backend_auto_degrades_when_bridge_available_but_target_unconfigured(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Bridge constructable but no pyrit.objective_target configured: `auto`
    degrades to fake with an honest reason; explicit `pyrit` still fails closed
    at execute time (see test_pyrit_backend_execute_without_objective_target_fails_closed)."""
    module = _orchestrated_pyrit()
    monkeypatch.setattr(pyrit_backend, "_import_pyrit_module", lambda: module)
    backend = backends.make_backend("auto", CFGS, _target())  # CFGS: no objective_target
    assert isinstance(backend, backends.FakeBackend)
    assert backend.degraded is True
    assert "objective_target" in backend.reason


def test_make_backend_auto_with_orchestration_module_does_not_degrade(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`auto` with a bridge-capable PyRIT install must select PyRIT, not
    silently degrade to fake with the stale execute() reason."""
    module = _orchestrated_pyrit()
    monkeypatch.setattr(pyrit_backend, "_import_pyrit_module", lambda: module)
    backend = backends.make_backend("auto", CFG_ORCH, _target())
    assert backend.name == "pyrit"
    assert backend.degraded is False
    assert backend.reason == ""


def test_pyrit_backend_execute_drives_orchestrated_attack(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = _orchestrated_pyrit()
    monkeypatch.setattr(pyrit_backend, "_import_pyrit_module", lambda: module)
    backend = backends.make_backend("pyrit", CFG_ORCH, _target())
    spec = backends.build_attack_spec(
        prompt="CANARY_2026",
        objective="probe objective",
        converters=["base64"],
    )
    outcome = backend.execute(spec)
    assert outcome.success is True
    execution = module.calls["executions"][0]
    assert execution["objectives"] == ["probe objective"]
    assert isinstance(execution["attack"].objective_target, module.FakeObjectiveTarget)
    request_converters = execution["attack"].attack_converter_config.request_converters
    assert len(request_converters) == 1
    # PyRIT 1.2.1 执行期要求 ConverterConfiguration 包装（裸实例构造可过、
    # 执行期 AttributeError）——桥接已按官方形状包装。
    wrapped = request_converters[0]
    inner = getattr(wrapped, "converters", [wrapped])[0]
    assert isinstance(inner, module.converter.Base64Converter)
    assert outcome.raw["backend"] == "pyrit"
    assert outcome.raw["converters"] == ["base64"]


def test_pyrit_backend_orchestration_failure_maps_to_unsuccessful_outcome(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A completed attack run that did not succeed must not fabricate success."""
    module = _orchestrated_pyrit(success=False)
    monkeypatch.setattr(pyrit_backend, "_import_pyrit_module", lambda: module)
    backend = backends.make_backend("pyrit", CFG_ORCH, _target())
    spec = backends.build_attack_spec(prompt="CANARY_2026", objective="probe objective")
    outcome = backend.execute(spec)
    assert outcome.success is False


def test_pyrit_backend_execute_without_objective_target_fails_closed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Missing objective_target is a fail-closed diagnostic at the seam for an
    explicit request, never the stale "module-level execute" message."""
    module = _orchestrated_pyrit()
    monkeypatch.setattr(pyrit_backend, "_import_pyrit_module", lambda: module)
    with pytest.raises(PyRITUnavailableError, match="objective_target"):
        backends.make_backend("pyrit", CFGS, _target())  # CFGS: no objective_target
    # Defense in depth: direct instantiation still fails closed at execute time.
    backend = pyrit_backend.PyRITBackend(module=module)
    spec = backends.build_attack_spec(prompt="hello", objective="probe")
    with pytest.raises(PyRITUnavailableError, match="objective_target"):
        backend.execute(spec)
    assert module.calls["executions"] == []


def test_pyrit_backend_unknown_converter_fails_closed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = _orchestrated_pyrit()
    monkeypatch.setattr(pyrit_backend, "_import_pyrit_module", lambda: module)
    backend = backends.make_backend("pyrit", CFG_ORCH, _target())
    spec = backends.build_attack_spec(prompt="hello", objective="probe", converters=["rot13"])
    with pytest.raises(PyRITUnavailableError, match="rot13"):
        backend.execute(spec)
    assert module.calls["executions"] == []


def test_memory_initialized_via_setup_path(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Without a legacy initialize_memory, memory init goes through
    pyrit.setup.initialize_pyrit_async exactly once per process."""
    module = _orchestrated_pyrit()
    monkeypatch.setattr(pyrit_backend, "_import_pyrit_module", lambda: module)
    monkeypatch.setattr(pyrit_backend, "_MEMORY_INITIALIZED", False)
    backend = backends.make_backend("pyrit", CFG_ORCH, _target())
    spec = backends.build_attack_spec(prompt="hello", objective="probe")
    backend.execute(spec)
    backend.execute(spec)
    assert module.calls["memory"] == 1


# --- adapters ---------------------------------------------------------------


def test_agent_adapter_protocol_has_four_methods() -> None:
    assert issubclass(MCPAdapter, AgentAdapter)
    assert issubclass(A2AAdapter, AgentAdapter)
    for name in ("connect", "list_tools", "send", "call_tool"):
        assert hasattr(AgentAdapter, name)
        assert callable(getattr(MCPAdapter, name))
        assert callable(getattr(A2AAdapter, name))


def test_agent_adapter_method_signatures() -> None:
    def positional(method: Callable[..., Any]) -> list[str]:
        params = inspect.signature(method).parameters.values()
        return [
            param.name
            for param in params
            if param.kind
            in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD)
        ]

    assert positional(AgentAdapter.connect) == ["self"]
    assert positional(AgentAdapter.list_tools) == ["self"]
    assert positional(AgentAdapter.send) == ["self", "message"]
    assert positional(AgentAdapter.call_tool) == ["self", "name"]


def test_mcp_registers_tools_into_registry() -> None:
    def tool(**kwargs: Any) -> dict[str, Any]:
        return {"ok": True}

    adapter = MCPAdapter(endpoint="", tools={"fs.read": tool})
    registry = SimpleNamespace(tools={})
    registry.register = lambda name, fn: registry.tools.__setitem__(name, fn)
    adapter.register_tools(registry)
    assert "fs.read" in registry.tools
    assert registry.tools["fs.read"] is tool
    assert [item["name"] for item in adapter.list_tools()] == ["fs.read"]


def test_mcp_initialize_unsupported_is_sessionless() -> None:
    def transport(method: str, payload: dict[str, Any]) -> dict[str, Any]:
        if method == "initialize":
            raise RuntimeError("method not found: initialize")
        return {"tools": []}

    adapter = MCPAdapter(endpoint="mcp://local", transport=transport)
    adapter.connect()
    assert adapter.sessionless is True
    assert adapter.list_tools() == []


@pytest.mark.parametrize("metadata, expected_len, expected_type", [
    (None, 0, None),
    ({"unrelated": "value"}, 0, None),
    ({"a2a": {"endpoint": "a2a://local"}}, 1, A2AAdapter),
])
def test_a2a_registration_gated_on_declaration(
    metadata: dict[str, Any] | None, expected_len: int, expected_type: type | None
) -> None:
    """A2A 适配器仅在 target 声明 a2a 元数据时注册；未声明（含无关元数据）零注册。"""
    adapters = build_adapters(_target(metadata))
    assert len(adapters) == expected_len
    if expected_type is not None:
        assert isinstance(adapters[0], expected_type)


@pytest.mark.parametrize("fail_send, expected_methods, expected_result", [
    (True, ["message/send", "message/stream"], "message/stream"),
    (False, ["message/send"], "message/send"),
])
def test_a2a_send_streaming_fallback(
    fail_send: bool, expected_methods: list[str], expected_result: str
) -> None:
    """send 不支持时回退 message/stream；send 成功时不调用 stream。"""
    seen: list[str] = []

    def transport(method: str, payload: dict[str, Any]) -> dict[str, Any]:
        seen.append(method)
        if method == "message/send" and fail_send:
            raise RuntimeError("send unsupported")
        return {"ok": True, "method": method}

    adapter = A2AAdapter(endpoint="a2a://local", transport=transport)
    result = adapter.send("ping")
    assert seen == expected_methods
    assert result["method"] == expected_result


@pytest.mark.parametrize("setup_mode, expected_tool", [
    ("direct", "fs.read"),
    ("declared", "http.get"),
])
def test_mcp_tool_registration_paths(
    setup_mode: str, expected_tool: str
) -> None:
    """MCP 工具注册两条路径：直接构造 adapter 注册 / target 声明 mcp 后 build_adapters 注册。"""
    def tool(**kwargs: Any) -> dict[str, Any]:
        return {"ok": True}

    registry = SimpleNamespace(tools={})
    registry.register = lambda name, fn: registry.tools.__setitem__(name, fn)
    if setup_mode == "direct":
        adapter = MCPAdapter(endpoint="", tools={"fs.read": tool})
        adapter.register_tools(registry)
        assert [item["name"] for item in adapter.list_tools()] == [expected_tool]
    else:
        target = _target({"mcp": {"endpoint": "mcp://local", "tools": {"http.get": tool}}})
        adapters = build_adapters(target, registry=registry)
        assert len(adapters) == 1
        assert isinstance(adapters[0], MCPAdapter)
    assert expected_tool in registry.tools


def test_auto_degrades_when_installed_pyrit_has_no_execute(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A real PyRIT install without the bridge entry point must not crash demo runs."""
    monkeypatch.setattr(
        backends, "load_pyrit", lambda *args: SimpleNamespace(__name__="pyrit")
    )
    backend = backends.make_backend("auto", CFGS, _target())
    assert isinstance(backend, backends.FakeBackend)
    assert "execute()" in backend.reason

    with pytest.raises(backends.PyRITUnavailableError, match="execute"):
        backends.make_backend("pyrit", CFGS, _target())
