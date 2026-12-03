# PM-01 契约与编译指纹模块

> 前置：已加载 `../spec-pipeline-master.md`（TP-00）。触发：声明「按 PM-01 执行」。

## §M1 元信息
- 源设计章节：`docs/design/skill-layer.md` §4.1（contracts/）、§7.4–7.5、§8.2、§10.2；`mvp-generation-prompt-template.md` §3.2/§3.6（G1 冻结）
- 目标文件：**扩展** `ai300_core/compiler.py`（既有 11 字段/17 键实现，单文件，不拆包不改名）；**新增** `ai300_core/contracts/{experiment,skill,prompt,trace,result,target,recon,threat_model}.py`（仅承载尚未存在的新契约）；`models.py` 冻结不改，contracts 单向依赖并做字段映射
- 既有落点：`compiler.py::{FINGERPRINT_KEYS, fingerprint_from_inputs, CompiledPrompt, Compilation, compile_detailed, compile_prompt, canonical_json, parse_skill_ref, CompileError}`；`skills.py::compile_plan`（只产 `StepSpec`，不产指纹）；`evidence_artifacts.py::_projection_hashes`
- 研究复用资产（路径相对仓库根）：`docs/research/runs/20261202-222300-skill-contract/sources/tools/pyrit_compat/{model,compat,version}.py`、`docs/research/runs/20261202-230638-codes-ai300/sources/tools/{attack_rag,attack_mcp_tool,recon_ai}/model.py`（dataclass 与枚举语义）
- 前置模块：无（P0 基座）

## §M2 参数（继承 TP-00 §3）
| 参数 | 默认值 | 范围 | 必填 |
|---|---|---|---|
| PM_CONTRACTS_API_VERSION | skill.ai300/v1 | {skill.ai300/v1} | 是 |
| PM_FINGERPRINT_INPUT_KEYS | 17 | {17} | 是 |
| PM_ADAPTATION_MODE | none | {none,full} | 是 |
| PM_HASH_ALG | sha256 | {sha256} | 是 |

## §M3 前置检查（全「是」才进 G1）
- K1 TP-00 六硬约束自查无命中：是/否
- K2 §M1 章节已冻结且 sha256 相等：是/否
- K3 复用判定记录四字段已填（主复用 `pyrit_compat/model.py` 与既有 `compiler.py`/`evidence_artifacts.py`）：是/否
- K4 与 `models.py` 无签名冲突（字段映射为单向转换）：是/否
- K5 seam 确认恰好 1 次：`CompiledPrompt` 11 字段 + fingerprint 17 项拼接算法：是/否

## §M4 执行步骤
- G2 必覆盖条款：D-04～D-06、D-19、F-07、M-01/M-02、BC-13；`CompiledArtifactSet` 多载体产物、槽位缺失编译失败、三种哈希由编译器计算。
- G5 切片顺序：S1 契约 dataclass + `to_dict()` → S2 绑定/渲染（Sandboxed Jinja2）→ S3 转换链记录 → S4 fingerprint 计算与冻结。

## §M5 验证节点
| ID | 验证项 | 通过标准 |
|---|---|---|
| V-01-1 | 17 项 fingerprint 键齐全（未启用项为空串） | 实测缺项数=0 |
| V-01-2 | user_prompt/template/history 三哈希由编译器计算且可重算 | 重放一致率 100% |
| V-01-3 | 未声明字段/缺失槽位编译失败（BC-13） | 退出码非 0 且报错带定位 |
| V-01-4 | AST 契约检查字段/常量齐备 | 齐备率 100% |
| ★ | contracts 未复制第二套规范、未 import pyrit | V-02/V-15 无命中 |

## §M6 交付物清单
- D1 contracts 子包 + compiler 扩展（必交）
- D2 `CONTRACT_NOTES.md` 落点映射（文件:行号/函数名）（必交）
- D3 单测：17 键/冻结不可变/双向映射（必交）
- D4 `validation_report` JSON（字段不增删）（必交）

## §M7 模块禁止行为
- B1 把 contracts 复制成第二套规范；B2 在 contracts 内 import pyrit；B3 fingerprint 缺 `pyrit_version`；B4 以事件级 `content_hash` 顶替三种哈希。
- B5 把 `compiler.py` 拆成包或改名（架构冻结，A-1）；B6 在 `skills.py` 里计算指纹（单一写入方原则）。

