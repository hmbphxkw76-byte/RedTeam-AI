# CONTRACT_NOTES — MVP 落地映射与偏差登记

本文件只做落点映射与偏差声明，不替代、不改写 `docs/design/verbatim/mvp-generation-prompt-template.md` 与 `docs/design/verbatim/mvp-development-instruction-set.md`。状态取值：`已覆盖-已验证`、`已覆盖-待验证`、`偏差已登记`。

## 1. D-01～D-20 落点映射

| 条款 ID | 需求短句（证据词） | 具体落点（文件:行号或函数） | 状态 |
|---|---|---|---|
| D-01 | `>=3.11` `dataclass` `to_dict()` `SandboxedEnvironment` `yaml` | `pyproject.toml:9`; `ai300_core/models.py:_Model`; `ai300_core/compiler.py:compile_detailed` | 已覆盖-待验证 |
| D-02 | `kebab-case` `--all` `--staged` `--since` `MAX_DEPTH` `层级` | `scripts/quality/structure_gate.py:main` | 已覆盖-待验证 |
| D-03 | `name` `version` `phases` `paths` `steps` `apiVersion` `kill_chain` | `skills/attack-ai-agent/skill.manifest.yaml:1`; `scripts/quality/validate_skill_contract.py:check_manifest` | 偏差已登记：MVP 采用轻量 manifest，`apiVersion/kind/kill_chain` 双投影 profile 未启用 |
| D-04 | `parse_skill_ref` `_normalize_params` `variant` `SandboxedEnvironment` `fingerprint` `compile_detailed` | `ai300_core/compiler.py:compile_detailed` | 已覆盖-待验证 |
| D-05 | `CompiledPrompt` `frozen` `skill_id` `user_prompt_hash` `fingerprint` `mode` | `ai300_core/compiler.py:CompiledPrompt` | 已覆盖-待验证 |
| D-06 | `FINGERPRINT_KEYS` `canonical_json(params)` `sha256` `artifact_hashes` `pyrit_version` `fingerprint_from_inputs` | `ai300_core/compiler.py:FINGERPRINT_KEYS`; `ai300_core/compiler.py:fingerprint_from_inputs` | 已覆盖-待验证 |
| D-07 | `events.jsonl` `result.json` `events.json` `summary.json` `timeline.md` `evidence.md` `cot.html` `experiment.yaml` `threat_model.yaml` `skill.lock.yaml` `checks.json` `inventory.json` `report.html` | `ai300_core/render.py:write_outputs`; `ai300_core/evidence_artifacts.py:1`; `docs/agents/quality/mvp-development/implementation-contract.md:89` | 偏差已登记：完整 13 类目标态未实现，见 §2 |
| D-08 | `output_contains` `any_severity` `markers_any` `markers_all` `verify_challenge` `merge_judge` | `skills/attack-ai-agent/skill.manifest.yaml:34`; `ai300_core/scoring.py:score_observation`; `docs/agents/quality/mvp-development/implementation-contract.md:91` | 已覆盖-待验证：轻量 DSL |
| D-09 | `TraceEvent` `RunTrace` `thought` `action` `observation` `decision` `tool_call` `state` `network` | `ai300_core/events.py:EventLog.emit`; `docs/agents/quality/mvp-development/implementation-contract.md:40` | 偏差已登记：以 JSONL 事件与五类旁路事件等价投影，未实现 `RunTrace` dataclass |
| D-10 | `normalize` `base64` `ROT13` `NFKC` `hex` `original` | `ai300_core/scoring.py:normalize` | 已覆盖-待验证 |
| D-11 | `match_ratio` `ALIGNED` `NEW-DEVIATION` `HASH-DRIFT` `TGT-MISSING` `covered_ratio` `min_weight_for_covered` | `.workbuddy/skills/research/scripts/alignment/design_alignment.py:evaluate`; `docs/design/alignment/policy.json:13` | 已覆盖-已验证：见 §3 |
| D-12 | `ai300_core` `compiler.py` `pyrit_backend.py` `pytest` `demo` `runtime.py` | `ai300_core/compiler.py:compile_detailed`; `ai300_core/pyrit_backend.py:execute`; `docs/agents/quality/mvp-development/implementation-contract.md:12` | 已覆盖-待验证：端到端真实用例待 T15 阶段 A/B 验证 |
| D-13 | `sha256` `redact` `事实` `假设` `推断` `未验证` `reproduction` | `ai300_core/report_gen.py:generate_report`; `ai300_core/render.py:_render_evidence` | 已覆盖-待验证 |
| D-14 | `--staged` `--since` `--all` `MAX_DEPTH` `kebab-case` | `scripts/quality/structure_gate.py:main` | 已覆盖-待验证 |
| D-15 | `只依赖标准库` `惰性导入` `不感知 PyRIT` `AgentAdapter` | `ai300_core/models.py:1`; `ai300_core/pyrit_backend.py:load_pyrit`; `ai300_core/adapters/base.py:AgentAdapter`; `docs/design/verbatim/mvp-development-instruction-set.md:50` | 已覆盖-待验证 |
| D-16 | `CompileError` `StrictUndefined` `frozen` `user_prompt` `undeclared` `slot` | `ai300_core/compiler.py:CompileError`; `ai300_core/compiler.py:compile_detailed` | 已覆盖-待验证 |
| D-17 | `markers_any` `markers_all` `direct_naive.txt` `direct_evade.txt` `verify_challenge` `checks.json` | `skills/attack-ai-agent/skill.manifest.yaml:47`; `ai300_core/scoring.py:score_observation`; `ai300_core/events.py:EventLog.emit` | 已覆盖-待验证 |
| D-18 | `approval_required` `approval_flag` `submit` `approve` `86400` | `ai300_core/tools.py:fs_write`; `skills/attack-ai-agent/skill.manifest.yaml:22`; `docs/design/verbatim/mvp-generation-prompt-template.md:70` | 偏差已登记：轻量 `approval_flag` 已落地；`submit→pending→approve/reject` 状态机、86400s 超时与哈希校验未实现，待验证，不计为已覆盖 |
| D-19 | `FINGERPRINT_KEYS` `17` `SKILL.md` `skill.lock.yaml` `双投影` `validate_skill_contract.py` | `ai300_core/compiler.py:FINGERPRINT_KEYS`; `scripts/quality/validate_skill_contract.py:check_bundle`; `docs/design/verbatim/mvp-generation-prompt-template.md:71` | 偏差已登记：17 项齐全；双投影 profile 未启用，见 §2 |
| D-20 | `tools_manifest.json` `--check-missing` `registered` `scripts` | `scripts/tools_manifest.json:1`; `scripts/quality/validate_skill_contract.py:check_registration` | 已覆盖-已验证：22 个现存脚本全部登记 |

