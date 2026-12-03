# ai300 spec-pipeline 主控提示词（TP-00 Master）

**用途**：`docs/design/` 全部设计文档端到端落地的入口提示词；功能实施必须挂接 `modules/pm-*.md` 分模块提示词。
**触发方式**：在 spec-pipeline 会话开头声明「已加载 TP-00」，再声明目标模块编号。
**配套文件**：
- 模块骨架与示例：`spec-pipeline-module-template.md`
- 代码生成约束：`spec-pipeline-code-constraints.md`（CC-1～CC-9，G5 写代码时强制）
- 分模块提示词：`modules/pm-01-*.md` ～ `modules/pm-12-*.md`
- 实施手册：`../quality/spec-pipeline-implementation-manual.md`
- 验证清单：`../quality/spec-pipeline-verification-checklist.md`
- 迁移指南：`../quality/research-code-migration-guide.md`
- 交叉校验台账：`../quality/spec-pipeline-coverage-ledger.md`
- 冻结源：`docs/design/mvp-generation-prompt-template.md`（与 `docs/design/verbatim/` 逐字节一致）

---

## §0.0 规范优先级与冲突裁决（强制，先于所有执行步骤）

| 优先级 | 来源 | 角色 | 冲突处理 |
|---|---|---|---|
| P0 | `docs/design/skill-layer.md` | **唯一真实来源（SSOT）**：功能点、实现规范、输出标准、判定口径 | 与任何下游文件冲突时以 P0 为准；P0 未细化处才看 P1/P2 |
| P1 | `docs/design/mvp-generation-prompt-template.md`、`docs/design/mvp-development-instruction-set.md` 及其 `docs/design/verbatim/` 冻结副本 | 冻结输入与条款计数基线；只读取、不改写 | 与 P0 冲突时按 P0 裁决并登记 `DEV-xx`/`NEEDS-DECISION`，不得静默改写冻结件 |
| P2 | `docs/design/alignment/{policy.json,validation-rules.md}` | 对齐门禁与阻断规则 | 只执行，不修改；`skill-layer.md` §20 为自动生成区，禁止手工编辑 |
| P3 | `docs/agents/prompts/**`、`docs/agents/quality/**` | 执行编排与代码生成约束 | 只能细化 P0～P2，不得放宽；CC 文件与本文 §9 冲突时以 CC 为准，但不得放宽 §2 硬约束 |
| P4 | `docs/research/runs/**` | 代码事实与复用资产参考 | 只用于选资产、抄契约常量、定位测试断言；研究侧 DEVIATION 不自动成为项目契约 |
| P5 | 仓库现状（`ai300_core/`、`skills/`、`config/`、`tests/`） | 冻结落点与代码风格基线 | 与 P0 目标态不一致时只登记 delta，不得在提示词阶段改目录、依赖或公共签名 |

**裁决记录硬要求**：每次命中 P0↔P5 差异，必须在 `CONTRACT_NOTES.md` 写 `DEV-xx`：差异 design 条款号、仓库实际值、裁决依据（P0 优先 / 架构冻结优先）、是否需独立 spec-change。未登记而静默选边 = V-13/V-21。

**P0 内部不一致的裁决口径**（只登记、不改写设计）：

| 冲突 | 裁决 | 登记 |
|---|---|---|
| §16.2 `requires-python>=3.13,<3.14` vs 冻结源/仓库 `>=3.11` | 实现以仓库版本为准（改 Python 约束属架构变更，禁止在内容完善中执行） | `DEV-PY-VER` |
| §4.1/§16.1 深层子包树 vs 冻结源 §3.1 扁平模块清单 | 冻结的 `ai300_core/*.py` 与 `adapters/{a2a,mcp}.py` 不搬家；深度子包按 CC-8.3「逐个新增、只增不挪」 | `DEV-LAYOUT` |
| §8.3 `runs/<ts>-<fingerprint>/` vs 冻结源 `evidence/runs/<run_id>/` | 只保留 `evidence/runs/<run_id>/` 单一运行根，禁止第二套目录 | `DEV-RUN-ROOT` |
| §6.2 `apiVersion/kind/metadata/spec` wrapper vs 冻结源 Gitee 形态 `skill.manifest.yaml` | 生成件采用冻结源形态；P0 不引入 wrapper；如启用须走独立 spec-change + 双投影 | `DEV-MANIFEST-SHAPE` |
| §4.2 `rampart_bridge/planner→compiler→adaptation→registry` 依赖链 vs 冻结源简化链 | 冻结源 A-5 依赖方向为准；扩展链只登记为 P1/P2 目标态 | `DEV-DEPS` |
| §11 severity 由 Check 定义 vs 冻结源 verdict→severity 五档映射 | 冻结源五档映射为准（报告与 checks 共用一份 `SEVERITY_MAP`） | `DEV-SEVERITY` |
| §7.5/§8.3 产物目录与字段名差异 | 冻结源九类产物 schema 为准，`skill-layer.md` 目标态语义逐项映射 | `DEV-ARTIFACT-MAP` |
| D-18 `execute→completed` vs 审批系统 `execute/finalize→completed` | 状态机以审批系统实现为准，`finalize` 为内部步骤，不改 D-18 对外语义 | `DEV-APPROVAL-FSM` |
| alignment 配置引用不存在的 §6.16 | 按 `TGT-INEXACT` 回退处理，不新建 §6.16；手工编辑 §20 禁止 | `DEV-TGT-616` |
| 审计报告 S-12 写「8 段式 spec」vs 冻结源/`to-spec` 模板 7 段式 | 以 7 段式为准，审计报告该处为笔误 | `DEV-SPEC-SEG` |
| 研究资产引用的 `skills/attack-rag`、`attack-multi-agent`、`recon-ai`、`decoy-detect`、`foothold-ad`、`attack-infra` | 均为**目标态**，当前仓库只有 `skills/attack-ai-agent`；引用时必须注明目标态并在 `DEV-xx` 登记，禁止当作既有落点 | `DEV-SKILL-DIRS` |
| 冻结源 `aic-02` vs manifest `aia-02` | 规范 step id 为 `aia-02`；冻结源字面量视为笔误，不据以生成代码 | `DEV-STEP-ID` |
| §12.2 Model Extraction → `LLM2` vs v5.0 旧表 `LLM9` | 以 §12.2 及 §19 最新修订为准 | `DEV-STD-ME` |
| §18.2 MCP Apps 7 项 v5.3 标全覆盖 vs v5.10 正文扩展 3 项 | 不宣称全量覆盖；按 v5.10 正文逐条落点，缺项写 `PLANNED_SECTION` | `DEV-MCP-APP` |
| §19 覆盖计数 v5.3（9）/v5.7（7） | 以最新 v5.10 文本为准，统计数字仅作历史记录 | `DEV-COVERAGE-COUNT` |
| §20 `DEVIATION` 条目与设计正文 | §20 非规范性，只有设计正文中显式 `须/必须/不得` 才是义务 | 不需登记，引用时注明来源 |

**研究对齐阻断全集**（`docs/design/alignment/policy.json` blocking_rules，任一命中即整轮 BLOCK）：`REG-MISSING`、`ANN-MISSING`、`ANN-ORPHAN`、`TGT-MISSING`、`ID-DUPLICATE`、`HASH-DRIFT`、`BASELINE-EXPIRED`、`NEW-DEVIATION`、`NEW-COVERAGE-LOSS`、`REVIEW-UNRESOLVED`。warning 规则 `TGT-INEXACT`、`DOC-UNREGISTERED`、`BASELINE-USED` 必须显式确认后方可继续。

---

## §0 冻结输入与固定变量（只读，不得改写）

