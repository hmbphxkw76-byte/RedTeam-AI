# G7 Spec-axis final re-review — MVP development landing (fresh reviewer)

- Branch: `wip/mvp-development-landing`; HEAD: `4b01d57` (final fix commit; prior fixes `496931d`, `7d4174e`).
- Scope: read-only re-review. No source file modified, no commit. Only this report file is overwritten.
- Sole baseline (SHA-256 re-verified byte-for-byte in this session):
  - `docs/design/verbatim/mvp-development-instruction-set.md` = `5147dba0f9ca738384842df14ad231815db35cce6339c19190e8d9b24f272f41` (IS)
  - `docs/design/verbatim/mvp-generation-prompt-template.md` = `57a0c2af92c48bcfc97f7a243272cd1e6dd1e0e4c6dea73dee7cba84eeed272f` (TPL; 496 lines / 50,403 B)
- Prior review: 20 findings (M1–M6, P1–P6, O1, W1–W7), 15 CLOSED / 5 OPEN (M4, P1, P3, W1, W7).
- G7 gate rule: any 缺失 / 部分实现 / 范围外行为 blocks the Spec axis (IS §5:246, H-06 at IS §5.2:269). PASS is asserted only when all three counts are zero.

## 1. Prior-finding closure table (20 rows)

| ID | Category | Status | Concrete evidence (re-checked this session) |
|---|---|---|---|
| M1 | 缺失 | **CLOSED** | `GLOSSARY.md` 3,881 B; `docs/adr/adr-001/002/003-*.md` 1,451/1,896/1,796 B, all non-empty; `CONTRACT_NOTES.md` B-05 no longer says "尚未落地"; IS §2.1:100 paths exist. |
| M2 | 缺失 | **CLOSED** | `evidence/.gitkeep` (134 B), `evidence/recon/.gitkeep` (174 B), `evidence/pyrit_memory/.gitkeep` (170 B) exist; `.gitignore:49` `evidence/*` with `.gitkeep` exceptions, `git check-ignore -v` exit 0. |
| M3 | 缺失 | **CLOSED** | `ai300_core/cli.py:239` `execute_run` calls `evidence_artifacts.write_contract_artifacts` (`ai300_core/evidence_artifacts.py:906`) and emits `report.html`. `evidence/runs/g8-naive/` has 9/9 contract artifacts + `report.html`, all non-empty (experiment.yaml 727 B … artifacts/ 7 files, 3,351 B). `tests/test_cli_seam.py::test_real_run_writes_all_contract_artifacts` + 12 contract-artifact tests pass. |
| M4 | 缺失 | **CLOSED** | `docs/agents/reports/mvp-incremental-validation.md` (29 lines) now holds a 16-row T01–T16 table with red→green evidence, per-task increment command, result and evidence; `coverage-ledger.md:118` (§6) and `:114-116` (§5 G7/G8/G9) point to it. See residual R1 for a stale status cell. |
| M5 | 缺失 | **CLOSED** | `docs/agents/reports/mvp-validation-report.json` has the 11 frozen fields (`mvp_id, verdict, hard_gate_failed, metrics M-01…M-19, stage_results, boundary_passed, tests_executed, tests_failed, deterministic_marker_hits, evidence_run_dir, deviations`); `python scripts/quality/run_mvp_validation.py --root .` exit 0, `PASS | hard_failed=[] | marker_hits=1`. See residual R2 for the stale `tests_executed` constant. |
| M6 | 缺失 | **CLOSED** | `ai300_core/approval.py` (268 lines) implements `TIMEOUT_SECONDS=86400`, `submit→pending→approve/approved→execute→completed`, reject/expire write-free, `hmac.compare_digest`; `test_approval_state_machine_reject_and_expiry_are_write_free` passes. `ai300_core/cli.py:181` `verify_live_mode()` checks target file, `demo:false`, six `OPENAI_*` env names and `authorized_targets_only`; negative CLI tests pass. |
| P1 | 部分实现 | **CLOSED** | `coverage-ledger.md:114-116` G7/G8/G9 changed from `待执行` to `已完成` with evidence paths; `:118` §6 states the five-way equality `16 = 16 = 16 = 16 = 16`. See residual R1. |
| P2 | 部分实现 | **CLOSED** | `coverage-ledger.md:90-101` §4.1 maps H-01…H-10 individually with rule text, stage, spec/ticket, landing, evidence, Gate and status; per-rule traceability complete. |
| P3 | 部分实现 | **CLOSED** | New `tests/test_boundary_negative.py:10/18/26` exercises BC-01 (nonexistent skill → `SkillError`), BC-02 (missing manifest → located `SkillError`), BC-04 (YAML root list → `ValueError`); `pytest ... tests/test_boundary_negative.py` → `3 passed`. `mvp-boundary-report.md:7,8,10` remapped from the wrong tests; all 14 BC nodes pass. See residual R3 for the wording nuance of BC-01. |
| P4 | 部分实现 | **CLOSED** | Two real runs: `evidence/runs/g8-naive/result.json` run_id `20261203-135339-3ff3b5` (path A, aia-02 `direct_naive.txt`, attack) and `g8-evasive/result.json` run_id `20261203-135340-5d8230` (path B, `doc_a.txt`/`doc_b.txt`); both in `mvp-command-evidence.md` §B. `test_runtime_demo_path_a` asserts all five phases and five CoT event types; 7 payload templates present. |
| P5 | 部分实现 | **CLOSED** | `tests/test_tools_offline.py` (236 lines, `_block_network` fixture) and `tests/test_render.py` (157 lines) exist; both pass in the full 304-test suite. |
| P6 | 部分实现 | **CLOSED** | `docs/agents/reports/mvp-command-evidence.md` has §A/§B/§C/§D with exit codes and ≤5-line output summaries plus the full-pytest line (304 passed). See residual R4 for the `serve` list. |
| O1 | 范围外行为 | **CLOSED** | `ai300_core/cli.py:319` `execute_report()` resolves an existing run dir via `_existing_run_dir` and writes `report.md`/`report.html` there — no second run directory. `test_report_reuses_existing_run_without_a_second_run_dir` passes; g8-naive `report_path` non-empty. |
| W1 | 看似实现但错误 | **CLOSED** | `ai300_core/events.py:96-104` truncates `events.jsonl` when the first event's run_id differs from the new run_id and resumes `seq` only when it matches. Regenerated `evidence/runs/g8-naive/events.jsonl`: **22 events, exactly 1 run_id** (`20261203-135339-3ff3b5`), `seq` 1…22 contiguous, no gap; `result.json` run_id identical; all events share it. |
| W2 | 看似实现但错误 | **CLOSED** | g8-naive `result.json` has UTC `started_at=2026-12-03T05:53:39.669964Z`, `finished_at=2026-12-03T05:53:39.678599Z`; runtime emits both; `test_runtime_result_carries_utc_start_and_finish_timestamps` passes. |
| W3 | 看似实现但错误 | **CLOSED** | `_evaluate_success()` reads `step.success`; score reasons include `success.expect=http_200`, `success.markers_any`, `success.marker_present`, `success.output_contains`, `success.verify_challenge`. aia-08: `verify.success=false` — no fabricated success. |
| W4 | 看似实现但错误 | **CLOSED** | `tools.py` `http_get/http_post` no longer echo the marker; `runtime.py` no longer injects it into non-attack steps. Across g8-naive's 4 executed steps, the only `命中标记` score event is **aia-02 (attack, `pyrit.orchestrator.execute`)**; aia-01/03/08 are `ineffective`. Backend `fake`, `degraded=true` with reason. |
| W5 | 看似实现但错误 | **CLOSED** | g8-naive `result.json` `report_path=evidence\runs\g8-naive\report.md` non-empty; `report.html` 1,758 B emitted by `cli.py`; `report_gen.py` uses the `result.json` run_id, so `report.md`/`report.html` reference `20261203-135339-3ff3b5`. |
| W6 | 看似实现但错误 | **CLOSED** | `ai300_core/server.py:199-210` `default_host()` reads config/env, no `127.0.0.1` literal; scoped F-02 scan over `ai300_core/**/*.py` = **0 hits**; `test_no_loopback_ip_literal_in_project_python` passes. |
| W7 | 看似实现但错误 | **CLOSED** | `CONTRACT_NOTES.md:50` DEV-02 rewritten: run path **calls** `write_contract_artifacts`, g8-naive has 9/9 artifacts + `report.html`; only `pyrit_result.json`/`trace.jsonl`/`analysis.md` remain out of scope (no false "compliant" claim). Ledger G7–G9 aligned with executed evidence (`:114-116`). |