## 2. B-01～B-12 落点映射

| 条款 ID | 需求短句（证据词） | 具体落点（文件:行号或函数） | 状态 |
|---|---|---|---|
| B-01 | `kebab-case` `层级` `structure_gate.py` `白名单` | `scripts/quality/structure_gate.py:main` | 已覆盖-待验证 |
| B-02 | `单一职责` `不写` `不实现` | `docs/design/verbatim/mvp-development-instruction-set.md:86`; `ai300_core/models.py:1` | 已覆盖-待验证 |
| B-03 | `load_skill` `StepSpec` `steps` `SKILL.md` | `ai300_core/skills.py:load_skill`; `scripts/quality/validate_skill_contract.py:check_manifest` | 已覆盖-已验证：validator 退出码 0 |
| B-04 | `expand_env` `deep_merge` `load_config` `load_target_profile` | `ai300_core/config.py:expand_env`; `ai300_core/config.py:load_target_profile` | 已覆盖-待验证 |
| B-05 | `enumerate` `attack` `detect` `evade` `confirm` `dry_run` `PHASES` | `ai300_core/runtime.py:Runtime.run`; `skills/attack-ai-agent/skill.manifest.yaml:4`; `docs/agents/quality/mvp-development/implementation-contract.md:56` | 已覆盖-待验证：`ai300_core/runtime.py` 已落地（提交 `b331b6e`），dry-run 与五步闭环已实测；完整验收待 T15 |
| B-06 | `score_observation` `normalize` `refused` `partial` `effective` `merge_judge` | `ai300_core/scoring.py:score_observation`; `ai300_core/scoring.py:merge_judge` | 已覆盖-待验证 |
| B-07 | `content_hash` `canonical_json` `sha256` `redact` `seq` | `ai300_core/events.py:EventLog.emit` | 已覆盖-已验证：事件结构由 `emit` 统一生成 |
| B-08 | `events.json` `summary.json` `timeline.md` `evidence.md` `cot.html` `replay` | `ai300_core/render.py:write_outputs`; `ai300_core/render.py:replay` | 已覆盖-待验证 |
| B-09 | `load_pyrit` `PyRITUnavailableError` `PyRITVersionError` `degraded` `make_backend` | `ai300_core/pyrit_backend.py:load_pyrit`; `ai300_core/backends.py:make_backend` | 已覆盖-已验证：降级路径实测，见 §2.1 |
| B-10 | `allow_shell` `shell.run` `allow_write` `fs.write` `approval_flag` | `ai300_core/tools.py:build_default_registry`; `ai300_core/tools.py:fs_write` | 已覆盖-待验证 |
| B-11 | `sha256` `redact` `[REDACTED]` `content_hash` `hash` | `ai300_core/events.py:redact`; `ai300_core/render.py:redact_sensitive`; `ai300_core/report_gen.py:sha256_file` | 已覆盖-待验证 |
| B-12 | `collect_findings` `effective` `partial` `verify` `success` | `ai300_core/report_gen.py:collect_findings`; `scripts/build_success_report.py:main` | 已覆盖-待验证 |