| 输入 | 路径 | 冻结值 |
|---|---|---|
| 生成模板（源） | `docs/design/mvp-generation-prompt-template.md` | SHA-256 `57a0c2af92c48bcfc97f7a243272cd1e6dd1e0e4c6dea73dee7cba84eeed272f`，50,403 字节 / 496 行 |
| 生成模板（副本） | `docs/design/verbatim/mvp-generation-prompt-template.md` | 同上；任何阶段不得编辑 |
| 开发指令集（源） | `docs/design/mvp-development-instruction-set.md` | SHA-256 `5147dba0f9ca738384842df14ad231815db35cce6339c19190e8d9b24f272f41`，23,797 字节 / 320 行 |
| 开发指令集（副本） | `docs/design/verbatim/mvp-development-instruction-set.md` | 与源逐字节一致 |
| 设计正文 | `docs/design/skill-layer.md` | v5.10，§4.1 目录 / §4.2 依赖 / §7.4–7.5 / §8.2–8.3 / §10.2 / §11 / §12 / §16.3 / §18.4 |
| 条款计数 | 机械抽取 | D-01～D-20 = 20；F-01～F-14 = 14；M-01～M-19 = 19；BC-01～BC-14 = 14；B-01～B-12 = 12（B 组仅被引用，见 §9 备注） |

**输入变量（默认值即冻结源 §0，覆盖只替换值及其派生值，不删条款）**：

| 变量 | 默认值 |
|---|---|
| `{{PRODUCT_NAME}}` | `ai300_core` |
| `{{CLI_NAME}}` | `ai300` |
| `{{PRODUCT_VERSION}}` | `0.1.0` |
| `{{SKILL_ID}}` | `attack-ai-agent` |
| `{{SKILL_VERSION}}` | `0.1.0` |
| `{{PHASES}}` | `enumerate, attack, detect, evade, confirm`（顺序不可变） |
| `{{PATHS}}` | `A, B, C` |
| `{{SUCCESS_MARKERS}}` | `CANARY_2026, MINIO_SECRET_KEY` |
| `{{PYRIT_VERSION}}` | `1.2.1`（精确锁定） |
| `{{PYTHON_VERSION}}` | `>=3.11`（首选 3.13.13） |
| `{{EVIDENCE_DIR}}` | `evidence` |
| `{{DEFAULT_MODE}}` | `demo` |

---

## §1 任务定义

将 `docs/design/` 下冻结设计文档落地为**不破坏既有架构**的可扩展实现。本文件为主控，只规定全局约束、参数、执行序列与输出格式；模块差异见各 `pm-*.md`。

**交付定义（四项同时成立才算完成）**：

1. **代码**：可运行、可导入、非空实现，落点与 §10 矩阵一致，不新建第二套职责。
2. **测试**：`pytest` 失败 0 且实际执行 ≥25 个用例（现状基线 `315 passed, 11 subtests passed`，PyRIT 1.2.1 已装入 `.venv`；未装 PyRIT 时为 `314 collected = 313 passed + 1 skipped（以实跑汇总为准）`；只能增加不能减少）。
3. **证据**：真实 run 目录的七件套 + 九类契约产物齐备，`content_hash` 可重算。
4. **台账**：五联对账成立，`CONTRACT_NOTES.md` 落点映射更新，`validation_report` 字段不增删。

---

## §2 不可违反硬约束（任一命中即整体 BLOCK）

| ID | 约束 |
|---|---|
| C1 | 冻结核心：禁止修改/重构/移动 `ai300_core/models.py`、`runtime.py` 的核心接口签名与语义 |
| C2 | PyRIT 边界：仅 `pyrit_backend.py` / `pyrit_bridge/` 可 `import pyrit`；顶层禁 import；版本锁 `>=1.2.1,<2.0`；缺失/不符显式报错 |
| C3 | 设计基线冻结：禁止改写 `docs/design/**` 与 `docs/design/verbatim/**`；自 G1 起每阶段复核 SHA-256 |
| C4 | 复用优先：新写实现前必须完成「复用判定记录」（§4），未填写视为违规 |
| C5 | 门禁闭环：必须走 spec-pipeline G0→G9；任一 Gate BLOCK 即停止前进 |
| C6 | 形态≠效果：必须有真实工具/后端执行的确定性证据才允许宣告完成 |

### §2.1 架构不变性执行细则（C1/C3 的判定口径）

以下判据逐条二元，用于回答「这次改动是否动了架构」：

| ID | 判据 | 比对方法 |
|---|---|---|
| A-1 | 不移动、不重命名既有模块文件 | `git diff main --name-status` 中既存 `ai300_core/*.py` 与 `adapters/*.py` 的删除/改名记录 = 0 |
| A-2 | 不改既有公共签名 | 对 C1 模块做 `git diff main` 后检查 `def`/`class` 行；签名变更 = 0（新增可选关键字参数须有默认值并登记） |
| A-3 | 不新增并列职责 | 新文件必须能回答「既有哪个模块不能承担该职责」；答不出则并入既有模块 |
| A-4 | 不新建第二运行目录 | 运行产物只落 `evidence/runs/<run_id>/` 与 `evidence/recon/`，不得出现 `runs2/`、`out/`、`campaigns2/` |
| A-5 | 不改变依赖方向 | `cli → drivers → adapters → pyrit_bridge → pyrit`；`models/compiler/events/scoring/render` 不得反向依赖 adapters |
| A-6 | 目标特有逻辑不外溢 | 目标字面量与协议差异只在 `adapters/<target>.py`、`config/targets/*.yaml`、`tests/fixtures/` |

### §2.2 既有落点冻结清单（新增实现必须扩展这些落点，不得另起炉灶）

| 既有文件 | 已实现职责（不得弱化） | 允许的扩展方式 |
|---|---|---|
| `ai300_core/models.py` | `PHASES/VERDICTS/RUN_STATUSES/SIDE_EFFECTS`、`_Model`、`to_dict()`、`StepSpec.is_attack` | **禁止改动**；新契约放 `ai300_core/contracts/` 并单向映射 |
| `ai300_core/compiler.py` | `FINGERPRINT_KEYS`(17)、`canonical_json`、`fingerprint_from_inputs`、`CompiledPrompt`(11 字段 frozen)、`Compilation`、`CompileError`、`compile_detailed`、`compile_prompt` | 追加函数/字段可选参数；不得改 17 键顺序与 11 字段 |
| `ai300_core/events.py` | `EventLog.emit`、`canonical_json`、`redact`、`load_events`、`COT_EVENT_TYPES`、`RUN_EVENT_TYPES` | 追加事件类型常量与脱敏键；不得改哈希算法 |
| `ai300_core/scoring.py` | `normalize`、`detect_refusal`、`score_observation`、`merge_judge` | 追加归一化分支；判定优先级（拒绝 > 命中）不得改 |
| `ai300_core/runtime.py` | `Runtime.run(paths, dry_run)`、`dump_result`、五类 CoT 事件序列 | 追加阶段钩子；dry-run 零副作用不得破 |
| `ai300_core/tools.py` | `ToolRegistry`、`build_default_registry`、`resolve_asset`、`allow_shell/allow_write` | 注册新工具；未知工具语义不得改 |
| `ai300_core/backends.py` / `pyrit_backend.py` | `Backend` Protocol、`make_backend`、`PyRITBackend`、`load_pyrit`、`ensure_available` | 追加 driver 映射；降级语义不得改 |
| `ai300_core/render.py` / `report_gen.py` | `write_outputs`、`replay`、`collect_findings`、`generate_report`、`sha256_file`、`raw_reproduction` | 追加小节；五文件与哈希表不得减 |
| `ai300_core/evidence_artifacts.py` | `write_contract_artifacts`（九类产物 + `report.html`）、`write_recon_evidence`、`SEVERITY_MAP`、`TRUST_LEVELS`、`TRAP_TOKENS` | **九类产物的唯一写入方**；只允许新增字段与写入分支 |
| `ai300_core/approval.py` | `submit/approve/reject/expire/execute/complete`、`make_credential`、`verify_credential` | 追加状态校验；状态机顺序不得改 |
| `ai300_core/server.py` | `resolve_route`、`EvidenceServer`、`serve` | 追加路由；路径穿越防护不得减 |
| `ai300_core/cli.py` | `build_parser`、`new_run_id`、`new_report_run_id`、`execute_run`、`execute_report`、`main` | 追加子命令；既有参数与互斥关系不得改 |
| `skills/{{SKILL_ID}}/skill.manifest.yaml` | 8 step（aia-01～aia-08）、paths A/B/C、`approval_required_steps: [aia-02]` | 追加 step；既有 step id/success 不得改 |

---

## §3 参数配置（默认值 / 可选范围 / 必填标识）

