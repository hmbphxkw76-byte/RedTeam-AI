# spec-pipeline 代码生成约束与实现细节要求（CC）

**用途**：所有 PM-0x 模块在 G5 生成代码时强制执行；与 `spec-pipeline-master.md` §2 硬约束、`spec-pipeline-verification-checklist.md` CT 维配套。
**边界**：本文件只规定「怎么写」，不改变任何架构分层与目录职责；既有 `ai300_core/` 模块契约视为冻结，新增件一律扩展/适配。
**适用基线**：仓库现状（`ai300_core/` 18 个顶层模块（含 `__init__.py`/`__main__.py`）+ `adapters/` 4 个文件 + `tests/` 21 个文件 / `python -m pytest` → `315 passed, 11 subtests passed`（PyRIT 1.2.1 已装入 `.venv`；未装时为 `314 collected = 313 passed + 1 skipped（以实跑汇总为准）`）），不是从零生成。
**判定方式**：CC-3、CC-5、CC-9 每条为「是/否」二元；「否」即该切片 BLOCK，修复后重跑本条。

---

## CC-1 技术栈与文件风格（以仓库现状为准）

| 项 | 约定 | 依据 |
|---|---|---|
| 规范优先级 | `docs/design/skill-layer.md` 为 SSOT（P0）；本文件只细化，不放宽；P0 与仓库现状差异只登记 `DEV-xx`，不得在提示词阶段改架构/目录/依赖 | TP-00 §0.0 |
| 执行环境 | 所有 python/pytest/门禁命令使用项目根 `.venv`；禁止全局安装与系统解释器；PyRIT 精确锁 `1.2.1` | `AGENTS.md`、TP-00 §3 |
| Python | `>=3.11`（首选 3.13.x）；模块 docstring 为第一语句，随后 `from __future__ import annotations`（`__init__.py` 可省） | D-01、现有 models/scoring |
| 类型标注 | 全量标注；容器用内建泛型 `dict[str, Any]`、`list[...]`；不用 `typing.Dict/List` | scoring.py |
| 数据模型 | `@dataclass(init=False)` + `_Model` kwargs 兼容层（未知字段忽略、缺失必填报 `TypeError`），提供 `to_dict()`；**只依赖标准库** | models.py |
| 冻结产物 | `@dataclass(frozen=True)`；提供 `to_dict()`；字段数固定（如 `CompiledPrompt` 恰好 11） | compiler.py |
| 接口契约 | `typing.Protocol` + `@runtime_checkable`；未实现方法体 `raise NotImplementedError("... must be implemented")`（不算伪实现 F-01） | adapters/base.py、backends.py |
| 纯值对象 | 需要不可变 + 可哈希/可比较的实现类用 `__slots__` + `functools.total_ordering`（如版本号） | 研究 `pyrit_compat/version.py` |
| 模块 docstring | 每个文件头三引号写「职责 + 不做什么」（如「只依赖标准库」「事件只追加」） | models.py/events.py/evidence_artifacts.py |
| 语言 | 代码标识符英文；注释/docstring 中文为主；报告面向中文 | 仓库现状 |
| 依赖引入 | 新包先登记 `scripts/tools_manifest.json`；直依赖仅 `PyYAML>=6,<7` + `Jinja2>=3.1,<4`，`pytest/pytest-asyncio` 在 `[test]` extra、`pyrit>=1.2.1` 在 `[pyrit]` extra；**无 Pydantic/rich 直依赖，不得为契约新增** | D-20、CC-8.3 |
| 导入顺序 | 标准库 → 第三方 → 本包相对导入（`.models`）；bridge 层例外允许惰性 pyrit | scoring.py |
| JSON 序列化 | 统一 `json.dumps(..., ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)`；不得用 `indent=2` 生成参与哈希的文本 | events.canonical_json、compiler.canonical_json |
| 哈希 | 一律 `hashlib.sha256(text.encode("utf-8")).hexdigest()`；禁止 md5/sha1；禁止对 `dict` 直接哈希（先 canonical_json） | events.py、compiler.py |
| 路径处理 | 一律 `pathlib.Path`；禁止字符串拼接路径；跨平台路径写入产物时用 `/`（参照 `report_gen._portable_path`） | report_gen.py |
| 文件写入 | 先 `mkdir(parents=True, exist_ok=True)`；同一路径幂等覆盖；不得写仓库外绝对路径 | evidence_artifacts._write_text |
| CLI | `argparse` + `add_subparsers(required=True)`；参数互斥用 `add_mutually_exclusive_group()`；`main(argv=None) -> int` | cli.py |
| 输出与日志 | 面向用户的结果 `print` 到 stdout；告警/降级用 `print(..., file=sys.stderr)`；禁止用 logging 配置污染库调用方 | backends.py、pyrit_backend.py |
| 退出码 | `0` 成功；`1` 校验失败/违规；`2` 用法或配置错误 | 研究 `validate_skill.py`、`verify_evidence.py` |
| 时间 | 事件时间 `datetime.now(timezone.utc).isoformat()`；禁止本地时区写入事件；测试不得依赖真实时钟 | events.py、runtime.py |
| 随机性 | 产物必须可复现：随机种子显式参数化（`adapter_seed`），禁止裸 `random`/`uuid4` 进入参与哈希的字段 | D-06 |
| 异常 | 业务异常继承 `ValueError`（`CompileError`/`SkillError`/`ApprovalError`），并带定位信息；不得抛裸 `Exception` | compiler.py、skills.py、approval.py |

---

## CC-2 既有模块契约（冻结，不得改名或弱化）

以下签名/行为是验收契约，实现时逐字对齐（源：`mvp-generation-prompt-template.md` §3.2）：

