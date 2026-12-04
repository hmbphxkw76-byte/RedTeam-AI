#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""new_spec_instance.py 脚手架的单元测试（标准库 unittest）。

覆盖：草案字段完整性、SHA-256 正确性、条款族机械计数、度量期望值、
ledger_families 允许为空、无效源文档报错退出码。
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "scaffold"))

import new_spec_instance as nsi  # noqa: E402

SOURCE_TEXT = """# 测试规范

## 条款

- D-01 结构要求一
- D-02 结构要求二
- D-03 结构要求三
- F-01 禁令一
- F-02 禁令二

```json
{"example": true}
```

```bash
echo hello
python -m demo
```
"""


class BuildDraftTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.source = self.root / "spec-demo.md"
        self.source.write_text(SOURCE_TEXT, encoding="utf-8", newline="\n")

    def tearDown(self):
        self.tmp.cleanup()

    def draft(self, rel: str) -> dict:
        return nsi.build_draft(self.source, rel, "", False)

    def test_sha256_matches_file_bytes(self):
        draft = self.draft("spec-demo.md")
        expected = hashlib.sha256(self.source.read_bytes()).hexdigest()
        self.assertEqual(draft["expected_sha256"], expected)

    def test_frozen_and_ledger_paths_derived(self):
        draft = self.draft("spec-demo.md")
        self.assertEqual(draft["frozen"], "docs/design/verbatim/spec-demo.md")
        self.assertEqual(draft["ledger"], "docs/agents/quality/spec-demo-coverage-ledger.md")
        self.assertEqual(draft["pipeline"], nsi.PIPELINE_DOC)

    def test_id_patterns_counted_mechanically(self):
        draft = self.draft("spec-demo.md")
        by_rule = {p["rule"]: p for p in draft["id_patterns"]}
        self.assertEqual(by_rule["ID-D"]["count"], 3)
        self.assertEqual(by_rule["ID-F"]["count"], 2)
        self.assertNotIn("ID-M", by_rule)  # 未出现的条款族不进草案
        self.assertTrue(by_rule["ID-D"]["sequential"])

    def test_metrics_reflect_source(self):
        draft = self.draft("spec-demo.md")
        by_rule = {m["rule"]: m["expected"] for m in draft["metrics"]}
        self.assertEqual(by_rule["METRIC-FENCE"], 4)  # 两个围栏块 = 4 条 ``` 行
        self.assertEqual(by_rule["METRIC-JSON"], 1)
        self.assertEqual(by_rule["METRIC-COMMAND"], 2)

    def test_ledger_families_empty_and_flagged(self):
        draft = self.draft("spec-demo.md")
        self.assertEqual(draft["ledger_families"], [])
        self.assertIn("ledger_families 待人工", draft["change_note"])

    def test_evidence_contract_flag_passthrough(self):
        draft = nsi.build_draft(self.source, "spec-demo.md", "", True)
        self.assertTrue(draft["evidence_contract"])

    def test_draft_passes_gate_structural_validation(self):
        problems = nsi.validate_draft(self.draft("spec-demo.md"))
        self.assertEqual(problems, [])

    def test_instance_id_kebab_derivation(self):
        self.assertEqual(nsi.default_instance_id("My Spec_v2.md"), "my-spec-v2")

    def test_missing_source_returns_error(self):
        with self.assertRaises(FileNotFoundError):
            nsi.build_draft(self.root / "no-such-file.md", "no-such-file.md", "", False)


class MainTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.source = self.root / "spec-demo.md"
        self.source.write_text(SOURCE_TEXT, encoding="utf-8", newline="\n")
        self.prev_cwd = os.getcwd()
        os.chdir(self.root)  # --source 以仓库根相对路径为契约

    def tearDown(self):
        os.chdir(self.prev_cwd)
        self.tmp.cleanup()

    def test_main_writes_draft_file(self):
        out = self.root / "out" / "draft.json"
        code = nsi.main_with_args(["--source", "spec-demo.md", "--output", str(out)])
        self.assertEqual(code, 0)
        draft = json.loads(out.read_text(encoding="utf-8"))
        self.assertEqual(draft["id"], "spec-demo")
        self.assertEqual(draft["source"], "spec-demo.md")

    def test_main_missing_source_exit_1(self):
        code = nsi.main_with_args(["--source", "missing.md"])
        self.assertEqual(code, 1)

    def test_main_absolute_source_exit_2(self):
        code = nsi.main_with_args(["--source", str(self.source)])
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