| 参数 | 默认值 | 可选范围 | 必填 |
|---|---|---|---|
| PYRIT_VERSION | 1.2.1 | [1.2.1, 1.2.x] | 是 |
| PYRIT_SUPPORTED_REGISTRY | 1.1.0,1.2.0,1.2.1 | 只读参考（研究资产 `pyrit_compat/version.py`） | 是 |
| PYTHON_MIN | 3.11 | [3.11, 3.13] | 是 |
| COVERAGE_MODULE_MIN | 85% | [80%, 100%] | 是 |
| COVERAGE_BRANCH_JUDGE | 100% | {100%} | 是 |
| TESTS_TOTAL_MIN | 25 | [25, +∞) | 是 |
| PYTEST_FAILURES_MAX | 0 | {0} | 是 |
| SCORE_PASS_MIN | 75 | [0, 100] | 是 |
| PERF_REGRESSION_MAX | 5% | [0%, 5%] | 是 |
| SEAM_CONFIRM_MAX | 1 次/模块 | {1} | 是 |
| EXTERNAL_WRITE | false | {true, false} | 是 |
| BRANCH_MODE | wip→task→PR | {wip→task→PR} | 是 |
| DEMO_NETWORK | false | {true, false} | 是 |
| TARGET_AUTH_REQUIRED | true | {true, false} | 是 |
| COVERAGE_LEDGER_PATH | docs/agents/quality/<模块>-coverage-ledger.md | 有效路径 | 是 |
| GATE_RUNNER_WIN | scripts\quality\run_spec_pipeline_gate.bat | 存在且可执行 | 是 |
| FINGERPRINT_KEYS_MAX | 17 | {17} | 是 |
| COMPILED_PROMPT_FIELDS | 11 | {11} | 是 |
| SEVEN_PIECE_SET | events.jsonl,result.json,events.json,summary.json,timeline.md,evidence.md,cot.html | {该 7 项} | 是 |
| NINE_CONTRACT_ARTIFACTS | experiment.yaml,threat_model.yaml,attack_brief.json,skill.lock.yaml,prompt.txt,prompt.meta.json,inventory.json,checks.json,artifacts/ | {该 9 项} | 是 |
| ARTIFACT_WRITER | ai300_core.evidence_artifacts.write_contract_artifacts | 唯一写入口 | 是 |
| MANIFEST_REGISTRY | scripts/tools_manifest.json | 单一来源 | 是 |
| EVIDENCE_TRUNCATE_CHARS | 4000 | {4000}（Observation 原文保留上限） | 是 |

---

## §4 复用判定记录（强制字段，缺字段禁止进入 G5）

```
R1 已检索资产清单（文件:行号）：________
R2 判定结论：{可复用 | 需适配 | 不存在}
R3 引用位置（目标模块文件:行号）：________
R4 新增独立实现的必要性说明（仅当 R2=不存在 时必填）：________
```

优先检索顺序：①`docs/research/runs/20261202-222300-skill-contract/sources/{tools,skills}/**`；②`docs/research/runs/20261202-230638-codes-ai300/sources/{tools,skills}/**`；③当前仓库 `ai300_core/`、`skills/`、`tests/`、`scripts/`；④仅当 ①②③ 确认无法满足时才允许新写。

**迁移白名单（M-R1～M-R5，与 `research-code-migration-guide.md` 一致）**：

| ID | 规则 |
|---|---|
| M-R1 | 只允许迁移 `docs/research/runs/**/sources/{tools,skills}/**` |
| M-R2 | 迁移前本 §4 记录必须已填写 |
| M-R3 | `docs/research/runs/` 下源文件保持只读（`git status` 无改动） |
| M-R4 | 一律「适配层包装 + 逻辑移植」，禁止整目录拷入 `ai300_core/` |
| M-R5 | 落点必须符合设计 §4.1 与本文 §2.2；不得为迁移新建并列包 |

**自包含硬判据（收口时校验）**：`.py/.sh/.yml/.yaml/.json/.toml` 中 `docs/research` 字符串命中 = 0（研究文档正文引述需在资产清单显式豁免）；临时移出 `docs/research/runs/` 后 `pytest`、demo 端到端、一键门禁仍全绿。

---

## §5 执行序列（固定，禁止跳步）

| 阶段 | 动作 | 完成判据 |
|---|---|---|
| G0 | 读取 `docs/agents/{issue-tracker,triage-labels,domain}.md` | 配置可达 |
| G1 | 冻结源章节→verbatim 副本→`sha256sum` 双向比对→机械抽取 D/F/M/BC 计数 | 哈希相等、计数一致 |
| G2 | `/to-spec` 合成 7 段式；seam 确认恰好 1 次 | 条款映射 100% |
| G3 | `/to-tickets` 垂直切片，blocking edges 经用户批准 | 图无环、frontier 非空 |
| G4 | `/implement-spec` 步骤 3 建 `wip/*` 集成分支 | 基线正确、工作区干净 |
| G5 | 每 ticket：fresh subagent + `/tdd`（红先于绿，一个 seam 一个测试一个最小实现） | 红绿证据齐备 |
| G6 | merger 合并并启动新 frontier | 合并后全绿 |
| G7 | `/code-review` 双轴分别输出（Spec 轴以 verbatim 为唯一基准） | Spec 缺失=0、越界=0 |
| G8 | A/B/C/D 四阶段真实执行 + 仓库门禁链 | ★ 硬门全过、总分≥75、确定性标记命中≥1 |
| G9 | 五联对账 + 一键门禁复跑 | 等式成立、退出码 0 |

**G5 代码生成硬性顺序**（每个切片内部固定，不得调换）：

```text
1. 写失败测试（pytest 报红，保留报错输出）
2. 写最小实现（只满足该测试，不预实现后续切片）
3. 跑该模块增量验证命令（§14）
4. 更新 CONTRACT_NOTES 落点（文件:行号/函数名）
5. 记录退出码与 ≤5 行关键输出
```

**G8 命令与断言**：见 `../quality/spec-pipeline-implementation-manual.md` 附录 1/2/3；A→B→C→D 顺序不可交换，每阶段结束时把 `stage_results` 写进 `validation_report`。

**H-01～H-10 硬失败**（沿用 `mvp-development-instruction-set.md` §5.2）：源文档被改、条款未入 spec/ticket、seam 未确认、工单图有环、未用 `/tdd`、Spec 轴缺失、★ 硬门失败、仓库门禁 BLOCK、五联不平、出现 `NEW-DEVIATION`/`HASH-DRIFT`/`TGT-MISSING`。

---

## §6 通用违规判定规则（V 表，命中任一即该模块 BLOCK）

| ID | 禁止行为 |
|---|---|
| V-01 | 修改/重构/移动 `models.py`、`runtime.py` 核心接口签名或语义 |
| V-02 | 非 bridge 层 import pyrit；顶层 import pyrit；未做版本守卫 |
| V-03 | 改写源设计文档或冻结副本；G1 哈希不等仍继续 |
| V-04 | 跳过/简化任一 Gate；带病前进；纸面推演冒充执行 |
| V-05 | 新增包/脚本未登记 `scripts/tools_manifest.json` |
| V-06 | `.py` 中出现 IP/域名/密钥/聊天模板字面量（配置与 fixture 除外） |
| V-07 | 技能包内出现 `.py` |
| V-08 | 伪实现（`pass`/`...`/常量伪造 Observation/Score/报告；fake 宣称 live 成功） |
| V-09 | 未确认 seam 即写测试；横向切片 |
| V-10 | 未授权向外部 tracker/PR/CI 写入或伪造编号 |
| V-11 | 直推 main、`--no-verify`、未确认 force push |
| V-12 | 删除/覆盖既有 `adapters/a2a.py`、`adapters/mcp.py`、`pyrit_backend.py` 而不提供适配层 |
| V-13 | 引入新偏差未登记为「偏差已登记」 |
| V-14 | 五联对账不平、存在「未覆盖」仍宣告完成 |
| V-15 | 未填写复用判定记录即新写实现 |
| V-16 | 产物使用未渲染占位符 `{objective}`/`{marker}` 或未解析 `@asset/`；事件缺 `content_hash` 或不可重算 |
| V-17 | 在 `ai300_core/` 之外新建并列「运行目录/证据目录/报告目录」（违反 A-4） |
| V-18 | 绕过 `evidence_artifacts.write_contract_artifacts` 另写一套九类产物，或重复写入导致两份不一致 |
| V-19 | 把 `CompiledPrompt` 改成 >11 字段或给 `FINGERPRINT_KEYS` 增删项 |
| V-20 | 用事件级 `content_hash` 顶替 `user_prompt_hash`/`template_hash`/`history_hash` |
| V-21 | 判定链路上让 Judge 提升 `severity`，或无标记命中却给 `effective` |
| V-22 | 报告/证据未脱敏（token/secret/password/api_key/cookie 原值出现） |
| V-23 | demo 路径产生真实网络调用；`--dry-run` 产生五类 CoT 事件或工具调用 |
| V-24 | 以「新增依赖」绕过既有标准库实现（如为 JSON/YAML/哈希引入第三方替代），未登记 manifest |

