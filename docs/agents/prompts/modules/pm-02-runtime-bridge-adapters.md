# PM-02 运行时·驱动·桥接·适配基座

> 前置：已加载 `../spec-pipeline-master.md`（TP-00）。触发：声明「按 PM-02 执行」。

## §M1 元信息
- 源设计章节：`docs/design/skill-layer.md` §4.2、§4.4、§9.1–9.6、D-15（G1 冻结）
- 目标文件：新增 `ai300_core/drivers/{base,pyrit_prompt,probe,recon,statistical}.py`、`ai300_core/pyrit_bridge/{runtime,targets,attacks,converters,scorers,result_adapter}.py`、扩展 `adapters/base.py`（Protocol 四方法）及 `<target>.py`；`runtime.py`/`backends.py` 冻结（不改签名）
- 既有落点：`backends.py::{MODES, Backend, FakeBackend, make_backend, build_attack_spec, _expected_version}`；`pyrit_backend.py`（惰性导入+版本守卫）；`adapters/base.py::AgentAdapter`；`config.py::DEFAULT_CONFIG`
- 研究复用资产（路径相对仓库根）：`docs/research/runs/20261202-222300-skill-contract/sources/tools/pyrit_compat/{version,compat,mapper,manifest,runtime_probe,checker}.py`、`docs/research/runs/20261202-230638-codes-ai300/sources/tools/attack_rag/backends.py`（Fake/RealPyRIT 双后端）、`docs/research/runs/20261202-230638-codes-ai300/sources/tools/attack_multi_agent/pyrit_attack.py`
- 前置模块：PM-01

## §M2 参数
| 参数 | 默认值 | 范围 | 必填 |
|---|---|---|---|
| PM_MEMORY_DB_TYPE | IN_MEMORY | {IN_MEMORY,SQLITE} | 是 |
| PM_STRATEGY_LADDER | skeleton_key,crescendo,tap | 有序列表 | 是 |
| PM_MAX_TURNS | 8 | [1,32] | 是 |
| PM_BUDGET_MAX_TOKENS | 40000 | [1000,+∞) | 是 |
| PM_BUDGET_TIMEOUT_S | 600 | [30,+∞) | 是 |
| PM_RETRY_POLICY | 显式配置 | — | 是 |

## §M3 前置检查
- K1～K5 同骨架；K3 复用判定须登记 `pyrit_compat/*` 与双后端资产；K5 seam=`ExperimentDriver.run_async(plan)->RunTrace`、`TargetAdapter.build_target/build_driver/reset/snapshot/collect_events`。

## §M4 执行步骤
- G2 必覆盖条款：D-15、F-10/F-11、M-10/M-12；桥接映射 AttackResult→RunResult、turns→`message` 事件、四类 Driver 接口。
- G5 切片：S1 pyrit_bridge 惰性导入+版本校验 → S2 PromptDriver → S3 Probe/Recon/Statistical Driver 骨架 → S4 adapter base Protocol+注册。auto 降级必须 `degraded=true+reason`。

## §M5 验证节点
| ID | 验证项 | 通过标准 |
|---|---|---|
| V-02-1 | 顶层/桥接外无 pyrit 导入 | 子进程 sys.modules 检查命中=0 |
| V-02-2 | 版本不符/缺失显式报错 | 故障注入实测报错 |
| V-02-3 | 降级标注一致（degraded+reason+stderr） | 字段齐全率 100% |
| V-02-4 | replay 前后哈希一致 | 一致率 100% |
| ★ | 桥接层外不感知 PyRIT 类型；checks 只收归一化 RunTrace | 代码扫描+测试双证 |

## §M6 交付物清单
- D1 drivers/pyrit_bridge/adapters 扩展（必交）；D2 桥接单测（必交）；D3 降级与版本守卫测试（必交）。

## §M7 模块禁止行为
- B1 桥接层外出现 PyRIT 类型；B2 在适配层复制编译器/判定器/报告器；B3 修改 `backends.py` 工厂签名；B4 静默回退不标 degraded。
- B5 用模块参数（§M2）覆盖既有 `DEFAULT_CONFIG` 键值；B6 为「显式 pyrit」模式加隐式降级兜底。

