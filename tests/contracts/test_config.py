"""BC-05: environment expansion keeps missing placeholders and applies defaults."""
from __future__ import annotations

import os

from arsenal.core.config import expand_env


def test_expand_env_defaults_and_preserves_missing() -> None:
    os.environ.pop("AI300_G8_MISSING", None)
    assert expand_env("${AI300_G8_MISSING}") == "${AI300_G8_MISSING}"
    assert expand_env("${AI300_G8_MISSING:-fallback}") == "fallback"
    os.environ["AI300_G8_PRESENT"] = "value-123"
    try:
        assert expand_env("${AI300_G8_PRESENT}") == "value-123"
    finally:
        os.environ.pop("AI300_G8_PRESENT", None)