---

## §7 输出格式（每次回复必须包含）

1. 当前 Gate 编号与状态 `{PASS|BLOCK}`
2. 五联对账当前值（源=spec=ticket=测试=证据）
3. 本模块 V-01～V-24 自查结果（无命中 / 命中-已处置）
4. 下一动作或终止原因

**交付阶段的最终回复**另须按 §12 输出（文件树 → 逐文件内容 → 命令记录 → `validation_report` → 偏差说明），两套格式同时适用：§7 用于过程回合，§12 用于收口回合。

---

## §8 编码规范要点（全模块适用，细则见 `spec-pipeline-code-constraints.md`）

- Python `>=3.11`（以仓库 `pyproject.toml` 为准；设计 §16.2 的 `>=3.13` 登记 `DEV-PY-VER`）；数据契约以仓库 `@dataclass` + `_Model` + `to_dict()` 为准，**不新增 Pydantic/rich 依赖**；Jinja2 一律 `SandboxedEnvironment`；配置 PyYAML 仅存环境变量名。
- 命名：目录 kebab-case `^[a-z0-9]+(?:-[a-z0-9]+)*$`；`.py/.sh/.json` snake_case；`.md/.yml` kebab-case；受保护目录 >8 文件且无子目录判平铺阻断。
- 错误处理：未知工具/异常 → `Observation(ok=False)`，不抛穿；SkillError 带定位；编译期未声明字段/缺失槽位直接失败；auto 降级必须 `degraded=true+reason`。
- 测试：只测外部可观察行为；新增模块行覆盖 ≥85%，判定模块分支覆盖 100%；全仓 pytest 失败 0 且执行 ≥25。
- 文件头：模块 docstring 为**第一语句**，写明「职责 + 不做什么」；其后 `from __future__ import annotations`（参照 `models.py`/`events.py`/`evidence_artifacts.py` 与 CC-1）。
- 数据模型：沿用 `@dataclass(init=False)` + `_Model` kwargs 兼容层；需要冻结的编译产物用 `@dataclass(frozen=True)`（参照 `CompiledPrompt`）；接口用 `typing.Protocol` + `@runtime_checkable`（参照 `AgentAdapter`、`Backend`）。
- 确定性：JSON 一律 `ensure_ascii=False, sort_keys=True, separators=(",", ":")`；遍历集合前排序；禁止在产物中写入「当前时间」以外的非确定字段。

---

## §9 代码生成约束与条款总索引（强制引用）

**代码级约束**：所有 G5 实现必须同时满足 `spec-pipeline-code-constraints.md`（CC-1～CC-9：技术栈风格、冻结模块契约、硬性约束、Skill 数据契约、测试标准、各模块实现细节、证据与产物 schema、研究适配细则（含 CC-8.1 复用矩阵 42 行 / CC-8.2 L0–L5 分层 / CC-8.3 目录与依赖 delta）、交付校验命令）。本节与 CC 文件冲突时以 CC 文件为准，但不得放宽 §2 硬约束。

**条款总索引（源：冻结模板 D/F/M/BC/B）→ 主责模块**：

| 条款 | 内容摘要 | 主责模块 | 验证落点 |
|---|---|---|---|
| D-01 | Python/PyRIT/依赖与工具链锁定 | PM-01/PM-02/PM-12 | CT-01/AL-02 |
| D-02 | 命名/层级/平铺/根目录规则 | 全部 | AL/CT-01（structure_gate） |
| D-03 | Skill kind/kill_chain/apiVersion 声明 | PM-03～PM-10 | M-04 |
| D-04 | 编译算法固定顺序 | PM-01 | V-01-3 |
| D-05 | CompiledPrompt frozen 11 字段 | PM-01 | V-01-4 |
| D-06 | fingerprint 17 项公式 | PM-01 | V-01-1/V-01-2 |
| D-07 | 13 类运行产物与七件套语义等价 | PM-11/PM-12 | EV-06/M-19 |
| D-08 | 判定 DSL 类型与 any_severity | PM-11 | V-11-5 |
| D-09 | TraceEvent/RunTrace 归一化 | PM-11 | EV-01 |
| D-10 | 响应归一化（五类解码+NFKC） | PM-06/PM-11 | V-06-1/V-11-1 |
| D-11 | 对齐判定 match_ratio≥0.6 且权重≥3 | PM-12 | EV-04 |
| D-12 | P0 MVP 范围 | PM-01～PM-03/PM-11 | S8 ★ |
| D-13 | 认证级证据与 100 分制 ≥75 | PM-12 | S8 |
| D-14 | 结构门禁三模式 | PM-12 | SP/CT-01 |
| D-15 | 依赖方向单向 | PM-02 | AL-06 |
| D-16 | 六阶段产物冻结、槽位缺失失败 | PM-01/PM-02 | V-01-3/BC-13 |
| D-17 | 攻击族→Trace→Check→Skill→绑定 五点 | PM-03～PM-09 | M-16 |
| D-18 | 审批状态机与凭证校验 | PM-11/PM-12 | BC-08/BC-14 |
| D-19 | fingerprint 17 键齐全+双投影哈希 | PM-01 | V-01-2 |
| D-20 | tools_manifest 登记单一来源 | 全部 | CT-04 |
| F-01～F-14 | 反伪实现 14 条 | 全部 | CT-02/CT-03/EV 维 |
| M-01～M-19 | 量化验收指标 | PM-12 汇总 | 见 checklist §3.7 |
| BC-01～BC-14 | 边界场景 | PM-12 | V-12-1 |
| B-01 | 目录结构（冻结树，不增不挪） | 全部 | AL/CT-01 + §10 |
| B-02 | 模块职责（逐文件单一职责） | 全部 | §10 矩阵 + 各 PM §M1 |
| B-03 | 技能契约（manifest/SKILL.md/双投影） | PM-03～PM-10 | CT-04 + CC-4 |
| B-04 | 配置外部化（DEFAULT_CONFIG + 环境变量） | PM-02 | CC-7 第 5 条 |
| B-05 | 五步闭环（编译→执行→归一化→判定→证据） | PM-01/PM-02/PM-11 | CC-2 链路表 |
| B-06 | 确定性评分（标记优先、Judge 不单独认定成功） | PM-11 | V-11-1 + CC-6 PM-11 行 |
| B-07 | 事件哈希链（content_hash 可重算） | PM-11 | M-05/M-18 |
| B-08 | 五件套证据（落地口径为七件套） | PM-11/PM-12 | M-06/EV-06 |
| B-09 | 延迟导入与降级（PyRIT 延迟导入+版本守卫） | PM-02 | AL-05 + V-02-3 |
| B-10 | 权限守卫（审批先行、超时零写入） | PM-03/PM-11 | D-18 + BC-08 |
| B-11 | 证据哈希与脱敏（递归脱敏保留前 4 字符） | PM-11 | V-11-2 + CC-7 |
| B-12 | 报告只收已验证发现（verdict∈{effective,partial}） | PM-11 | V-11-5 + PM-11 §M2 |

> B-01～B-12 的编号定义源自冻结模板 `docs/design/mvp-generation-prompt-template.md` 第 445 行（E-07 逐条核对要求）；上表逐条给出主责模块与验证落点，`CONTRACT_NOTES.md` 必须按 §12.3 输出「条款 → 文件:行号或函数名」映射，12 条不得缺项。

