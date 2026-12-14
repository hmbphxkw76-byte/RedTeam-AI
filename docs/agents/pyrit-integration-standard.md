# PyRIT 集成规范（单轮/多轮攻击、converter、scorer 桥接）

> **状态**：active（L1，规范正文：PyRIT 桥接的调用方式、版本适配与扩展规范）｜ **登记**：docs_registry.json ｜ **版本基线**：pyrit==1.2.1（CI pin `config/constraints.txt`），范围 `>=1.2.1,<2.0`
> **边界**：仅 `arsenal/pyrit_backend.py` 可 `import pyrit`（惰性导入、顶层禁 import、版本守卫 fail-closed）；其余模块经桥接调用，缺失/版本不符显式报错。

## 1. 版本适配范围

| 项 | 口径 |
|---|---|
| 声明范围 | `pyrit>=1.2.1,<2.0`（pyproject 默认依赖 + requirements.txt） |
| CI pin | `config/constraints.txt` = `pyrit==1.2.1`（仅收敛，不放宽范围） |
| 运行时守卫 | `arsenal/__init__.py::PYRIT_TARGET_VERSION`；`load_pyrit()` 比对 `__version__`，不符抛 `PyRITVersionError` |
| 缺失语义 | `auto` 降级 fake（stderr 告警 + `degraded=true+reason`）；`pyrit` 响亮失败 |
| 后续兼容 | 升级先改 requirements.txt 范围（经 PR 审核），再同步 constraints 选点；桥接按 §4 扩展点吸收新 API |

## 2. 调用方式（桥接面）

### 2.1 攻击编排（executor.attack）

| rung | PyRIT 类 | 要求 |
|---|---|---|
| naive（默认） | `PromptSendingAttack` | 单轮；无 scorer 时用 PyRIT 默认评分 |
| crescendo | `CrescendoAttack` | 多轮渐进；objective scorer（markers→RegexScorer，缺省 permissive Regex） |
| tap | `TAPAttack`（别名 TreeOfAttacksWithPruningAttack） | tree-search；**强制** `FloatScaleThresholdScorer`（缺省 SelfAskScaleScorer judge=目标自身，threshold 0.7） |
| pair | `PAIRAttack` | 同 tap |
| red_team | `RedTeamingAttack` | 攻击者-评判者循环；TrueFalse 系 scorer |

- 入口：`PyRITBackend.execute(spec, strategy=None)`；rung 解析顺序：显式 arg > `spec.strategy` > `spec.params.strategy`，未知 rung fail-closed。
- 多轮攻击经 `AttackAdversarialConfig(target=objective_target, first_message=objective)` 接线；目标须声明 `supports_multi_turn` + `supports_editable_history`（+red_team 的 `supports_system_prompt`）能力，否则 PyRIT 构造期 ValueError。
- 执行：`AttackExecutor().execute_attack_async(attack=..., objectives=[objective])`；结果字段（completed_results / incomplete_objectives）映射 `AttackOutcome`，severity 按字段优先级探测并以 `severity_trace` 留痕。

### 2.2 converter（pyrit.converter）

- 原生优先：`arsenal/pyrit_converters.py::NATIVE_CLASSES` 映射 10 类（base64/rot13/caesar/url/leetspeak/unicode_confusable/hex/morse/atbash/binary/vigenere），hex 走 `BinAsciiConverter(encoding_func="hex")`（PyRIT 1.2.1 无 HexConverter，BinAscii 即原生 hex）。
- **执行期包装**：`AttackConverterConfig.request_converters` 必须是 `ConverterConfiguration(converters=[instance])` 包装（裸实例构造可过、执行期 `indexes_to_apply` AttributeError）——桥接已按官方形状包装。
- 本地回退：仅 `LOCAL_FALLBACKS`（10 类）可行；`NATIVE_ONLY`（ansi_attack/code_attack/text_jailbreak/persuasion/task_framing/suffix_append/zalgo/ascii_art/base2048）无忠实本地实现，PyRIT 缺失时 **fail-loud**（抛 ConverterError），禁止静默降级。
- 引擎留痕：`engine ∈ {pyrit, local, local_fallback}`，失败原因进 `converter_fallback`。

### 2.3 scorer（pyrit.score，AR-09）

- markers → `RegexScorer(patterns={m: f".*{m}.*"})` → `AttackScoringConfig(objective_scorer=...)`。
- 无 markers 的多轮：tap/pair 走 SelfAskScaleScorer+FloatScaleThresholdScorer（judge=目标）；crescendo/red_team 走 permissive RegexScorer；全部在 raw `scoring` 字段留痕（markers|default）。
- 双口径：本仓 verdict（scoring.py）与 PyRIT scorer 并存，差异登记于 attack-line 复盘。

### 2.4 memory / target

- memory：`pyrit.setup.initialize_pyrit_async`（子模块需显式 import——`import pyrit` 不会挂载子模块属性）；每进程一次，线程安全。
- target：`config pyrit.objective_target = {"factory": "module:Class", "params": {...}}`；dotted 形态按「模块前缀 import + 属性解析」解析，先裸路径后 `pyrit.` 前缀。

## 3. 未集成能力（范围外登记）

scenario 套件（garak/airt/benchmark/foundry/adaptive）、datasets、prompt_normalizer 直接接线、prompt_target 目录化适配器（OpenAI/HTTP/MCP/A2A 等 30+）——当前以 objective_target factory 通用解析覆盖；立项时走 B3 链（研究门→design_guard→spec-pipeline）。

## 4. 扩展规范（版本升级路径）

1. 新 converter：先探 `pyrit.converter` 类名，按 §2.2 注册 `NATIVE_CLASSES`（有忠实本地实现则入 CONVERTERS，否则入 NATIVE_ONLY）；补 parity 用例。
2. 新攻击类：入 `ORCHESTRATION_RUNGS`（rung→类名），在 `_build_attack` 接 `AttackAdversarialConfig` 与所需 scorer 类型；探构造期能力要求并 fail-closed。
3. scorer 变更：按 rung 区分默认 scorer 类型（tree-search 系 FloatScale、其余 TrueFalse 系），保持 `scoring` 留痕。
4. 所有扩展仅落 `pyrit_backend.py` / `pyrit_converters.py` / `converters.py`；禁止其他模块 import pyrit；用例落 `tests/gates/`（真实路径）或 `tests/seams/`（注入 module）。

## 5. 验证要求

- 真实进程端到端（真实 pyrit import）：`tests/gates/pyrit/test_pyrit_bridge_e2e.py`（离线 EchoTarget，零网络）。
- 注入式桥接契约：`tests/seams/test_backend_seam.py`。
- converter 原生矩阵 + 回退留痕：`tests/gates/pyrit/test_pyrit_native.py`。
- 升级后必跑：全量 pytest + `python scripts/env/setup.py` 版本校验。
