"""``python -m ai300_core`` entry point; no business logic lives here."""

from __future__ import annotations

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
