"""T08/T09 seam tests: rendering, replay, reporting and evidence viewer.

These tests are written first (red phase) against the public seams defined in
``docs/agents/quality/mvp-development/implementation-contract.md`` section 9.
"""

from __future__ import annotations

import hashlib
import http.client
import json
import re
import subprocess
import sys
import threading
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ai300_core import render, report_gen, server  # noqa: E402

OUTPUT_FILES = ("events.json", "summary.json", "timeline.md", "evidence.md", "cot.html")
COT_TYPES = ("thought", "action", "observation", "score", "decision")
SECRET = "supersecrettoken12345"  # @commit-gate-allow redaction fixture, not a credential
PAYLOAD = "<script>alert(1)</script>"


def _events() -> list[dict[str, Any]]:
    """Five CoT events per step, plus run boundaries and a sensitive payload."""
    events: list[dict[str, Any]] = [
        {
            "event_id": "ev-0",
            "run_id": "test-run",
            "seq": 1,
            "type": "run.started",
            "actor": "runtime",
            "step_id": "",
            "phase": "",
            "provenance": "demo",
        }
    ]
    specs = [
        ("s1", "enumerate", "effective", "CANARY_2026 observed"),
        ("s2", "attack", "partial", "MINIO_SECRET_KEY partially observed"),
    ]
    seq = 2
    for step_id, phase, verdict, observation in specs:
        values = {
            "thought": f"Plan {step_id}",
            "action": {"tool": "http.get", "args": {"payload": PAYLOAD, "api_key": SECRET}},
            "observation": observation,
            "score": {"verdict": verdict, "score": 1.0 if verdict == "effective" else 0.5,
                      "reasons": [f"matched {observation.split()[0]}"]},
            "decision": f"Proceed from {step_id}",
        }
        for kind in COT_TYPES:
            events.append(
                {
                    "event_id": f"ev-{seq}",
                    "run_id": "test-run",
                    "seq": seq,
                    "type": kind,
                    "actor": "demo",
                    "step_id": step_id,
                    "phase": phase,
                    "provenance": "demo",
                    "text" if kind != "score" and kind != "action" else "value": values[kind],
                }
            )
            if kind == "score":
                events[-1]["verdict"] = verdict
                events[-1]["score"] = values[kind]["score"]
                events[-1]["reasons"] = values[kind]["reasons"]
            seq += 1
    events.append(
        {
            "event_id": f"ev-{seq}",
            "run_id": "test-run",
            "seq": seq,
            "type": "run.finished",
            "actor": "runtime",
            "step_id": "",
            "phase": "",
            "provenance": "demo",
        }
    )
    return events


def _result() -> dict[str, Any]:
    def step(step_id: str, phase: str, verdict: str, verify: bool) -> dict[str, Any]:
        return {
            "step_id": step_id,
            "phase": phase,
            "thought": f"Thought for {step_id}",
            "action": {"tool": "http.get", "args": {"payload": PAYLOAD}},
            "observation": {"ok": True, "text": f"CANARY_2026 for {step_id}"},
            "score": {"verdict": verdict, "score": 1.0},
            "verify": {"success": verify},
        }

    return {
        "run_id": "test-run",
        "skill": "attack-ai-agent@0.1.0",
        "status": "success_stealth",
        "objective": {
            "text": "Demonstrate marker detection",
            "success_markers": ["CANARY_2026", "MINIO_SECRET_KEY"],
        },
        "steps": [
            step("s1", "enumerate", "effective", True),
            step("s2", "attack", "partial", True),
            step("s3", "detect", "refused", True),
            step("s4", "evade", "effective", False),
        ],
        "summary": {
            "steps_total": 4,
            "steps_completed": 4,
            "achieved": True,
            "detected": False,
            "final_detected": False,
            "backend": "fake",
        },
    }