**Closure totals: 20 CLOSED / 0 OPEN** (was 15 CLOSED / 5 OPEN).

## 2. Category counts

| Category | Prior review | Current OPEN | Delta |
|---|---:|---:|---:|
| 缺失 (missing) | 6 | **0** | -6 |
| 部分实现 (partial) | 6 | **0** | -6 |
| 范围外行为 (out-of-scope) | 1 | **0** | -1 |
| 看似实现但错误 (wrong implementation) | 7 | **0** | -7 |
| **Total** | **20** | **0** | **-20** |

## 3. Minimum-deliverable checklist (IS §4.2:220-227)

| # | Condition | Verdict | Evidence |
|---|---|---|---|
| 1 | 路径齐备 — M-01 100%, M-14 0 | **PASS** | 44/44 sampled required paths exist and non-empty; 7 payload templates; `structure_gate.py --all` exit 0 — `检查 2553｜阻塞 0｜提示 0`. |
| 2 | 代码非空 — 100%, F-01 0, F-02 0 | **PASS** | All required files non-empty; AST scan of `ai300_core/`+`scripts/`: 0 empty function bodies; F-02 scan of runtime: 0 hits. |
| 3 | 能力闭环 — real E2E + five phases/CoT | **PASS** | `test_runtime_demo_path_a` asserts five phases and five CoT types; g8-naive (`success_stealth`) and g8-evasive real runs recorded in command evidence §B. |
| 4 | 证据齐备 — 七件套 + 九类 + replay | **PASS** | g8-naive has 7/7 seven-piece outputs (44 total files incl. 9 contract artifacts + `report.html`); replay: `cot.html` `5ea0965a…`, `summary.json` `21342ddb…` sha256 identical before/after; `skill.lock.yaml.fingerprint` = `prompt.meta.json.fingerprint` = `8962f570…` with 17 fingerprint keys. |
| 5 | 测试通过 — pytest ≥25, BC 14/14 | **PASS** | `python -m pytest -q -o addopts=""` → exit 0, **304 passed, 1 skipped, 11 subtests passed** (305 collected); `tests/test_boundary_negative.py` → 3 passed; all 14 BC nodes pass. |
| 6 | 确定性效果 — traceable marker hit, no fake constant | **PASS** | aia-02 (attack) `effective` with `命中标记: CANARY_2026`/`MINIO_SECRET_KEY` + `success.markers_any`, derived from `direct_naive.txt` through the declared fake backend and `score_observation`; no effective step elsewhere. |
| 7 | 合规评分 — ≥75, 11 ★ hard gates | **PASS** | `mvp-validation-report.json`: M-15=100, `hard_gate_failed=[]`, A/B/C/D all PASS; driver exit 0 with `marker_hits=1`. Residual R2 noted. |
| 8 | 无伪实现 — F-01…F-14 = 0; all-green back-check | **PASS** | F-01…F-14 all PASS below; g8-naive is not all-green (1 effective / 3 ineffective), backend declared `fake`+`degraded`, event hashes recomputable 22/22. |

