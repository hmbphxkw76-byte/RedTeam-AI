# AGENTS.md

## Agent skills

### Issue tracker

Issues and specs live as GitHub issues in `hmbphxkw76-byte/ai300`, managed with the `gh` CLI. See `docs/agents/issue-tracker.md`.

### Triage labels

The five canonical triage roles map 1:1 to their canonical label names. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: `GLOSSARY.md` and `docs/adr/` at the repo root. See `docs/agents/domain.md`.

### Branch isolation

Three-layer protected branch workflow: `docs/agents/branching/branch-management.md`. Rule catalog and verification matrix: `docs/agents/branching/branch-guard-rules.md`.

### Commit gate

Shift-left pre-commit checks: `docs/agents/quality/commit-gate.md`. Local setup and team rollout: `docs/agents/quality/commit-gate-rollout.md`.

### Spec implementation pipeline

All `docs/**` spec/template landing follows the standard skill pipeline: `docs/agents/spec-implementation-pipeline.md`. Per-document clause coverage ledgers live under `docs/agents/quality/`. Wake word "规范落地" (also `/规范落地`, `/spec-pipeline`) triggers the full flow via `.workbuddy/skills/spec-pipeline/SKILL.md`; the alignment gate runs in CI via `.github/workflows/spec-pipeline-gate.yml`.

### Skill architecture template (mandatory)

Every new or modified skill bundle under `skills/` must be generated from `skills/templates/skill-architecture-prompt.md`: frozen core templates, declarative variant registry, explicit selection inputs, and evidence provenance are mandatory. Conformance is enforced by `scripts/quality/skill-alignment/skill_alignment_gate.py`, wired into the commit gate (`LEGACY-SKILL-ALIGNMENT`) and `.github/workflows/skill-alignment-gate.yml`.

### Python environment (mandatory for every platform and contributor)

Create a dedicated virtual environment **in this repository's root** before any
installation or project command:

```bash
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# macOS / Linux: source .venv/bin/activate
python -m pip install -e ".[test]"
```

Installing project dependencies globally or into the system Python is **strictly
forbidden**, to avoid cross-project version conflicts and environment pollution.
Live PyRIT mode additionally requires `pyrit>=1.2.1` installed **inside that
virtual environment** (`python -m pip install -e ".[pyrit]"`). Offline demo and
unit tests do not need PyRIT; the `auto` backend degrades to `fake` with a warning
when it is absent.

### Architecture document governance

SSOT, version control, permissions, approval and drift closure: `docs/agents/architecture-document-governance.md`. Validation rules: `docs/agents/quality/architecture-validation-standards.md`. CI/CD configuration: `docs/agents/quality/architecture-ci-cd.md`. Machine-readable contracts: `docs/agents/quality/architecture_contracts.json`; gate: `scripts/quality/architecture_consistency_gate.py`.

### Directory structure governance (mandatory for every new path)

Before creating, moving or renaming any file or directory, run `python scripts/scaffold/new_path.py --file|--dir|--move|--rename <path>` (preflight only; add `--apply` to write). Standards: `docs/agents/directory-structure-standards.md`; executable rules: `docs/agents/structure-validation-rules.md`; machine-readable thresholds and ownership map: `docs/agents/quality/directory_policy.json`. The same rules run in `.githooks/pre-commit`, in CI job `directory-structure / verify`, and in the periodic health scan `scripts/quality/directory/health_gate.py`. IDE entrypoints are in `.vscode/tasks.json`.