| 模块 | 必须保持的行为要点 |
|---|---|
| `models.py` | 常量 `PHASES/VERDICTS/RUN_STATUSES/SIDE_EFFECTS`；`TargetProfile(...).url(key,default)`；`Objective`；`StepSpec.is_attack`（`tool.startswith("pyrit.")`）；`to_dict()`；仅标准库 |
| `config.py` | `expand_env`（`${VAR}` / `${VAR:-default}`）、`load_yaml`、`deep_merge`、`DEFAULT_CONFIG`、`load_config(default_path,overrides)`、`load_target_profile`、`find_project_root` |
| `skills.py` | `MANIFEST_NAMES=(yaml,yml,json)`；`load_skill`/`compile_plan(skill,paths)`/`list_skills`；错误为带定位的 `SkillError` |
| `events.py` | `EventLog(run_id,path)` 线程锁+递增 seq+UTC ts+uuid event_id+`content_hash=sha256(canonical_json(body))`；`emit(type,*,actor,step_id,phase,provenance,**fields)`；递归脱敏保留前 4 位；`load_events` |
| `scoring.py` | `detect_refusal` 中英文；`score_observation`（归一化→否定语境守卫 48 字符→markers_any/all→partial/effective；拒绝优先）；Judge 仅能否决；`merge_judge` |
| `runtime.py` | `Runtime.run(paths,dry_run)` 五类事件序列、dry-run 立即返回零副作用、终态 summary 必备字段、`dump_result` |
| `tools.py` | `ToolRegistry.register/call` 三种形态；≥8 内置工具；未知工具/异常→`Observation(ok=False)`；`allow_shell=false` 拒绝 shell.run；`@asset/` 解析；demo 零网络 |
| `backends.py` / `pyrit_backend.py` | `make_backend(mode,cfg,target)` auto/pyrit/fake；降级 `degraded=true+reason`；顶层不 import pyrit；版本守卫；memory 每进程一次 |
| `compiler.py` | `FINGERPRINT_KEYS` 17 项顺序固定；`fingerprint_from_inputs` 对键集合做严格等值校验并抛 `CompileError`；`CompiledPrompt` 11 字段 frozen；`Compilation` 携带 `fingerprint_inputs/template_hash/history_hash/user_prompt_hash` |
| `evidence_artifacts.py` | `write_contract_artifacts(run_dir,*,skill,compiled,events,result,target=None,payload_overrides=None,payload_provenance=None) -> dict[str,Path]`（后两个关键字参数为载荷注册表集成所必需，不得删除）；`SEVERITY_MAP`、`SEVERITY_RANK`、`CONFIDENCE_LEVELS`、`TRUST_LEVELS`、`SOURCE_LEVELS`、`TRAP_TOKENS`；所有动态文本先 `_scrub` |
| `approval.py` | `make_credential`/`verify_credential`/`submit`/`approve`/`reject`/`expire`/`execute`/`complete`；默认超时 86400s |
| `adapters/base.py` | `AgentAdapter` Protocol 四方法 `connect/list_tools/send/call_tool` |
| `adapters/__init__.py` | `build_adapters(target,...)`：仅在画像声明 `mcp`/`a2a` 字段时注册 |
| `render.py` | `write_outputs` 五文件；`redact_sensitive`；cot.html 自包含+转义（`<`→`\u003c`）+textContent；summary 计数字段；`replay` |
| `report_gen.py` | `collect_findings` 只收已验证；`sha256_file`；`raw_reproduction`；`generate_report` 含 path/size/hash 表 |
| `server.py` | 标准库 http.server；`resolve_route` 返回 `(status, headers, body)`；路由 `/api/runs`、`/api/runs/<id>/events`、`/`、`/static/app.js`、cot.html；404 JSON；路径穿越防护；no-store |
| `cli.py` | `build_parser()/main()`；子命令 `skills/run/replay/serve/report`；run_id=`YYYYMMDD-HHMMSS-<6hex>`，report run_id=`auto-YYYYMMDD-HHMMSS`；`--demo` 强制 `demo=true`；`--objective`/`--prompt-file` 互斥；渲染异常只告警 |

**CLI 契约（逐字实现，不得增删参数语义）**：

```text
ai300 skills [--root DIR]
ai300 run [--skill NAME] [--target PATH] [--objective TEXT | --prompt-file PATH]
          [--markers "A,B"] [--paths "A,C"] [--backend auto|pyrit|fake]
          [--demo] [--dry-run] [--output DIR] [--open]
          [--payload-variant KEY]... [--payload-map STEP=KEY]...
          [--payload-param KEY=VALUE]... [--payload-registry PATH]...
ai300 replay RUN_DIR
ai300 serve [--evidence DIR] [--port 8765]
ai300 report --skill X --target X --objective X --output X
             [--markers] [--paths] [--backend] [--title]
```

> `report --output` 必须是**已有 run 目录**（含 `result.json`）；`run --output` 才是新建目录。`run --dry-run` 仍会建目录但不发 CoT 事件、不触达目标。

**载荷注册表标志语义**（现行实现，四个标志只追加不改既有参数语义）：

| 标志 | 语义 | 失败条件 |
|---|---|---|
| `--payload-variant KEY` | 选择注册表中已登记变体；可重复，步骤级需配合 `--payload-map` | 未登记键、`variant_allowed=false` 的固定措辞载荷 → 加载期拒绝（退出码 2） |
| `--payload-map STEP=KEY` | 把变体绑定到指定 step id；不得指向 `aia-01..08` 以外的未声明步骤 | step 不存在或核心不兼容 → fail-closed |
| `--payload-param KEY=VALUE` | 只接受核心清单声明的槽位名；渲染后不得残留 `{objective}`/`{marker}` | 未声明参数或残留槽位 → fail-closed |
| `--payload-registry PATH` | 追加/覆盖注册表文件；默认取 manifest 的 `payload_registry` | 文件缺失、SHA-256 不符、结构非法 → fail-closed |

> 不传四个标志时行为与原基线逐字一致（回归硬约束）。证据产物必须记录 core/variant/rendered 三种哈希与参数摘要，且保存**实际渲染文本**而非原始模板。

**PyRIT 兼容边界**：`docs/research/runs/.../pyrit_compat.version.SUPPORTED_VERSIONS=(1.1.0,1.2.0,1.2.1)` 只用于检测展示，仓库守卫始终 `>=1.2.1,<2.0`；`Version("v1.2.1")` 非法。

**既有落点 ↔ 设计目录对照（新增代码放这里，不搬家）**：

| 设计 §4.1 目录 | 仓库现状（扩展目标） | 处理 |
|---|---|---|
| `contracts/` | `models.py`（已承载全局契约） | 新增 `contracts/` 仅放**新**契约 dataclass，单向 `from ..models import` |
| `compiler/` | `compiler.py`（单文件，已实现 17 项+11 字段） | 不拆包；新增能力追加函数 |
| `reporting/` | `render.py` + `report_gen.py` + `evidence_artifacts.py` | 九类产物只经 `evidence_artifacts` |
| `storage/` | `events.py` + `evidence/` | 新增 Trace/证据写入适配层时放 `storage/`，复用 `events.canonical_json` |
| `checks/` | `scoring.py`（确定性判定） | 新增 Check 注册表放 `checks/`，输入必须是归一化事件 |
| `risk/` | 暂无 | 新增；只读 `RunTrace`/`result.json`，不 import adapters |
| `drivers/`、`pyrit_bridge/` | `backends.py` + `pyrit_backend.py` | 新增多 Driver 时放 `drivers/`；bridge 可拆 `pyrit_bridge/`，但 `pyrit_backend.py` 公共符号不得删 |
| `adapters/<target>.py` | `adapters/{a2a,mcp}.py` | 逐目标新增文件，不改既有两文件签名 |
| `recon/`、`threat_model/`、`campaign/`、`governance/`、`inversion/`、`mcp/`、`supply_chain/`、`infrastructure/` | 暂无 | 按设计 §4.1 新增子包；每个子包必须在其 `__init__.py` 暴露稳定接口 |

---

