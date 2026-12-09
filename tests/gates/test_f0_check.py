# -*- coding: utf-8 -*-
"""f0_check 一键 F0 自检采集器单元测试（GE-03，阶段 1/2 工作单 T1）。"""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "quality"))

import f0_check as f0  # noqa: E402


class CollectTest(unittest.TestCase):
    """collect() 在真实仓库根上产出 7 项 PASS 与规范字段。"""

    def test_collect_all_pass_real_root(self) -> None:
        # CI 在 detached HEAD/PR 合并 ref 上运行；F0 的分支检查应判 BLOCK（本地 wip 流程语义），
        # 故在单测中固化该环境项，仅验证采集器本身的行为。
        with mock.patch.object(f0, "check_branch", return_value=("PASS", "monkeypatched")):
            with mock.patch.object(f0, "check_hooks", return_value=("PASS", "monkeypatched")):
                with mock.patch.object(f0, "check_remote", return_value=("PASS", "monkeypatched")):
                    report = f0.collect(ROOT, "test-card")
        self.assertEqual(report["verdict"], "PASS", msg=json.dumps(report, ensure_ascii=False))
        self.assertEqual(sorted(report["checks"].keys()), sorted(f0.CHECK_KEYS))
        self.assertEqual(report["flow_card_id"], "test-card")
        self.assertTrue(report["generated_at"])
        for item in report["checks"].values():
            self.assertEqual(item["status"], "PASS")

    def test_collect_block_propagates(self) -> None:
        with mock.patch.object(f0, "check_config", return_value=("BLOCK", "config missing")):
            report = f0.collect(ROOT, "test-card")
        self.assertEqual(report["verdict"], "BLOCK")
        self.assertEqual(report["checks"]["config"]["status"], "BLOCK")


class MainTest(unittest.TestCase):
    """main() 退出码与 JSON 产物落盘。"""

    def test_main_pass_writes_json(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(f0, "check_branch", return_value=("PASS", "monkeypatched")):
                with mock.patch.object(f0, "check_hooks", return_value=("PASS", "monkeypatched")):
                    rc = f0.main([
                        "--flow-card-id", "test-card",
                        "--root", str(ROOT),
                        "--output-dir", tmp,
                        "--skip-remote",
                    ])
            self.assertEqual(rc, 0)
            out = Path(tmp) / "test-card" / "f0-check.json"
            payload = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(payload["verdict"], "PASS")
            self.assertEqual(len(payload["checks"]), 7)

    def test_main_block_exit_code(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(f0, "check_hooks", return_value=("BLOCK", "hooksPath unset")):
                rc = f0.main([
                    "--flow-card-id", "test-card-block",
                    "--root", str(ROOT),
                    "--output-dir", tmp,
                    "--skip-remote",
                ])
            self.assertEqual(rc, 1)


class ConcurrentCheckTest(unittest.TestCase):
    """check_concurrent：WARN 信号登记为 PASS；检测器故障 fail-closed BLOCK。"""

    def test_concurrent_pass_records_signals(self) -> None:
        payload = json.dumps(
            {
                "verdict": "WARN",
                "open_cards": [{"id": "c1"}],
                "claimed_stashes": [{"ref": "stash@{0}"}],
                "worktrees": [],
            }
        )
        fake = mock.Mock(returncode=0, stdout=payload)
        with mock.patch.object(f0.subprocess, "run", return_value=fake):
            status, evidence = f0.check_concurrent(ROOT)
        self.assertEqual(status, "PASS")
        self.assertIn("verdict=WARN", evidence)
        self.assertIn("open_cards=1", evidence)
        self.assertIn("claimed_stashes=1", evidence)

    def test_concurrent_crash_fails_closed(self) -> None:
        fake = mock.Mock(returncode=1, stdout="boom")
        with mock.patch.object(f0.subprocess, "run", return_value=fake):
            status, evidence = f0.check_concurrent(ROOT)
        self.assertEqual(status, "BLOCK")
        self.assertIn("exit=1", evidence)

    def test_concurrent_missing_script_blocks(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            status, evidence = f0.check_concurrent(Path(tmp))
        self.assertEqual(status, "BLOCK")
        self.assertIn("missing", evidence)


if __name__ == "__main__":
    unittest.main()
