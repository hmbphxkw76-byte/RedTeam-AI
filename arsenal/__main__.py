"""``python -m arsenal`` entry point; no business logic lives here."""

from __future__ import annotations

from .core.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