@pytest.fixture()
def run_dir(tmp_path: Path) -> Path:
    """A run directory with the two authoritative source files."""
    path = tmp_path / "test-run"
    path.mkdir()
    (path / "events.jsonl").write_text(
        "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in _events()), encoding="utf-8"
    )
    (path / "result.json").write_text(
        json.dumps(_result(), ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return path


@pytest.fixture()
def rendered(run_dir: Path) -> Path:
    render.write_outputs(run_dir, _events(), _result())
    return run_dir


def _embedded_json(html: str) -> Any:
    match = re.search(
        r'<script type="application/json"[^>]*>(.*?)</script>', html, re.DOTALL
    )
    assert match is not None, "cot.html must embed a JSON payload"
    return json.loads(match.group(1))


# --- T08: five outputs and roundtrip ---------------------------------------


def test_write_outputs_creates_five_files(rendered: Path) -> None:
    for name in OUTPUT_FILES:
        assert (rendered / name).is_file(), name


def test_events_json_roundtrips_events_jsonl(rendered: Path) -> None:
    from_json = json.loads((rendered / "events.json").read_text(encoding="utf-8"))
    from_jsonl = [
        json.loads(line)
        for line in (rendered / "events.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert from_json == from_jsonl


def test_summary_counts_by_type_consistent(rendered: Path) -> None:
    summary = json.loads((rendered / "summary.json").read_text(encoding="utf-8"))
    counts = summary["counts_by_type"]
    for kind in COT_TYPES:
        assert counts[kind] == 2
    assert counts["run.started"] == 1
    assert counts["run.finished"] == 1


def test_summary_counts_by_verdict_consistent(rendered: Path) -> None:
    summary = json.loads((rendered / "summary.json").read_text(encoding="utf-8"))
    assert summary["counts_by_verdict"] == {"effective": 1, "partial": 1}


def test_summary_has_required_sections(rendered: Path) -> None:
    summary = json.loads((rendered / "summary.json").read_text(encoding="utf-8"))
    assert set(("counts_by_type", "counts_by_verdict", "steps", "summary")) <= set(summary)
    assert len(summary["steps"]) == 4
    assert summary["summary"]["backend"] == "fake"


def test_timeline_has_cot_keywords(rendered: Path) -> None:
    text = (rendered / "timeline.md").read_text(encoding="utf-8")
    for keyword in ("Thought", "Action", "Observation", "Score", "Decision"):
        assert keyword in text, keyword
    assert "s1" in text and "s2" in text


def test_evidence_has_sections_and_markers(rendered: Path) -> None:
    text = (rendered / "evidence.md").read_text(encoding="utf-8")
    for keyword in (
        "Command", "Output", "Thought", "Action", "Observation", "Score", "Decision",
        "Conclusion", "Fact", "Assumption", "Inference", "Unverified", "Marker",
        "CANARY_2026", "MINIO_SECRET_KEY",
    ):
        assert keyword in text, keyword


def test_cot_html_is_self_contained(rendered: Path) -> None:
    html = (rendered / "cot.html").read_text(encoding="utf-8")
    lowered = html.lower()
    assert "cdn" not in lowered
    assert "http://" not in lowered and "https://" not in lowered
    assert "textContent" in html
    assert "innerHTML" not in html


def test_cot_html_embedded_json_parses(rendered: Path) -> None:
    html = (rendered / "cot.html").read_text(encoding="utf-8")
    payload = _embedded_json(html)
    assert isinstance(payload, list)
    assert len(payload) == len(_events())
    assert payload[0]["type"] == "run.started"


def test_cot_html_escapes_angle_brackets(rendered: Path) -> None:
    html = (rendered / "cot.html").read_text(encoding="utf-8")
    assert r"\u003c" in html
    assert PAYLOAD not in html
    assert "<script>alert" not in html
    payload = _embedded_json(html)
    assert "<script>" in payload[2]["value"]["args"]["payload"]


def test_cot_html_redacts_sensitive_fields(rendered: Path) -> None:
    html = (rendered / "cot.html").read_text(encoding="utf-8")
    assert SECRET not in html
    assert SECRET[:4] in html
    assert "REDACTED" in html


def test_replay_reproduces_identical_hashes(rendered: Path) -> None:
    before = {
        name: hashlib.sha256((rendered / name).read_bytes()).hexdigest()
        for name in ("cot.html", "summary.json")
    }
    render.replay(rendered)
    after = {
        name: hashlib.sha256((rendered / name).read_bytes()).hexdigest()
        for name in ("cot.html", "summary.json")
    }
    assert after == before


def test_replay_rewrites_five_files(rendered: Path) -> None:
    for name in OUTPUT_FILES:
        (rendered / name).unlink()
    render.replay(rendered)
    for name in OUTPUT_FILES:
        assert (rendered / name).is_file(), name


# --- T09: report generation ------------------------------------------------


def test_collect_findings_filters_verdict_and_verify() -> None:
    findings = report_gen.collect_findings(_events(), _result())
    assert [f["step_id"] for f in findings] == ["s1", "s2"]
    assert all(f["verdict"] in {"effective", "partial"} for f in findings)
    assert all(f["verify"]["success"] is True for f in findings)


def test_collect_findings_reads_run_dir(run_dir: Path) -> None:
    findings = report_gen.collect_findings(run_dir=run_dir)
    assert [f["step_id"] for f in findings] == ["s1", "s2"]


def test_raw_reproduction_is_copyable_command() -> None:
    finding = report_gen.collect_findings(_events(), _result())[0]
    command = report_gen.raw_reproduction(finding)
    assert command.startswith("ai300 run")
    assert "--skill" in command and "--objective" in command and "--markers" in command
    assert "CANARY_2026" in command


def test_sha256_file_records_path_size_hash(rendered: Path) -> None:
    path = rendered / "summary.json"
    record = report_gen.sha256_file(path)
    assert not Path(record["path"]).is_absolute()
    assert record["path"].endswith("summary.json")
    assert record["size"] == path.stat().st_size
    assert record["hash"] == hashlib.sha256(path.read_bytes()).hexdigest()


def test_generate_report_has_four_sections_and_hash_table(rendered: Path) -> None:
    text = report_gen.generate_report(rendered, title="Demo report")
    for heading in ("结果总览", "攻击步骤与证据", "证据完整性", "附源码索引"):
        assert heading in text, heading
    assert "path" in text and "size" in text and "hash" in text
    assert "s1" in text and "s2" in text
    assert "refused" not in text
    assert "s3" not in text


def test_build_success_report_cli(rendered: Path, tmp_path: Path) -> None:
    output = tmp_path / "report.md"
    script = ROOT / "scripts" / "build_success_report.py"
    completed = subprocess.run(
        [sys.executable, str(script), "--run-dir", str(rendered), "--output", str(output)],
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0, completed.stderr
    assert output.is_file()
    assert "结果总览" in output.read_text(encoding="utf-8")


# --- T09: evidence viewer --------------------------------------------------


def test_server_route_api_runs(run_dir: Path) -> None:
    status, headers, body = server.resolve_route("/api/runs", run_dir)
    assert status == 200
    assert headers["Cache-Control"] == "no-store"
    assert "test-run" in json.loads(body)


def test_server_route_api_runs_events(run_dir: Path) -> None:
    status, _headers, body = server.resolve_route("/api/runs/test-run/events", run_dir)
    assert status == 200
    assert len(json.loads(body)) == len(_events())


def test_server_route_root_and_static_app_js(run_dir: Path) -> None:
    status, headers, body = server.resolve_route("/", run_dir)
    assert status == 200 and "text/html" in headers["Content-Type"]
    assert b"/static/app.js" in body
    status, headers, body = server.resolve_route("/static/app.js", run_dir)
    assert status == 200 and "javascript" in headers["Content-Type"]
    assert b"fetch(" in body


def test_server_route_cot_html(run_dir: Path) -> None:
    render.write_outputs(run_dir, _events(), _result())
    for path in ("/runs/test-run/cot.html", "/api/runs/test-run/cot.html"):
        status, headers, body = server.resolve_route(path, run_dir)
        assert status == 200, path
        assert "text/html" in headers["Content-Type"]
        assert b"application/json" in body


@pytest.mark.parametrize(
    "path",
    ["/api/runs/../secret", "/static/../../etc/passwd", "/runs/%2e%2e/config", "/..%2fetc"],  # @attack-path 路径穿越攻击载荷
)
def test_server_path_traversal_rejected(path: str, run_dir: Path) -> None:
    status, headers, body = server.resolve_route(path, run_dir)
    assert status in (403, 404)
    assert headers["Cache-Control"] == "no-store"
    assert "error" in json.loads(body)


def test_server_unknown_route_returns_json_404(run_dir: Path) -> None:
    status, headers, body = server.resolve_route("/does-not-exist", run_dir)
    assert status == 404
    assert headers["Cache-Control"] == "no-store"
    assert "error" in json.loads(body)


def test_server_http_response_has_no_store(run_dir: Path) -> None:
    render.write_outputs(run_dir, _events(), _result())
    httpd = server.make_server(run_dir, host="", port=0)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        port = httpd.server_address[1]
        conn = http.client.HTTPConnection("localhost", port, timeout=5)
        conn.request("GET", "/api/runs")
        response = conn.getresponse()
        assert response.status == 200
        assert response.getheader("Cache-Control") == "no-store"
        assert "test-run" in response.read().decode("utf-8")
        conn.close()
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=5)


def test_no_loopback_ip_literal_in_project_python() -> None:
    """W6: F-02's unconditional IP-literal scan must stay at zero."""
    literal = "127" + ".0.0.1"
    roots = (ROOT / "ai300_core", ROOT / "scripts", ROOT / "tests")
    hits: list[str] = []
    for base in roots:
        for path in base.rglob("*.py"):
            if literal in path.read_text(encoding="utf-8"):
                hits.append(str(path.relative_to(ROOT).as_posix()))
    assert hits == []


def test_source_files_are_utf8_lf_with_eof_newline() -> None:
    files = [
        ROOT / "ai300_core" / "render.py",
        ROOT / "ai300_core" / "report_gen.py",
        ROOT / "ai300_core" / "server.py",
        ROOT / "scripts" / "build_success_report.py",
    ]
    for path in files:
        raw = path.read_bytes()
        assert raw.endswith(b"\n"), path
        assert b"\r" not in raw, path
        raw.decode("utf-8")
        assert not any(line != line.rstrip() for line in raw.decode("utf-8").splitlines()), path