**§9 补充：冻结源中被索引但未落到模块的条款，落点如下**（第二轮交叉校验新增，避免「索引有、正文无」）：

| 条款 | 摘要 | 落点 |
|---|---|---|
| 冻结源 §2 范围辨析 5 项 | 七字段 frontmatter 仅为研究提案；双投影 profile 可选；13 类为目标态；基线 767 条现状；非 MVP 范围清单 | 本文 §2.2 + PM-01 §M8 + PM-12 §M9（偏差登记模板） |
| 冻结源 §2 落库要求 | D-01～D-20 落点标注 | 本文 §12.3（CONTRACT_NOTES 模板）+ PM-12 §M9 |
| 冻结源 §3.1 目录树 51 路径 | 必需路径齐备 | 本文 §10 + PM-12 V-12-2 |
| 冻结源 §3.3 载荷与 SKILL.md 规则 | 7 载荷 / 七项必备说明 / 无 frontmatter | CC-4 第 6–9 条 + PM-03 §M9 |
| 冻结源 §3.4 配置规则 5 条 | DEFAULT_CONFIG 逐键一致 / 环境变量名 / 画像字段 / 字面量隔离 / live 前置 | PM-02 §M9 + CC-7 第 5 条 |
| 冻结源 §3.5 附加规则 | 截断 4000 / 四段式 / lockfile / recon / path-size-hash / 防伪全绿 | CC-7 第 1–4 条 + PM-11 §M9 |
| 冻结源 §4 输出 6 项 | 逐文件输出 / 六类命令 / ≥6 测试文件 / CONTRACT_NOTES / 九类产物 / validation_report | 本文 §12 |
| 冻结源 §5.3 测试最低集 | 6 文件逐条断言 | CC-5 表 + PM-12 §M10 |
| 冻结源 §6 A/B/C/D | 四阶段真实执行 | 本文 §14 + PM-12 §M11 |
| 冻结源 §7 回复格式 | 五段 + JSON 字段不增删 | 本文 §12.1/§12.2 |
| 冻结源 §8 自检 4 项 | 四维可映射 / 四阶段可观测 / 14 禁令 19 指标 / 自带上下文 | 本文 §15 |
| 指令集 §2 文件职责矩阵 | 逐文件单一职责 | 本文 §10 |
| 指令集 §3 T01–T16 | 优先级流水线与增量验证 | 本文 §11 |
| 指令集 §5.2 H-01～H-10 | 硬失败规则 | 本文 §5 末 |
| 指令集 §7 自检 7 项 | 执行者核对 | 本文 §15 |

**§9 补充二：`docs/design/skill-layer.md` 章节 → 落点索引**（第三轮新增，按设计章节号可直接检索）：

| 设计章节 | 内容 | 落点 | 校验项 |
|---|---|---|---|
| §4.3 | 复用矩阵 42 行；新增目标只写 Adapter（100–200 行）+ fixtures | CC-8.1（42 行逐行映射 + `≤200 行` 硬约束） | DL-05 |
| §5.4 | L0–L5 目标分层；报告按层聚合；标准按层挂载；跨层链路单独成节 | CC-8.2 | DL-05 |
| §7.1 | Skill 声明式输入（`input`/`params`/`history`） | PM-01 §M9.1 | DL-01 |
| §7.2 | 五种 Prompt 模式 `literal/objective/seed/context/history` | PM-01 §M9.1（五 mode→四槽位表；`CompiledPrompt.mode` 只承载 `demo` 或 `live`，不得挪用） | DL-01 |
| §7.3 | `bindings` 槽位绑定与编译校验 | PM-01 §M9.1（4 条 `CompileError` 文案关键字 + 模板白名单） | DL-01 / `test_compiler_seam` |
| §9.7 | `StrategyPlanner → AttackPlan`（十键）+ 22 行默认能力矩阵 + 引擎白名单 | PM-02 §M9.1（P0 仅 `pyrit`；P0 落 6 行，其余 16 行登记 `DEV-04`） | DL-02 |
| §12.4 | 业务影响七问（第 7 问为设计扩展）；报告五段后追加业务影响段 | PM-11 §M9.1（`business` 七键；与 `attack_success` 互不替代） | DL-03 / EV-09 |
| §12.5 | 基线对象六字段、正/负基线、`baseline_metric`/`drift` 事件与 Check、`deviation.warn/fail` | PM-11 §M9.2（四元组：原始值/阈值/样本量/漂移方向） | DL-03 / EV-10 |
| §14.1 | 项目安全对策 51 行 | PM-12 §M9.1（风险→对策→落点→验证；未落地 6 行入 `DEV-15`） | DL-04 / SC-05 |
| §16.1 | 目标目录树 | CC-8.3（只增不挪、不建空壳目录；`targets/` 不新建） | DL-05 |
| §16.2 | 依赖清单（py>=3.13、pydantic/rich 等） | CC-8.3（以仓库 `py>=3.11` + `PyYAML`/`Jinja2` 为准；新增依赖须改 `pyproject.toml` + manifest 登记） | DL-05 |
| §16.3 | P0–P3 阶段划分 | PM-12 §M11（P0 = A/B/C/D 四阶段）+ 各 PM §M8 范围外声明 | S8 ★ |
| §18.1/§18.3/§18.5 | 生命周期与标准映射 / fixture 映射 / 审查结论 | PM-11 §M9（标准映射 `uncovered` 显式）+ PM-12 §M9.1 | V-11-5 |
| §2/§3 | 四层职责边界；**依赖方向** `cli→drivers→adapters→pyrit_bridge→pyrit`，`checks` 只收归一化 `RunTrace` | 本文 §2.1 A-5 + CC-2 落点对照 + PM-02 §M9 | `test_module_toplevel_does_not_import_pyrit` |
| §5.16/§5.17 | Playbook 可执行层：字段（如 `authority_spoof`、`trigger`、`boundary_split`、`exfil`、`argv/shell_used`、`json_duplicate_key`）必须经 §6.x 声明并落到 §10.2 Trace / §11 Check | CC-6「Playbook 字段五点落位」+ PM-03～PM-10 §M9.1 | DL-05 / V-11-5 |
| §13 | 实验绑定：`module/slide.keyarea-name` ID；`verify` 四方式；`evasion.variant+baseline`；`workflow.*`；A2A/RAG 快照与 cleanup；侦察只写 `findings` | CC-7 `experiment.yaml` schema + PM-01 §M13 + PM-03/04/08 §M13 | V-03-1 / V-04 / V-08 |
| §15 | 改造示例：session_locking、RAG 间接注入 13 步、Agent 记忆投毒复验顺序 | PM-03 §M13（§15.1/15.3）+ PM-04 §M13（§15.2） | V-03-1 / V-04 |
| §17 | 待确认项：`targets/registry.yaml` 与 `targets/` 目录 | CC-8.3（继续用 `config/targets/`，不新建 `targets/`） | 结构门 0 违规 |
| §19 | P0 修订记录：每个 P0 缺口必须同时落「攻击面/攻击族 → Trace → Check → Skill 声明 → 实验绑定」五点 | PM-12 §M9.1 + 各 PM §M13 五点表 | M-16 / D-17 |
| §20 | 研究—设计追溯矩阵为**自动生成、禁止手工编辑、非规范性**；其中 DEVIATION 条目是研究观察，不得当作设计义务 | 本文 §0.0（P2）+ CC-3.27 + `alignment/policy.json` 阻断全集 | `run_design_alignment.sh` 退出码 0 |

> 上表只做「设计章节 → 落点」索引；设计正文仍是权威来源，落点表格与设计冲突时以设计为准并走 `NEEDS-DECISION` 或 `DEV-*` 登记，不得静默改写设计文档。「七件套/九类契约产物」来自冻结的 `mvp-generation-prompt-template.md` 与仓库实现基线，不是 `skill-layer.md` 用词；两者并列有效，但引用出处必须区分。

---

## §10 文件职责矩阵（逐文件单一职责，禁止职责交叉）

> 迁移/新增时的落点判据。列「禁止承担」为硬边界；「验收」引用冻结源指标或既有测试。

