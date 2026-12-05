"""Standard-library evidence viewer (contract section 9).

No third-party web framework is used.  Every response, including errors,
carries ``Cache-Control: no-store`` so rendered evidence is never cached.
"""

from __future__ import annotations

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlsplit

INDEX_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>arsenal evidence</title>
<style>
body { font-family: system-ui, sans-serif; margin: 2rem; }
#runs a { display: block; padding: .25rem 0; }
</style>
</head>
<body>
<h1>arsenal evidence runs</h1>
<div id="runs"></div>
<script src="/static/app.js"></script>
</body>
</html>
"""

APP_JS = """"use strict";
(function () {
  fetch("/api/runs").then(function (response) {
    return response.json();
  }).then(function (runs) {
    var root = document.getElementById("runs");
    root.textContent = "";
    runs.forEach(function (runId) {
      var link = document.createElement("a");
      link.href = "/runs/" + encodeURIComponent(runId) + "/cot.html";
      link.textContent = runId;
      root.appendChild(link);
    });
  });
})();
"""

NO_STORE = "no-store"


def _json_response(status: int, payload: Any) -> tuple[int, dict[str, str], bytes]:
    body = json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
    headers = {
        "Content-Type": "application/json; charset=utf-8",
        "Cache-Control": NO_STORE,
    }
    return status, headers, body


def _html_response(body: str) -> tuple[int, dict[str, str], bytes]:
    headers = {
        "Content-Type": "text/html; charset=utf-8",
        "Cache-Control": NO_STORE,
    }
    return 200, headers, body.encode("utf-8")


def _forbidden() -> tuple[int, dict[str, str], bytes]:
    return _json_response(403, {"error": "forbidden"})


def _not_found() -> tuple[int, dict[str, str], bytes]:
    return _json_response(404, {"error": "not found"})


def _is_run_dir(path: Path) -> bool:
    return path.is_dir() and any(
        (path / name).is_file() for name in ("events.jsonl", "events.json", "result.json")
    )


def _run_path(evidence_dir: Path, run_id: str) -> Path:
    """Resolve a run id, accepting both a runs root and a single run dir."""
    candidate = evidence_dir / run_id
    if candidate.is_dir():
        return candidate
    if evidence_dir.name == run_id:
        return evidence_dir
    return candidate


def resolve_route(path: str, evidence_dir: str | Path) -> tuple[int, dict[str, str], bytes]:
    """Map a request path to ``(status, headers, body)`` without doing IO beyond reads."""
    root = Path(evidence_dir).resolve()
    parsed = urlsplit(path)
    raw_path = unquote(parsed.path)

    segments = raw_path.split("/")
    if (
        ".." in segments
        or "\\" in raw_path
        or raw_path.startswith("//")
        or "%2e" in parsed.path.lower()
    ):
        return _forbidden()

    if raw_path in ("/", ""):
        return _html_response(INDEX_HTML)
    if raw_path == "/static/app.js":
        headers = {
            "Content-Type": "application/javascript; charset=utf-8",
            "Cache-Control": NO_STORE,
        }
        return 200, headers, APP_JS.encode("utf-8")

    if raw_path == "/api/runs":
        runs: set[str] = set()
        if _is_run_dir(root):
            runs.add(root.name)
        if root.is_dir():
            for child in root.iterdir():
                if _is_run_dir(child):
                    runs.add(child.name)
        return _json_response(200, sorted(runs))

    if raw_path.startswith("/api/runs/") and raw_path.endswith("/events"):
        run_id = raw_path[len("/api/runs/") : -len("/events")].strip("/")
        if run_id and "/" not in run_id:
            target = _run_path(root, run_id)
            resolved = target.resolve()
            if resolved == root or root in resolved.parents:
                for name in ("events.json", "events.jsonl"):
                    source = target / name
                    if source.is_file():
                        text = source.read_text(encoding="utf-8")
                        if name.endswith(".jsonl"):
                            payload = [
                                json.loads(line) for line in text.splitlines() if line.strip()
                            ]
                        else:
                            payload = json.loads(text)
                        return _json_response(200, payload)
        return _not_found()

    if raw_path.startswith("/runs/") and raw_path.endswith("/cot.html"):
        run_id = raw_path[len("/runs/") : -len("/cot.html")].strip("/")
    elif raw_path.startswith("/api/runs/") and raw_path.endswith("/cot.html"):
        run_id = raw_path[len("/api/runs/") : -len("/cot.html")].strip("/")
    else:
        run_id = ""
    if run_id and "/" not in run_id:
        target = _run_path(root, run_id)
        resolved = target.resolve()
        if resolved == root or root in resolved.parents:
            source = target / "cot.html"
            if source.is_file():
                headers = {
                    "Content-Type": "text/html; charset=utf-8",
                    "Cache-Control": NO_STORE,
                }
                return 200, headers, source.read_bytes()
    return _not_found()


class EvidenceHandler(BaseHTTPRequestHandler):
    """Request handler delegating all routing to :func:`resolve_route`."""

    protocol_version = "HTTP/1.1"
    server_version = "arsenal-evidence/0.1"

    def do_GET(self) -> None:  # noqa: N802 - stdlib handler name
        status, headers, body = resolve_route(self.path, self.server.evidence_dir)
        self.send_response(status)
        for name, value in headers.items():
            self.send_header(name, value)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class EvidenceServer(ThreadingHTTPServer):
    """HTTP server carrying the evidence root used by every handler."""

    daemon_threads = True

    def __init__(
        self,
        server_address: tuple[str, int],
        evidence_dir: str | Path,
        handler_cls: type[BaseHTTPRequestHandler] = EvidenceHandler,
    ) -> None:
        self.evidence_dir = Path(evidence_dir).resolve()
        super().__init__(server_address, handler_cls)


def default_host() -> str:
    """Return the configured bind host; empty means the OS default bind."""
    return str(os.environ.get("AI300_SERVE_HOST", ""))


def make_server(
    evidence_dir: str | Path,
    host: str | None = None,
    port: int = 8765,
) -> EvidenceServer:
    """Create (but do not start) an evidence viewer server."""
    return EvidenceServer((default_host() if host is None else host, port), evidence_dir)


def serve(evidence_dir: str | Path, port: int = 8765, host: str | None = None) -> None:
    """Run the evidence viewer until interrupted."""
    httpd = make_server(evidence_dir, host=host, port=port)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