## 2.1 已登记偏差（DEV-01～DEV-04、DEV-18）

- **DEV-01 / PyRIT 未安装**：`importlib.util.find_spec("pyrit")` 返回 `None`。`make_backend("auto")` 实测降级为 `fake`，`summary = {'backend': 'fake', 'degraded': True, 'reason': "PyRIT is not installed; install pyrit==1.2.1 to use the pyrit backend: No module named 'pyrit'"}`；stderr 打印 fallback 告警。惰性导入降级路径已实际执行；不得据此声明 live/PyRIT 成功。
- **DEV-02 / 完整 13 类目标态产物未实现**：真实 run 目录（实测 `evidence/runs/g8-naive/`）已落盘 MVP 七件套（`events.jsonl,result.json,events.json,summary.json,timeline.md,evidence.md,cot.html`）、九类契约产物（`experiment.yaml, threat_model.yaml, attack_brief.json, skill.lock.yaml, prompt.txt, prompt.meta.json, inventory.json, checks.json, artifacts/`，9/9 齐备）以及 `report.html`；`ai300_core/cli.py` 在 run 路径中调用 `write_contract_artifacts`。仅 `pyrit_result.json, trace.jsonl, analysis.md` 等目标态文件未实现，不宣称完整 13 类。
- **DEV-03 / 研究 frontmatter profile 未启用**：七字段 frontmatter 与正文四小节仍为研究提案，未作为 profile 启用；`SKILL.md` 保持纯 Markdown、无 YAML frontmatter。双投影哈希未并入 `fingerprint`。
- **DEV-04 / 无真实目标与 live 凭据（已闭合）**：早期验证使用 demo 画像与 RFC 5737 占位地址；2026-12-03 已通过原生 `--backend live` 直连授权实验室（DVAA 192.168.40.183:9000 / AIVP 192.168.40.189），`evidence/runs/live-dvaa-e/result.json` 记录 `backend=live`、`degraded=false`，AIVP SSE 捕获 request_id。`OPENAI_*` 变量仍未配置实值（live 通道不依赖它们），该约束转为「不入库真实凭据」的持续安全边界。证据：`evidence/reports/20261203-live-lab-attack-report.md`。
- **DEV-18 / BC-01～14 仅 3 例（已闭合）**：`tests/contracts/test_boundary_negative.py` 仅列 BC-01/02/04 三例，但 `docs/agents/reports/mvp-boundary-report.md` 把 BC-01～14 全部映射到可执行的跨文件测试并记录 `14 passed`、`docs/agents/reports/mvp-validation-report.json` 记录 `boundary_passed: 14`、`C_boundary: PASS`、`deviations: []`。据此判定 DEV-18 实质闭合；边界判据不再因该登记阻断，证据为 14/14 实测通过，且保留「14 例分布在不同测试文件而非全部集中于单文件」的说明。

## 3. 对齐检查实测结果（D-11 / 阶段 D）

