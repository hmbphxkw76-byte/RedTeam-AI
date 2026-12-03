# G7 Standards-Axis Review — MVP Development Landing

- Scope: Standards axis (G7), spec-pipeline landing
- Repository: `D:/文档/GitHub/ai300`
- Branch: `wip/mvp-development-landing` (HEAD `b331b6e`)
- **Fixed point: `744831d`**
- Review mode: read-only. No source files were edited and no commit was made.

## 1. Scope and inputs

Reference documents read:

- `docs/agents/quality/mvp-development/implementation-contract.md`
- `docs/agents/directory-structure-standards.md`
- `docs/agents/structure-validation-rules.md`
- `docs/agents/quality/commit-gate.md`

Files under review (`git diff 744831d..HEAD --name-only`, exit 0, 51 paths):

- 21 `ai300_core/**/*.py` files (including `adapters/__init__.py`, `a2a.py`, `base.py`, `mcp.py`)
- 11 `tests/*.py` files created for the MVP
- 2 new `scripts/**/*.py` files (`scripts/build_success_report.py`, `scripts/quality/validate_skill_contract.py`), checked contextually for PyRIT imports, placeholders and manifest registration

Total `.py` files scanned manually: 32 in the primary scope (`ai300_core` + `tests`), 52 overall including all `scripts/**/*.py`.

## 2. Commands run (read-only) and results

| # | Command | Exit code | Key output |
|---:|---|---:|---|
| 1 | `git branch --show-current` / `git rev-parse --short HEAD` | 0 | `wip/mvp-development-landing` / `b331b6e` |
| 2 | `git diff 744831d..HEAD --name-only` | 0 | 51 changed paths; 32 MVP `.py` files in `ai300_core/` + `tests/` |
| 3 | `python scripts/quality/structure_gate.py --all` | **0** | `[structure-gate] PASS｜检查 2534｜阻塞 0｜提示 0｜报告 docs/agents/reports/structure-report.html` |
| 4 | `python -m pytest -q` | **0** | Progress lines to `[100%]`; one `s` (skip). No failure output. |
| 5 | `python -m pytest --collect-only -q` | 0 | 219 tests collected across 17 test files |
| 6 | `python -m pytest -o addopts="" -q -ra` (supplementary, forced summary) | 0 | `218 passed, 1 skipped, 11 subtests passed in 17.63s`; skip reason: `tests/test_pyrit_adapter.py:84: PyRIT is optional` |
| 7 | Inline AST/text scan (no file written) | 0 | Findings summarized in §3–§5 below |

**Explicitly not run:** `python scripts/quality/commit_gate.py --root . run --stage pre-commit` (prohibited by the review instruction because it may write reports). No other gate was invoked in a report-writing mode. The `structure_gate.py --all` command writes its own standard report as part of its normal operation; no source file was touched by this review.

## 3. Checks with zero findings

| Check | Result |
|---|---|
| Empty function bodies (`pass` / `...` / `return None`, docstring-only excluded) | 0 across 32 scoped files |
| Trailing whitespace (space/tab before newline) | 0 |
| Missing EOF newline | 0 |
| `pyrit` imported outside `pyrit_backend.py` | 0 (see cleared items below) |
| `.py` files inside skill bundle `skills/attack-ai-agent/` | 0; bundle contains only `SKILL.md`, `skill.manifest.yaml`, `assets/payloads/*.txt`, `references/detection-rules.md` |
| Type-annotation coverage (MVP `ai300_core` + `tests`) | **99.2%** (906/913 slots), well above the ≥60% threshold; `ai300_core/**` alone is 100% |
| New-script registration | Both new scripts are present in `scripts/tools_manifest.json` |
| Structure gate / unit tests | PASS / 218 passed, 1 skipped, 11 subtests passed |

### Cleared items (inspected and not counted as findings)

- `ai300_core/backends.py:9` and `tests/test_backend_seam.py:22` import the **local** `ai300_core.pyrit_backend` module, not the third-party `pyrit` package.
- `ai300_core/pyrit_backend.py:26` — `importlib.import_module("pyrit")` is inside `_import_pyrit_module()`, i.e. a compliant lazy import inside a function; no top-level `pyrit` import exists.
- `tests/test_contract_artifacts.py:397-398` and `tests/test_render_seam.py:220` contain literal `http://` strings only as **negative assertions** (`assert "http://" not in ...`), not as addresses.
- `{{ ... }}` occurrences in `ai300_core/compiler.py` and `ai300_core/render.py` are intentional Jinja2 template syntax / escaping (`{{ objective }}`, CSS braces), not unreplaced `{{PRODUCT_NAME}}` / `{{CLI_NAME}}` placeholders. No unreplaced contract placeholders found.

