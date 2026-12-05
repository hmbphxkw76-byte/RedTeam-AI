"""OASI objective modules: one module per AI-300 chapter axis (plan v1.1 §2.2).

Each module owns the scenario wiring for its axis; registry specs stay pure
data. Kinds: ``runtime`` scenarios assemble a CLI namespace over
``arsenal.cli.execute_run``; the ``adapter`` kind probes protocol adapters
offline.
"""

from __future__ import annotations