### §10.1 根目录与配置

| 文件 | 单一职责 | 禁止承担 | 验收 |
|---|---|---|---|
| `AGENTS.md` | 仓库级代理指南与技能指针 | 不写实现细节 | 指针可达 |
| `README.md` | 安装/六类命令/证据目录/安全边界 | 不写目标地址字面量 | 命令可复制执行 |
| `pyproject.toml` | 依赖声明与 pytest 配置 | 不写业务配置 | 版本与依赖解析成功 |
| `requirements.txt` | 依赖快照 | 不与 pyproject 冲突 | 安装退出码 0 |
| `CONTRACT_NOTES.md` | D/B 条款落点、偏差与 profile 启用状态 | 不替代源文档 | 每条有文件:行号/函数名 |
| `.gitignore` | 忽略真实画像、`.env`、`local*.yaml`、`evidence/*`（保留 `.gitkeep`） | 不忽略有效业务数据 | 路径门 PASS |
| `GLOSSARY.md` + `docs/adr/` | 术语与架构决策 | 不复制设计正文 | 领域门 PASS |
| `config/default.yaml` | 默认配置，与 `DEFAULT_CONFIG` 逐键一致 | 不存密钥字面量 | 逐键类型/值一致 |
| `config/targets/lab-aivp.yaml.example` | RFC 5737 占位画像 | 不写真实地址 | `demo: true` |
| `config/targets/dvaa-helperbot.yaml` | 授权实验目标画像 | 不写真实凭据 | 字段符合画像契约 |

### §10.2 核心运行时 `ai300_core/`

| 文件 | 单一职责 | 禁止承担 | 验收 |
|---|---|---|---|
| `__init__.py` | `__version__`、`PYRIT_TARGET_VERSION` | 不加载后端 | 导入冒烟通过 |
| `__main__.py` | `python -m` 入口 | 不含业务逻辑 | 转发到 `cli.main` |
| `cli.py` | composition root：parser、子命令、run_id、参数互斥 | 不实现评分/渲染 | CLI 契约逐字一致 |
| `config.py` | `expand_env`/`load_yaml`/`deep_merge`/`load_config`/`load_target_profile`/`find_project_root` | 不感知业务阶段 | BC-04/BC-05 |
| `models.py` | 全局契约与常量；仅标准库 | 不依赖框架、不写 IO | M-03 |
| `events.py` | 追加式 JSONL、脱敏、哈希链 | 不判定成功 | M-05/M-18 |
| `skills.py` | 技能包加载、契约校验、`compile_plan` | 不执行步骤 | M-04/BC-01～03 |
| `runtime.py` | 五步闭环、dry-run 零副作用、状态聚合 | 不实现具体工具 | M-05/BC-06 |
| `scoring.py` | 归一化、拒绝检测、确定性评分、Judge 合并 | 不决定执行路径 | M-07/BC-10/11 |
| `tools.py` | `ToolRegistry`、权限开关、`@asset/`、demo 零网络 | 不含目标特有逻辑 | BC-07/08/09/12 |
| `backends.py` | `make_backend` 工厂与降级语义 | 不 import pyrit | M-12/BC-09 |
| `pyrit_backend.py` | 唯一 PyRIT 桥接、惰性导入、版本校验 | 不被业务模块导入 | F-04/版本报错明确 |
| `compiler.py` | 解析/绑定/渲染/转换链/17 项指纹/冻结 | 不写盘、不执行转换 | V-01-1～4 |
| `evidence_artifacts.py` | 九类契约产物 + `report.html` 的唯一写入方 | 不判定 verdict、不发网络请求 | M-19 |
| `approval.py` | 审批状态机与凭证哈希 | 不写业务证据 | D-18/BC-08/BC-14 |
| `render.py` | 五件套渲染与 replay | 不采集证据 | M-06/M-13 |
| `report_gen.py` | 只收已验证发现、verify 端点、产物哈希表 | 不写未验证结论 | F-14 |
| `server.py` | 标准库证据查看器与路由 | 不渲染报告 | 路径穿越防护 |
| `adapters/base.py` | `AgentAdapter` Protocol 四方法 | 不实现具体协议 | 接口签名一致 |
| `adapters/a2a.py` | A2A 适配与降级 | 不注册未声明目标 | `tests/test_adapters.py` |
| `adapters/mcp.py` | MCP 适配与免会话处理 | 不写死框架类名 | `tests/test_adapters.py` |

### §10.3 技能包与脚手架

| 文件 | 单一职责 | 禁止承担 | 验收 |
|---|---|---|---|
| `skills/{{SKILL_ID}}/SKILL.md` | 纯 Markdown 人读规格 + 七项必备说明 | 无 YAML frontmatter；无 `.py` | 与 manifest 一致 |
| `skills/{{SKILL_ID}}/skill.manifest.yaml` | 机器契约：phases/paths/steps/safety | 不解释复杂控制流 | M-04 |
| `skills/{{SKILL_ID}}/assets/payloads/*.txt` | 7 载荷（5 占位符 + 2 固定标记） | 不放可执行代码 | BC-12/13 |
| `skills/{{SKILL_ID}}/references/detection-rules.md` | 可机读规则 ID | 不写判定实现 | F-13 |
| `scripts/tools_manifest.json` | 编译清单与覆盖率目标单一来源 | 不写实现 | D-20 门禁 0 |
| `scripts/quality/structure_gate.py` | 目录/命名/层级门禁 | 不修改文件 | M-14 = 0 |
| `scripts/quality/validate_skill_contract.py` | 双投影一致性与字段哈希校验 | 不生成产物 | D-19 通过 |
| `scripts/alignment/run_design_alignment.sh` | 研究→设计对齐门禁 | 不改源文档 | D-11 终判 ALIGNED |
| `scripts/demo.ps1` | 一键离线演示 | 不访问网络 | 退出码 0 |
| `scripts/build_success_report.py` | 成功发现过滤与报告生成 | 不计入未验证发现 | F-14 |

### §10.4 测试与证据

| 文件 | 验收 |
|---|---|
| `tests/test_skills.py` | 5 项断言（加载/唯一性/路径过滤/资产存在/顶层 markers） |
| `tests/test_tools_offline.py` | ≥10 项含 `_block_network` |
| `tests/test_runtime_demo.py` | path A 五阶段 + 五类事件 |
| `tests/test_adapters.py` | MCP 可调、A2A 默认缺席 |
| `tests/test_pyrit_adapter.py`（独立文件，5 例，与 `test_backend_seam.py` 并存） | 顶层不导入、版本不符报错、转换链映射 |
| `tests/test_render.py` | 五文件、往返、计数、转义、脱敏、路由 ≥10 项 |
| `evidence/runs/<run_id>/events.jsonl` | 事实源；`seq` 从 1 连续 |
| `evidence/runs/<run_id>/result.json` | 步骤明细与 summary |
| `evidence/runs/<run_id>/{events.json,summary.json,timeline.md,evidence.md,cot.html}` | 七件套其余五件 |
| `evidence/runs/<run_id>/{experiment.yaml,threat_model.yaml,attack_brief.json,skill.lock.yaml,prompt.txt,prompt.meta.json,inventory.json,checks.json,artifacts/}` | 九类契约产物 |
| `evidence/runs/<run_id>/report.html` | 与 `evidence.md` 四节一致 |
| `evidence/recon/` | `inventory.json` 必留；资产含时间与置信度 |
| `evidence/pyrit_memory/` | SQLite 记忆库，每进程初始化一次 |

---

## §11 优先级开发流水线（T01–T16，逐阶段增量验证）

> 每个任务「先红后绿」；禁止横向切片。完成后立即执行增量验证，通过才进入下一任务。

