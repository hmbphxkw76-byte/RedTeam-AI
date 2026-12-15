"""V-4/V-5 契约测试：TaskRequest 9 字段 / TaskResponse 6 字段逐字段校验.

对齐蓝图表 C-1：`python -m pytest tests/bus/test_delegate.py -q` 全 PASS。
"""

from __future__ import annotations

import pytest

from arsenal.bus.delegate import TaskRequest, TaskResponse


def _make_request(**overrides: object) -> TaskRequest:
    params: dict[str, object] = {
        "from_agent": "orchestrator",
        "to_agent": "recon-agent",
        "task_type": "recon.hosts",
        "payload_ref": "ref://hosts",
        "budget_ref": "ref://budget-1",
        "scope_ref": "ref://scope-1",
        "depth": 1,
        "deadline_ts": "2026-12-15T01:00:00Z",
    }
    params.update(overrides)
    return TaskRequest.create(**params)  # type: ignore[arg-type]


def test_task_request_field_count_nine() -> None:
    """TaskRequest 字段数 = 9（蓝图 §8.1）."""
    assert len(TaskRequest.__dataclass_fields__) == 9
    assert set(TaskRequest.__dataclass_fields__) == {
        "request_id",
        "from_agent",
        "to_agent",
        "task_type",
        "payload_ref",
        "budget_ref",
        "scope_ref",
        "depth",
        "deadline_ts",
    }


def test_task_request_create_auto_id() -> None:
    """create 工厂缺省生成 request_id（uuid4）."""
    req = _make_request()
    assert req.request_id
    req.validate()


def test_task_request_validate_rejects_missing_fields() -> None:
    """逐字段校验：空字段逐一拒绝."""
    with pytest.raises(ValueError):
        _make_request(from_agent="").validate()
    with pytest.raises(ValueError):
        _make_request(to_agent="").validate()
    with pytest.raises(ValueError):
        _make_request(task_type="").validate()
    with pytest.raises(ValueError):
        _make_request(payload_ref="").validate()
    with pytest.raises(ValueError):
        _make_request(budget_ref="").validate()
    with pytest.raises(ValueError):
        _make_request(scope_ref="").validate()
    with pytest.raises(ValueError):
        _make_request(deadline_ts="").validate()


def test_task_request_validate_rejects_depth_over_cap() -> None:
    """depth > 4（DEFAULT_DELEGATION_DEPTH_CAP）拒绝（蓝图 §8.1）."""
    with pytest.raises(ValueError):
        _make_request(depth=5).validate()


def test_task_request_validate_registry_membership() -> None:
    """注册表注入校验：from/to 不在注册表拒绝."""
    req = _make_request()
    with pytest.raises(ValueError):
        req.validate(registry={"orchestrator": None})
    req.validate(registry={"orchestrator": None, "recon-agent": None})


def test_task_response_field_count_six() -> None:
    """TaskResponse 字段数 = 6（蓝图 §8.1）."""
    assert len(TaskResponse.__dataclass_fields__) == 6
    assert set(TaskResponse.__dataclass_fields__) == {
        "request_id",
        "status",
        "result_ref",
        "consumed_budget",
        "gate_receipts",
        "error_class",
    }


def test_task_response_reject_requires_error_class() -> None:
    """rejected 响应必须携带 error_class（escalation 三分类之一）."""
    req = _make_request()
    resp = TaskResponse.reject(req, error_class="agent_unavailable")
    resp.validate()
    assert resp.status == "rejected"
    assert resp.error_class == "agent_unavailable"


def test_task_response_status_enum() -> None:
    """status 三态枚举校验."""
    resp = TaskResponse(request_id="r1", status="completed", result_ref="ref://out")
    resp.validate()
    bad = TaskResponse(request_id="r1", status="bogus")
    with pytest.raises(ValueError):
        bad.validate()
