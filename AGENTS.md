# AGENTS.md

## Interaction protocol (mandatory for every session)

The following rules apply to every conversation in this repository and take precedence over default assistant behavior. They are mirrored in user-level long-term memory so they remain effective across IDEs and model platforms.

### 1. Default path — prompt polishing / optimization

For any user input that is an **instruction-type command** and does **not** match an exemption in §2, the final output is the **optimized prompt**; the original task is not executed. Apply industry-standard prompt-engineering best practices and satisfy all of the following:

- **Full intent parsing (100%)**: identify the core goal, implicit needs and constraint boundaries from the original input; retain all information with zero omission.
- **Task decomposition**: split complex tasks at independently executable granularity; state each subtask's dependencies and execution order explicitly; form a complete, clear execution chain.
- **Implementation path and standards**: add a concrete implementation route, actionable execution standards and technical requirements; define the operating specification and quality acceptance criteria for every step.
- **Verification and alignment**: add multi-dimensional post-completion verification rules, quantifiable acceptance criteria and a result-alignment mechanism; specify the concrete method for checking output against expectations, with quantifiable validation rules.
- **Ambiguity elimination**: remove ambiguous wording, missed requirements, execution drift and fuzzy boundaries; the optimized instruction must contain no vague expressions and no room for divergent interpretation.
- **Self-sufficiency**: the final optimized prompt must be explicit, complete and actionable enough that the receiving agent can understand the intent exactly and start work immediately without any additional information.

### 2. Exemptions — execute directly, no prompt polishing

- Inputs beginning with `/` (slash or skill commands such as `/spec-pipeline`): skip the polishing flow entirely; execute the corresponding task directly.
- Inputs containing a question mark (`?` or `？`): give the complete answer directly; no prompt polishing.
- Merge, commit, push and all wake-word instructions (e.g. `同清`, `必落`, `全跑`): perform the corresponding operation directly; no prompt polishing.
- Explicit confirmation, e.g. `确认`: execute the most recently output optimized prompt directly; the confirmation itself is never polished.

### 3. Confirmation-driven execution

- The polished prompt is a deliverable only. The underlying task is executed **only after** the user replies with `确认`.
- On `确认`, execute the most recently output optimized prompt in full: honor its decomposition, implementation standards, verification rules and quantifiable acceptance criteria. Do not re-polish, restate or ask for further input.
- If a confirmation message also carries new or modified requirements, treat those parts as a new instruction-type input: polish them, output the revised prompt, and wait for a further `确认` before executing.
- If no optimized prompt precedes a `确认`, ask the user to identify the target prompt before executing.

### 4. Persistence and precedence

- These rules take effect automatically in every subsequent conversation.
- They are stored both here (project-level, cross-IDE via the `AGENTS.md` convention) and in user-level long-term memory (cross-project).
- Any change to these rules must be applied to all copies together.

## Wake-word registry (cross-IDE)

Seven two-character wake words share one grammar: `必研` (research gates G1–G5), `必设` (research→design alignment S0–S7 + design_guard), `必落` (spec-pipeline G0–G9; aliases `规范落地` / `/spec-pipeline`), `同清` (repo sync-clean; aliases `仓库同清` / `仓库同步清理` / `repo-sync-clean`), `全跑` (end-to-end F0–F7 chain), `必审` (prompt audit Steps 0–7), `必治` (deviation→governance loop). Hitting a wake word executes the pipeline directly; see §2 exemptions for questions and `/` commands.

- Full copy-paste prompts (self-contained, IDE/model independent): `docs/agents/prompts/{wake-words/biyan-research-pipeline,wake-words/bishe-design-pipeline,wake-words/biluo-spec-pipeline,wake-words/quanpao-full-chain,wake-words/bishen-prompt-audit,wake-words/bizhi-governance-loop,repo-sync-clean}.md`.
- Orchestration definition and hand-off credentials: `docs/agents/full-chain-pipeline.md` (F0–F7, C1–C3, HF-01–HF-06).
- WorkBuddy-only thin wrappers: `.workbuddy/skills/{biyan,bishe,biluo,tongqing,quanpao,bishen,bizhi}/SKILL.md` (pointers only; cross-IDE use never depends on them).
- Entrance `确认` never pre-exempts the embedded human confirmation points (G2 seam, G3 ticket graph, design_guard approve).

## Planning artifacts isolation (cross-IDE)

Two artifact classes are mutually exclusive and must **never be mixed**:

- **Working / planning artifacts** (过程性文件 — working papers, intermediate products, uncontrolled files): their value is exhausted by the work session or decision that produced them. Stored **only** under `.planning/` (gitignored, never committed, never registered).
- **Engineering artifacts** (工程性文件 — normative documents, controlled documents, deliverables): authoritative, versioned, gate-checked. Stored **only** in controlled locations (`docs/**`, policy JSONs, root contracts) and registered in `docs_registry.json`.

Classification test — apply in order; all three must agree:

1. **Destination**: promotion into the SSOT / controlled system? Engineering = yes; working = no.
2. **Lifecycle**: after delivery, long-term maintenance + version control + gate enforcement required? Engineering = yes; working = no.
3. **Location**: `docs/**` with a registry entry = engineering; `.planning/**` under gitignore = working.

Conflict rule: when the three disagree, destination + lifecycle override location; mark the file header `> STATUS: migration pending` and close it through the matching governance channel. Never place a working artifact in a controlled location (SSOT pollution), and never treat an engineering artifact as a disposable planning draft.

Classification is decided by the three tests above, **never by filename, suffix or category label** — a file named report / evidence / log is not thereby controlled, nor is it thereby disposable. Three disposition tiers:

