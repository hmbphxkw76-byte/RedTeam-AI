"""W3 seam: standards registry loading and coverage computation.

Central mapping repository per ``docs/design/skill-layer.md:4617`` — the
standard↔step relationships live in a versioned registry file
(``config/standards-registry.yaml``), never hardcoded in a skill or a report
template. Coverage partitions declared standards and kill_chain stages into
covered/uncovered against the executed step ids (:4602 explicit uncovered
marking). Fail-soft by design: a missing or malformed registry yields empty
coverage so legacy paths never crash.
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

import yaml

REGISTRY_RELATIVE = "config/standards-registry.yaml"


def load_registry(root: Path | str | None) -> dict[str, Any]:
    """Load the versioned standards registry; ``{}`` when absent/malformed."""
    if root is None:
        return {}
    path = Path(root) / REGISTRY_RELATIVE
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError):
        return {}
    return dict(data) if isinstance(data, Mapping) else {}


def _mapping_table(registry: Mapping[str, Any], key: str) -> Mapping[str, Any]:
    table = registry.get(key)
    return table if isinstance(table, Mapping) else {}


def standards_coverage(
    *,
    declared_standards: list[str] | None,
    declared_kill_chain: list[str] | None,
    registry: Mapping[str, Any],
    executed_step_ids: Any,
) -> dict[str, Any]:
    """Partition declared standards/kill_chain into covered/uncovered.

    A declared id is covered when at least one registry-mapped step executed
    in the run; otherwise it lands in uncovered with its mapped steps listed
    for the reverse index (:4617). Uncovered is a queryable gap, never a
    vulnerability and never omitted (:4602, :3006).
    """
    mappings = _mapping_table(registry, "mappings")
    stages = _mapping_table(registry, "kill_chain")
    executed = {str(step) for step in (executed_step_ids or [])}

    def partition(
        declared: list[str] | None,
        table: Mapping[str, Any],
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        covered: list[dict[str, Any]] = []
        uncovered: list[dict[str, Any]] = []
        for declared_id in declared or []:
            identifier = str(declared_id)
            mapped = [str(step) for step in (table.get(identifier) or [])]
            executed_hits = [step for step in mapped if step in executed]
            if executed_hits:
                covered.append({"id": identifier, "steps": executed_hits})
            else:
                uncovered.append({"id": identifier, "steps": mapped})
        return covered, uncovered

    standards_covered, standards_uncovered = partition(declared_standards, mappings)
    chain_covered, chain_uncovered = partition(declared_kill_chain, stages)
    version = registry.get("version") if isinstance(registry, Mapping) else None
    return {
        "registry_version": version,
        "standards": {"covered": standards_covered, "uncovered": standards_uncovered},
        "kill_chain": {"covered": chain_covered, "uncovered": chain_uncovered},
    }