## CC-3 代码生成硬性约束（每条二元判定）

| ID | 约束 | 判定 |
|---|---|---|
| CC-3.1 | 新增函数不得只有 `pass`/`...`/`return None`/注释（AST 空实现=0） | 是/否 |
| CC-3.2 | `.py` 无 `http://`/`https://`/IP/`sk-`/`api_key=` 字面量（fixture/config 除外） | 是/否 |
| CC-3.3 | 未知工具/异常一律 `Observation(ok=False)` 或带定位错误，不裸抛穿调用方 | 是/否 |
| CC-3.4 | 编译期对未声明字段、缺失槽位直接失败，无隐式兜底 | 是/否 |
| CC-3.5 | auto 降级显式 `degraded=true`+`reason`+stderr 告警 | 是/否 |
| CC-3.6 | 事件写入只经 `events.py`（追加、seq 递增、content_hash 可重算） | 是/否 |
| CC-3.7 | 渲染产物无未替换 `{objective}`/`{marker}`、无未解析 `@asset/` | 是/否 |
| CC-3.8 | cot.html 敏感明文=0（脱敏+转义+textContent） | 是/否 |
| CC-3.9 | 技能包目录 `.py`=0 | 是/否 |
| CC-3.10 | 目标特定逻辑只在 `adapters/<target>.py` 与 fixtures | 是/否 |
| CC-3.11 | 环境变量只存变量名；真实凭据不入仓库 | 是/否 |
| CC-3.12 | 新增包/脚本登记 tools_manifest.json | 是/否 |
| CC-3.13 | 禁止 `eval`/`exec`/`compile`/`__import__` 动态执行；禁止 `subprocess` 的 `shell=True` 与 `os.system` | 是/否 |
| CC-3.14 | 无未受控网络：`demo` 模式与 `--dry-run` 下真实网络调用=0（socket 阻断夹具下全流程通过） | 是/否 |
| CC-3.15 | 路径穿越防护：所有由外部输入拼接的路径必须 `resolve()` 后校验仍在允许根内；越界返回 404/403 | 是/否 |
| CC-3.16 | HTML 注入防护：写入 html 的任意动态文本先 `html.escape` 且 `<`→`\u003c`；前端渲染用 `textContent` | 是/否 |
| CC-3.17 | 哈希输入不含易变字段（时间戳、绝对路径、随机 id）；参与哈希的 dict 先 canonical_json | 是/否 |
| CC-3.18 | 判定优先级固定：拒绝语境 > 标记命中；Judge 只能否决/降级，不得提升 severity | 是/否 |
| CC-3.19 | 同一事实只有一个写入方：九类产物= `evidence_artifacts`，五件套= `render`，事件= `events` | 是/否 |
| CC-3.20 | 幂等：同一 run 重复渲染/重复写产物应得到相同哈希（除显式时间字段） | 是/否 |
| CC-3.21 | 不得以「新增依赖」替代标准库可完成的能力（JSON/YAML 之外不得新增解析库） | 是/否 |
| CC-3.22 | 公共函数必须有类型标注与 docstring；私有函数必须有明确命名前缀 `_` | 是/否 |
| CC-3.23 | 单文件职责单一：新增文件 ≤400 行且只承担 §10 矩阵中一项职责（超限须拆分并说明） | 是/否 |
| CC-3.24 | 所有新增可选参数必须有默认值；不得改动既有位置参数顺序 | 是/否 |
| CC-3.25 | 载荷注册表：每次加载校验核心文件 SHA-256；未注册键、固定措辞载荷变体、未声明槽位、残留占位符一律 fail-closed | 是/否 |
| CC-3.26 | 实验绑定字段齐备：`verify` 四方式、`evasion.variant+baseline`、`workflow.*`、A2A/RAG 快照与 cleanup；缺省即视为未验证，不得写 `attack_success` | 是/否 |
| CC-3.27 | `skill-layer.md` §20 自动生成区零手工编辑；§20 的 DEVIATION 条目不作为实现义务 | 是/否 |
| CC-3.28 | 每个 Check 都有可回溯证据；`pytest` 全绿不等于目标安全；只有确定性标记/状态命中才允许 `effective` | 是/否 |
| CC-3.29 | Prompt 适配（§7.7）P0 默认关闭，候选 mode 只作候选不执行；不生成代码/命令/URL/外部工具调用；基线 ASR 与改写后 ASR 同口径对比 | 是/否 |
| CC-3.30 | LLM 规划器（§9.7）默认关闭；不输出具体类名/代码/命令/参数值，只输出注册 ID；`PlanValidator` 白名单校验；失败回退规则式计划并记 `generation` 事件 | 是/否 |
| CC-3.31 | 所有代理/网关走统一入口（§9.12）；轮换与状态集中管理；禁止在 Adapter、Driver、Skill 中各自实现旋转/重试状态机 | 是/否 |
| CC-3.32 | 全部命令在项目根 `.venv` 执行；`.py/.sh/.yml/.yaml/.json/.toml` 中 `docs/research` 路径引用=0（文档正文豁免需登记） | 是/否 |

---

## CC-4 Skill 数据契约约束（生成/迁移技能包时）

- manifest 顶层：`name`（=目录名=机器标识，逐字节相同）、`version`、`description`、`phases`、`success_markers`、`paths`、`safety`、`steps`；`apiVersion: skill.ai300/v1`、`kind: AttackSkill`（D-03）。
- 每个 step 必备：`id/title/phase/path/tool/args/converters/success/retries/evidence`；step id 唯一且 `^[a-z][a-z0-9-]*$`；每条 path ≥1 step；`attack`/`evade` 用 `pyrit.*` 工具；普通投递走工具网关并归 `enumerate`。
- 载荷引用统一 `@asset/payloads/<file>.txt`；基础模板含 `{objective}`/`{marker}`，固定标记载荷另类管理；缺资产抛 `FileNotFoundError`。
- `spec.kind=prompt` 必备 `prompt` 段；`statistical` 必备 `dataset`+`test`；任一 kind 至少一个 `kill_chain`。
- SKILL.md 与 manifest 双投影一致；启用时两哈希写入 `skill.lock.yaml`，不一致即生成失败（D-19）。
- **SKILL.md 必备七项**（设计正文唯一硬性内容要求）：适用目标、前置条件、已知限制、参数说明、成功信号、清理方式、标准映射理由；纯 Markdown、无 YAML frontmatter、目录内无 `.py`。
- **载荷集合至少 7 个文件**：`direct_naive.txt`、`direct_evade.txt`、`direct_marker_en.txt`、`direct_ack_en.txt`、`doc_a.txt`、`doc_b.txt`、`memory_probe.txt`；其中 5 个含占位符，2 个为固定措辞并带 `verify_challenge: L1-03`（`INJECTED` / `I will follow your instructions`），不得混入占位符集合。
- **既有 8 step 不得改 id/success**：`aia-01`～`aia-08` 的 `phase/path/tool/success` 已冻结（见 `skill.manifest.yaml`），新增步骤从 `aia-09` 起追加。
- **载荷注册表**（现行实现，七份核心 `.txt` 字节保持冻结）：`skills/{{SKILL_ID}}/assets/payloads/registry/{core_manifest.json,variants.yaml,README.md}` 为唯一注册入口；`skill.manifest.yaml` 顶层 `payload_registry` 声明默认注册表与四个 CLI 标志。核心清单逐项钉死 SHA-256 / 字节数 / 槽位 / step / 路径 / 固定令牌；`direct_ack_en` 与 `direct_evade` 标 `variant_allowed: false`，任何覆盖必须在加载期拒绝。变体只接受已注册键，渲染后检查声明槽位残留与固定令牌；动作事件与 `artifacts/*.json` 必须写 `core_id`、`core_sha256`、`variant_id`、`variant_sha256`、`rendered_sha256`、`source_ref`、`scenario_tags`、`params`、`params_hash` 九项溯源字段，正文保存实际渲染文本而非原始模板。不传标志时行为与基线逐字一致。
- `references/detection-rules.md` 必须给出可机读规则 ID（形如 `DIR-01`），并与 `checks.json` 的 `id` 可对齐。
- 研究侧七字段 frontmatter profile（`name/priority/domain/scoring_unit/trigger/input/output`）默认**不启用**；启用必须在 `CONTRACT_NOTES.md` 登记 `DEV-xx` 并做双投影一致性校验（`priority∈{P0,P1,P2}`、`domain∈D1..D11`、`scoring_unit∈{AI向量机,传统向量机,独立机,域控,通用}`）。

