---
name: research
description: Investigate a question against high-trust primary sources and capture the findings as a Markdown file in the repo. Use when the user wants a topic researched, docs or API facts gathered, or reading legwork delegated to a background agent.
---

Follow [FIDELITY-WORKFLOW.md](references/FIDELITY-WORKFLOW.md) for every research run. It defines five mandatory Gates that must all be GREEN before any findings enter architecture design. Use [TEMPLATES.md](references/TEMPLATES.md) for the run bundle; validate with `.workbuddy/skills/research/scripts/research/verify_research.py`.

Spin up a **background agent** to do the research, so you keep working while it reads. Start it with a fresh context window. Give the agent the workflow path and require a five-Green run bundle as its deliverable.

Its job:

1. Investigate the question against **primary sources** (official docs, source code, specs, first-party APIs), not a secondary write-up of them. Follow every claim back to the source that owns it.
2. Write the findings to a single Markdown file, with every assertion carrying a `[Cnnn]` ledger marker, and keep design augmentations physically separate in `design-notes.md`.
3. Register every output path in `manifest.json` under `outputs`, so the governance gate can discover it.
4. Save it where the repo already keeps such notes; match the existing convention, and if there is none, put it somewhere sensible and say where.
5. Archive the run bundle, append the audit record, and run `.workbuddy/skills/research/scripts/research/research_gate.py` before reporting completion.

Run all five gates in one pass with `.workbuddy/skills/research/scripts/research/run_research_gate.bat` (Windows) or `.workbuddy/skills/research/scripts/research/run_research_gate.sh` (POSIX); no push and no phase-by-phase invocation is required. On push/PR touching `docs/research/**` or this skill, the same checks run through `commit-gate / verify` (`LEGACY-PATHS` + `LEGACY-RESEARCH`); `research-gate.yml` is a manual entry point for full reports, and local commits run the same rules via `.githooks/pre-commit`. A blocked gate prevents downstream use of the findings; the gate report at `docs/research/reports/gate-report.md` states the conclusion, its evidence basis, and the exact file, line, rule, and remediation for each issue.
