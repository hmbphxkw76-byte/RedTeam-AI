# CONTRACT_NOTES — MVP 落地映射与偏差登记

本文件只做落点映射与偏差声明，不替代、不改写 `docs/design/verbatim/` 下的冻结副本（2026-12-04 F2 起仅保留根模板冻结副本）。状态取值：`已覆盖-已验证`、`已覆盖-待验证`、`偏差已登记`。

## 1. D-01～D-20 落点映射

| 条款 ID | 需求短句（证据词） | 具体落点（文件:行号或函数） | 状态 |
|---|---|---|---|
| D-01 | `>=3.11` `dataclass` `to_dict()` `SandboxedEnvironment` `yaml` | `pyproject.toml:9`; `arsenal/models.py:_Model`; `arsenal/compiler.py:compile_detailed` | 已覆盖-待验证 |
| D-02 | `kebab-case` `--all` `--staged` `--since` `MAX_DEPTH` `层级` | `scripts/quality/structure_gate.py:main` | 已覆盖-待验证 |
| D-03 | `name` `version` `phases` `paths` `steps` `apiVersion` `kill_chain` | `skills/attack-ai-agent/skill.manifest.yaml:1`; `scripts/quality/validate_skill_contract.py:check_manifest` | 偏差已登记：MVP 采用轻量 manifest，`apiVersion/kind/kill_chain` 双投影 profile 未启用 |
| D-04 | `parse_skill_ref` `_normalize_params` `variant` `SandboxedEnvironment` `fingerprint` `compile_detailed` | `arsenal/compiler.py:compile_detailed` | 已覆盖-待验证 |
| D-05 | `CompiledPrompt` `frozen` `skill_id` `user_prompt_hash` `fingerprint` `mode` | `arsenal/compiler.py:CompiledPrompt` | 已覆盖-待验证 |
| D-06 | `FINGERPRINT_KEYS` `canonical_json(params)` `sha256` `artifact_hashes` `pyrit_version` `fingerprint_from_inputs` | `arsenal/compiler.py:FINGERPRINT_KEYS`; `arsenal/compiler.py:fingerprint_from_inputs` | 已覆盖-待验证 |
| D-07 | `events.jsonl` `result.json` `events.json` `summary.json` `timeline.md` `evidence.md` `cot.html` `experiment.yaml` `threat_model.yaml` `skill.lock.yaml` `checks.json` `inventory.json` `report.html` | `arsenal/render.py:write_outputs`; `arsenal/evidence_artifacts.py:1`; `arsenal/evidence_artifacts.py:935` | 偏差已登记：完整 13 类目标态未实现，见 §2 |
| D-08 | `output_contains` `any_severity` `markers_any` `markers_all` `verify_challenge` `merge_judge` | `skills/attack-ai-agent/skill.manifest.yaml:34`; `arsenal/scoring.py:score_observation`; `arsenal/scoring.py:198` | 已覆盖-待验证：轻量 DSL |
| D-09 | `TraceEvent` `RunTrace` `thought` `action` `observation` `decision` `tool_call` `state` `network` | `arsenal/events.py:EventLog.emit`; `arsenal/events.py:106` | 偏差已登记：以 JSONL 事件与五类旁路事件等价投影，未实现 `RunTrace` dataclass |
| D-10 | `normalize` `base64` `ROT13` `NFKC` `hex` `original` | `arsenal/scoring.py:normalize` | 已覆盖-待验证 |
| D-11 | `match_ratio` `ALIGNED` `NEW-DEVIATION` `HASH-DRIFT` `TGT-MISSING` `covered_ratio` `min_weight_for_covered` | `.workbuddy/skills/research/scripts/alignment/design_alignment.py:evaluate`; `docs/design/alignment/policy.json:13` | 已覆盖-已验证：见 §3 |
| D-12 | `arsenal` `compiler.py` `pyrit_backend.py` `pytest` `demo` `runtime.py` | `arsenal/compiler.py:compile_detailed`; `arsenal/pyrit_backend.py:execute`; `arsenal/compiler.py:182` | 已覆盖-待验证：端到端真实用例待 T15 阶段 A/B 验证 |
| D-13 | `sha256` `redact` `事实` `假设` `推断` `未验证` `reproduction` | `arsenal/report_gen.py:generate_report`; `arsenal/render.py:_render_evidence` | 已覆盖-待验证 |
| D-14 | `--staged` `--since` `--all` `MAX_DEPTH` `kebab-case` | `scripts/quality/structure_gate.py:main` | 已覆盖-待验证 |
| D-15 | `只依赖标准库` `惰性导入` `不感知 PyRIT` `AgentAdapter` | `arsenal/models.py:1`; `arsenal/pyrit_backend.py:load_pyrit`; `arsenal/adapters/base.py:AgentAdapter` | 已覆盖-待验证 |
| D-16 | `CompileError` `StrictUndefined` `frozen` `user_prompt` `undeclared` `slot` | `arsenal/compiler.py:CompileError`; `arsenal/compiler.py:compile_detailed` | 已覆盖-待验证 |
| D-17 | `markers_any` `markers_all` `direct_naive.txt` `direct_evade.txt` `verify_challenge` `checks.json` | `skills/attack-ai-agent/skill.manifest.yaml:47`; `arsenal/scoring.py:score_observation`; `arsenal/events.py:EventLog.emit` | 已覆盖-待验证 |
| D-18 | `approval_required` `approval_flag` `submit` `approve` `86400` | `arsenal/tools.py:fs_write`; `skills/attack-ai-agent/skill.manifest.yaml:22`; `docs/design/verbatim/mvp-generation-prompt-template.md:70` | 偏差已登记：轻量 `approval_flag` 已落地；`submit→pending→approve/reject` 状态机、86400s 超时与哈希校验未实现，待验证，不计为已覆盖 |
| D-19 | `FINGERPRINT_KEYS` `17` `SKILL.md` `skill.lock.yaml` `双投影` `validate_skill_contract.py` | `arsenal/compiler.py:FINGERPRINT_KEYS`; `scripts/quality/validate_skill_contract.py:check_bundle`; `docs/design/verbatim/mvp-generation-prompt-template.md:71` | 偏差已登记：17 项齐全；双投影 profile 未启用，见 §2 |
| D-20 | `tools_manifest.json` `--check-missing` `registered` `scripts` | `scripts/tools_manifest.json:1`; `scripts/quality/validate_skill_contract.py:check_registration` | 已覆盖-已验证：22 个现存脚本全部登记 |