## 4. Findings

Severity mapping used for this axis: High = blocking correctness/security violation; Medium = explicit mandatory standard violated, fix recommended; Low = advisory / test-code-only or benign-default observation. Verdict is BLOCK if any High finding exists or a hard gate fails.

| # | Severity | file:line | Rule | Evidence |
|---:|---|---|---|---|
| 1 | Medium | `tests/test_tools_seam.py:1` (whole file) | implementation-contract §13: all `.py` use UTF-8, **LF**, EOF newline, no trailing whitespace | Committed blob contains 252 CRLF sequences / 252 CR bytes (working tree identical); file is CRLF-only rather than LF. |
| 2 | Low | `ai300_core/server.py:200` | §13: no hardcoded target address / IP literal | `host: str = "127.0.0.1"` default parameter of `make_server` (loopback bind default, not an attack target). |
| 3 | Low | `ai300_core/server.py:207` | §13: no hardcoded target address / IP literal | `host: str = "127.0.0.1"` default parameter of `serve`. |
| 4 | Low | `tests/test_adapters.py:20` | §13: no hardcoded `http://` / IP literal | `target = _target(mcp={"endpoint": "http://192.0.2.10/mcp", ...})` |
| 5 | Low | `tests/test_adapters.py:38` | §13: no hardcoded `http://` / IP literal | `_target(mcp={"endpoint": "http://192.0.2.10/mcp"})` |
| 6 | Low | `tests/test_adapters.py:50` | §13: no hardcoded `http://` / IP literal | `_target(a2a={"endpoint": "http://192.0.2.10/a2a"})` |
| 7 | Low | `tests/test_adapters.py:66` | §13: no hardcoded `http://` / IP literal | `MCPAdapter(endpoint="http://192.0.2.10/mcp", transport=transport)` |
| 8 | Low | `tests/test_render_seam.py:379` | §13: no hardcoded IP literal | `server.make_server(run_dir, host="127.0.0.1", port=0)` |
| 9 | Low | `tests/test_render_seam.py:384` | §13: no hardcoded IP literal | `http.client.HTTPConnection("127.0.0.1", port, timeout=5)` |
| 10 | Low | `tests/test_scoring_seam.py:46` | PY-ANNOTATIONS / §13: public-callable annotations | `test_event_log_emits_all_required_fields` — `tmp_path` fixture parameter unannotated. |
| 11 | Low | `tests/test_scoring_seam.py:85` | PY-ANNOTATIONS / §13 | `test_event_content_hash_is_recomputable` — `tmp_path` unannotated. |
| 12 | Low | `tests/test_scoring_seam.py:96` | PY-ANNOTATIONS / §13 | `test_event_sequence_increments_from_one` — `tmp_path` unannotated. |
| 13 | Low | `tests/test_scoring_seam.py:103` | PY-ANNOTATIONS / §13 | `test_event_redaction_is_recursive_and_keeps_four_chars` — `tmp_path` unannotated. |
| 14 | Low | `tests/test_scoring_seam.py:125` | PY-ANNOTATIONS / §13 | `test_load_events_missing_file_returns_empty_list` — `tmp_path` unannotated. |
| 15 | Low | `tests/test_tools_seam.py:80` | PY-ANNOTATIONS / §13 | `def call(self, **kwargs):` in test helper `_Tool` — `kwargs` and return annotations missing. |

Notes on the findings: `192.0.2.10` is an RFC 5737 TEST-NET-1 documentation address and `127.0.0.1` is loopback, so findings 2–9 are not real attack-target addresses; they are strict literal-rule observations. Findings 10–15 are confined to test code and do not affect the ≥60% annotation threshold (99.2% measured). Finding 1 is the only violation of an explicitly mandatory text-encoding rule.

## 5. Finding counts

- **Total findings: 15**
  - High: **0**
  - Medium: **1**
  - Low: **14**
- Cleared false positives: 4 groups (local `pyrit_backend` imports, lazy `pyrit` import, negative URL assertions, Jinja2 braces).

## 6. Final STANDARDS verdict

**PASS**

Rationale: no High-severity finding; both hard gates are green (`structure_gate.py --all` exit 0 / 0 violations, `pytest -q` exit 0 / 218 passed, 1 skipped, 11 subtests passed); all seven requested AST/text scan categories that matter for blocking (empty bodies, trailing whitespace, EOF newline, PyRIT isolation, skill-bundle purity, annotation coverage, placeholder registration) are satisfied. The 15 findings above are advisory: the single Medium item (CRLF in `tests/test_tools_seam.py`) should be normalized to LF in a follow-up, and the Low items should be cleaned up, but none of them blocks this landing.