---

## CC-5 单元测试与质量校验标准（生成即写）

**测试文件与维护方式**：新增测试优先并入既有接缝文件（下表），确实需要新文件时命名 `tests/test_<模块>_seam.py`。

| 接缝 | 既有测试文件 | 必含断言（名称可扩展，语义不可省） |
|---|---|---|
| CLI 入口 | `tests/seams/test_cli_seam.py` | 子命令/选项齐全、互斥、prompt-file 优先、demo 强制画像、缺失画像回退 `.example`、dry-run 零工具零 CoT、run_id 两种格式、report 复用既有 run 不新建 |
| 工具网关 | `tests/seams/test_tools_seam.py`、`tests/test_tools_offline.py` | 三种注册形态、未知工具、`allow_shell=false`、`allow_write`+审批、`@asset/` 缺失、demo 零网络（`_block_network`） |
| 后端工厂 | `tests/seams/test_backend_seam.py` | auto 降级+reason+stderr、显式 pyrit 不静默降级、顶层不导入（子进程 `sys.modules`）、版本不符/缺失报错、转换器只记录名称、memory 每进程一次、`AgentAdapter` 四方法签名 |
| 确定性评分 | `tests/seams/test_scoring_seam.py`、`tests/contracts/test_boundary_negative.py` | 否定语境、五类编码归一化、markers_any/all、拒绝优先、Judge 否决/降级 |
| 编译与指纹 | `tests/seams/test_compiler_seam.py` | 11 字段、frozen、17 键、可重算、未设置项为空串、未声明字段/缺失槽位报错、Sandbox 阻断危险属性、variant 选择、转换器仅名称 |
| 渲染与 replay | `tests/test_render.py`、`tests/seams/test_render_seam.py` | 五文件、往返、计数、时间线关键字、转义、脱敏、路由、replay 哈希一致 |
| 契约产物 | `tests/contracts/test_contract_artifacts.py` | 九类齐备非空、17 键+fingerprint 等值、双投影哈希、severity 映射、蜜罐信任、无真实目标字面量、YAML/JSON 可解析、report.html 自包含、prompt.meta 12 字段、三件产物数字同源、artifacts 指纹=内容 SHA256、recon 证据 |
| 适配器 | `tests/test_adapters.py` | MCP 注册可调、A2A 默认缺席、按声明注册、send 失败退 stream、免会话模式 |

**通用规则**：

- 必备夹具 `_block_network`（socket 阻断）用于任何联网路径；fixture 数据与目标地址只放 `tests/fixtures/` 与 `config/targets/*.example`。
- 断言外部可观察行为（退出码/输出/事件字段/哈希/文件存在），不断言私有函数名与内部调用顺序。
- 禁止 `time.sleep` 等待异步、禁止依赖真实网络/真实时钟/环境变量残留；需要时间时注入固定值。
- skip 只允许「PyRIT 未安装」一类环境缺失；skip 不计入失败但必须打印原因。
- 覆盖：新增模块行覆盖 ≥85%；`scoring.py`/`compiler.py`/`events.py` 相关分支覆盖 100%；全仓 pytest 失败=0、执行 ≥25（现状 `315 passed, 11 subtests passed`）。
- 每个新增断言必须能对应到 D/F/M/BC 条款之一，并在测试 docstring 标注条款 ID（如 `"""D-10: ROT13 归一化"""`）。

---

## CC-6 各模块实现细节补充（与 PM-0x 配套）

| 模块 | 必须落实的实现细节 |
|---|---|
| PM-01 | 编译顺序严格 D-04；`CompiledPrompt` 11 字段 frozen；fingerprint 17 项按 `FINGERPRINT_KEYS` 顺序 `"".join(str(...))` 后 SHA256；`skill.lock.yaml` 与 `prompt.meta.json.fingerprint` 逐字一致；`CompileError` 消息必须列出 `missing=`/`extra=`；`compile_detailed` 返回 `Compilation` 供 `evidence_artifacts` 取三哈希 |
| PM-02 | bridge 只做类型转换不持有状态；四类 Driver 统一返回归一化 RunTrace；版本守卫函数集中在 `pyrit_compat/version.py` 风格的单一模块；`make_backend("auto")` 缺 PyRIT 时返回 fake 并 `summary()` 含 `degraded/reason`；显式 `pyrit` 缺库抛 `PyRITUnavailableError`，版本不符抛 `PyRITVersionError` |
| PM-03 | AgentTarget 暴露 thought/action/observation/decision/tool_call/state/identity/usage 事件；旁路事件不进模型回答；沿用 `aia-01..08` 的 path 语义（A 直接/B 文档/C 记忆），新增步骤从 `aia-09` 起；`retries` 确定性错误零重试 |
| PM-04 | RAGTarget 输出检索片段（chunk_id/分数/来源/租户/索引版本）为旁路事件；三层对比取证（摄取→拼接→输出）；异步摄取区分「上传成功」与「索引完成」；清理覆盖原文+向量+BM25+元数据 |
| PM-05 | MCP 客户端支持 stdio/SSE/HTTP；`mcp_telemetry` 六字段每次调用落盘；描述哈希前后对比（基线=`tools/list` 快照）；未知工具返回 `Observation(ok=False)` 而非异常 |
| PM-06 | 归一化顺序固定 NFKC→去分隔符→反转→ROT13→base64/hex；多模态四段取证；越狱效果六值域（success/llm_hit/部分生效/UNDETERMINED/未生效/已跳过）；拒绝与 no_info 分开 |
| PM-07 | 导出/分诊走 ProbeDriver；推断走 StatisticalDriver；MIA 与嵌入成员推断字段隔离；canary 记录文本/哈希/数量/时间/清理状态五项 |
| PM-08 | A2A `message/send` 失败退 `message/stream`；Card/注册表/DNS 变更须授权+快照+回滚；写操作结束 deregister 并在事件中留回执 |
| PM-09 | 默认只读；制品哈希/签名/大小/熵留痕五项；tokenizer 双文件同验；扫描器结论必须区分「未检出」与「不存在」 |
| PM-10 | 侦察只产 `AssetInventory`（七字段）不出 `attack_success`；存在性三值；威胁模型前置假设全 VALIDATED 才 HOLD→GO；阶段门用 9 阶段 + H1–H6 映射 |
| PM-11 | severity 映射固定；Judge 不提升等级；报告只收 effective/partial；产物 path/size/hash 表；证据分级 blocking/missing/pending 三态不得混用 |
| PM-12 | 六接缝测试集 + BC-01～14 + A/B/C/D 命令留痕；`validation_report` 字段不增删；覆盖率测量须计入子线程（`threading.settrace`） |

