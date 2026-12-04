# -*- coding: utf-8 -*-
"""文档登记表门禁（docs_registry_gate）的单元测试。

覆盖：登记一致性、未注册文件、双 SSOT、非法 status/authority、重定向存根与索引唯一性。
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/quality"))

import docs_registry_gate as gate  # noqa: E402


def _entry(path: str, **kw) -> dict:
    base = {
        "path": path,
        "role": "engineering-standard",
        "authority": "L1",
        "status": "active",
        "owner": "architecture",
        "summary": "",
        "source_of_truth_for": "",
    }
    base.update(kw)
    return base


class DocsRegistryGateTest(unittest.TestCase):
    """Builds throwaway repositories so each rule can be exercised in isolation."""

    def _repo(self, documents, extra_files=None, generated=None, exempt=None, **extra):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        (root / "docs/agents/quality").mkdir(parents=True)
        (root / "docs/README.md").write_text("# index\n", encoding="utf-8")
        files = {"docs/README.md": "# index\n"}
        files.update(extra_files or {})
        if not any(d["path"] == "docs/README.md" for d in documents):
            documents = list(documents) + [_entry("docs/README.md", role="index")]
        for rel, text in files.items():
            target = root / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")
        registry = {
            "version": "1.0.0",
            "documents": documents,
            "generated_globs": generated or [],
            "exempt_globs": exempt or [],
        }
        registry.update(extra)
        (root / gate.REGISTRY_REL).write_text(json.dumps(registry), encoding="utf-8")
        return root

    def test_repository_registry_passes(self):
        violations, stats = gate.run(ROOT)
        self.assertEqual([v.as_dict() for v in violations], [])
        self.assertGreater(stats["documents"], 0)

    def test_missing_declared_path_is_reported(self):
        root = self._repo([_entry("docs/ghost.md")])
        rules = [v.rule for v in gate.check_entries(root, json.loads(
            (root / gate.REGISTRY_REL).read_text(encoding="utf-8"))["documents"])]
        self.assertIn("REG-MISSING", rules)

    def test_invalid_status_and_authority_are_reported(self):
        root = self._repo([
            _entry("docs/README.md", role="index", status="latest"),
            _entry("docs/README.md", authority="L9"),
        ])
        data = json.loads((root / gate.REGISTRY_REL).read_text(encoding="utf-8"))
        details = " ".join(v.detail for v in gate.check_entries(root, data["documents"]))
        self.assertIn("invalid status", details)
        self.assertIn("invalid authority", details)

    def test_unregistered_markdown_is_reported(self):
        root = self._repo([], extra_files={"docs/orphan.md": "# orphan\n"})
        data = json.loads((root / gate.REGISTRY_REL).read_text(encoding="utf-8"))
        rules = [v.rule for v in gate.check_coverage(root, data)]
        self.assertIn("REG-UNREGISTERED", rules)

    def test_generated_glob_covers_churning_reports(self):
        root = self._repo(
            [],
            extra_files={"docs/agents/reports/x-report.md": "# r\n"},
            generated=["docs/agents/reports/*-report.md"],
        )
        data = json.loads((root / gate.REGISTRY_REL).read_text(encoding="utf-8"))
        self.assertEqual(gate.check_coverage(root, data), [])

    def test_dual_ssot_is_blocked(self):
        docs = [
            _entry("docs/a.md", source_of_truth_for="gate"),
            _entry("docs/b.md", source_of_truth_for="gate"),
        ]
        rules = [v.rule for v in gate.check_dual_ssot(docs)]
        self.assertIn("REG-DUAL-SSOT", rules)

    def test_same_topic_on_non_active_documents_is_allowed(self):
        docs = [
            _entry("docs/a.md", source_of_truth_for="gate"),
            _entry("docs/b.md", status="historical", source_of_truth_for="gate"),
        ]
        self.assertEqual(gate.check_dual_ssot(docs), [])

    def test_redirect_stub_requires_existing_target(self):
        good = self._repo([], extra_files={
            "docs/new.md": "# new\n",
            "docs/old.md": "# old\n\n> 已并入 `docs/new.md` §1\n",
        })
        docs = [_entry("docs/old.md", status="redirect")]
        self.assertEqual(gate.check_redirects(good, docs), [])

        bad = self._repo([], extra_files={"docs/old.md": "# old\n\n> 已并入 `docs/gone.md`\n"})
        rules = [v.rule for v in gate.check_redirects(bad, docs)]
        self.assertIn("REG-REDIRECT", rules)

    def test_redirect_stub_must_not_keep_body(self):
        body = "\n".join(f"line {i}" for i in range(20))
        root = self._repo([], extra_files={
            "docs/new.md": "# new\n",
            "docs/old.md": f"# old\n\n> 已并入 `docs/new.md`\n\n{body}\n",
        })
        details = " ".join(v.detail for v in gate.check_redirects(root, [_entry("docs/old.md", status="redirect")]))
        self.assertIn("content lines", details)

    def test_index_entry_is_required(self):
        root = self._repo([_entry("docs/README.md", role="reading-guide")])
        rules = [v.rule for v in gate.check_index(root, [{"role": "reading-guide"}])]
        self.assertIn("REG-INDEX", rules)

    def test_missing_registry_is_config_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                gate.load_registry(Path(tmp))

    def test_glob_matching_normalises_separators(self):
        self.assertTrue(gate.matches("docs\\agents\\reports\\a-report.md", ["docs/agents/reports/*-report.md"]))
        self.assertFalse(gate.matches("docs/agents/quality/a.md", ["docs/agents/reports/*-report.md"]))

    def test_index_map_flags_row_pointing_at_unregistered_path(self):
        index = "## 4. 主题\n\n| 主题 | SSOT | 说明 |\n|---|---|---|\n| 门禁 | `agents/ghost.md` | x |\n\n## 5. 其他\n"
        root = self._repo([], extra_files={"docs/README.md": index})
        details = " ".join(v.detail for v in gate.check_index_map(root, [_entry("docs/README.md", role="index")]))
        self.assertIn("not registered", details)

    def test_index_map_flags_ssot_missing_from_index(self):
        index = "## 4. 主题\n\n| 主题 | SSOT | 说明 |\n|---|---|---|\n| 其他 | `agents/other.md` | x |\n\n## 5. 其他\n"
        root = self._repo(
            [_entry("docs/README.md", role="index"), _entry("docs/silent.md", source_of_truth_for="沉默主题")],
            extra_files={"docs/README.md": index, "docs/silent.md": "# silent\n", "docs/agents/other.md": "# o\n"},
        )
        docs = json.loads((root / gate.REGISTRY_REL).read_text(encoding="utf-8"))["documents"]
        details = " ".join(v.detail for v in gate.check_index_map(root, docs))
        self.assertIn("docs/silent.md", details)

    def test_header_rule_respects_scope_and_exemptions(self):
        root = self._repo(
            [
                _entry("docs/adr/adr-900-x.md", source_of_truth_for="决策"),
                _entry("docs/agents/prompts/p.md", role="prompt-template", source_of_truth_for="提示词"),
            ],
            extra_files={
                "docs/adr/adr-900-x.md": "# ADR\n\n正文\n",
                "docs/agents/prompts/p.md": "# 提示词\n",
            },
            header_scope=["docs/adr/**", "docs/agents/**"],
            header_exempt=["docs/agents/prompts/**"],
        )
        data = json.loads((root / gate.REGISTRY_REL).read_text(encoding="utf-8"))
        details = " ".join(v.detail for v in gate.check_headers(root, data, data["documents"]))
        self.assertIn("docs/adr/adr-900-x.md", details)
        self.assertNotIn("docs/agents/prompts/p.md", details)

    def test_header_rule_accepts_declared_status(self):
        root = self._repo(
            [_entry("docs/adr/adr-901-x.md", source_of_truth_for="决策")],
            extra_files={"docs/adr/adr-901-x.md": "# ADR\n\n> **状态**：active（L1）｜**主题**：决策\n"},
            header_scope=["docs/adr/**"],
        )
        data = json.loads((root / gate.REGISTRY_REL).read_text(encoding="utf-8"))
        self.assertEqual(gate.check_headers(root, data, data["documents"]), [])

    def test_link_rule_reports_missing_target(self):
        root = self._repo(
            [_entry("docs/a.md", source_of_truth_for="甲")],
            extra_files={"docs/a.md": "# A\n\n见 [B](b.md) 与 [C](missing.md)\n"},
        )
        data = json.loads((root / gate.REGISTRY_REL).read_text(encoding="utf-8"))
        details = " ".join(v.detail for v in gate.check_links(root, data, data["documents"]))
        self.assertIn("missing.md", details)


if __name__ == "__main__":
    unittest.main()
