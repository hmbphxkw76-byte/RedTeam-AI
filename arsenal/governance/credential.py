"""W13 seam: C4 run-evidence credential (final-solution.md §3).

C4 is the runtime chain's single credential flowing back to the governance
chain — evidence pointers, not a gate: no commit-gate rules are added and
``commit_gate_policy.json`` stays untouched. ``content_hash`` is per-event
(events.py) — there is no hash chain between events; integrity checks seq
continuity and per-event content_hash recomputation plus a redaction scrub
sample. Generation failures write nothing (:3.2 exit-code semantics).
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ..core.events import canonical_json
from ..reporting.render import replay
from ..reporting.report_gen import sha256_file

_C4_FILENAME = "c4.json"
_SENSITIVE_KEY_PARTS: tuple[str, ...] = (
    "token",
    "secret",
    "password",
    "passwd",
    "api_key",
    "apikey",
    "authorization",
    "cookie",
)


class CredentialError(RuntimeError):
    """W13: C4 generation preconditions unmet (zero credential disk writes)."""


C4_FLOW_CARD_FIELDS: dict[str, str] = {
    "credential_id": "C4-<run_id> 流转卡引用键（指针）",
    "path": "evidence/runs/<run_id>/c4.json 凭证落盘路径（指针）",
    "report_sha256": "报告文件 SHA-256（防篡改锚点，指针）",
    "verify_success": "所有步骤 verify.success 的与（成功证据标志）",
}


def c4_flow_card(credential: Mapping[str, Any]) -> dict[str, Any]:
    """Extract the C4 flow-card fields — pointers only, never evidence content."""
    return {field: credential.get(field) for field in C4_FLOW_CARD_FIELDS}


def _event_integrity(events: list[dict[str, Any]]) -> dict[str, Any]:
    """Recompute seq continuity, per-event content_hash, and the scrub sample."""
    seq_ok = True
    content_hash_ok = True
    scrub_sample_ok = True
    previous: int | None = None
    for event in events:
        seq = event.get("seq")
        if not isinstance(seq, int):
            seq_ok = False
            continue
        if previous is not None and seq != previous + 1:
            seq_ok = False
        previous = seq
        recorded = event.get("content_hash")
        body = {key: value for key, value in event.items() if key != "content_hash"}
        recomputed = hashlib.sha256(canonical_json(body).encode("utf-8")).hexdigest()
        if recorded != recomputed:
            content_hash_ok = False
        for key, value in event.items():
            lowered = key.lower()
            if not any(part in lowered for part in _SENSITIVE_KEY_PARTS):
                continue
            text = "" if value is None else str(value)
            if text and "REDACTED" not in text.upper():
                scrub_sample_ok = False
    return {
        "seq_ok": seq_ok,
        "content_hash_ok": content_hash_ok,
        "scrub_sample_ok": scrub_sample_ok,
    }


def _replay_consistent(run_dir: Path) -> bool:
    """Two independent re-renders of the five views must match byte-for-byte."""
    first = replay(run_dir)
    second = replay(run_dir)
    for name, path in first.items():
        other = second.get(name)
        if other is None or path.read_bytes() != Path(other).read_bytes():
            return False
    return True


def _generator_version() -> str:
    try:
        from importlib.metadata import version

        return version("arsenal")
    except Exception:
        return "unknown"


def _load_events(events_path: Path) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    for line in events_path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            event = json.loads(line)
            if isinstance(event, Mapping):
                events.append(dict(event))
    return events


def build_c4(
    run_dir: str | Path,
    report_path: str | Path,
    output_path: str | Path | None = None,
) -> dict[str, Any]:
    """Build and persist the C4 credential; failures write nothing (:3.2)."""
    directory = Path(run_dir)
    report = Path(report_path)
    events_path = directory / "events.jsonl"
    result_path = directory / "result.json"
    missing = [
        str(path)
        for path in (events_path, result_path, report)
        if not path.is_file()
    ]
    if missing:
        raise CredentialError(f"authoritative files missing: {missing}")
    events = _load_events(events_path)
    result = json.loads(result_path.read_text(encoding="utf-8"))
    steps = result.get("steps") or []
    flags = [
        bool((step.get("verify") or {}).get("success"))
        for step in steps
        if isinstance(step, Mapping)
    ]
    if flags and not any(flags):
        raise CredentialError("verify 全假: no step verified — refusing to issue C4")
    integrity = _event_integrity(events)
    if not (
        integrity["seq_ok"]
        and integrity["content_hash_ok"]
        and integrity["scrub_sample_ok"]
    ):
        raise CredentialError(f"event integrity check failed: {integrity}")
    if not _replay_consistent(directory):
        raise CredentialError("replay mismatch: five views not byte-identical")
    credential: dict[str, Any] = {
        "credential_id": f"C4-{result.get('run_id') or directory.name}",
        "run_id": str(result.get("run_id") or directory.name),
        "authoritative_files": {
            str(events_path): {
                "sha256": sha256_file(events_path),
                "size": events_path.stat().st_size,
            },
            str(result_path): {
                "sha256": sha256_file(result_path),
                "size": result_path.stat().st_size,
            },
        },
        "verify_success": all(flags) if flags else False,
        "report_path": str(report),
        "report_sha256": sha256_file(report),
        "replay_consistent": True,
        "event_integrity": integrity,
        "backend": str(result.get("backend") or ""),
        "degraded": bool(result.get("degraded")),
        "stop_reason": result.get("stop_reason"),
        "target_profile_ref": str(result.get("target_profile_ref") or ""),
        "scope_ref": str(result.get("scope_ref") or ""),
        "generated_at": datetime.now(timezone.utc)
        .isoformat()
        .replace("+00:00", "Z"),
        "generator_version": _generator_version(),
    }
    destination = Path(output_path) if output_path else directory / _C4_FILENAME
    credential["path"] = str(destination)
    destination.write_text(
        json.dumps(credential, ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8",
    )
    return credential


def check_c4(run_dir: str | Path, credential_path: str | Path) -> bool:
    """Verify an existing C4 credential against its authoritative files."""
    directory = Path(run_dir)
    path = Path(credential_path)
    if not path.is_file():
        return False
    try:
        credential = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return False
    if not isinstance(credential, Mapping):
        return False
    for raw, expected in (credential.get("authoritative_files") or {}).items():
        file_path = Path(str(raw))
        if not file_path.is_file():
            return False
        if sha256_file(file_path) != expected.get("sha256"):
            return False
        if file_path.stat().st_size != expected.get("size"):
            return False
    report_path = credential.get("report_path")
    if not report_path or not Path(str(report_path)).is_file():
        return False
    if sha256_file(Path(str(report_path))) != credential.get("report_sha256"):
        return False
    events_path = directory / "events.jsonl"
    if not events_path.is_file():
        return False
    try:
        events = _load_events(events_path)
    except json.JSONDecodeError:
        return False
    if _event_integrity(events) != credential.get("event_integrity"):
        return False
    return True