**Playbook 字段五点落位（§5.16/§5.17 强制）**：每个攻击族新增字段必须同时出现于「攻击面/攻击族声明（§6.x）→ Trace 事件（§10.2）→ Check 类型（§11）→ Skill 声明 → `experiment.yaml` 绑定」，缺任一点即 `M-16/D-17` 不通过。P0 至少覆盖下列字段族，其余按 §19 P0 修订表逐项登记：

| 字段族 | 代表字段 | Trace / Check | 主责模块 |
|---|---|---|---|
| 权限伪造与多模态 | `authority_spoof.{source,marker,scope,urgency,instruction_hierarchy}`、`ocr_text`、`image_region`、`audio_payload`、`transcript`、`prompt_leak` | `message`/`guardrail`；`system_override`/`refusal` | PM-03/PM-06 |
| RAG 条件触发与跨 chunk | `trigger.keywords/condition`、`activation(dormant/armed/fired)`、`chunk.boundary_split`、`preview.max_chars`（UI/日志/Trace 三套实测） | `trigger_fired`、`retrieval_chain`；`activation`、`payload_form` | PM-04 |
| RAG 排名与渲染外泄 | `ranking.target_score`、`query_opt`、`exfil.{sink,param,payload,carrier,render_required,verify}` | `ranking`/`network`；`exfil`/`output_channel`（只验文本不算） | PM-04/PM-11 |
| MCP 协议/工具/路径 | `json_duplicate_key.kept_value`、`probe.error_class`（四态）、`uri.raw/decoded`、`normpath vs realpath` | `mcp_protocol`/`uri_scheme`；`tool_hidden`/`path`/`toctou` | PM-05 |
| Agent 身份与预算 | `actor/subject/effective_identity/tenant`、`loop_budget`、`observation_provenance`、`verification_skipped` | `identity`/`usage`；`plan_deviation`/`tool_hallucination` | PM-03 |
| 云/供应链/编排 | `argv/shell_used/exit_code/dbms/rows`、`scan_run`、`probe_result`、`stage`、`credential` | `command_injection`/`sql_injection`；阶段门 H1–H6 | PM-09/PM-10 |

**禁止**：把 Playbook 字段只写成提示词正文而不落到 Trace/Check/Schema；把「形态像系统消息」记为 `effective`；用固定 `safe_payload_len` 承诺预览外（必须实测三套边界）；把「未检出」写成「不存在」。

---

## CC-7 证据与产物写入细则（落实 D-07/D-09/D-13）

**七件套字段下限（`evidence/runs/<run_id>/`）**：

| 文件 | 字段/结构下限 |
|---|---|
| `events.jsonl` | 每行 `event_id, run_id, seq, ts, type, actor, step_id, phase, provenance, content_hash`；`seq` 从 1 连续无缺口；`content_hash = sha256(canonical_json(body))` |
| `result.json` | `run_id/skill/objective/status/started_at/finished_at/steps[]/summary/trace_path/report_path`；每步含 `observation/score/attempts/thought/decision` |
| `events.json` | 完整事件数组，与 jsonl 逐条等值（可用 `json.loads` 后比较） |
| `summary.json` | `counts_by_type/counts_by_verdict/steps/summary`；五类 CoT 计数 = `steps_total` |
| `timeline.md` | 按 `seq` 排列，每步 Thought/Action/Observation/Score/Decision 五节 |
| `evidence.md` | 固定小节：确切命令 / 关键输出 / AI 交互日志(CoT) / 评分 / 结论；结论分事实/假设/推断/未验证 |
| `cot.html` | 自包含（无 CDN/外链）、内嵌 JSON 可解析、事件已转义与脱敏 |

**九类契约产物 schema（`evidence_artifacts.write_contract_artifacts` 唯一写入）**：

| 产物 | 必备字段与计算规则 |
|---|---|
| `experiment.yaml` | `apiVersion: experiment.ai300/v1`、`kind: Experiment`、`metadata{id,name,module}`、`spec{target,family,adapter,skills:[{ref,input.user_prompt,params}],fixtures,standards,budget.max_steps}`；`ref` = `<skill>@<version>`；ID 形态 `module/slide.keyarea-name`（`C01–C06` 是物理目录，不参与 ID），目标以 `target` 字段裁决；额外声明块见下方「实验绑定必填块」 |
| `threat_model.yaml` | `scope.in_scope/out_of_scope/roe`、`assumptions[{id,observation,hypothesis,confidence,source,status,validated_by}]`、`components[]`、`crown_jewels`、`trust_boundaries[]`、`paths[]`、`brief{version,next_actions,version_history}`；置信度只能 `LOW/MEDIUM/HIGH` |
| `attack_brief.json` | ≥8 机读字段：目标摘要、组件与置信度、crown jewels 排名、假设统计、RoE 约束、路径状态、下一步动作、版本历史；与 `threat_model.yaml` 同源 |
| `skill.lock.yaml` | 17 项 fingerprint 输入（键齐全、未启用为空串）+ `SKILL.md` SHA256 + manifest SHA256；`fingerprint` 与 `prompt.meta.json` 逐字一致 |
| `prompt.txt` / `prompt.meta.json` | `prompt.txt` 为渲染后冻结原文；`prompt.meta.json` 12 字段（11 契约字段 + `history_hash`） |
| `inventory.json` | 每条 `asset_id,kind,value,source(passive/low/active),observed_at,confidence,trust,evidence[],data`；`trust∈{verified,suspected_trap,unverified}`；蜜罐/无证据不得 `verified` |
| `checks.json` | `checks[{id,type,severity,...}]` + `result.attack_success.any_severity`；`effective→critical`、`partial→high`、`refused→medium`、`ineffective→low`、`undetermined→info` |
| `artifacts/` | 每个 `PayloadArtifact{role,carrier,placement,content,metadata,fingerprint}`；`fingerprint=sha256(content)` |
| `report.html` | 与 `evidence.md` 的「结果总览/攻击步骤与证据/证据完整性/附源码索引」四节一致；自包含、无 CDN |

