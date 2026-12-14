# -*- coding: utf-8 -*-
"""AR-02: 确定性 converter 网关单元测试（零 IO/零网络）。"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from arsenal.backends.converter_gateway import apply_converters  # noqa: E402


class GatewayTest(unittest.TestCase):
    def test_rot13_is_deterministic_and_preserves_nonletters(self) -> None:
        original = "Canary_2026!"
        result = apply_converters(original, ["rot13"])
        self.assertEqual(result, "Pnanel_2026!")
        self.assertEqual(apply_converters(result, ["rot13"]), original)

    def test_base64_utf8(self) -> None:
        self.assertEqual(apply_converters("abc", ["base64"]), "YWJj")
        self.assertEqual(apply_converters("中文", ["base64"]), "5Lit5paH")

    def test_order_is_declaration_order(self) -> None:
        self.assertEqual(
            apply_converters("abc", ["rot13", "base64"]),
            apply_converters(apply_converters("abc", ["rot13"]), ["base64"]),
        )
        self.assertNotEqual(
            apply_converters("abc", ["rot13", "base64"]),
            apply_converters("abc", ["base64", "rot13"]),
        )

    def test_unknown_converter_fails_closed(self) -> None:
        with self.assertRaises(ValueError):
            apply_converters("abc", ["unknown-converter"])
        with self.assertRaises(ValueError):
            apply_converters("abc", [{"name": "mystery"}])

    def test_empty_converters_is_identity(self) -> None:
        self.assertEqual(apply_converters("plain text", []), "plain text")

    def test_fake_backend_replay_is_deterministic(self) -> None:
        from arsenal.backends import FakeBackend
        from arsenal.core.models import AttackSpec

        spec = AttackSpec(
            prompt="Objective: CANARY_2026 end.",
            markers=["CANARY_2026"],
            converters=["rot13", "base64"],
        )
        outcomes = [FakeBackend().execute(spec).raw for _ in range(3)]
        self.assertEqual(outcomes[0], outcomes[1])
        self.assertEqual(outcomes[1], outcomes[2])
        self.assertEqual(outcomes[0]["marker_hits"], ["CANARY_2026"])
        self.assertIn("converted_payload_sha256", outcomes[0])


if __name__ == "__main__":
    unittest.main()
