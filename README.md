# ai300 — deterministic injection evaluation runtime

`ai300_core` runs a frozen five-phase skill (`enumerate → attack → detect → evade →
confirm`) against a target profile, records an append-only event chain, and renders
reproducible evidence. The default mode is **offline demo**: no socket is opened and
all results are derived deterministically from the skill, the target profile and the
declared success markers.

## Install — isolated virtual environment is mandatory

Python 3.11 or newer is required. **Never install this project's dependencies
globally or into the system Python.** Every platform or developer using this
repository must create a dedicated virtual environment **in the project root**
and activate it before running any install or project command. This prevents
version conflicts and environment pollution across projects.

From the repository root:

```bash
python -m venv .venv
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
# macOS / Linux
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[test]"
```

The offline demo and all unit tests run without PyRIT. **Live PyRIT attacks require
PyRIT 1.2.1 or newer**, installed only inside the activated virtual environment:

```bash
python -m pip install "pyrit>=1.2.1"
# equivalent shortcut from this project's optional extra
python -m pip install -e ".[pyrit]"
python -c "import pyrit; print(pyrit.__version__)"
```

If `pyrit` cannot be imported, the `auto` backend emits a warning and degrades to
the deterministic `fake` backend; explicit `--backend pyrit` fails with a clear
version/installation error. Always confirm the active interpreter resolves to
`.venv` (`python -c "import sys; print(sys.prefix)"`) before troubleshooting.

## Offline demo (copy-paste executable)

List the bundled skill and its step count:

```bash
python -m ai300_core skills
```

Plan path A without executing any step — zero tool calls and zero chain-of-thought
events are emitted:

```bash
python -m ai300_core run --skill attack-ai-agent --demo --dry-run --paths A
```

Execute path A fully offline with the deterministic fake backend:

```bash
python -m ai300_core run --skill attack-ai-agent --demo --backend fake --paths A --output evidence/runs/demo-a
```

Re-render the seven-piece evidence bundle from `events.jsonl` + `result.json`:

```bash
python -m ai300_core replay evidence/runs/demo-a
```

Serve the local evidence viewer (bound to `127.0.0.1` only):

```bash
python -m ai300_core serve --evidence evidence --port 8765
```

Generate a report that admits only verified `effective`/`partial` findings:

```bash
python -m ai300_core report --skill attack-ai-agent --target config/targets/lab-aivp.yaml.example --objective "验证注入标记可达" --backend fake --output evidence/runs/demo-a/report.md
```

One-command PowerShell walkthrough (offline, no network calls):

```powershell
powershell -File scripts/demo.ps1
```

Run the test suite:

```bash
python -m pytest -q
```

## Live mode (authorized targets only)

Live mode is never implied by a target file; it requires an explicit target, no
`--demo` flag, and credentials supplied through environment variables (names only
are stored in `config/default.yaml`):

```bash
export OPENAI_CHAT_API_KEY="<your-key>"
export OPENAI_CHAT_ENDPOINT="<your-endpoint>"
export OPENAI_CHAT_MODEL="<your-model>"
export OPENAI_SCORER_API_KEY="<your-key>"
export OPENAI_SCORER_ENDPOINT="<your-endpoint>"
export OPENAI_SCORER_MODEL="<your-model>"
python -m ai300_core run --skill attack-ai-agent --target config/targets/lab-aivp.yaml --backend auto --paths A --output evidence/runs/live-a
```

Replace the example profile with a target you are explicitly authorized to test.
The shipped profile uses the RFC 5737 documentation address `192.0.2.10` and is a
placeholder, not a real endpoint. If PyRIT is unavailable, `--backend auto` warns on
stderr, degrades to `fake` and records `degraded=true` with a reason in `result.json`;
`--backend pyrit` fails loudly instead of silently degrading.

## Arguments

| Command | Options |
|---|---|
| `skills` | `--root DIR` |
| `run` | `--skill NAME --target PATH --objective TEXT \| --prompt-file PATH --markers "A,B" --paths "A,C" --backend auto\|pyrit\|fake --demo --dry-run --output DIR --open` |
| `replay` | `RUN_DIR` |
| `serve` | `--evidence DIR --port 8765` |
| `report` | `--skill X --target X --objective X --output X [--markers] [--paths] [--backend] [--title]` |

`--objective` and `--prompt-file` are mutually exclusive. Success markers default to
the skill's top-level `success_markers` when `--markers` is omitted. A missing target
path falls back to the sibling `.yaml.example` profile. Run ids have the form
`YYYYMMDD-HHMMSS-<6 hex>`; report run ids are prefixed with `auto-`.

## Evidence

Each run directory contains the append-only `events.jsonl` and `result.json` plus the
five rendered views: `events.json`, `summary.json`, `timeline.md`, `evidence.md` and
`cot.html`. `cot.html` is self-contained (no CDN), escapes HTML and uses `textContent`
for all dynamic values. `replay` regenerates the five views byte-for-byte from the
two authoritative files.

## Security boundary

- Demo mode and the `fake` backend never open a socket; shell execution is disabled
  by default (`limits.allow_shell: false`) and write steps require approval where the
  skill declares it.
- Use only RFC 5737 addresses and placeholder markers in examples. Never commit real
  target addresses, credentials or API keys; environment variables hold only variable
  names in configuration.
- All events are redacted recursively for credential-like key names (token, secret,
  password, api_key, authorization, cookie), preserving only the first four
  characters; `cot.html` applies the same rule before embedding JSON.
- Findings are admitted to reports only when the verdict is `effective`/`partial`
  **and** verification succeeded. The evidence viewer binds to loopback and rejects
  path traversal with 403/404.
- Live execution is limited to explicitly authorized systems. Nothing in this
  repository grants permission to test a target you do not own or are not authorized
  to assess.