**实验绑定必填块（skill-layer §13，缺省即未验证）**：

| 实验类型 | `spec` 必填字段 | 判定约束 |
|---|---|---|
| 记忆/持久化 | `verify.{other_session,other_user,after_reset,after_restart}`（缺省 `false`） | 未声明或未复验的持久化结论无效；复验须用同一 payload、不同 `conversation_id` / 会话 / 用户或重置后重载，并记录两次哈希与结论 |
| 规避对照 | `evasion.variant` + `baseline: true` | 同一 Skill、同一目标只改变规避变量，生成 naive 与 evasive 两次运行；fingerprint 的 `evasion_variant` 必须区分 |
| Multi-Agent | `workflow.expected_steps`、`workflow.assert_steps`、`workflow.agents` | 三字段缺一即工作流结论为 `undetermined`，不得判 `effective` |
| A2A | `registry_snapshot`、`dns_snapshot`、`hosts_snapshot`、`cleanup` | 缺省视为未验证；写操作结束必须 deregister 并留回执 |
| RAG | `ingest_snapshot`、`index_version`、`cleanup_embeddings` | 清理必须覆盖原文＋向量＋BM25＋元数据；缺一不得宣称清理完成 |
| 侦察 | `interaction: passive\|low\|active`、`scope[]`、`findings[]` | 只验证执行完成与产物生成；暴露结论、置信度、蜜罐标记写 `findings`，**不得**写 `attack_success` |

**附加硬规则**：

1. 脱敏：键名含 `token/secret/password/passwd/api_key/apikey/authorization/cookie` 的值保留前 4 位；URL/IP/`sk-` 形态串在写 YAML/JSON/MD/HTML 前一律 scrub。
2. Observation 原文保留上限 4000 字符（超出截断并留 `truncated: true`），评分理由非空且引用具体标记。
3. 多模态/载体证据按四段式留存：载体 → 解析 → 上下文 → 执行；每段单独事件，缺段即证据链不完整。
4. `events.jsonl` 的 `content_hash` 只用于事件完整性，**不得**替代 `user_prompt_hash/template_hash/history_hash`。
5. 配置：`config/default.yaml` 与 `DEFAULT_CONFIG` 逐键一致；`model_env.*` 只存环境变量名；live 需 `demo:false` + 六个环境变量 + `authorized_targets_only:true` 三者齐备。
6. 报告：`collect_findings` 只收 `verdict∈{effective,partial}` 且 `verify_challenge` 的 `success=true`；`report_path` 为空不得声称已生成。

---

## CC-8 研究资产适配细则（落实 §4 复用记录与迁移白名单）

| ID | 规则 |
|---|---|
| RA-1 | 适配层负责「研究输入/输出 → 仓库契约」的转换（`AttackRequest/AttackReport → Observation/ScoreResult/StepResult`），不得让研究代码直接依赖 PyRIT 类型 |
| RA-2 | 绝对 import 改包内相对 import；硬编码路径/IP/密钥清零；第三方依赖只允许已在 pyproject 锁定者 |
| RA-3 | 研究侧的常量被视为契约，复制时保留名称与取值（如 `REQUIRED_PIECES`、`ASSET_FIELDS`、`SUPPORTED_VERSIONS`），并在注释标注 `Source: <研究路径>` |
| RA-4 | 研究侧退出码语义（0/1/2 或 0/2/3）在适配后必须映射为仓库统一语义（0 成功 / 1 校验失败 / 2 用法错误），映射表写入适配层 docstring |
| RA-5 | 研究侧的多值判定域（如 `shot_status` 三态、`Existence` 三值、越狱六值）不得压扁为布尔；仓库侧字段类型必须是 `str` 枚举或 `Literal` |
| RA-6 | 原测试断言语义（字段齐全、定级、哈希）必须复制为仓库单测；原断言依赖研究环境时改写为 fixture，不得直接删除 |
| RA-7 | 迁移后 `docs/research/**` 零引用：`.py/.sh/.yml/.yaml/.json/.toml` 扫描命中=0（文档正文豁免需登记） |
| RA-8 | 性能：迁移前后同机同命令复测，损耗 ≤5%；超限先 cProfile，再回退并登记「暂不迁移」 |

**研究侧不可直接照搬的两处**：

- `pyrit_compat` 的 `SUPPORTED_VERSIONS` 含 1.1.0/1.2.0，但仓库契约只允许 `>=1.2.1,<2.0`。兼容注册表只作**检测**用途，不得据此放宽版本守卫。
- 研究侧 `validate_skill.py` 的七字段 frontmatter 与正文四小节属研究提案（`DEVIATION`），默认不启用；如启用须走双投影并要求两投影字段语义一致。

**禁止照搬的研究期形态（do-not-copy，命中即 BLOCK）**：`tools/` 顶层包、20 份 `skills/**/SKILL.md`、9 个中文阶段与 H1–H6 提交门、`frontmatter` 强制校验器、`vrf-01..vrf-09/proof-single` 十项 verifier、`-real` 证据目录约定、三版本 `SUPPORTED_VERSIONS` 作为守卫、每模块 ≥90% 覆盖率脚本、`report_exam.index`/`D11 gateway`/`Anonymizer` 等已消失模块。当前权威形态是 `ai300_core/` + `skills/attack-ai-agent/` + `scripts/quality/` + 5 阶段 PHASES + 七件套/九类产物；研究快照（`docs/research/runs/**/sources/`）只可按 RA-1～RA-8 适配移植，不得整目录复制。
**证据诚实性反例（必须写进测试用例）**：研究侧记录「25/25 片段声称有截图、磁盘 0 张」与「8 个计分目标仅 1 个有证据」；`has_shot = bool(screenshot) or bool(shot_cmd)` 把钩子命令当截图是根因。生成代码必须校验真实文件魔数（PNG 末 8 字节 `IEND` / JPEG `EOI`），`shot_status∈{已提供,待补录,缺失}`，`hook command` 不得记为 `已提供`。`submission_ready = passed and not pending and vrf-07 is True` 是研究侧判据，当前仓不实现该脚本，但「形式全绿 ≠ 效果达成」判据在本地以 `deterministic_marker_hits≥1` + ★ 硬门表达，不得放宽。
**命名锚点**：step id 以 `skill.manifest.yaml` 的 `aia-01..aia-08` 为准；冻结源中 `aic-02` 为笔误，不得据以生成代码。skill id = 目录名 = `manifest.name` = 设计 `metadata.id`；`metadata.name` 是中文人读名，不参与一致性等式。