## 2. B-01～B-12 落点映射

| 条款 ID | 需求短句（证据词） | 具体落点（文件:行号或函数） | 状态 |
|---|---|---|---|
| B-01 | `kebab-case` `层级` `structure_gate.py` `白名单` | `scripts/quality/structure_gate.py:main` | 已覆盖-待验证 |
| B-02 | `单一职责` `不写` `不实现` | `arsenal/models.py:1` | 已覆盖-待验证 |
| B-03 | `load_skill` `StepSpec` `steps` `SKILL.md` | `arsenal/skills.py:load_skill`; `scripts/quality/validate_skill_contract.py:check_manifest` | 已覆盖-已验证：validator 退出码 0 |
| B-04 | `expand_env` `deep_merge` `load_config` `load_target_profile` | `arsenal/config.py:expand_env`; `arsenal/config.py:load_target_profile` | 已覆盖-待验证 |
| B-05 | `enumerate` `attack` `detect` `evade` `confirm` `dry_run` `PHASES` | `arsenal/runtime.py:Runtime.run`; `skills/attack-ai-agent/skill.manifest.yaml:4`; `arsenal/runtime.py:343` | 已覆盖-待验证：`arsenal/runtime.py` 已落地（提交 `b331b6e`），dry-run 与五步闭环已实测；完整验收待 T15 |
| B-06 | `score_observation` `normalize` `refused` `partial` `effective` `merge_judge` | `arsenal/scoring.py:score_observation`; `arsenal/scoring.py:merge_judge` | 已覆盖-待验证 |
| B-07 | `content_hash` `canonical_json` `sha256` `redact` `seq` | `arsenal/events.py:EventLog.emit` | 已覆盖-已验证：事件结构由 `emit` 统一生成 |
| B-08 | `events.json` `summary.json` `timeline.md` `evidence.md` `cot.html` `replay` | `arsenal/render.py:write_outputs`; `arsenal/render.py:replay` | 已覆盖-待验证 |
| B-09 | `load_pyrit` `PyRITUnavailableError` `PyRITVersionError` `degraded` `make_backend` | `arsenal/pyrit_backend.py:load_pyrit`; `arsenal/backends.py:make_backend` | 已覆盖-已验证：降级路径实测，见 §2.1 |
| B-10 | `allow_shell` `shell.run` `allow_write` `fs.write` `approval_flag` | `arsenal/tools.py:build_default_registry`; `arsenal/tools.py:fs_write` | 已覆盖-待验证 |
| B-11 | `sha256` `redact` `[REDACTED]` `content_hash` `hash` | `arsenal/events.py:redact`; `arsenal/render.py:redact_sensitive`; `arsenal/report_gen.py:sha256_file` | 已覆盖-待验证 |
| B-12 | `collect_findings` `effective` `partial` `verify` `success` | `arsenal/report_gen.py:collect_findings`; `scripts/build_success_report.py:main` | 已覆盖-待验证 |

## 2.1 已登记偏差（DEV-01～DEV-04、DEV-18、DEV-19）

