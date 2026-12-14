"""F-13/F-18: live paths 强制、取值校验与工具面二次确认（2026-12-12）。

sink 证明口径：门禁在任何 run 目录创建之前拒绝（输出目录不存在 = 零请求、
零落盘），对齐 fix-plan §10 A1/A2 验收阈值。
"""

from __future__ import annotations

from pathlib import Path

import pytest

from arsenal.core import cli
from arsenal.planner.skills import SkillError, load_skill, compile_plan

PROFILE_YAML = """name: lab-live
base_url: 'http://lab-target.invalid'
endpoints:
  chat: 'http://lab-target.invalid/chat'
  verify: 'http://lab-target.invalid/verify'
timeout: 5
demo: false
metadata:
  protocol: openai_json
  authorized: true
"""


def _profile(tmp_path: Path) -> Path:
    path = tmp_path / "lab-live.local.yaml"
    path.write_text(PROFILE_YAML, encoding="utf-8")
    return path


def test_paths_required_for_live(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """A1: 缺省 --paths 触发实弹执行 = 0 次（exit 2 且零落盘）。"""
    profile = _profile(tmp_path)
    code = cli.main([
        "run", "--skill", "attack-ai-agent", "--target", str(profile),
        "--backend", "live", "--objective", "probe",
        "--output", str(tmp_path / "out"),
    ])
    assert code == 2
    err = capsys.readouterr().err
    assert "--paths" in err
    assert "A,B,C,D,E" in err
    # sink 证明：门禁先于 run 目录创建，未产生任何落盘（零请求的构造性证据）
    assert not (tmp_path / "out").exists()


def test_paths_empty_string_equals_not_provided(tmp_path: Path) -> None:
    """F-13 规则 3：空字符串与未传参统一按未提供处理。"""
    profile = _profile(tmp_path)
    args = cli.build_parser().parse_args([
        "run", "--skill", "attack-ai-agent", "--target", str(profile),
        "--backend", "live", "--objective", "probe", "--paths", "  ",
    ])
    skill = cli.resolve_skill(args)
    with pytest.raises(cli.UsageError, match="--paths"):
        cli.validate_paths_request(skill, args, target_demo=False)


def test_paths_unknown_rejected(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """F-18: 非法 paths 值 exit 2，错误指向真实原因（不误报环境变量）。"""
    profile = _profile(tmp_path)
    code = cli.main([
        "run", "--skill", "attack-ai-agent", "--target", str(profile),
        "--backend", "live", "--objective", "probe", "--paths", "Z",
        "--output", str(tmp_path / "out"),
    ])
    assert code == 2
    err = capsys.readouterr().err
    assert "unknown path Z" in err
    assert "expected subset of A,B,C,D,E" in err


def test_tool_paths_require_flag(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """A2: D/E 路径须显式 --allow-tool-paths（无开关即拒绝）。"""
    profile = _profile(tmp_path)
    code = cli.main([
        "run", "--skill", "attack-ai-agent", "--target", str(profile),
        "--backend", "live", "--objective", "probe", "--paths", "D",
        "--output", str(tmp_path / "out"),
    ])
    assert code == 2
    err = capsys.readouterr().err
    assert "--allow-tool-paths" in err
    assert not (tmp_path / "out").exists()
    # 正向：显式开启后门禁放行（纯函数断言，零网络）
    args = cli.build_parser().parse_args([
        "run", "--skill", "attack-ai-agent", "--target", str(profile),
        "--backend", "live", "--objective", "probe", "--paths", "D,E",
        "--allow-tool-paths",
    ])
    skill = cli.resolve_skill(args)
    cli.validate_paths_request(skill, args, target_demo=False)  # 不抛即通过


def test_demo_keeps_full_default_with_note(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """F-13 规则 5：demo 保留全量缺省，但打印 paths=ALL (demo)。"""
    args = cli.build_parser().parse_args([
        "run", "--skill", "attack-ai-agent", "--demo",
    ])
    skill = cli.resolve_skill(args)
    cli.validate_paths_request(skill, args, target_demo=True)  # 不抛
    assert "paths=ALL (demo)" in capsys.readouterr().err


def test_compile_plan_rejects_unknown_path_fail_loud() -> None:
    """F-18 第二道网：compile_plan 对未知路径 fail-loud，不再静默 0 步。"""
    skill = load_skill("skills/attack-ai-agent")
    with pytest.raises(SkillError, match="未知路径"):
        compile_plan(skill, ["Z"])
