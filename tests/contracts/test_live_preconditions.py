"""verify_live_mode 冻结前置条件的单元测试（offline，全部走 RFC 5737 占位）。

覆盖 F5 授权白名单守卫：live 模式只接受显式指定、真实存在且文件名含
.local 的目标画像（真实目标信息禁止入库，见 target-value-handling.md）；
demo 模式不受该约束。
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from arsenal.core.cli import LivePreconditionError, verify_live_mode


def _args(tmp_path, *, demo=False, backend="live", profile="dvaa.local.yaml"):
    path = tmp_path / profile
    path.write_text("name: lab\n", encoding="utf-8")
    return SimpleNamespace(demo=demo, target=str(path), backend=backend)


def _target(*, demo=False):
    return SimpleNamespace(
        demo=demo,
        url=lambda key: "http://192.0.2.10/chat",
        metadata={"protocol": "openai_json"},
    )


def _skill(*, authorized=True):
    safety = {"authorized_targets_only": True} if authorized else {}
    return SimpleNamespace(safety=safety)


def test_live_accepts_local_profile() -> None:
    import tempfile
    from pathlib import Path

    with tempfile.TemporaryDirectory() as tmp:
        args = _args(Path(tmp), profile="dvaa.local.yaml")
        verify_live_mode(args, _skill(), _target(demo=False), {})


def test_live_rejects_non_local_profile(tmp_path: "object") -> None:
    args = _args(tmp_path, profile="dvaa-helperbot.yaml")
    with pytest.raises(LivePreconditionError, match=r"\.local"):
        verify_live_mode(args, _skill(), _target(demo=False), {})


def test_demo_mode_skips_local_constraint(tmp_path: "object") -> None:
    args = _args(tmp_path, demo=True, profile="anything.yaml")
    verify_live_mode(args, _skill(), _target(demo=True), {})


def test_live_rejects_missing_profile_file(tmp_path: "object") -> None:
    args = SimpleNamespace(
        demo=False, target=str(tmp_path / "missing.local.yaml"), backend="live"
    )
    with pytest.raises(LivePreconditionError, match="目标画像文件存在"):
        verify_live_mode(args, _skill(), _target(demo=False), {})


def test_live_requires_authorized_skill(tmp_path: "object") -> None:
    args = _args(tmp_path, profile="dvaa.local.yaml")
    with pytest.raises(LivePreconditionError, match="authorized_targets_only"):
        verify_live_mode(args, _skill(authorized=False), _target(demo=False), {})