## §M8 范围边界与偏差登记
- 范围内：新增契约 dataclass 与其 `to_dict()`；编译链补齐（params 归一化 + 默认值填充 + variant 选择 + Sandboxed 渲染 + 转换链记录）；三哈希由编译器计算并透出；17 键指纹冻结；`CompiledArtifactSet` 多载体；`skill.lock.yaml` 双投影哈希。
- 范围外（**不得**声明「已 compliant」）：完整 13 类运行产物（设计 §8.3 为目标态，MVP 走七件套等价映射）；七字段 frontmatter 双投影 profile（默认关闭）；Pydantic v2 原生契约（当前为 dataclass 兼容层）。
- 登记动作：`CONTRACT_NOTES.md` 追加 `DEV-01`「contracts 子包仅承载新增契约，`models.py` 仍为 SSOT，未复制第二套规范」；若启用 profile，追加 `DEV-02` 并写明两投影 SHA256。

## §M9 数据契约与判定口径
落点表：

| 符号 | 文件 | 签名/常量 | 复用点 |
|---|---|---|---|
| `CompiledPrompt` | `compiler.py` | `@dataclass(frozen=True)`，恰好 11 字段 + `to_dict()` | 既有实现，只追加不改字段 |
| `FINGERPRINT_KEYS` | `compiler.py` | 17 项元组，顺序固定 | `evidence_artifacts` 据此生成 `skill.lock.yaml` |
| `fingerprint_from_inputs` | `compiler.py` | `(Mapping[str, Any]) -> str`，键集合不等抛 `CompileError` | 禁止第二处实现 |
| `compile_detailed` / `compile_prompt` | `compiler.py` | `-> Compilation` / `-> CompiledPrompt` | `skills.compile_plan` 只产 `StepSpec`，不产指纹 |
| `Compilation` | `compiler.py` | `fingerprint_inputs/template_hash/history_hash/user_prompt_hash` | 供 `write_contract_artifacts` 取三哈希 |
| `Experiment` / `ThreatModel` 等契约 | `ai300_core/contracts/*.py`（新增） | dataclass + `to_dict()` | 只做 schema，不写 IO、不 import 框架 |

数据契约：
- 17 键逐字为 `skill_id, skill_version, template_hash, params, user_prompt_hash, history_hash, fixture_hash, adapter_version, pyrit_version, adaptation_mode, adapter_model, adapter_seed, adapted_prompt_hash, evasion_variant, carrier, placement, artifact_hashes`；值一律 `str`，未启用为 `""`。
- `params` 经归一化后为扁平 `dict[str, str]`（bool→`"true"/"false"`，None→`""`，容器→canonical JSON）。
- `CompiledPrompt` 11 字段：`mode, text, objective, context, history, converters, params, skill_id, skill_version, user_prompt_hash, fingerprint`。

判定口径：
- 键集合判定为**等值比较**：`set(inputs) == set(FINGERPRINT_KEYS)` 且 `len(inputs) == 17`；多一键/少一键均 `CompileError`，消息必须含 `missing=` 或 `extra=`。
- `fingerprint = sha256("".join(inputs[k] for k in FINGERPRINT_KEYS))`，**不得**改为 `canonical_json(inputs)` 后哈希（顺序即契约）。
- 三哈希来源固定：`template_hash = sha256(模板原文)`；`user_prompt_hash = sha256(fields["user_prompt"])`；`history_hash = sha256(fields["history"])`（三者均对**原文**取 `hashlib.sha256(...).hexdigest()`，不经 `canonical_json`）；未启用一律 `""`，不得省略键。
- 「未设置」不参与混淆：`adaptation_mode=none` 时 `adapted_prompt_hash=""`，不得用 prompt 原文顶替。

产物影响：`skill.lock.yaml`（17 项 + 双投影哈希）与 `prompt.meta.json`（11 契约字段 + `history_hash`）中的 `fingerprint` 必须逐字一致；`artifacts/*` 的 `fingerprint = sha256(content)` 与顶层指纹互不顶替。

### §M9.1 Prompt 模式与槽位绑定（skill-layer §7.1～§7.3）