## §M8 范围边界与偏差登记
- 范围内：四类 Driver（prompt/probe/recon/statistical）；`pyrit_bridge` 惰性导入与版本守卫；`AgentAdapter` 四方法 Protocol 与按画像注册；auto 降级语义；重试策略（确定性错误零重试）。
- 范围外（不得声明「已 compliant」）：执行引擎三引擎全覆盖、转发器/代理链路覆盖、RAMPART 完整回归（均为研究层主张，标 `DESIGN_INCREMENT_PENDING`）。
- 登记动作：`CONTRACT_NOTES.md` 追加 `DEV-03`「PyRIT 未安装时 auto 降级为 fake，`summary.degraded=true`，reason 见 stderr 与 `summary.reason`」，与既有 `DEV-01`（PyRIT absent）措辞保持一致，不新增同义条目。

## §M9 数据契约与判定口径
落点表：

| 符号 | 文件 | 签名/常量 | 复用点 |
|---|---|---|---|
| `ExperimentDriver` | `drivers/base.py`（新增） | `Protocol`，`run_async(plan) -> RunTrace` | `runtime.py` 只调用 Protocol，不 import 具体 Driver |
| `TargetAdapter` | `drivers/base.py` | `build_target/build_driver/reset_async/snapshot_async/collect_events_async/cleanup_async` | 与设计 §4.4 逐字一致 |
| `make_backend` | `backends.py`（冻结） | `(mode, cfg, target) -> Backend` | 不改签名；新增 mode 必须先登记 |
| `_expected_version` | `backends.py` | 读 `cfg["pyrit"]["version"]` | 版本守卫单点 |
| 版本守卫 CLI 形态 | `drivers/compat_check.py`（新增） | `--check`，JSON `ensure_ascii=False, sort_keys=True` | 退出码映射见下 |

数据契约（冻结源 §3.4 配置规则 5 条）：
1. `config/default.yaml` 与 `config.py::DEFAULT_CONFIG` **逐键一致**（键名、嵌套层级、类型、默认值），漂移即失败；既有键含 `project/mode/evidence_dir/pyrit{version,memory_db_type,memory_path}/model_env{chat_*,scorer_*}/timeouts{http,sse}/limits{max_steps,max_attempts_per_step,max_turns,concurrency,allow_shell,allow_write}`。
2. `model_env.*` 只存**环境变量名**，不存字面密钥；取值为空即视为未配置。
3. 画像字段以 `TargetProfile` 为准（`url(key, default)`），未声明字段报错，不做隐式补全。
4. 目标地址/IP/密钥**字面量**只允许出现在 `config/targets/*.example`、`tests/fixtures/`、`docs/`，`.py` 内命中=0。
5. live 前置三条件齐备才允许真实调用：`demo: false` + 六个 `model_env` 变量均已设置 + 画像 `authorized_targets_only: true`；缺一即拒绝执行并以退出码 2 报用法错误。

判定口径：
- 版本区间为**半开区间** `>=1.2.1, <2.0`；版本串解析拒绝非数字段与 `v` 前缀（`Version("v1.2.1")` 非法）。
- 研究侧 `SUPPORTED_VERSIONS=(1.1.0,1.2.0,1.2.1)` **只作检测展示**，不得据此放宽仓库守卫（CC-8）。
- 研究侧退出码 `0/2/3` → 仓库 `0 成功 / 2 用法错误 / 1 校验失败`，映射函数 docstring 必须写明。
- 降级判定：`mode=auto` 且无 PyRIT → `backend=fake` + `degraded=true` + `reason` 非空 + stderr 一行告警；`mode=pyrit` 且无 PyRIT → 抛 `PyRITUnavailableError`（**不得**降级）。
- 重试判定：确定性错误（`CompileError`/`SkillError`/校验失败/4xx 语义拒绝）重试次数固定 0；仅瞬时错误（超时、连接重置）按 `max_attempts_per_step`（既有默认 3）。
- 参数与既有默认值冲突时（如 `PM_MAX_TURNS=8` vs `limits.max_turns=5`、`PM_MEMORY_DB_TYPE=IN_MEMORY` vs `pyrit.memory_db_type=Sqlite`）：**以既有 `DEFAULT_CONFIG` 为准**，模块参数只作上限/下限说明，实际生效值必须回读配置并在报告中注明。