1. **Tier 1 — default ignore**: one-off working papers, exploratory drafts, temporary checklists stay in `.planning/` and are never pushed.
2. **Tier 2 — criteria exception → controlled**: artifacts with long-term audit value, external replay needs, or CI consumption (even if named acceptance report / evidence / execution record) are classified as engineering by the tests, then committed with `docs_registry.json` registration and gate enforcement.
3. **Tier 3 — summary promotion**: artifacts worth sharing but not needing full-text control are distilled into a controlled document (ADR / conclusion summary) via `docs/README.md` §8 "confirmation = promotion"; the original working paper stays in `.planning/`.

Allowed working / planning artifact categories under `.planning/` (7 types): 规划稿 planning drafts / proposals; 执行记录 execution records; 验收报告 acceptance / verification reports; 评审报告 review reports; backlog; 证据 evidence; 临时清单 temporary / scratch checklists.

- Working / planning artifacts go to `.planning/documents/` first (gitignored, never committed). While in planning, **never modify `docs/**`, policy JSONs or root contracts directly** — unconfirmed plans must not pollute the SSOT.
- After explicit user confirmation, the finalized document enters the repo through its matching governance channel: registry registration (new/removed/moved docs), `design_guard` approval (design changes), or the research gate (research changes). Working files are not migrated into the formal system by default; retention is only via explicit L4 registration.
- Engineering artifacts are managed by the SSOT chain only: `docs/README.md` §4 topic→SSOT map, `docs_registry.json` registration in the same commit, and the registry / structure / commit gates. No engineering artifact may live in `.planning/`.
- Machine boundary: `.gitignore` contains `.planning/`, and the registry and structure gates never scan it. Authoritative local convention (Chinese, incl. per-category naming and path rules): `.planning/README.md`.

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

### Document retirement

Retirement criteria, three-tier disposal (mark-deprecated / archive / immediate-cleanup), monthly scan workflow and the append-only audit log: `docs/agents/document-retirement-policy.md`. Machine-readable policy (authoritative numbers): `docs/agents/quality/document_retirement_policy.json`. Executor: `scripts/quality/document_retirement.py` — `scan` is read-only; every disposition requires a human-confirmed plan (`apply --plan ... --apply`); zero automatic deletion. Audit integrity is wired into the commit gate as `LEGACY-DOC-RETIREMENT`.

### Spec implementation pipeline

All `docs/**` spec/template landing follows the standard skill pipeline: `docs/agents/spec-implementation-pipeline.md` (normative G0–G9). The operational view of the same pipeline is `docs/agents/quality/spec-pipeline-implementation-manual.md` (steps S0–S11); it never overrides the G-numbered definition. Per-document clause coverage ledgers live under `docs/agents/quality/`. Wake word "规范落地" (also `/规范落地`, `/spec-pipeline`) triggers the full flow via `.workbuddy/skills/spec-pipeline/SKILL.md`; the alignment gate runs in CI via `.github/workflows/spec-pipeline-gate.yml`.

### Prompt audit

Audit `AGENTS.md`, skills, rules, commands, prompt templates and request-building code for instructions that no longer fit the target model or the repository. Normative workflow: `docs/agents/prompt-audit-standard.md` (normative Steps 0–7, four pattern groups, keep list, two deliverables). Wake word "提示词审计" (also `/prompt-audit`, `prompt audit`) triggers `.workbuddy/skills/prompt-audit/SKILL.md`. The audit always produces a report plus a proposed diff and never applies edits without explicit consent; upstream source is preserved byte-exact under `docs/agents/prompt-audit/source-prompt-audit.md`.

### Requirement intake

New requirements enter the governance chain through a four-channel decision tree (bugfix / spec landing / research-first / direct implementation) with a deviation-to-governance-change feedback loop: `docs/agents/requirement-intake.md`.

### Spec evidence contract

Spec-pipeline instances can opt in to machine-checked process evidence (classes E-1~E-7, gate rule `EVID-CONTRACT`): `docs/agents/quality/spec-pipeline-evidence-contract.md`. Scaffolding for registering new pipeline instances: `scripts/scaffold/new_spec_instance.py`.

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

### Documentation single source of truth (mandatory for every document change)

Entry point, authority levels (L0–L4) and the topic→SSOT map: `docs/README.md`. Maintenance rules: `docs/agents/documentation-ssot-standards.md`. Machine-readable registry: `docs/agents/quality/docs_registry.json`; gate: `scripts/quality/docs_registry_gate.py` (`LEGACY-DOCS-REGISTRY`).

Before creating a document, check `docs/README.md` §4: if the topic already has an SSOT, **update that one**; never add a parallel version. Every new or changed document must be registered (`path`/`role`/`authority`/`status`/`source_of_truth_for`) in the same commit. Research documents are inputs (L2), never normative: when they conflict with `docs/design/**`, the design SSOT wins.

### Directory structure governance (mandatory for every new path)

Before creating, moving or renaming any file or directory, run `python scripts/scaffold/new_path.py --file|--dir|--move|--rename <path>` (preflight only; add `--apply` to write). Standards: `docs/agents/directory-structure-standards.md`; executable rules: `docs/agents/structure-validation-rules.md`; machine-readable thresholds and ownership map: `docs/agents/quality/directory_policy.json`. The same rules run in `.githooks/pre-commit`, in CI job `directory-structure / verify`, and in the periodic health scan `scripts/quality/directory/health_gate.py`. IDE entrypoints are in `.vscode/tasks.json`.