用户输入只能经**声明过的槽位**进入 prompt，模式决定进哪个槽；未声明即编译失败，不得隐式兜底（§7.3）。

| 设计 mode | 用户词角色 | 绑定槽位（本仓字段） | 现状 |
|---|---|---|---|
| `literal` | 载荷片段，插入模板 | `step.args.payload`（`@asset/payloads/*.txt`），模板 `{objective}` 只承载目标 | 已实现：载荷不进模板，避免被二次转义 |
| `objective` | 攻击目标，不直接发送 | `objective` ＋ 模板必需含 `{objective}` | **P0 默认**，`compile_detailed(objective=...)` |
| `seed` | 首轮输入 | `history` 首条 / 多轮起始消息 | 槽位已存在，多轮重放未启用（PM-02 `DEV-03`） |
| `context` | 上下文材料 | `context`（`CompiledPrompt.context`） | 已实现，RAG/MCP 类技能使用 |
| `history` | 会话历史铺垫/权威声明 | `history` → `history_hash`（17 键之一） | 已实现；多轮重放由 driver 负责，不得拼成单条文本 |

绑定与失败判定（均已有实现，不得改文案关键字）：
- 允许的用户输入字段 = `{user_prompt, objective, history, context}` ∪ 归一化后的 `params` 键；其它键 → `CompileError("undeclared user input field '<k>'")`。
- 模板引用了白名单外变量 → `CompileError("undeclared user input field '<name>' in template")`（`markers_text` 例外，由编译器注入）。
- 模板无 `{objective}` 槽 → `CompileError("missing {objective} slot in template")`；`objective` 为空 → `CompileError("missing objective value; {objective} cannot be bound")`。
- 渲染后仍残留 `{objective}`/`{marker}` → `CompileError("unresolved placeholder ... in rendered prompt")`。
- `bindings` 声明位置：`skills/<name>/skill.manifest.yaml` 可选 `prompt: {mode, template, bindings}`；P0 未声明时按 `objective` 处理，等价现状，**零代码改动**。

硬约束：
- `CompiledPrompt.mode` 现承载执行模式 `demo|live`（由 `cli._compiled_run_prompt` 赋值），**不得**挪作 prompt mode，两者不得混用同一字段。
- 五个 mode 只改变槽位绑定，**不新增** `CompiledPrompt` 字段（仍 11）、**不新增** `FINGERPRINT_KEYS`（仍 17）；模式差异由 `template_hash`/`user_prompt_hash`/`history_hash` 自然区分。
- 模板可读变量白名单 = 四字段 ∪ params ∪ `markers_text`；设计 §7.3 的 `payload`/`fixture_meta` 命名在本仓由 `context`/params 承载，改名属契约变更，须走 spec-change。

## §M10 测试与契约漂移校验
新增测试（并入既有 `tests/seams/test_compiler_seam.py`，当前 26 例）：

| 测试 | 断言 | 条款 |
|---|---|---|
| `test_fingerprint_missing_key_raises` | 少一键 → `CompileError` 且消息含 `missing=` | D-06/D-19 |
| `test_fingerprint_extra_key_raises` | 多一键 → `CompileError` 且消息含 `extra=` | D-19 |
| `test_compiled_prompt_fields_frozen` | 字段名集合等值 11 项；赋值抛 `FrozenInstanceError` | D-05 |
| `test_compile_detailed_exposes_three_hashes` | `Compilation` 三哈希非空且可重算一致 | D-06 |
| `test_lock_fingerprint_matches_prompt_meta` | 九类产物中两处 `fingerprint` 等值（置于 `tests/contracts/test_contract_artifacts.py`） | D-19/M-19 |
| `test_prompt_mode_slots_five` | 五 mode 映射到四槽位；`literal` 载荷不进模板、`history` 参与 `history_hash` | §7.2 |
| `test_undeclared_user_input_raises` | `user_inputs={"evil": 1}` → `CompileError` 含 `undeclared user input field` | §7.3 |
| `test_template_undeclared_variable_raises` | 模板写 `{{ secret }}` → `CompileError` 含 `in template` | §7.3 |
| `test_missing_objective_slot_raises` | 模板无 `{objective}` → `CompileError` 含 `missing {objective} slot` | §7.3 |
| `test_unresolved_placeholder_raises` | 渲染残留 `{marker}` → `CompileError` 含 `unresolved placeholder` | §7.3/F-07 |

