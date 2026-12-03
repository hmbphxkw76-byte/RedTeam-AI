#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""本地明文考试报告封存与校验的单元测试。"""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "security"))

import seal_exam_evidence as seal  # noqa: E402


class SealTest(unittest.TestCase):
    def test_seal_verify_and_rotate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            exam = root / "evidence" / "exam"
            exam.mkdir(parents=True)
            report = exam / "report.local.md"
            report.write_text("api_key: VALUE @target-value-observed\n", encoding="utf-8")

            self.assertEqual(seal.seal(root, rotate=False), 0)
            self.assertEqual(seal.verify(root), 0)
            # 默认拒绝覆盖已有封存
            self.assertEqual(seal.seal(root, rotate=False), 1)
            # 篡改后校验失败
            report.write_text("api_key: CHANGED @target-value-observed\n", encoding="utf-8")
            self.assertEqual(seal.verify(root), 1)
            # 显式 rotate 后恢复一致
            self.assertEqual(seal.seal(root, rotate=True), 0)
            self.assertEqual(seal.verify(root), 0)

    def test_verify_without_seal_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(seal.verify(Path(tmp)), 1)


if __name__ == "__main__":
    unittest.main()
