"""Objective modules: one module per exam capability axis (plan v1.1 §2.2).

Each module owns the scenario wiring for its axis; registry specs stay pure
data. Kinds: ``runtime`` scenarios assemble a CLI namespace over
``arsenal.core.cli.execute_run``; the ``adapter`` kind probes protocol adapters
offline.
"""

from __future__ import annotations
