#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""protocol_sync_check 门禁的单元测试（标准库 unittest + 临时目录夹具）。

覆盖四条退出码路径：0=逐字同步、1=漂移（附 unified diff）、
2=结构错误（锚点缺失 / ```text fence 缺失），外加切片语义与真实仓库回归。
main() 的 root 由模块 __file__ 推导，测试以 mock 指向夹具仓库。
"""
from __future__ import annotations

import io
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "quality"))

import protocol_sync_check as gate  # noqa: E402

COPY_REL = "docs/agents/prompts/wake-words/prompt-polishing-protocol.md"

SECTION_BODY = (
    "## 2. Interaction protocol\n"
    "\n"
    "### 2.1 Default path\n"
    "\n"
    "- rule A\n"
    "- rule B\n"
)


def make_repo(
    tmp: Path,
    *,
    section: str = SECTION_BODY,
    copy_body: str | None = None,
    with_anchor_end: bool = True,
    with_fence: bool = True,
) -> Path:
    """构造最小仓库夹具；默认配置为逐字同步（exit 0）状态。"""
    (tmp / "scripts" / "quality").mkdir(parents=True, exist_ok=True)
    agents = section + ("## 3. Wake-word registry\n" if with_anchor_end else "")
    (tmp / "AGENTS.md").write_text(agents, encoding="utf-8")
    copy_dir = tmp / "docs" / "agents" / "prompts" / "wake-words"
    copy_dir.mkdir(parents=True, exist_ok=True)
    body = section if copy_body is None else copy_body
    fence_text = f"```text\n{body}```\n" if with_fence else body
    (tmp / COPY_REL).write_text(fence_text, encoding="utf-8")
    return tmp


def run_main(tmp: Path) -> tuple[int, str, str]:
    """在夹具仓库上运行 main()，返回 (退出码, stdout, stderr)。"""
    out, err = io.StringIO(), io.StringIO()
    fake_script = str(tmp / "scripts" / "quality" / "protocol_sync_check.py")
    with mock.patch.object(gate, "__file__", fake_script):
        with redirect_stdout(out), redirect_stderr(err):
            code = gate.main()
    return code, out.getvalue(), err.getvalue()


class ExtractionTest(unittest.TestCase):
    def test_section_sliced_between_anchors_exclusive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp))
            self.assertEqual(gate.extract_agents_section(root), SECTION_BODY)

    def test_missing_anchor_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), with_anchor_end=False)
            with self.assertRaises(ValueError):
                gate.extract_agents_section(root)

    def test_missing_fence_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), with_fence=False)
            with self.assertRaises(ValueError):
                gate.extract_copy_block(root)


class MainExitCodesTest(unittest.TestCase):
    def test_in_sync_returns_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, out, _ = run_main(make_repo(Path(tmp)))
            self.assertEqual(code, 0)
            self.assertIn("OK (", out)
            self.assertIn("lines verbatim", out)

    def test_mismatch_returns_one_with_diff(self):
        with tempfile.TemporaryDirectory() as tmp:
            drifted = SECTION_BODY.replace("- rule B", "- rule B drifted")
            code, out, err = run_main(make_repo(Path(tmp), copy_body=drifted))
            self.assertEqual(code, 1)
            self.assertIn("MISMATCH", err)
            self.assertIn("--- AGENTS.md §2", out)
            self.assertIn("- rule B drifted", out)

    def test_missing_anchor_returns_two(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, _, err = run_main(make_repo(Path(tmp), with_anchor_end=False))
            self.assertEqual(code, 2)
            self.assertIn("STRUCTURE ERROR", err)

    def test_missing_fence_returns_two(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, _, err = run_main(make_repo(Path(tmp), with_fence=False))
            self.assertEqual(code, 2)
            self.assertIn("STRUCTURE ERROR", err)


class RealRepoRegressionTest(unittest.TestCase):
    def test_current_repo_in_sync(self):
        """当前仓库 AGENTS.md §2 与跨 IDE 副本必须逐字同步。"""
        self.assertEqual(gate.main(), 0)


if __name__ == "__main__":
    unittest.main()