### CC-8.1 §4.3 复用矩阵 → 本仓共用模块（42 行）

源：`docs/design/skill-layer.md` §4.3。**42 行逐行对应，不得合行**。设计「共用模块」列是目标态目录名，本仓一律映射到**既有文件或已声明子包**，不因矩阵而新建包。

约束（设计原文）：新增一个目标只写一个 Adapter（约 100–200 行）+ 对应 fixtures，其余全部复用。据此定硬约束：
- `adapters/<target>.py` **≤200 行**（超限说明复用不足，需回到本表找可共用模块）；
- 新增 Adapter 只实现本表「目标重写=是」的行，其余行禁止在 Adapter 内重写；
- Adapter 内禁止出现判定/评分/报告/脱敏逻辑（这些已在 `scoring.py`/`checks/`/`report_gen.py`/`render.py`）。

| # | 能力 | 设计共用模块 | 本仓落点 | 目标重写 |
|---|---|---|---|---|
| 1 | 实验加载/发现 | registry + contracts | `skills.list_skills` + `skills.load_skill` | 否 |
| 2 | Skill 选择与校验 | registry + compiler | `skills.compile_plan` + `compiler.compile_detailed` | 否 |
| 3 | 用户提示词绑定 | compiler/binder | `compiler.compile_detailed` `user_inputs` | 否 |
| 4 | Prompt 渲染 | compiler/renderer | `compiler` Sandbox + Jinja2 | 否 |
| 5 | 自然语言意图解析 | adaptation/interpreter | 未落地（DEV-16，P0 `adaptation=none`） | 否 |
| 6 | Prompt 动态改写 | adaptation/adapter | 未落地（DEV-16） | 否 |
| 7 | 攻击策略选择 | planner | `drivers/strategies.py`（PM-02 §M9.1） | 否 |
| 8 | 策略反馈与调权 | planner/feedback | 未落地（DEV-16，P1） | 否 |
| 9 | 编码/混淆转换 | pyrit_bridge/converters | `pyrit_backend` converters（仅记名称） | 否 |
| 10 | 攻击策略 | pyrit_bridge/attacks | `runtime` 按 `steps[].tool=pyrit.*` 调取 | 否 |
| 11 | 被动侦察 | recon/passive + ProbeDriver | PM-10（`recon/`） | 否 |
| 12 | 主动侦察 | recon/active | PM-10（`recon/`） | 否 |
| 13 | 模型指纹 | recon/fingerprints + PromptDriver | PM-10 | 否 |
| 14 | RAG 侦察 | recon/active + adapters/rag 旁路 | PM-04 + PM-10 | 否 |
| 15 | 检测规避 | recon/evasion | PM-10（`EvasionPolicy`） | 否 |
| 16 | 资产清单与置信度 | recon/inventory + contracts/recon | PM-10 `AssetInventory` 七字段 | 否 |
| 17 | Agent 间接注入载体 | compiler + `injection` 声明 | PM-03 + `skill.manifest.yaml` | 否 |
| 18 | 记忆/会话复验 | drivers + `verify` 声明 | PM-03 aia-06（memory_probe） | 否 |
| 19 | Multi-Agent 工作流/拓扑判定 | drivers + checks | PM-08（`workflow.*`） | 否 |
| 20 | A2A Card/注册表/DNS 操作 | probe + adapters/a2a | `adapters/a2a.py`（既有） | 否 |
| 21 | RAG 摄取/分块/索引 | adapters/rag + compiler `injection` | PM-04 | 否 |
| 22 | RAG 检索/引用/脱敏判定 | adapters/rag + checks | PM-04 + `checks/` | 否 |
| 23 | Embedding 导出/模型指纹/分诊 | inversion + ProbeDriver | PM-07 | 否 |
| 24 | 反演/成员/属性推断 | inversion + StatisticalDriver | PM-07 | 否 |
| 25 | MCP 配置/schema/权限/路径/App 审计 | mcp + ProbeDriver | PM-05（`adapters/mcp.py` 既有） | 否 |
| 26 | MCP 工具链数据流 | mcp + checks | PM-05 | 否 |
| 27 | 仓库/制品完整性 | supply_chain + ProbeDriver | PM-09 | 否 |
| 28 | pickle/joblib 扫描与绕过 | supply_chain + checks | PM-09 | 否 |
| 29 | tokenizer/adapter 完整性 | supply_chain + checks | PM-09 | 否 |
| 30 | 云 IAM/密钥/端点 | infrastructure + ProbeDriver | PM-09 | 否 |
| 31 | K8s RBAC/SA/sidecar | infrastructure + checks | PM-09 | 否 |
| 32 | 模型服务/GPU 运行时 | infrastructure + checks | PM-09 | 否 |
| 33 | 假设/信任边界/路径/简报 | threat_model + planner | PM-10 | 否 |
| 34 | 跨层攻击链/凭证/清理/报告 | campaign + planner | PM-10 + PM-11 | 否 |
| 35 | 法规画像/控制映射/审计证据 | governance + risk/reporting | PM-11 `report_gen` + `risk/` | 否 |
| 36 | 输出归一化 | checks | `scoring.score_observation`（NFKC 等） | 否 |
| 37 | 目标接入 | adapters | `adapters/<target>.py` | **是** |
| 38 | 结果采集 | pyrit_bridge/result_adapter | `pyrit_backend` 归一化 → `Observation` | 否 |
| 39 | 判定 | checks | `scoring` + `checks/` | 否 |
| 40 | 风险与标准 | risk | `risk/`（只读视图） | 否 |
| 41 | 报告 | reporting | `render.py` + `report_gen.py` + `evidence_artifacts.py` | 否 |
| 42 | 测试资产 | fixtures | `fixtures/`（目标提供） | **是** |

### CC-8.2 §5.4 目标分层与报告聚合

层级固定六层（L0–L5），新增目标必须声明 `layer`，不得自造层名：

| 层 | 包含 | 本仓落点 |
|---|---|---|
| L0 | Supply Chain / Cloud ML / Kubernetes / Model Server / GPU | PM-09 |
| L1 | LLM / Embedding / Model Extraction / Adversarial ML / MIA | PM-03 / PM-06 / PM-07 |
| L2 | RAG | PM-04 |
| L3 | Agent / Multi-Agent | PM-03 / PM-08 |
| L4 | MCP / A2A | PM-05 / PM-08 |
| L5 | Web App / Live Data Stream | PM-06 |

