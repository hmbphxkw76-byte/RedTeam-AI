"""Scenario orchestration layer (P0b): scenario registry over arsenal seams.

Practical engagement scenarios: registry-driven capability execution over the
arsenal seams. Boundary (plan v1.1 §4): this package may only import
``arsenal`` and the standard library. It never imports ``engagements`` and
never mutates arsenal semantics; missing primitives are recorded as gaps
instead of patched here.
"""

from __future__ import annotations

__version__ = "0.1.0"

__all__ = ["__version__"]
