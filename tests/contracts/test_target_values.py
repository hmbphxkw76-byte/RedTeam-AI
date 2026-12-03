#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""靶机值变量层的单元测试（标准库 unittest）。"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "security"))

import target_values  # noqa: E402


class TargetValuesTest(unittest.TestCase):
    def test_env_overrides_local_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / "targets.local.json"
            config.write_text(json.dumps({"target_url": "https://from-file.invalid"}),
                              encoding="utf-8")
            values = target_values.load_target_values(
                environ={"TARGET_URL": "https://from-env.invalid"}, config_path=config)
            self.assertEqual(values["target_url"], "https://from-env.invalid")

    def test_placeholder_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / "targets.local.json"
            config.write_text(json.dumps({"target_api_key": "<FILL_LOCALLY>"}),
                              encoding="utf-8")
            self.assertEqual(target_values.load_target_values(environ={}, config_path=config), {})

    def test_require_raises_with_hint(self):
        with self.assertRaises(RuntimeError) as ctx:
            target_values.require("target_password", {})
        self.assertIn("TARGET_PASSWORD", str(ctx.exception))

    def test_mask_and_plaintext_gate(self):
        self.assertEqual(target_values.mask("abcdefghij"), "abcd**ghij")
        values = {"target_password": "s3cr3t-value-2026"}
        self.assertNotIn("s3cr3t", target_values.report_value("target_password", values, {}))
        self.assertEqual(
            target_values.report_value("target_password", values,
                                       {"ALLOW_PLAINTEXT_REPORT": "1"}),
            "s3cr3t-value-2026")


if __name__ == "__main__":
    unittest.main()