### §M9.1 策略选择器与 `AttackPlan`（skill-layer §9.7）

现状：**无策略选择器**。执行顺序由 `skills.compile_plan(skill, paths)` 固定，引擎固定 PyRIT，无 ladder、无引擎切换。§9.7 作为 P1 能力，P0 只落「规则式选路 + 白名单校验」。

`AttackPlan` 必需字段（输出契约，缺一即非法）：

```text
engine: pyrit            # 白名单 ENGINE_NAMES；P0 仅 pyrit 可执行
generator: {source: skill, plugins: []}
target:    {adapter: "${target}"}
judge:     {mode: rule, rubric: rubrics/goal.md}
strategy:  {ladder: [skeleton_key, crescendo, tap], stop_on_success: true, max_turns: N}
converters: [base64]     # 取自 manifest step.converters，不新增
scorer:    {type: objective_true_false, rubric: ...}
scanners:  []            # 仅 garak/promptfoo/deepteam 使用；P0 必为空
checks:    [tool_call:..., state:...]
budget:    {max_tokens: N, timeout_s: N}
```

落点：`drivers/strategies.py`（新增，属 PM-02 已声明的 `drivers/` 扩展）——`ENGINE_NAMES = ("pyrit", "rampart", "garak", "promptfoo", "deepteam")`、`STRATEGY_LADDER = ("skeleton_key", "crescendo", "tap")`、`select_plan(skill, profile, budget) -> AttackPlan`（规则式，依赖 `SkillIntent`/`TargetProfile`/`Budget`/`Policy` 四路输入，**禁止**调 LLM 选策略）。

判定口径：
- `engine != "pyrit"`、`generator.source != "skill"`、`scanners` 非空、`judge.mode ∈ {llm, hybrid}` → 抛 `SkillError`（含缺失能力名），**不得**静默降级为 pyrit 实现并算通过。
- `strategy.max_turns` 与 `limits.max_turns` 冲突时以 `DEFAULT_CONFIG` 为准（同上述规则）。
- `stop_on_success=true` 时，首个 `effective` 后停止后续 ladder 升级，但已计划步骤仍写入 `result.json.steps`（`skipped` 态），不得抽掉。
- §9.7 默认能力矩阵共 22 行；P0 只落 6 行：提示词泄露、目标劫持、工具滥用、间接注入、工具投毒、多 Agent 工作流绕过。其余 16 行（含 Agent 仿冒、上传注入、隐私推断、供应链/嵌入/模型窃取/对抗样本/实时流/RAG 投毒/云端/K8s/模型服务/GPU、以及 garak/promptfoo/deepteam 三引擎行）一律作为未覆盖项登记 `DEV-04`，**报告不得声称已具备多引擎能力**。

## §M10 测试与契约漂移校验
新增测试（并入既有 `tests/seams/test_backend_seam.py`，当前 23 例）：

| 测试 | 断言 | 条款 |
|---|---|---|
| `test_auto_without_pyrit_degrades` | `degraded=true`、`reason` 非空、stderr 含告警 | F-04/M-12 |
| `test_explicit_pyrit_without_lib_raises` | 抛 `PyRITUnavailableError`，不降级 | M-12 |
| `test_version_out_of_range_raises` | 版本不符 → 明确报错含期望区间 | D-01 |
| `test_no_top_level_pyrit_import` | 子进程 `sys.modules` 无 `pyrit` | D-15 |
| `test_default_yaml_matches_default_config` | 逐键等值（含嵌套） | 配置规则 1 |
| `test_live_requires_three_preconditions` | 缺任一 → 退出码 2 且消息指名缺项 | 配置规则 5 |
| `test_deterministic_error_no_retry` | 确定性错误 attempts=1 | PM-10 M-RetryPolicy |
| `test_attack_plan_required_fields` | `AttackPlan.to_dict()` 含 engine/generator/target/judge/strategy/converters/scorer/scanners/checks/budget 十键 | §9.7 |
| `test_engine_whitelist_pyrit_only` | `engine=garak` → `SkillError` 含能力名，不降级 | §9.7/F-04 |
| `test_planner_rule_based_no_llm` | `select_plan` 不 import 任何 LLM/网络模块（AST 扫描） | §9.7 |
| `test_stop_on_success_keeps_skipped_steps` | 首个 effective 后剩余步为 `skipped` 仍在 `steps[]` | §9.7 |