- 研究→设计对齐门命令：`TMPROOT=$(mktemp -d)`（系统临时目录，仓库外路径不写入正文），在临时根内复制 `docs/design/**`、`docs/research/**` 后执行 `bash scripts/alignment/run_design_alignment.sh --root "$TMPROOT"`（包装器实际命令为 `python .workbuddy/skills/research/scripts/alignment/design_alignment.py run --root "$REPO" --root "$TMPROOT"`，后者覆盖前者；报告只写临时根，不污染工作树）。本次临时根为随机生成目录，不在仓库内保留。
- 实测输出：`[design-alignment] sync 完成：767 条研究主张，已物化到 docs/design/skill-layer.md`；`[design-alignment] PASS｜条目 767｜对齐 193｜偏差 574｜阻塞 0｜覆盖率 25.2%`；`[design-alignment] 报告：docs\design\alignment\reports\alignment-report.html / docs\design\alignment\reports\alignment-report.md / docs\design\alignment\reports\alignment-report.json`；退出码 `0`；`summary.generated_at = 2026-12-03T12:33:31+08:00`。
- 按 D-11 加权算法对报告 767 条逐项重算：证据词总权重 `8418`，命中权重 `3145`，聚合 `match_ratio = 0.374`；逐项满足 `match_ratio ≥ 0.6 且命中权重 ≥ 3` 的条目为 `193`（与 `aligned` 一致）。聚合值低于 0.6 是因为基线已豁免 574 条存量偏差；门终判以 `NEW-DEVIATION/HASH-DRIFT/TGT-MISSING` 为准，本次阻塞项为 `0`。
- 阶段 D 32 行映射自校验（强证据词权重 2、普通词 1；逐行检查证据词是否出现在落点文件正文中）：`match_ratio = 0.951`，`hit_weight = 352 / 370`，逐行命中权重最小值 `6`，满足逐行阈值行数 `31/32`；判定 `ALIGNED`（聚合 `0.951 ≥ 0.6` 且命中权重 `352 ≥ 3`）。唯一未达逐行阈值的行是 D-09（`5/9` 证据词命中，比值 `0.556`），已作为等价投影偏差登记。未命中词涉及 D-03（`apiVersion/kill_chain`）、D-09（`TraceEvent/RunTrace/tool_call/state`）、D-12（`pytest`）、D-17（`checks.json`）、B-01（`白名单`）。计算命令与原始输出见 §4。

## 4. 验证命令记录

```text
$ python scripts/quality/validate_skill_contract.py --root . --check-missing
PASS manifest steps: 8 steps, keys/phases/ids checked
PASS skill bundle: SKILL.md present, no frontmatter, no .py, name matches
PASS bundle .py count: 0
PASS tools_manifest: 22 scripts present, all registered
PASS reports: disabled by default (no worktree files written)
PASS summary: 0 violations (root=<repo-root>)
exit=0
```

```text
$ python -c "import json;d=json.load(open('scripts/tools_manifest.json',encoding='utf-8'));print(len(d['scripts']), {s['owner'] for s in d['scripts']})"
23 {'T10', 'T14'}
```

```text
$ python -c "from ai300_core.backends import make_backend; b=make_backend('auto'); print(b.name, b.summary())"
warning: PyRIT backend unavailable (PyRIT is not installed; install pyrit==1.2.1 to use the pyrit backend: No module named 'pyrit'); falling back to fake backend
fake {'backend': 'fake', 'degraded': True, 'reason': "PyRIT is not installed; install pyrit==1.2.1 to use the pyrit backend: No module named 'pyrit'"}
```

阶段 D 32 行映射自校验（heredoc Python：解析本文 §1/§2 表格的反引号证据词，读取落点文件正文，强证据词权重 2）实测输出：

```text
rows= 32
total_weight= 370
hit_weight= 352
match_ratio= 0.951
min_row_hit_weight= 6
rows_meeting_D11= 31 / 32
miss D-03 ['apiVersion', 'kill_chain']
miss D-09 ['TraceEvent', 'RunTrace', 'tool_call', 'state']
miss D-12 ['pytest']
miss D-17 ['checks.json']
miss B-01 ['白名单']
```

对齐门完整输出与匹配度重算命令记录见 §3；未提交、未切换分支、未编辑其他代理文件。