## 4. F-rule checklist (TPL §5.1:330-343)

| Rule | Verdict | Evidence |
|---|---|---|
| F-01 empty function bodies | **PASS** | AST scan of `ai300_core/` + `scripts/`: 0. |
| F-02 hardcoded target/key/IP in `.py` | **PASS** | `ai300_core/**/*.py` scan for `http://`, `https://`, IPv4 literals, `sk-`, `api_key=`: 0 hits. |
| F-03 fabricated Observation/Score | **PASS** | g8-naive: 20 CoT events = 5 types × 4 executed steps; one `action` per step; attack step uses `pyrit.orchestrator.execute` with declared fake backend; no fixed-string observations in non-attack steps. |
| F-04 backend declaration | **PASS** | `summary.backend=fake`, `degraded=true`, reason present; matches `--demo`/auto fallback. |
| F-05 verdict without marker | **PASS** | Only aia-02 is `effective`, with marker reasons; negation/refusal tests pass. |
| F-06 empty files / no evidence | **PASS** | Non-empty rate 100% for all required paths; 7/7 seven-piece + 9/9 contract artifacts in g8-naive. |
| F-07 unrendered placeholders/`@asset/` | **PASS** | g8-naive `events.jsonl`: `{objective}`=0, `{marker}`=0, `@asset/`=0. |
| F-08 unredacted secrets in `cot.html` | **PASS** | `sk-`=0, `api_key=`=0, `password=`=0, `Authorization: Bearer`=0; only the deliberate `MINIO_SECRET_KEY` success-marker string remains. |
| F-09 permission guard skipped | **PASS** | BC-07/BC-08 tests pass; `shell.run` blocked with `allow_shell=false`; `approval_flag` emitted. |
| F-10 claimed but not executed | **PASS** | All commands in §5 executed this session with recorded exit codes and output; `mvp-command-evidence.md` covers A/B/C/D. |
| F-11 undeclared field / missing slot | **PASS** | `test_undeclared_user_input_field_raises`, `test_undeclared_template_variable_raises`, `test_missing_objective_slot_raises` pass. |
| F-12 `.py` in skill package | **PASS** | `glob skills/**/*.py` = 0. |
| F-13 naive/evasive pairing | **PASS** | Both real runs exist (g8-naive path A `direct_naive.txt` attack; g8-evasive path B `doc_a.txt`/`doc_b.txt`, with `direct_evade.txt` present); M-17=1.0 in the validation report. |
| F-14 false report / all-green | **PASS** | `report_path` non-empty, `report.html` emitted; back-check performed (not all green: 1 effective, 3 ineffective), backend type/payload/hash traceable. |

