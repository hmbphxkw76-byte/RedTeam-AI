# -*- coding: utf-8 -*-
"""对齐工具的换行符回归测试。

背景：``design_alignment.py`` 会重写 ``docs/design/skill-layer.md``，而该文件受
``design_guard`` 逐字节哈希约束。Windows 上 ``write_text`` 默认 CRLF，一次纯文本
改写就会变成整文件字节变化（``HASH-DRIFT``）。本测试锁住两点：

1. 重写保持文件原有行尾（LF 仍 LF，CRLF 仍 CRLF）；
2. 脚本内不存在未声明 ``newline`` 的 ``write_text`` 调用，防止缺陷回归。
"""
import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / ".workbuddy/skills/research/scripts/alignment/design_alignment.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("design_alignment_under_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class NewlinePreservationTest(unittest.TestCase):
    """行尾必须在重写时保持不变。"""

    @classmethod
    def setUpClass(cls):
        cls.module = _load_module()

    def _tmp(self, payload: bytes) -> Path:
        import tempfile

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = Path(tmp.name) / "doc.md"
        path.write_bytes(payload)
        return path

    def test_lf_file_stays_lf(self):
        path = self._tmp(b"# title\n\nbody\n")
        self.module.write_preserving_newline(path, "# title\n\nnew body\n")
        raw = path.read_bytes()
        self.assertNotIn(b"\r\n", raw)
        self.assertIn(b"new body", raw)

    def test_crlf_file_stays_crlf(self):
        path = self._tmp(b"# title\r\n\r\nbody\r\n")
        self.module.write_preserving_newline(path, "# title\n\nnew body\n")
        raw = path.read_bytes()
        self.assertEqual(raw, b"# title\r\n\r\nnew body\r\n")

    def test_new_file_defaults_to_lf(self):
        import tempfile

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = Path(tmp.name) / "nested" / "new.md"
        self.module.write_preserving_newline(path, "# new\n")
        self.assertEqual(path.read_bytes(), b"# new\n")

    def test_no_write_text_without_newline(self):
        import ast

        tree = ast.parse(SCRIPT.read_text(encoding="utf-8"))
        offenders = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            if not (isinstance(func, ast.Attribute) and func.attr == "write_text"):
                continue
            if not any(kw.arg == "newline" for kw in node.keywords):
                offenders.append(f"{SCRIPT.name}:{node.lineno}")
        self.assertEqual(offenders, [], f"write_text 未声明 newline：{offenders}")


if __name__ == "__main__":
    unittest.main()
