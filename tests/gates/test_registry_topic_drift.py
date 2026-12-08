# -*- coding: utf-8 -*-
"""registry 登记最小集扩展单元测试（GE-02，阶段 1/2 工作单 T3）。

REG-TOPIC-DRIFT：§4 每一行映射到的 registry 条目必须声明非空
``source_of_truth_for``（index 角色豁免），否则登记失去单源语义。
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "quality"))

import docs_registry_gate as gate  # noqa: E402

INDEX_TEMPLATE = """# docs

## 1. 层级

正文

## 4. 主题 → 唯一权威文档

| 主题 | 唯一 SSOT | 派生 |
|---|---|---|
| 主题一 | `agents/quality/a.md` | |
| 主题二 | `agents/quality/b.md` | |

## 5. 其他

尾段
"""


def _entry(path: str, topic: str) -> dict[str, str]:
    return {
        "path": path,
        "role": "engineering-standard",
        "authority": "L1",
        "status": "active",
        "owner": "architecture",
        "source_of_truth_for": topic,
    }


class TopicDriftTest(unittest.TestCase):
    """REG-TOPIC-DRIFT：空 source_of_truth_for 的 §4 行即违规。"""

    def _prepare(self, tmp: Path) -> Path:
        docs = tmp / "docs" / "agents" / "quality"
        docs.mkdir(parents=True)
        (tmp / "docs" / "README.md").write_text(INDEX_TEMPLATE, encoding="utf-8", newline="\n")
        return tmp

    def test_empty_ssot_row_flagged(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            root = self._prepare(Path(tmp))
            documents = [
                _entry("docs/agents/quality/a.md", "主题一 SSOT"),
                _entry("docs/agents/quality/b.md", ""),
            ]
            violations = gate.check_index_map(root, documents)
            drift = [v for v in violations if v.rule == "REG-TOPIC-DRIFT"]
            self.assertEqual(len(drift), 1)
            self.assertIn("docs/agents/quality/b.md", drift[0].detail)

    def test_declared_ssot_rows_pass(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            root = self._prepare(Path(tmp))
            documents = [
                _entry("docs/agents/quality/a.md", "主题一 SSOT"),
                _entry("docs/agents/quality/b.md", "主题二 SSOT"),
            ]
            violations = gate.check_index_map(root, documents)
            drift = [v for v in violations if v.rule == "REG-TOPIC-DRIFT"]
            self.assertEqual(drift, [])

    def test_real_repo_gate_green(self) -> None:
        """真实仓库：登记最小集修复后整体门禁必须全绿。"""
        rc = gate.main(["--root", str(ROOT)])
        self.assertEqual(rc, 0)


if __name__ == "__main__":
    unittest.main()