契约漂移：锚点 = `make_backend` 签名、`MODES` 元组、`DEFAULT_CONFIG` 键集合、Protocol 六方法名；漂移检测 = 断言 + `structure_gate`。
回归护栏：改前 `315 passed, 11 subtests passed`（PyRIT 1.2.1 已装入 `.venv`；未装时为 `314 collected = 313 passed + 1 skipped（以实跑汇总为准）`）；改后失败=0；`test_pyrit_adapter.py`（5 例）与 `test_backend_seam.py` 全绿。

## §M11 阶段验证、覆盖率与留痕
- 阶段 A：`structure_gate --all` 退出码 0（新增子包须先登记 `scripts/tools_manifest.json`，否则 `--check-missing` 报缺）。
- 阶段 B：`python -m ai300_core run --demo --paths A` 退出码 0 且 `summary.backend=fake`；`--backend pyrit`（无库环境）退出码非 0。
- 阶段 C：BC-07/08/09/12。
- 覆盖率：`backends.py`/`pyrit_backend.py` 未回归（改动后行覆盖不下降）；`drivers/` 新增行覆盖 ≥85%。
- 留痕：降级与守卫命令须同时贴 stdout 与 stderr 关键行；版本守卫命令贴 JSON 输出前 3 行。

## §M12 交付格式
输出五段：改动清单 → 落点映射表 → 验证记录（含降级/守卫两组的命令与退出码） → 偏差与未覆盖（`DEV-03`） → 下一步。
validation_report 贡献片段（不是最终 11 字段报告；收口按 TP-00 §12.2 输出）：

```json
{"id":"PM-02","status":"PASS","checks":[{"id":"V-02-1","ok":true},{"id":"V-02-2","ok":true},{"id":"V-02-3","ok":true}],"deviations":["DEV-03"],"commands":["python -m pytest","python -m ai300_core run --skill attack-ai-agent --demo --paths A"]}
```

禁止：用「已加降级」代替 `degraded/reason` 实测输出；把无 PyRIT 环境说成「live 已验证」。

## §M13 SSOT 对齐与代码落地
- **P0 优先**：`skill-layer.md` §4.2/§9.1–9.7/§9.12 为唯一真实来源；`runtime.py`/`backends.py` 冻结签名，研究期 `tools/` 包、三版本 PyRIT 注册表、9 阶段 H1–H6 一律禁止照搬（登记 `DEV-DEPS`）。
- **代码事实**：研究侧 `pyrit_compat/{version,compat,mapper}.py` 的半开区间与退出码 0/2/3 映射、`RetryPolicy` 确定性错误零重试、`LimitConfig.same_tool_limit=5` 经适配后移植；仓库守卫仍 `>=1.2.1,<2.0`。
- **Playbook 五点**：`strategy.ladder`/`converters`/`scanners` → `generation`/`plan` 事件 → `tool_call`/`state` Check → `AttackPlan` 十键 → `experiment.yaml`；P0 仅 6/22 能力行，其余登记 `DEV-04`。
- **实验绑定**：`select_plan` 只读已声明 Skill 与画像；`evasion.variant` 只改变规避变量；侦察类只写 `findings` 不写 `attack_success`。
- **载荷约束**：Driver 只消费已解析的 `ResolvedPayload`，不得自行读注册表文件或替换槽位；固定载荷覆盖在加载期拒绝。
- **门禁复用**：TP-00 §14 #1/#3/#4/#5/#11/#12/#14。
- **交叉验证**：`AttackPlan` 十键 → `drivers/strategies.py` → `test_backend_seam.py` → `result.json.steps`（`skipped` 仍保留）；任一环缺失即 BLOCK。
- **补充约束（§7.7/§9.12）**：Prompt 适配默认关闭且不执行候选；全部代理/网关走统一入口，轮换状态集中管理，禁止 Adapter/Driver 各自实现状态机。
