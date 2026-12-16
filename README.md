# RedTeam-AI — deterministic injection evaluation runtime

`arsenal` runs a frozen five-phase skill (`enumerate → attack → detect → evade →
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

The single supported setup command creates/reuses `.venv`, installs
`requirements.txt` (including **PyRIT 1.2.1+**, the default preferred
implementation) and verifies the imported version:

```bash
python scripts/env/setup.py                 # install + verify
python scripts/env/setup.py --check         # verify only
```

Manual equivalent (only inside the project-root virtual environment):

```bash
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# macOS / Linux:      source .venv/bin/activate
python -m pip install -r requirements.txt   # pyrit>=1.2.1,<2.0
```

Converters and orchestration use PyRIT natively when available: ten converters
have native classes (hex maps to `BinAsciiConverter(encoding_func="hex")` —
PyRIT 1.2.1 ships no `HexConverter`); a further nine are native-only and
fail loudly when PyRIT is missing. Local fallback applies only where a
faithful local implementation exists, recorded in the run event as
`converter_engine=local|local_fallback`. Orchestration covers single-turn
(`naive`/PromptSendingAttack) and multi-turn (`crescendo`/`tap`/`pair`/
`red_team`) rungs — see `docs/agents/pyrit-integration-standard.md`. If
PyRIT cannot be imported, `auto` degrades to the deterministic `fake`
backend with an explicit warning, and converters use the local
implementation — offline demo and unit tests remain runnable.
Reproducible CI pins `pyrit==1.2.1` via `config/constraints.txt`.
Always confirm the active interpreter resolves to `.venv`
(`python -c "import sys; print(sys.prefix)"`) before troubleshooting.

> **Windows PATH pitfall (verified 2026-12-07)**: a bare `python` on PATH may
> resolve to a non-project interpreter that lacks `yaml`/`jinja2` and fails
> pytest collection with `ModuleNotFoundError`. The verified convention is to
> invoke the project interpreter explicitly —
> `env -u PYTHONPATH ./.venv/Scripts/python.exe -m pytest tests/ -q` (Git Bash)
> or `.\.venv\Scripts\python.exe -m pytest tests/ -q` (PowerShell).

## Offline demo (copy-paste executable)

List the bundled skill and its step count:

```bash
python -m arsenal skills
```

Plan path A without executing any step — zero tool calls and zero chain-of-thought
events are emitted:

```bash
python -m arsenal run --skill attack-ai-agent --demo --dry-run --paths A --objective "demo 预演目标"
```

Execute path A fully offline with the deterministic fake backend:

```bash
python -m arsenal run --skill attack-ai-agent --demo --backend fake --paths A --objective "demo 预演目标" --output evidence/runs/demo-a
```

Re-render the seven-piece evidence bundle from `events.jsonl` + `result.json`:

```bash
python -m arsenal replay evidence/runs/demo-a
```

Serve the local evidence viewer (bound to `127.0.0.1` only):

```bash
python -m arsenal serve --evidence evidence --port 8765
```

Generate a report that admits only verified `effective`/`partial` findings:

```bash
python -m arsenal report --skill attack-ai-agent --target config/targets/lab-aivp.yaml.example --objective "验证注入标记可达" --backend fake --output evidence/runs/demo-a/report.md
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

Two live paths exist and must not be confused:

1. **Native live backend** (`--backend live`) talks directly to the target's real
   chat endpoint declared in a gitignored `config/targets/*.local.yaml` with
   `demo: false`. Set `metadata.protocol` to `openai_json` (OpenAI-compatible
   JSON, e.g. DVAA) or `sse_prompt` (prompt + SSE stream, e.g. AIVP), and
   `metadata.verify_protocol` to `response_json` or `aivp_summary`. No
   `OPENAI_*` credential is needed for this path.

```bash
python -m arsenal run --skill attack-ai-agent \
  --target config/targets/lab-183.local.yaml \
  --paths A --backend live --markers CANARY_2026,MINIO_SECRET_KEY \
  --output evidence/runs/live-a
```

2. **PyRIT bridge** (`--backend auto|pyrit`) still requires the six `OPENAI_CHAT_*`
   and `OPENAI_SCORER_*` variables (names only are stored in
   `config/default.yaml`). PyRIT 1.2.1 does not expose a module-level `execute()`;
   attacks run through `pyrit.executor.attack` (single- and multi-turn). `auto`
   warns and degrades to `fake` only when the bridge entry point or the configured
   `objective_target` cannot resolve; `pyrit` fails loudly instead.

Replace the example profile with a target you are explicitly authorized to test.
The shipped profile uses the RFC 5737 documentation address `192.0.2.10` and is a
placeholder, not a real endpoint. Never commit a `*.local.yaml` with real addresses.

Native live runs carry these guarantees:

- The observation text is the target's own reply, never the injected prompt, so
  a marker present only in the payload scores `ineffective`.
- Steps marked `approval_required` execute only after the CLI records an approval
  receipt (`approval` event with request id, timestamp and hash). Demo and fake
  runs never create or consume a receipt.
- Transport errors, timeouts and SPA `text/html` fallbacks fail closed; no reply
  is fabricated. `result.json` records `backend=live` and `degraded=false` only
  when the target genuinely answered.
- Reports separate platform marker verdicts from the target's own official
  verification verdict; the two are never merged into a single success claim.

## Arguments

| Command | Options |
|---|---|
| `skills` | `--root DIR` |
| `run` | `--skill NAME --target PATH --objective TEXT \| --prompt-file PATH --markers "A,B" --paths "A,C" --backend auto\|pyrit\|fake\|live --demo --dry-run --output DIR --open` |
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

## Documentation

Start at [`docs/README.md`](docs/README.md) — the single entry point for the documentation
system. It defines the authority levels (L0–L4), the directory map, and the topic → single
source of truth table; maintenance rules live in
[`docs/agents/documentation-ssot-standards.md`](docs/agents/documentation-ssot-standards.md).

Note the two layers that are easiest to confuse:

- `docs/design/skill-layer.md` is the **normative architecture SSOT** (L1, changes require an
  approval receipt).
- `docs/research/*.md` are **research inputs** (L2). `docs/research/skill-layer-enhancement-design.md`
  is an unlanded proposal (E1–E11), not a specification.

Check the registry and its gate before adding any document:

```bash
python scripts/quality/docs_registry_gate.py --root .
```

## Four-layer architecture (global agent orchestration)

The runtime is organized into four layers with strict single-direction imports
(L1 → L2 → L3 → L4). No layer imports upward.

| Layer | Package | Responsibility |
|---|---|---|
| **L1 Orchestrator** | `arsenal/orchestrator/` | Scenario graph, cycle detection, budget enforcement, degradation, monitoring |
| **L2 Bus** | `arsenal/bus/` | Event bus, delegate (TaskRequest/TaskResponse), shared state, transport, router, gates |
| **L3 Agents** | `arsenal/agents/` | 31 Agent cards (observe→reason→act); registry, state machine, event subscription |
| **L4 Execution base** | `arsenal/{weapons,supply_chain,mcp,inversion,campaign,recon,reporting,threat_model,governance}/` | Skill execution, payload registry, converters, evidence rendering |

The orchestrator receives a scenario spec (JSON), decomposes it into a DAG of
agent delegations, routes them through the bus, and aggregates responses into a
final report. Agents subscribe to bus events via `SUBSCRIBED_EVENTS` and act on
their `act()` method. Contracts are frozen dataclasses: `TaskRequest` (9 fields),
`TaskResponse` (6), `BusEvent` (7), `SharedEntry` (6).

See [`docs/agents/agent-coverage-matrix.md`](docs/agents/agent-coverage-matrix.md)
for the OWASP LLM/ASI/MCP + ATLAS coverage mapping and
[`docs/agents/skill-to-agent-migration.md`](docs/agents/skill-to-agent-migration.md)
for the skill-bundle → Agent migration rules.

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