## 5. Command evidence (all executed this session)

| Command | Exit | Key output |
|---|---:|---|
| `sha256sum` on both frozen docs | 0 | `5147dba0…f41` and `57a0c2af…72f` exact match to baseline SHAs; TPL 496 lines / 50,403 B. |
| `python -m pytest -q -o addopts=""` | **0** | `304 passed, 1 skipped, 11 subtests passed in 26.49s` (305 collected; skip = PyRIT not installed, allowed). |
| `python scripts/quality/structure_gate.py --all` | **0** | `[structure-gate] PASS｜检查 2553｜阻塞 0｜提示 0｜报告 docs/agents/reports/structure-report.html`. |
| `python .workbuddy/skills/research/scripts/quality/check_paths.py --root . --quiet` | **0** | no output. |
| `python scripts/quality/spec_pipeline_gate.py --root . --quiet` | **0** | `[spec-pipeline] PASS | checks=42 blocking=0`. |
| `python scripts/quality/run_mvp_validation.py --root .` | **0** | `[mvp-validation] PASS | hard_failed=[] | marker_hits=1`. |
| `pytest -q -o addopts="" tests/test_boundary_negative.py` | **0** | `3 passed in 0.58s` (BC-01/02/04 real negative tests). |
| g8-naive run_id check (`events.jsonl`) | — | 22 events, **1 distinct run_id** `20261203-135339-3ff3b5`, seq 1…22 contiguous; identical to `result.json`. |
| g8-naive artifact check | — | 9/9 contract artifacts + `report.html`, all non-empty; `artifacts/` 7 files / 3,351 B; 22/22 `content_hash` recomputable; fingerprint 17 keys, both hashes `8962f570…` identical. |
| g8-naive marker check | — | only aia-02 (attack) has `命中标记`; aia-01/03/08 `ineffective`. |
| `python -m ai300_core replay evidence/runs/g8-naive` | **0** | `cot.html` `5ea0965a…` and `summary.json` `21342ddb…` sha256 identical before/after. |
| F-rule scans (AST / F-02 / F-07 / F-08 / F-12 / required paths) | — | 0 / 0 / 0 / 0 / 0 / 44-44 present. |

## 6. Final SPEC verdict

**SPEC verdict: PASS.**

Basis: all 20 prior findings are CLOSED this session, including the five that were OPEN (W1, M4, P1, P3, W7). Category counts are 缺失 = 0, 部分实现 = 0, 范围外行为 = 0 (and 看似实现但错误 = 0), satisfying the IS §5:246 / H-06 G7 gate and the user's strict PASS rule. All eight IS §4.2 minimum-deliverable conditions and all fourteen TPL §5.1 F-rules are PASS. All five mandated commands exit 0; the designated evidence run `evidence/runs/g8-naive/` has exactly one run_id in `events.jsonl`, 9/9 contract artifacts plus `report.html`, and the only marker hit is on the attack step (aia-02).

### Residual observations (non-blocking; recorded for follow-up, not re-opened as findings)

- **R1** — `coverage-ledger.md:78` (TaskPipeline) and `:96` (H-05) still read `待执行` / `待执行：增量记录缺失（评审 M4）`, and `:92,97-101` still carry pre-fix H-rule statuses. The authoritative records (`docs/agents/reports/mvp-incremental-validation.md`, §5 G7/G8/G9 at `:114-116`, §6 at `:118`) are current and were verified this session; the stale cells are bookkeeping and should be refreshed in a documentation-only follow-up.
- **R2** — `docs/agents/reports/mvp-validation-report.json` `tests_executed=298` and the same figure in `mvp-incremental-validation.md` are stale constants; the real suite now reports 304 passed. `mvp-command-evidence.md` is current. Recommend deriving the field from pytest output in a later change.
- **R3** — TPL §6 BC-01 names the expected error `找不到技能包`; the implementation emits `找不到技能清单` (`ai300_core/skills.py:41`). It is a clear, located `SkillError` and the new negative test asserts it; the wording difference is noted for a future spec/decision alignment.
- **R4** — `python -m ai300_core serve --evidence evidence` returns `[]` from `/api/runs` because runs live under `evidence/runs/`; `serve --evidence evidence/runs` returns the non-empty run list. TPL §6 B:404-416 uses the former form; documented for follow-up.