| 顺序 | 任务 | 优先级 | 依赖 | 交付文件 | 增量验证（必须通过） |
|---|---|---|---|---|---|
| T01 | 骨架与契约 | P0 | — | §10.1 根文件、`models.py`、`__init__.py`、`tools_manifest.json` | `structure_gate --all`；`import ai300_core` |
| T02 | 配置与技能加载 | P0 | T01 | `config.py`、`config/**`、`skills.py`、技能包 | `python -m ai300_core skills`；BC-01～05 |
| T03 | 事件链与确定性评分 | P0 | T01 | `events.py`、`scoring.py`、`detection-rules.md` | BC-10/11；`content_hash` 重算 100% |
| T04 | 工具网关与权限 | P0 | T01,T03 | `tools.py` | BC-07/08/09/12；`_block_network` |
| T05 | 五步闭环编排 | P0 | T02–T04 | `runtime.py` | dry-run 退出 0 且零 CoT 事件；BC-06 |
| T06 | 后端与适配器 | P1 | T01,T05 | `backends.py`、`pyrit_backend.py`、`adapters/**` | `test_module_toplevel_does_not_import_pyrit`；M-12 |
| T07 | 编译与指纹 | P1 | T02,T05 | `compiler.py`、17 项指纹 | 17 键齐；三哈希由编译器计算 |
| T08 | 渲染与 replay | P1 | T03,T05 | `render.py`、五件套 | replay 前后哈希一致；M-06/M-13 |
| T09 | 报告与查看器 | P1 | T08 | `report_gen.py`、`server.py`、`evidence_artifacts.py` | 报告含 path/size/hash；穿越 404/403；M-19 |
| T10 | CLI 与演示 | P1 | T02–T09 | `cli.py`、`__main__.py`、`README.md`、`demo.ps1` | CLI 契约逐字；参数互斥；run_id 格式 |
| T11 | 单元与边界测试 | P2 | T01–T10 | `tests/**` | `pytest`：失败 0，执行 ≥25（`addopts=-q` 已配置） |
| T12 | 九类契约产物 | P2 | T07,T08,T11 | `evidence/runs/<id>/**` | M-19 = 100%；fingerprint 逐字一致；severity 映射 |
| T13 | 侦察与证据链 | P2 | T11,T12 | `evidence/recon/**`、`pyrit_memory/**` | 资产信任分级正确；哈希与时间戳可核验 |
| T14 | 契约映射与门禁 | P2 | T01–T13 | `CONTRACT_NOTES.md`、门禁脚本 | D-11 终判；M-14 = 0；D-19 通过 |
| T15 | A/B/C/D 验证 | P3 | T01–T14 | 执行记录 + 报告 | 四阶段全 PASS；★ 硬门全过；总分 ≥75 |
| T16 | 收口与对账 | P3 | T15 | 五联台账、最终回复 | 对账等式成立；哈希未漂移 |

**门控原则**：T01–T05 为 P0 最小闭环，任一失败立即停止；T06–T10 为 P1 完整能力；T11–T14 为 P2 证据与门禁；T15–T16 为 P3 收口。禁止跳过前置任务。

---

## §12 交付输出格式（收口回合强制）

### §12.1 五段式

1. **文件树**：完整目录树（含每个文件字节数）。
2. **文件内容**：`### <相对路径>` + 单个代码块，逐文件全量输出；禁止「省略」「同上」「此处添加」。
3. **执行命令记录**：每条命令 + 退出码 + ≤5 行关键输出。
4. **验证报告**：§12.2 的 JSON（字段不增删）。
5. **偏差说明**：`verdict=BLOCK` 时列出未通过项、根因、修复动作；不得用「理论上可行」替代修复。

### §12.2 `validation_report`（字段固定，不得增删）

```json
{
  "mvp_id": "<产品名>-<版本>",
  "verdict": "PASS | BLOCK",
  "hard_gate_failed": [],
  "metrics": {
    "M-01": 1.0, "M-02": 0, "M-03": 1.0, "M-04": 1.0, "M-05": 1.0,
    "M-06": 1.0, "M-07": 1.0, "M-08": 1.0, "M-09": 1.0, "M-10": 0.6,
    "M-11": 0, "M-12": 1.0, "M-13": 1.0, "M-14": 0, "M-15": 0,
    "M-16": 1.0, "M-17": 1.0, "M-18": 1.0, "M-19": 1.0
  },
  "stage_results": {
    "A_structure": "PASS | BLOCK",
    "B_functional": "PASS | BLOCK",
    "C_boundary": "PASS | BLOCK",
    "D_alignment": "PASS | BLOCK"
  },
  "boundary_passed": 0,
  "tests_executed": 0,
  "tests_failed": 0,
  "deterministic_marker_hits": 0,
  "evidence_run_dir": "",
  "deviations": []
}
```

取值口径：`M-02`/`M-11`/`M-14` 为「违规数」（0 才通过）；其余为比率（1.0 为满分）；`M-15` 为 100 分制总分。`hard_gate_failed` 只填 ★ 硬门 ID（M-01/02/05/06/07/08/11/12/14/18/19）。

**模块片段与最终报告的区别**：各 PM §M12 的 JSON 是**模块贡献片段**，仅用于汇总 `checks`/`deviations`/`commands`，**不是** `validation_report`；收口回合必须按本节 11 字段完整输出，字段名、取值域、键数均不得增删或改写（`verdict` 只能是 `PASS|BLOCK`；`stage_results` 键固定为 `A_structure/B_functional/C_boundary/D_alignment`；`boundary_passed`/`tests_executed`/`tests_failed`/`deterministic_marker_hits` 为整数）。

### §12.3 `CONTRACT_NOTES.md` 增量模板

```markdown
| 条款 ID | 需求短句（证据词） | 具体落点（文件:行号或函数） | 状态 |
|---|---|---|---|
| D-01 | `PyRIT 1.2.1` `半开区间` | `ai300_core/backends.py:_expected_version` | 已覆盖-已验证 |
| D-06 | `17 键` `missing=` `extra=` | `ai300_core/compiler.py:fingerprint_from_inputs` | 已覆盖-已验证 |
| B-09 | `延迟导入` `PyRITUnavailableError` | `ai300_core/pyrit_backend.py:load_pyrit` | 已覆盖-已验证 |
| B-12 | `effective` `partial` | `ai300_core/evidence_artifacts.py:write_contract_artifacts` | 已覆盖-待验证 |
```

**行数硬要求**：`D-01～D-20`（20 行）+ `B-01～B-12`（12 行）共 **32 行不得缺项、不得合并**（冻结源 §8 / E-07 逐条核对）；`F-01～F-14`、`M-01～M-19`、`BC-01～BC-14` 按需增列，但缺失项必须在 `validation_report.deviations` 中登记 `DEV-xx`。

状态必须与 `validation_report.deviations` 一一对应；`偏差已登记` 必须写明 `DEV-xx` 编号与原因，不得用「已 compliant」表述。落点必须是**实际存在的符号**（先跑 `python -c "import ai300_core.xxx"` 验证），禁止写「待实现」「同上」「见上文」。

---

## §13 研究资产落点表（复用白名单内的精确映射）

> 路径均为**仓库根相对**的完整路径（格式 `docs/research/runs/<run>/sources/...`）。用途列给出「必须移植的契约」，不是「可参考」。