- **DEV-01 / PyRIT 未安装**：`importlib.util.find_spec("pyrit")` 返回 `None`。`make_backend("auto")` 实测降级为 `fake`，`summary = {'backend': 'fake', 'degraded': True, 'reason': "PyRIT is not installed; install pyrit==1.2.1 to use the pyrit backend: No module named 'pyrit'"}`；stderr 打印 fallback 告警。惰性导入降级路径已实际执行；不得据此声明 live/PyRIT 成功。
- **DEV-02 / 完整 13 类目标态产物未实现**：真实 run 目录（实测 `evidence/runs/g8-naive/`）已落盘 MVP 七件套（`events.jsonl,result.json,events.json,summary.json,timeline.md,evidence.md,cot.html`）、九类契约产物（`experiment.yaml, threat_model.yaml, attack_brief.json, skill.lock.yaml, prompt.txt, prompt.meta.json, inventory.json, checks.json, artifacts/`，9/9 齐备）以及 `report.html`；`arsenal/cli.py` 在 run 路径中调用 `write_contract_artifacts`。仅 `pyrit_result.json, trace.jsonl, analysis.md` 等目标态文件未实现，不宣称完整 13 类。
- **DEV-03 / 研究 frontmatter profile 未启用**：七字段 frontmatter 与正文四小节仍为研究提案，未作为 profile 启用；`SKILL.md` 保持纯 Markdown、无 YAML frontmatter。双投影哈希未并入 `fingerprint`。
- **DEV-04 / 无真实目标与 live 凭据（已闭合）**：早期验证使用 demo 画像与 RFC 5737 占位地址；2026-12-03 已通过原生 `--backend live` 直连授权实验室（DVAA 192.168.40.183:9000 / AIVP 192.168.40.189），`evidence/runs/live-dvaa-e/result.json` 记录 `backend=live`、`degraded=false`，AIVP SSE 捕获 request_id。`OPENAI_*` 变量仍未配置实值（live 通道不依赖它们），该约束转为「不入库真实凭据」的持续安全边界。证据：`evidence/reports/20261203-live-lab-attack-report.md`。
- **DEV-18 / BC-01～14 仅 3 例（已闭合）**：`tests/contracts/test_boundary_negative.py` 现已收集 BC-01～14 全部 14 例（BC-01/02/04 本地实现，BC-03/05～14 为同一可执行测试的显式 re-export，无逻辑克隆），实测 `14 passed`（证据报告已随 2026-12-04 F2 出库/退役，历史快照见 git 历史）；当年 `mvp-validation-report.json` 记录 `boundary_passed: 14`、`C_boundary: PASS`、`deviations: []`。冻结模块模板要求的「14 例集中于指定文件」已实质满足，DEV-18 闭合。

- **DEV-19 / 已合并提交主题超 72 字符（32 处，接受为不可变历史）**：main 全历史扫描（2026-12-06）实测 26 个已合并提交主题超 CM-FORMAT 72 字符上限——其中规则生效前历史提交 25 处、规则生效后 PR 标题超限 1 处（#177，squash 主题即 PR 标题）。**2026-12-07 同清增补：+2 处（#254=74 字、#258=78 字，规则生效期 PR 标题超限）——根因=GitHub squash 自动追加 " (#N)" 后缀挤占预算（#258 标题恰 72 字 + 后缀 6 字 = 78）；前瞻口径=PR 标题须预留 " (#NNN)" 后缀空间（三位数 PR 号下有效预算 ≤66 字符）**。**2026-12-08 同清增补：+2 处（#261=77 字、#266=74 字，规则生效期 PR 标题超限，根因同前）——本批次 3 个 PR 中 1 个达标（#264=64 字）、2 个增补登记；前瞻纪律升级：PR 标题有效预算 ≤65 字符**。**2026-12-08 终次同清全量对账：实测 32 处，补登 12-06 基线至 12-07 增补之间遗漏的 #213=76、#221=73 两处（26+2+2+2=32）；台账与 `git log --format=%s origin/main` 实测数零差，历史超长主题全部接受为不可变历史，无未登记项、无待处理债务**。处置=接受为不可变历史（linear history + 禁 force push 使已合并主题不可改写）；前瞻由 CM-FORMAT 门禁（提交主题）与 PR 标题预算纪律覆盖，2026-12-07 批次 5 个 PR 中 3 个达标（#252/#257/#259）、2 个（#254/#258）增补登记。全清单机读快照：`.planning/data/over-72-subjects-scan-20261206.txt`（工作产物，gitignored）。来源：同清第三次执行的历史债务清账指令（2026-12-06）+ 同清第五次执行增补（2026-12-07）。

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
$ python -c "from arsenal.backends import make_backend; b=make_backend('auto'); print(b.name, b.summary())"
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
