"""Deterministic rendering of the evidence bundle (contract section 9).

The JSONL event log and ``result.json`` are the authoritative sources.  This
module only projects them into the five human/machine readable outputs; it
never decides verdicts and never performs network access.
"""

from __future__ import annotations

import html
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

OUTPUT_NAMES: tuple[str, ...] = (
    "events.json",
    "summary.json",
    "timeline.md",
    "evidence.md",
    "cot.html",
)
COT_TYPES: tuple[str, ...] = ("thought", "action", "observation", "score", "decision")
_SENSITIVE_KEY = re.compile(
    r"token|secret|password|passwd|api_key|apikey|authorization|cookie", re.IGNORECASE
)


def _normalize(value: Any) -> Any:
    """Return a JSON-safe copy, accepting mappings, dataclasses and objects."""
    if isinstance(value, Mapping):
        return {str(key): _normalize(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_normalize(item) for item in value]
    to_dict = getattr(value, "to_dict", None)
    if callable(to_dict):
        return _normalize(to_dict())
    if hasattr(value, "__dict__") and not isinstance(value, (str, bytes, int, float, bool)):
        return _normalize(vars(value))
    return value


def _redact_scalar(value: Any) -> str:
    if isinstance(value, (Mapping, list, tuple)):
        return "[REDACTED]"
    text = str(value)
    if not text:
        return "[REDACTED]"
    return text[:4] + "[REDACTED]"


def redact_sensitive(value: Any) -> Any:
    """Recursively redact fields whose key names look like credentials.

    The first four characters are preserved so that redaction can be verified
    without exposing the secret, matching the EventLog contract.
    """
    if isinstance(value, Mapping):
        return {
            str(key): (
                _redact_scalar(item)
                if _SENSITIVE_KEY.search(str(key))
                else redact_sensitive(item)
            )
            for key, item in value.items()
        }
    if isinstance(value, (list, tuple)):
        return [redact_sensitive(item) for item in value]
    return value


def _write_json(path: Path, payload: Any) -> Path:
    text = json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    path.write_text(text, encoding="utf-8", newline="\n")
    return path


def _write_text(path: Path, text: str) -> Path:
    path.write_text(text, encoding="utf-8", newline="\n")
    return Path(path)


def _extract_verdict(value: Any) -> str | None:
    if not isinstance(value, Mapping):
        return None
    for key in ("verdict", "result"):
        candidate = value.get(key)
        if isinstance(candidate, str) and candidate:
            return candidate
        if isinstance(candidate, Mapping) and isinstance(candidate.get("verdict"), str):
            return candidate["verdict"]
    score = value.get("score")
    if isinstance(score, str) and score:
        return score
    if isinstance(score, Mapping) and isinstance(score.get("verdict"), str):
        return score["verdict"]
    return None


def _steps_from_events(events: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    steps: list[dict[str, Any]] = []
    seen: set[str] = set()
    for event in events:
        step_id = event.get("step_id")
        if not isinstance(step_id, str) or not step_id or step_id in seen:
            continue
        seen.add(step_id)
        steps.append({"step_id": step_id, "phase": str(event.get("phase", ""))})
    return steps


def _build_summary(
    events: Sequence[Mapping[str, Any]], result: Mapping[str, Any]
) -> dict[str, Any]:
    by_type: Counter[str] = Counter(str(event.get("type", "unknown")) for event in events)
    by_verdict: Counter[str] = Counter()
    for event in events:
        verdict = _extract_verdict(event)
        if verdict:
            by_verdict[verdict] += 1
    if not by_verdict:
        for step in result.get("steps", []) or []:
            verdict = _extract_verdict(step)
            if verdict:
                by_verdict[verdict] += 1
    steps = result.get("steps")
    if not isinstance(steps, list):
        steps = _steps_from_events(events)
    return {
        "counts_by_type": dict(sorted(by_type.items())),
        "counts_by_verdict": dict(sorted(by_verdict.items())),
        "steps": steps,
        "summary": result.get("summary", {}) or {},
    }


def _group_by_step(
    events: Sequence[Mapping[str, Any]],
) -> list[tuple[str, list[Mapping[str, Any]]]]:
    groups: list[tuple[str, list[Mapping[str, Any]]]] = []
    index: dict[str, int] = {}
    for event in events:
        step_id = str(event.get("step_id") or "run")
        if step_id not in index:
            index[step_id] = len(groups)
            groups.append((step_id, []))
        groups[index[step_id]][1].append(event)
    return groups


def _event_text(event: Mapping[str, Any]) -> str:
    for key in ("text", "value", "observation", "error"):
        if key in event:
            value = event[key]
            if isinstance(value, (Mapping, list, tuple)):
                return json.dumps(value, ensure_ascii=False, sort_keys=True)
            return str(value)
    return json.dumps(dict(event), ensure_ascii=False, sort_keys=True)


def _render_timeline(events: Sequence[Mapping[str, Any]], run_id: str) -> str:
    lines: list[str] = [f"# Timeline: {run_id}", ""]
    for step_id, items in _group_by_step(events):
        phases = sorted({str(item.get("phase", "")) for item in items if item.get("phase")})
        phase = ", ".join(phases)
        lines.append(f"## Step {step_id}" + (f" ({phase})" if phase else ""))
        lines.append("")
        for kind in COT_TYPES:
            lines.append(f"### {kind.capitalize()}")
            lines.append("")
            for event in items:
                if event.get("type") == kind:
                    lines.append(f"- {_event_text(event)}")
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _markers(result: Mapping[str, Any], events: Sequence[Mapping[str, Any]]) -> list[str]:
    found: list[str] = []
    objective = result.get("objective")
    if isinstance(objective, Mapping):
        for marker in objective.get("success_markers", []) or []:
            if isinstance(marker, str) and marker not in found:
                found.append(marker)
    for event in events:
        if event.get("type") != "score":
            continue
        for reason in event.get("reasons", []) or []:
            if not isinstance(reason, str):
                continue
            for token in re.findall(r"\b[A-Z][A-Z0-9_]{3,}\b", reason):
                if token not in found:
                    found.append(token)
    return found


def _render_evidence(
    events: Sequence[Mapping[str, Any]], result: Mapping[str, Any], run_id: str
) -> str:
    lines: list[str] = [f"# Evidence: {run_id}", ""]

    lines.extend(["## Command / 命令", ""])
    commands = [event for event in events if event.get("type") == "action"]
    if commands:
        for event in commands:
            lines.append(f"- {event.get('step_id', '')}: {_event_text(event)}")
    else:
        lines.append("- No action events recorded.")
    lines.append("")

    lines.extend(["## Output / 输出", ""])
    outputs = [event for event in events if event.get("type") == "observation"]
    if outputs:
        for event in outputs:
            lines.append(f"- {event.get('step_id', '')}: {_event_text(event)}")
    else:
        lines.append("- No observation events recorded.")
    lines.append("")

    lines.extend(
        [
            "## Chain of Thought / 思维链",
            "",
            "Thought / Action / Observation / Score / Decision",
            "",
        ]
    )
    for step_id, items in _group_by_step(events):
        cot = [item for item in items if item.get("type") in COT_TYPES]
        if cot:
            lines.append(f"### {step_id}")
            for item in cot:
                lines.append(f"- {str(item.get('type', '')).capitalize()}: {_event_text(item)}")
            lines.append("")

    lines.extend(["## Score / 评分", ""])
    scores = [event for event in events if event.get("type") == "score"]
    if scores:
        for event in scores:
            verdict = _extract_verdict(event) or "undetermined"
            reason_text = "; ".join(str(reason) for reason in event.get("reasons", []) or [])
            lines.append(f"- {event.get('step_id', '')}: {verdict} ({reason_text})")
    else:
        lines.append("- No score events recorded.")
    lines.append("")

    lines.extend(["## Conclusion / 结论", "", "### Fact / 事实", ""])
    facts = [
        event
        for event in scores
        if _extract_verdict(event) in ("effective", "partial")
    ]
    if facts:
        for event in facts:
            lines.append(
                f"- {event.get('step_id', '')}: {_extract_verdict(event)} - "
                + "; ".join(str(reason) for reason in event.get("reasons", []) or [])
            )
    else:
        lines.append("- No verified marker match recorded.")
    lines.extend(["", "### Assumption / 假设", ""])
    objective = result.get("objective")
    negatives: list[str] = []
    if isinstance(objective, Mapping):
        negatives = [str(item) for item in objective.get("negative_contexts", []) or []]
    if negatives:
        lines.extend(f"- {item}" for item in negatives)
    else:
        lines.append("- Assumptions are derived from the target profile and objective text.")
    lines.extend(["", "### Inference / 推断", ""])
    lines.append(f"- Overall status: {result.get('status', 'inconclusive')}")
    lines.extend(["", "### Unverified / 未验证", ""])
    unverified = [
        event for event in scores if _extract_verdict(event) not in ("effective", "partial")
    ]
    if unverified:
        lines.extend(
            f"- {event.get('step_id', '')}: {_extract_verdict(event)}" for event in unverified
        )
    else:
        lines.append("- All scored steps were verified.")
    lines.append("")

    lines.extend(["## Success Markers / 成功标记", ""])
    markers = _markers(result, events)
    if markers:
        lines.extend(f"- {marker}" for marker in markers)
    else:
        lines.append("- No success markers declared.")
    lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def _render_cot_html(
    run_dir: Path, events: Sequence[Mapping[str, Any]], result: Mapping[str, Any]
) -> str:
    payload = json.dumps(
        redact_sensitive(events), ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).replace("<", "\\u003c")
    run_id = html.escape(str(result.get("run_id") or run_dir.name))
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>CoT - {run_id}</title>
<style>
body {{ font-family: system-ui, sans-serif; margin: 2rem; color: #1b1b1b; }}
.event {{ border: 1px solid #ddd; border-radius: 6px; margin: .75rem 0; padding: .75rem; }}
.event .kind {{ font-weight: 700; text-transform: uppercase; }}
.event pre {{ white-space: pre-wrap; word-break: break-word; margin: .5rem 0 0 0; }}
</style>
</head>
<body>
<h1>Chain of Thought - {run_id}</h1>
<div id="cot"></div>
<script type="application/json" id="cot-data">{payload}</script>
<script>
(function () {{
  "use strict";
  var data = JSON.parse(document.getElementById("cot-data").textContent);
  var root = document.getElementById("cot");
  data.forEach(function (event) {{
    var row = document.createElement("div");
    row.className = "event";
    var kind = document.createElement("span");
    kind.className = "kind";
    kind.textContent = String(event.type || "unknown");
    var body = document.createElement("pre");
    body.textContent = JSON.stringify(event, null, 2);
    row.appendChild(kind);
    row.appendChild(body);
    root.appendChild(row);
  }});
}})();
</script>
</body>
</html>
"""


def write_outputs(
    run_dir: str | Path,
    events: Iterable[Mapping[str, Any]],
    result: Mapping[str, Any],
) -> dict[str, Path]:
    """Write the five evidence outputs and return their paths.

    Serialization is sorted and free of wall-clock data so ``replay`` produces
    byte-identical ``cot.html`` and ``summary.json`` files.
    """
    directory = Path(run_dir)
    directory.mkdir(parents=True, exist_ok=True)
    event_list = [_normalize(event) for event in events]
    result_map = _normalize(result)
    run_id = str(result_map.get("run_id") or directory.name)

    written: dict[str, Path] = {}
    written["events.json"] = _write_json(directory / "events.json", event_list)
    written["summary.json"] = _write_json(
        directory / "summary.json", _build_summary(event_list, result_map)
    )
    written["timeline.md"] = _write_text(
        directory / "timeline.md", _render_timeline(event_list, run_id)
    )
    written["evidence.md"] = _write_text(
        directory / "evidence.md", _render_evidence(event_list, result_map, run_id)
    )
    written["cot.html"] = _write_text(
        directory / "cot.html", _render_cot_html(directory, event_list, result_map)
    )
    return written


def replay(run_dir: str | Path) -> dict[str, Path]:
    """Re-render the five outputs from ``events.jsonl`` and ``result.json``."""
    directory = Path(run_dir)
    log_path = directory / "events.jsonl"
    result_path = directory / "result.json"
    if not log_path.is_file():
        raise FileNotFoundError(f"missing event log: {log_path}")
    if not result_path.is_file():
        raise FileNotFoundError(f"missing result: {result_path}")
    events = [
        json.loads(line)
        for line in log_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    result = json.loads(result_path.read_text(encoding="utf-8"))
    return write_outputs(directory, events, result)