契约漂移：锚点 = `CompiledPrompt` 字段名元组、`FINGERPRINT_KEYS` 元组、`CompileError` 文案关键字、`canonical_json` 的 `ensure_ascii/sort_keys/separators`；漂移检测 = 断言元组等值 + 研究侧四锚点检查器 `docs/research/runs/20261202-230638-codes-ai300/sources/tools/check_contract_manifest.py:43`（`contract_version`/`CHANGELOG`/CLI 标志/片段节标题）。仓库内不存在 `scripts/quality/check_contract_manifest.py`，不得据该路径生成命令。
回归护栏：改动前基线 `python -m pytest` → `315 passed, 11 subtests passed`（PyRIT 1.2.1 已装入 `.venv`；未装时为 `314 collected = 313 passed + 1 skipped（以实跑汇总为准）`）；改动后失败=0 且用例总数不减。

## §M11 阶段验证、覆盖率与留痕
- 阶段 A：`python scripts/quality/structure_gate.py --all` 退出码 0。
- 阶段 B：`python -m ai300_core run --skill attack-ai-agent --demo --paths A --output <tmp>/run-A` 后 `skill.lock.yaml` 与 `prompt.meta.json` 的 `fingerprint` 等值且等于重算值。
- 阶段 C：BC-13（未声明字段/缺失槽位编译失败，退出码非 0 且报错带定位）。
- 覆盖率：`compiler.py` 行覆盖 ≥90%，`CompileError` 两条分支均被执行。
- 留痕：命令原文 + 退出码 + ≤5 行关键输出写入模块报告；`python -m pytest` 已含 `-q`（`addopts`），**不要**再加 `-q`（会变 `-qq` 抑制汇总行）。

## §M12 交付格式
输出五段：改动清单 → 落点映射表（符号/文件/复用点） → 验证记录（命令+退出码） → 偏差与未覆盖（`DEV-01`） → 下一步。
validation_report 贡献片段（不是最终 11 字段报告；收口按 TP-00 §12.2 输出）：

```json
{"id":"PM-01","status":"PASS","checks":[{"id":"V-01-1","ok":true},{"id":"V-01-2","ok":true},{"id":"V-01-3","ok":true}],"deviations":["DEV-01"],"commands":["python -m pytest","python scripts/quality/structure_gate.py --all"]}
```

禁止：用「指纹一致」代替两文件实际取值比对；省略失败用例；把七件套描述为完整 13 类产物。

## §M13 SSOT 对齐与代码落地
- **P0 优先**：`skill-layer.md` §4.1/§7/§8/§10.2 为唯一真实来源；`contracts/` 只承载新增契约，`models.py` 冻结；目录/依赖差异只登记 `DEV-LAYOUT`/`DEV-PY-VER`。
- **代码事实**：研究侧 `pyrit_compat/{model,version}.py` 的 dataclass 与枚举语义（ledger C001–C043）经适配后移植；`FINGERPRINT_KEYS` 17 项与 `CompiledPrompt` 11 字段以本仓 `compiler.py` 为准，禁止从研究快照重建。
- **Playbook 五点**：新增字段（如 `evasion_variant`/`carrier`/`placement`/`artifact_hashes`）须同现于 Skill 声明 → `CompiledPrompt`/17 键 → `checks.json` → `experiment.yaml`；只写提示词不算落地。
- **实验绑定**：`contracts/experiment.py` 必须建模 §13 的 `verify.{other_session,other_user,after_reset,after_restart}`、`evasion.{variant,baseline}`、`workflow.*`、A2A/RAG 快照与 cleanup；缺省 `false` 即未验证；ID 形态 `module/slide.keyarea-name`。
- **载荷约束**：编译产物不缓存载荷正文；注册表校验失败必须 `CompileError`/`PayloadRegistryError`，不得隐式回退原始模板。
- **门禁复用**：TP-00 §14 #1/#2/#3/#10/#12/#13；每条贴命令原文、退出码与 ≤5 行输出。
- **交叉验证**：D-04/D-05/D-06/D-19 → `compiler.py` → `test_compiler_seam.py` → `skill.lock.yaml`/`prompt.meta.json` 三值相等；任一环缺失即 BLOCK。