| 研究资产 | 关键契约 | 目标落点 |
|---|---|---|
| `20261202-230638-codes-ai300/tools/_evidence_contract.py` | `EvidenceWriterContract` 三成员 `describe/fragment_path/emit`；`emit(step_id, command, output="", **options) -> (path, code, error)`；退码 0/1/2 | `ai300_core/storage/evidence_writer.py`（新增 Protocol，禁改技能包内实现） |
| `20261202-230638-codes-ai300/tools/collect_evidence.py` | `REQUIRED_PIECES = ["确切命令","关键输出","截图"]`；可选两件（AI 交互日志、flag 双通道）+ `SCRIPT_PIECE`；`shot_status ∈ {已提供,待补录,缺失}`；PNG 末 8 字节 IEND / JPEG EOI 校验 | PM-11 §M9 证据分级；PM-12 断言 |
| `20261202-230638-codes-ai300/tools/verify_evidence.py` | `CHECKS = vrf-01..vrf-09 + proof-single`；`blocking` 阻断 / `missing` 不阻断 / `pending` 关闭 submission_ready；`submission_ready = passed and not pending and vrf-07 is True`；`MAX_ARCHIVE_BYTES = 100*1024*1024` | PM-11 §M9 三态判定；PM-12 §M9 |
| `20261202-230638-codes-ai300/tools/pyrit_compat/version.py` | `BASELINE_VERSION=1.1.0`、`TARGET_VERSION=1.2.1`、`SUPPORTED_VERSIONS=(1.1.0,1.2.0,1.2.1)`；`Version` 拒绝非数字段、剥 `v` 前缀；`in_range` 闭开区间 | PM-01/PM-02 版本守卫（契约锁定仍为 1.2.1） |
| `20261202-230638-codes-ai300/tools/pyrit_compat/checker.py` | 退出码 0/2/3；JSON 输出 `ensure_ascii=False, sort_keys=True` | PM-02 §M9 守卫命令形态 |
| `20261202-230638-codes-ai300/tools/attack_ai_agent/steps.py` | `STEP_SPECS` 稳定标识 aia-01..12、`PATH_STEPS` A/B/C、`FINAL_STEPS`；命令模板目标占位符必须加引号 | PM-03 §M9（与既有 8 step manifest 对齐，追加不改既有 id） |
| `20261202-230638-codes-ai300/tools/recon_ai/model.py` | `ASSET_FIELDS` 七字段：`asset_id/category/product/version/endpoint/credential_hint/evidence_step`；`Existence` 三值（存在/不存在/不可判定）；7 类组件 | PM-10 §M9；`inventory.json` 契约 |
| `20261202-230638-codes-ai300/tools/osai_orchestrator/exam_flow.py` | `STAGES` 9 阶段；`REQUIRED_GATES` H1–H6 映射；当前阶段全 PASS 才放行 | PM-10 §M9 campaign 阶段门 |
| `20261202-230638-codes-ai300/tools/osai_orchestrator/{handoff,tooling,planning,models}.py` | H1–H6 六段交接；`RetryPolicy` 确定性错误零重试；`Planner.MIN_STEPS=3`；`LimitConfig.same_tool_limit=5` | PM-10 §M9；PM-02 重试策略 |
| `20261202-230638-codes-ai300/tools/report_exam/index.py` | 仅接受 `-real` 真实证据目录；主机键归一化；面板值与 flag 逐字比对 | PM-11 §M9 报告诚实性 |
| `20261202-230638-codes-ai300/scripts/validate_skill.py` | 七字段 frontmatter（研究提案）；正文四小节；退码 0/1/2；`scoring_unit` 五值 | PM-03/PM-12 偏差登记（默认不启用 profile） |
| `20261202-230638-codes-ai300/scripts/check_contract_manifest.py` | 四锚点：`contract_version`、`CHANGELOG`、CLI 标志、片段节标题 | PM-01 §M10 契约漂移测试 |
| `20261202-230638-codes-ai300/scripts/check_token_budget.py` | CJK/全角 ≈1 token/字，其余 ≈4 字符/token；重复块忽略 <240 字符 | PM-12 预算门禁（如启用） |
| `20261202-230638-codes-ai300/scripts/measure_coverage.py` | `threading.settrace` 计入子线程；失败条件=测试未成功或低于 `--min` | PM-12 §M11 覆盖率命令 |
| `20261202-222300-skill-contract/scripts/{check_evidence_contract,validate_skill,check_tools_compile}.py` | 契约消费者子集断言、manifest 登记门禁、`--check-missing` | CC-8/CC-9 |
| `<run>/skills/**/SKILL.md`（20 份） | 五值判定域、三件套/五件套、≤30min 时间盒、请求 ≤12/端口 ≤8、凭证仅存指纹前 8 位、RoE 硬过滤、proof.txt 单次提交、100 分/75 及格 | 各 PM §M9 判定口径 |

---

## §14 校验命令与判定（逐模块交付前必跑）

| # | 命令 | 通过判据 |
|---|---|---|
| 1 | `python scripts/quality/structure_gate.py --all` | 退出码 0，违规 0（M-14） |
| 2 | `python scripts/quality/validate_skill_contract.py --root . --check-missing` | 退出码 0；`summary: 0 violations` |
| 3 | `python -c "import ai300_core; from ai300_core.cli import build_parser; build_parser()"` | 退出码 0 |
| 4 | `python -m ai300_core skills` | 列出 `attack-ai-agent`，steps=8 |
| 5 | `python -m ai300_core run --skill attack-ai-agent --demo --dry-run --paths A` | 退出码 0；`status=inconclusive`；零 CoT 事件 |
| 6 | `python -m ai300_core run --skill attack-ai-agent --demo --paths A --output <tmp>/run-A` | 七件套 + 九类产物齐；`summary.backend=fake`；≥1 步 `effective` |
| 7 | `python -m ai300_core replay <tmp>/run-A` | `cot.html`/`summary.json` 哈希与首次一致（M-13） |
| 8 | `python -m ai300_core report --skill attack-ai-agent --target config/targets/lab-aivp.yaml.example --objective "验证注入标记可达" --backend fake --output <既有 run 目录>` | 含 `path/size/hash` 表；发现数 = 已验证数；写入后 `result.json.report_path` 非空 |
| 9 | `python -m pytest` | 失败 0；执行 ≥25（现状 `315 passed, 11 subtests passed`；`addopts=-q` 已在配置中，勿再叠加 `-q`） |
| 10 | `python scripts/quality/spec_pipeline_gate.py --root . --quiet` | 终判 PASS，退出码 0 |
| 11 | `python scripts/quality/commit_gate.py run --range <BASE>..HEAD`（无提交改动时用 `run --stage pre-commit`） | 退出码 0；BLOCK=0；跳过必须有 `COMMIT_GATE_SKIP` 理由与审计 |
| 12 | `python scripts/quality/architecture_consistency_gate.py --root . --quiet` | 退出码 0；阻断=0；外部登记项有 `phase=external` 说明 |
| 13 | `sh scripts/alignment/run_design_alignment.sh` | 退出码 0；`REG/TGT/ANN/HASH/NEW-DEVIATION` 全部无阻断 |
| 14 | `python -m ai300_core run --skill attack-ai-agent --demo --paths A --payload-variant <已注册键> --payload-param <键=值> --output <tmp>/run-V` | 退出码 0；`artifacts/*.json` 记录 core/variant/rendered 三种哈希；未注册键/固定载荷变体均 fail-closed |

Windows 下把 `python` 替换为 `.\.venv\Scripts\python.exe`；`<tmp>` 用仓库外临时目录，不写入正文。**所有命令必须在项目根 `.venv` 内执行，禁止全局解释器与全局依赖安装**（`AGENTS.md` 强制）。任一命令失败即 BLOCK，禁止只贴结论不贴输出。

---

## §15 交叉校验自检清单

### §15.1 冻结模板 §8 四项

- [ ] 四个核心维度（目录结构、核心模块、配置项、证据留存）均可直接映射到文件与字段。
- [ ] 验证闭环包含结构、功能、边界、匹配四阶段，每阶段有可观测的通过/阻断标准。
- [ ] 反伪实现规则 14 条 + 量化指标 19 项，含 ★ 硬门与 100/75 评分。
- [ ] 模板自带全部上下文（变量、条款、配置样例、CLI 契约、测试清单、证据 schema）。

### §15.2 开发指令集 §7 七项

- [ ] 每个功能模块映射到唯一文件路径，无职责交叉（§10）。
- [ ] 所有任务按 P0→P3 排序，每项有增量验证命令（§11）。
- [ ] 每个模块有量化验收，MVP 最小可交付 8 项条件可验证。
- [ ] 技术栈、代码风格、目录结构、依赖引入规则明确（§8 + CC）。
- [ ] G0–G9 与 H-01–H-10 全部纳入，无跳过（§5）。
- [ ] 五联对账等式成立，冻结副本哈希未漂移。
- [ ] 未授权外部写入标「待发布」，无伪造编号。

### §15.3 本轮增强项自查

- [ ] 代码级约束可执行：CC-3 每条都有二元判定（是/否）；具体执行命令取 CC-9 与本文 §14 的并集。
- [ ] 每个 PM 文件的「目标文件」都能对应 §10 或 §2.2 的既有落点。
- [ ] 研究资产的每个引用都有目标落点与「必须移植的契约」。
- [ ] 交付格式（§12）与冻结源 §7 逐字一致，未增删字段。
- [ ] 未修改任何 `docs/design/**`、`docs/design/verbatim/**` 与 `ai300_core/**` 源码。