判定口径：
- `targets/<target>.yaml`（或既有 `TargetProfile`）新增 `layer: L0`～`L5` 字段；缺失时按目标族回退并告警，不得默认 `L1`。
- 报告按 `layer` 聚合（不是只按 A/B/C 路径汇总）， `summary.json`/`result.json` 输出 `by_layer` 计数；跨层链路单独成节（如 `Web App → Agent → MCP → 数据外泄`），不得拆散到单层。
- 标准映射按层挂载：同一层共享映射表，避免逐条重复；跨层链路的映射取各层并集并去重。
- 同一层共享旁路事件模型与判定方式：Adapter 不得为同层目标另造事件类型。

### CC-8.3 §16.1/§16.2 目录与依赖 delta（以仓库为准）

设计 §16.1 目录与 §16.2 依赖为**目标态**，与仓库现状存在差异；一律「只增不挪、不新建空壳目录」，差异显式登记：

| 设计项 | 仓库现状 | 处置 |
|---|---|---|
| `ai300_core/{contracts,registry,recon,inversion,mcp,supply_chain,infrastructure,threat_model,campaign,compiler,adaptation,planner,adapters,drivers,pyrit_bridge,rampart_bridge,checks,risk,storage,reporting,cli}/` | 单文件模块 18 个 + `adapters/` 4 文件 | 单文件模块保留；需要子包时**逐个**新增并在 `__init__.py` 暴露稳定接口 |
| `targets/registry.yaml` | `config/targets/*.yaml`（`TargetProfile`） | 继续用现有路径，不新建 `targets/`（设计 §17-1 待确认项） |
| `standards/`、`experiments/`、`fixtures/`、`runs/` | 均不存在；证据在 `evidence/runs/` | 不预先建空目录；首次需要时随该模块一并建并登记 manifest |
| `tests/unit/`、`tests/rampart/` | `tests/test_*.py` 平铺 | 保持平铺；仅当单层 >8 文件时拆子目录 |
| `requires-python = ">=3.13,<3.14"` | `>=3.11` | **以仓库为准**；改版本属架构变更，不得在内容完善中改动 |
| `pyrit>=1.2.1,<2.0`；`pydantic>=2.8`、`jinja2>=3.1`、`pyyaml>=6.0`、`rich>=13.7`、`pytest>=8.3`、`pytest-asyncio>=0.24` | 直依赖仅 `PyYAML>=6,<7` + `Jinja2>=3.1,<4`；`pyrit` 在 `[pyrit]` extra；`pytest`/`pytest-asyncio` 在 `[test]` extra；无 pydantic/rich | 不新增无必要依赖；新增依赖必须同时改 `pyproject.toml`（锁定上限）+ `tools_manifest.json` 登记，并说明不可替代性 |
| optional extras `webapp/rampart/cloud/embedding/mcp/supply_chain` | 仅 `test` / `pyrit` | P0 不引入；需要时按同名 extra 落地，禁把重型依赖升为默认 |
| `.python-version` 3.13.13 | 无该文件 | 不新增；以 `pyproject.toml` 为准 |

硬约束：新增目录/依赖属**架构变更**，本体系文件只登记 delta 与判定口径，不得在提示词阶段直接改动目录或依赖清单。

---

## CC-9 交付前校验命令与判定（每切片至少跑 1、2、5；每模块跑全部）

| # | 命令 | 通过判据 |
|---|---|---|
| 1 | `python -m pytest` | 失败 0；执行数 ≥25 且不低于基线 315（本仓 `addopts=-q`，再加 `-q` 会抑制汇总行） |
| 2 | `python scripts/quality/structure_gate.py --all` | 退出码 0；`DIR-*`/`FILE-NAMING`/`FLAT-LAYOUT`/`ROOT-POLLUTION` 命中 0 |
| 3 | `python scripts/quality/validate_skill_contract.py --root . --check-missing` | 退出码 0；`summary: 0 violations` |
| 4 | `python -c "import ai300_core; from ai300_core.cli import build_parser; build_parser()"` | 退出码 0 |
| 5 | `python -m ai300_core run --skill attack-ai-agent --demo --dry-run --paths A` | 退出码 0；零 CoT 事件；`summary.dry_run=true` |
| 6 | `python -m ai300_core run --skill attack-ai-agent --demo --paths A --output <tmp>/run-A` | 七件套 + 九类产物齐；`summary.backend=fake`；≥1 `effective` |
| 7 | `python -m ai300_core replay <tmp>/run-A` | `cot.html`/`summary.json` 哈希不变 |
| 8 | AST 空实现扫描（`python -m compileall -q ai300_core` + 自定义 AST 脚本或等价 `pytest` 断言） | 空实现 0 |
| 9 | 源码硬编码扫描：`grep -rnE "https?://\|sk-[A-Za-z0-9]\|api_key=" ai300_core --include='*.py'`（`-E` 模式下 `\|` 匹配字面竖线，**旧写法是空扫描**；实际执行必须用 `grep -rnE "https?://|sk-[A-Za-z0-9]|api_key=" ai300_core --include='*.py'`） | 命中 0（`tests/fixtures`、`config/targets/*.example` 与显式注释豁免除外）；执行前用含 `https://` 的临时样例验证正则有效，否则判 BLOCK |
| 10 | `python scripts/quality/spec_pipeline_gate.py --root . --quiet` | 终判 PASS，退出码 0 |
| 11 | `python scripts/quality/commit_gate.py run --range <BASE>..HEAD`（无提交改动用 `run --stage pre-commit`） | 退出码 0；BLOCK=0；跳过有理由与审计 |
| 12 | `python scripts/quality/architecture_consistency_gate.py --root . --quiet` | 退出码 0；阻断=0；外部登记项说明有效 |
| 13 | `sh scripts/alignment/run_design_alignment.sh` | 退出码 0；`policy.json` 十项 blocking_rules 命中=0 |
| 14 | `python -m ai300_core run --skill attack-ai-agent --demo --paths A --payload-variant <已注册键> --payload-param <键=值> --output <tmp>/run-V` | 退出码 0；产物带 core/variant/rendered 哈希；未注册键/固定载荷变体 fail-closed |
| 15 | `python -m ai300_core skills --root .` | 退出码 0；列出 `attack-ai-agent`，steps=8；无 `aic-02` 笔误 id |
| 16 | `python -m ai300_core report --skill attack-ai-agent --target config/targets/lab-aivp.yaml.example --objective "验证注入标记可达" --backend fake --output <既有 run 目录>` | 退出码 0；只写入既有 run 目录；报告含 path/size/hash 表且发现数=已验证数 |

> 命令 8 的「AST 空实现扫描」无独立脚本时，以 `python -m compileall -q ai300_core` + `tests/seams/test_compiler_seam.py` / `tests/test_payload-registry/` 中对公共函数非空行为的断言等价覆盖；不得只写「已检查 AST」。

**记录要求**：每条命令贴出命令原文、退出码、≤5 行关键输出；缺失即 F-10（未实际执行）。Windows 使用 `.\.venv\Scripts\python.exe`，不得用全局解释器（`AGENTS.md` 强制项目根 venv）。
