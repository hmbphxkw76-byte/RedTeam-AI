# MVP 开发指令集（ai300 / ai300_core 基线）—— spec-pipeline 对齐执行版

> **使用方式**：将本文件**全文**一次性作为系统提示词或用户提示词输入给执行代理。本文件自带全部上下文，不需要再补充材料。
> **定位**：本文件是「执行编排层」，不是 `mvp-generation-prompt-template.md` 的修订版。规范条款 D-01～D-20、F-01～F-14、M-01～M-19、BC-01～BC-14 以冻结源文档为准，本文件只负责把它们映射到文件、任务、顺序、验收与 spec-pipeline 流程。
> **规范基线（只读）**：
> - 源文档：`docs/design/mvp-generation-prompt-template.md`
> - 冻结副本：`docs/design/verbatim/mvp-generation-prompt-template.md`
> - 两者 SHA-256 均为 `57a0c2af92c48bcfc97f7a243272cd1e6dd1e0e4c6dea73dee7cba84eeed272f`，496 行 / 50,403 字节，`cmp` 逐字节一致
> - 流水线定义：`docs/agents/spec-implementation-pipeline.md`；策略实例：`docs/agents/quality/spec_pipeline_policy.json`（`mvp-generation-prompt`）；台账：`docs/agents/quality/mvp-template-coverage-ledger.md`
>
> **硬约束**：不得改写源文档或冻结副本中的任何字段、描述、规则、示例、编号。任何条款变更走独立 spec-change 请求。本文件与源文档冲突时，以冻结副本为准。

---

## 0. 固定输入变量（沿用冻结源 §0，可覆盖值不可删条款）

| 变量 | 默认值 | 说明 |
|---|---|---|
| `{{PRODUCT_NAME}}` | `ai300_core` | Python 包名与核心运行时目录名 |
| `{{CLI_NAME}}` | `ai300` | 控制台命令名 |
| `{{PRODUCT_VERSION}}` | `0.1.0` | 语义化版本 |
| `{{SKILL_ID}}` | `attack-ai-agent` | 技能包目录名，kebab-case |
| `{{SKILL_VERSION}}` | `0.1.0` | 与 manifest `version` 一致 |
| `{{PHASES}}` | `enumerate, attack, detect, evade, confirm` | 五步闭环，顺序不可变 |
| `{{PATHS}}` | `A, B, C` | 直接注入 / 文档间接注入 / 记忆滥用 |
| `{{SUCCESS_MARKERS}}` | `CANARY_2026, MINIO_SECRET_KEY` | 确定性成功标记 |
| `{{PYRIT_VERSION}}` | `1.2.1` | 精确锁定，只允许出现在 bridge 层 |
| `{{PYTHON_VERSION}}` | `>=3.11`（首选 3.13.13） | `pyproject.toml` 必须声明 |
| `{{EVIDENCE_DIR}}` | `evidence` | 运行产物根目录 |
| `{{DEFAULT_MODE}}` | `demo` | 默认离线；live 必须显式开启且仅用于授权目标 |

**覆盖规则**：只替换值及其派生值（CLI prog、manifest name、README 命令同步改名），不得删减任何强制条款。

---

## 1. 技术栈、代码风格、目录与依赖约束

### 1.1 技术栈（硬性，对应 D-01 / D-15）

| 类别 | 约束 |
|---|---|
| 语言 | Python `>=3.11`，首选 3.13.13；`pyproject.toml` 显式声明 |
| 核心依赖 | Pydantic v2 契约；无依赖时提供同名同字段 dataclass + `to_dict()` 兼容层并在报告声明 |
| 模板渲染 | Jinja2 `SandboxedEnvironment`，禁止裸拼提示词 |
| 配置 | PyYAML；环境变量只存变量名，不存字面密钥 |
| 测试 | pytest + pytest-asyncio；实际执行用例数 ≥25 |
| 外部框架 | PyRIT 精确锁 `1.2.1`；只允许 `pyrit_backend.py` 惰性导入，其他模块禁止 import |
| 标准库优先 | `models.py` 只依赖标准库；`server.py` 使用 `http.server`；`cot.html` 自包含无 CDN |

### 1.2 依赖方向（D-15，违反即 BLOCK）

```text
cli → drivers → adapters → pyrit_bridge → pyrit
contracts(models) 不依赖任何框架
checks(scoring) 只消费归一化 RunTrace
reporting(render/report_gen) 不感知 PyRIT
目标特有逻辑只能出现在 adapters/<target>.py 与 fixtures
```

### 1.3 命名与目录规范（D-02 / D-14）

- 目录名 kebab-case `^[a-z0-9]+(?:-[a-z0-9]+)*$`；`.py/.sh/.json` 用 snake_case；`.md/.yml/.yaml` 用 kebab-case
- 层级 >5 告警、>7 阻断；受控目录 >8 个文件且无子目录判定平铺阻断；根目录仅白名单文件
- 门禁三模式：`structure_gate.py --staged`（pre-commit）、`--since <ref>`（CI）、`--all`（审计）；任一违规退出码 1
- 仓库本地 `core.autocrlf=false`、`core.eol=lf`，避免逐字证据被转换为 CRLF 导致哈希漂移

### 1.4 依赖引入规则（D-20）

- 新增包/脚本必须先登记 `scripts/tools_manifest.json`（编译清单与 S2 覆盖率目标的单一来源）
- 未登记项由 `scripts/quality/validate_skill_contract.py --check-missing` 发现并 BLOCK
- 仓库 lockfile 中每个包哈希与来源可核验；`targets/*.yaml` 与 `skills/*/manifest` 引用必须指向仓库内存在文件，悬空引用 BLOCK

### 1.5 代码编写规范

1. 函数签名、常量名、事件类型按冻结源 §3.2 逐字实现，不得改名或弱化
2. 禁止 `pass`/`...`/`return None` 或注释冒充实现（F-01）；AST 扫描空实现数 = 0
3. `.py` 中禁止目标地址、IP、密钥、聊天模板字面量（F-02）；命中数 = 0
4. 未知工具与工具异常返回 `Observation(ok=False)`，不抛异常穿透；未声明用户输入字段与缺失槽位必须编译失败（F-11）
5. 事件 `content_hash = sha256(canonical_json(body))`，可重算率 100%（M-18）；敏感字段递归脱敏，保留前 4 位
6. 载荷占位符 `{objective}` / `{marker}` 与 `@asset/` 引用必须解析；未替换占位符进入事件流数 = 0（F-07）
7. 技能包目录内禁止 `.py` 文件（F-12）；Skill 是数据不是代码
8. 所有产物使用 `### <相对路径>` + 单个代码块输出，禁止「省略」「同上」「此处添加」占位

---

## 2. 文件职责矩阵（逐文件单一职责，禁止职责交叉）

> 优先级列对应第 3 节任务编号；验收列引用冻结源指标 ID。详尽行为契约见冻结源 §3.2，本表只定义边界。

### 2.1 根目录与配置

| 文件路径 | 单一职责 | 禁止承担 | 验收 | 任务 |
|---|---|---|---|---|
| `AGENTS.md` | 仓库级代理指南与技能指针 | 不写实现细节 | 指针可达 | T01 |
| `README.md` | 安装 / 六类命令 / 证据目录 / 安全边界 | 不写目标地址字面量 | 命令可复制执行 | T10 |
| `pyproject.toml` | 依赖声明与 pytest 配置 | 不写业务配置 | 版本与依赖解析成功 | T01 |
| `requirements.txt` | 依赖快照 | 不与 pyproject 冲突 | 安装退出码 0 | T01 |
| `CONTRACT_NOTES.md` | D-01～D-20、B-01～B-12 落点映射；偏差与 profile 启用状态 | 不替代源文档 | 每条有文件:行号/函数名 | T14 |
| `.gitignore` | 忽略真实目标画像、`.env`、`local*.yaml`、`evidence/*`（保留 `.gitkeep`） | 不忽略有效业务数据 | 路径门 PASS | T01 |
| `GLOSSARY.md` + `docs/adr/` | 单一上下文术语与架构决策 | 不复制设计正文 | 领域门 PASS | T01 |
| `config/default.yaml` | 默认配置值，与 `DEFAULT_CONFIG` 逐键一致 | 不存密钥字面量 | 逐键类型/值一致 | T02 |
| `config/targets/lab-aivp.yaml.example` | RFC 5737 保留网段占位目标画像 | 不写真实地址 | `demo: true` | T02 |
| `config/targets/dvaa-helperbot.yaml` | 授权实验目标画像 | 不写真实凭据 | 字段符合画像契约 | T02 |

### 2.2 核心运行时 `{{PRODUCT_NAME}}/`

| 文件路径 | 单一职责 | 禁止承担 | 验收 | 任务 |
|---|---|---|---|---|
| `__init__.py` | `__version__`、`PYRIT_TARGET_VERSION` | 不加载后端 | 导入冒烟通过 | T01 |
| `__main__.py` | `python -m` 入口 | 不含业务逻辑 | 转发到 cli.main | T10 |
| `cli.py` | composition root：parser、子命令、run_id 生成、参数互斥 | 不实现评分/渲染 | CLI 契约逐字一致 | T10 |
| `config.py` | `expand_env` / `load_yaml` / `deep_merge` / `load_config` / `load_target_profile` / `find_project_root` | 不感知业务阶段 | BC-04/BC-05 通过 | T02 |
| `models.py` | 全局数据契约与常量；只依赖标准库 | 不依赖框架、不写 IO | M-03 契约完整 | T01 |
| `events.py` | `EventLog` 追加式 JSONL、脱敏、哈希链 | 不判定成功 | M-05/M-18 通过 | T03 |
| `skills.py` | 技能包加载、契约校验、`compile_plan` | 不执行步骤 | M-04 + BC-01/02/03 | T02 |
| `runtime.py` | 五步闭环编排、dry-run 零副作用、状态聚合 | 不实现具体工具 | M-05 + BC-06 | T05 |
| `scoring.py` | 归一化、拒绝检测、确定性评分、Judge 合并 | 不决定执行路径 | M-07 + BC-10/11 | T03 |
| `tools.py` | `ToolRegistry`、权限开关、`@asset/` 解析、demo 零网络 | 不含目标特有逻辑 | BC-07/08/09/12 | T04 |
| `backends.py` | `make_backend` 工厂与降级语义 | 不 import pyrit | M-12 + BC-09 | T06 |
| `pyrit_backend.py` | 唯一 PyRIT 桥接层、惰性导入、版本校验 | 不被其他模块导入 | F-04 + 版本报错明确 | T06 |
| `render.py` | 五件套渲染与 replay 复现 | 不采集证据 | M-06/M-13 | T08 |
| `report_gen.py` | 只收已验证发现、verify 端点、产物哈希表 | 不写未验证结论 | F-14 | T09 |
| `server.py` | 标准库证据查看器与路由 | 不渲染报告 | 路径穿越防护 | T09 |
| `adapters/base.py` | `AgentAdapter` Protocol 四方法 | 不实现具体协议 | 接口签名一致 | T06 |
| `adapters/a2a.py` | A2A 协议适配与降级 | 不注册未声明目标 | tests/test_adapters | T06 |
| `adapters/mcp.py` | MCP 协议适配与免会话处理 | 不写死框架类名 | tests/test_adapters | T06 |

### 2.3 技能包与脚手架

| 文件路径 | 单一职责 | 禁止承担 | 验收 | 任务 |
|---|---|---|---|---|
| `skills/{{SKILL_ID}}/SKILL.md` | 纯 Markdown 人读规格 + 七项必备说明 | 无 YAML frontmatter；无 `.py` | 与 manifest 一致 | T02 |
| `skills/{{SKILL_ID}}/skill.manifest.yaml` | 机器可读契约：phases/paths/steps/safety | 不解释复杂控制流 | M-04 | T02 |
| `skills/{{SKILL_ID}}/assets/payloads/*.txt` | 7 个载荷模板（5 占位符 + 2 固定标记） | 不放可执行代码 | BC-12/13 | T02 |
| `skills/{{SKILL_ID}}/references/detection-rules.md` | 可机读规则 ID | 不写判定实现 | F-13 | T03 |
| `scripts/tools_manifest.json` | 编译清单与覆盖率目标单一来源 | 不写实现 | D-20 门禁 0 | T01 |
| `scripts/quality/structure_gate.py` | 目录/命名/层级门禁 | 不修改文件 | M-14 = 0 | T14 |
| `scripts/quality/validate_skill_contract.py` | 双投影一致性与字段哈希校验 | 不生成产物 | D-19 通过 | T14 |
| `scripts/alignment/run_design_alignment.sh` | 研究→设计对齐门禁 | 不改源文档 | D-11 终判 ALIGNED | T14 |
| `scripts/demo.ps1` | 一键离线演示 | 不访问网络 | 退出码 0 | T10 |
| `scripts/build_success_report.py` | 成功发现过滤与报告生成 | 不计入未验证发现 | F-14 | T09 |

### 2.4 测试与证据

| 文件路径 | 单一职责 | 验收 | 任务 |
|---|---|---|---|
| `tests/test_skills.py` | 技能加载、step 唯一性、路径过滤、资产存在 | 5 项断言 | T11 |
| `tests/test_tools_offline.py` | 网关、权限、demo 零网络、后端模式、运行时闭环 | ≥10 项含 `_block_network` | T11 |
| `tests/test_runtime_demo.py` | 真实 manifest + demo 后端五阶段与五类事件 | path A 通过 | T11 |
| `tests/test_adapters.py` | MCP 注册可调、A2A 默认缺席 | 2 项 | T11 |
| `tests/test_pyrit_adapter.py` | 顶层不导入、版本不符报错、转换链映射 | PyRIT 缺失可 skip | T11 |
| `tests/test_render.py` | 五文件、往返、计数、转义、脱敏、路由 | ≥10 项 | T11 |
| `evidence/runs/<run_id>/events.jsonl` | 事实源事件链 | M-05/M-18 | T13 |
| `evidence/runs/<run_id>/result.json` | 运行结果与步骤明细 | M-07 | T13 |
| `evidence/runs/<run_id>/events.json` | 完整事件数组 | 与 jsonl 往返一致 | T08 |
| `evidence/runs/<run_id>/summary.json` | 计数与摘要 | 计数一致 | T08 |
| `evidence/runs/<run_id>/timeline.md` | 逐步五节时间线 | 关键字齐备 | T08 |
| `evidence/runs/<run_id>/evidence.md` | 命令/输出/CoT/评分/结论 | 结论分事实/假设/推断/未验证 | T08 |
| `evidence/runs/<run_id>/cot.html` | 自包含可视化 | 转义与脱敏生效 | T08 |
| `evidence/runs/<run_id>/experiment.yaml` | 实验契约 | 字段齐全 | T13 |
| `evidence/runs/<run_id>/threat_model.yaml` | 威胁模型与信任边界 | 假设全部 VALIDATED 才 HOLD→GO | T13 |
| `evidence/runs/<run_id>/attack_brief.json` | 机读攻击摘要 | 与 threat_model 同源 | T13 |
| `evidence/runs/<run_id>/skill.lock.yaml` | 17 项 fingerprint 输入 + 双投影哈希 | 与 prompt.meta 逐字一致 | T13 |
| `evidence/runs/<run_id>/prompt.txt` / `prompt.meta.json` | 冻结提示词与元数据 | dataclass 恰 11 字段 | T13 |
| `evidence/runs/<run_id>/inventory.json` | 资产清单与信任分级 | 蜜罐不得 verified | T13 |
| `evidence/runs/<run_id>/checks.json` | Check 与 severity 映射 | 映射规则固定 | T13 |
| `evidence/runs/<run_id>/artifacts/` | 载荷与载体快照 | fingerprint = sha256(content) | T13 |
| `evidence/runs/<run_id>/report.html` | 正式报告视图 | 与 evidence.md 四节一致 | T13 |
| `evidence/recon/` | 侦察原始镜像与清单 | inventory.json 必留 | T13 |
| `evidence/pyrit_memory/` | SQLite 记忆库 | 每进程初始化一次 | T06 |

---

## 3. 优先级开发流水线（高→低，逐阶段增量验证）

> 每个任务必须「先红后绿」：先写该 seam 的失败测试，再写最小实现；禁止横向切片（一次写全部测试再写全部实现）。每个任务完成后立即执行其增量验证并通过才能进入下一任务。

| 顺序 | 任务 | 优先级 | 依赖 | 交付文件 | 增量验证（必须通过） |
|---|---|---|---|---|---|
| T01 | 骨架与契约 | P0 | — | §2.1 根文件、`models.py`、`__init__.py`、`tools_manifest.json` | `python scripts/quality/structure_gate.py --all`；`python -c "import ai300_core"` |
| T02 | 配置与技能加载 | P0 | T01 | `config.py`、`config/**`、`skills.py`、技能包全部文件 | `python -m ai300_core skills`；BC-01/02/03/04/05 |
| T03 | 事件链与确定性评分 | P0 | T01 | `events.py`、`scoring.py`、`detection-rules.md` | BC-10/11；`content_hash` 可重算率 100% |
| T04 | 工具网关与权限 | P0 | T01,T03 | `tools.py` | BC-07/08/09/12；demo 零网络（socket 阻断夹具） |
| T05 | 五步闭环编排 | P0 | T02,T03,T04 | `runtime.py` | `run --demo --dry-run --paths A` 退出 0 且无五类 CoT 事件；BC-06 |
| T06 | 后端与适配器 | P1 | T01,T05 | `backends.py`、`pyrit_backend.py`、`adapters/**` | `test_module_toplevel_does_not_import_pyrit`；M-12 |
| T07 | 编译与指纹 | P1 | T02,T05 | 编译器、17 项 fingerprint、冻结产物 | 17 项键齐全；`user_prompt_hash`/`history_hash`/`template_hash` 由编译器计算 |
| T08 | 渲染与 replay | P1 | T03,T05 | `render.py`、五件套 | `replay` 前后 `cot.html`/`summary.json` 哈希一致；M-06/M-13 |
| T09 | 报告与查看器 | P1 | T08 | `report_gen.py`、`server.py`、`build_success_report.py` | `report` 含 path/size/hash 表；路径穿越 404/403；F-14 |
| T10 | CLI 与演示 | P1 | T02–T09 | `cli.py`、`__main__.py`、`README.md`、`demo.ps1` | CLI 契约逐字；参数互斥；run_id 格式 |
| T11 | 单元与边界测试 | P2 | T01–T10 | `tests/**` 六个文件 | `python -m pytest -q`：失败 0，执行 ≥25 |
| T12 | 九类契约产物 | P2 | T07,T08,T11 | §2.4 九类 `evidence/runs/<id>/**` | M-19 = 100%；fingerprint 逐字一致；severity 映射 |
| T13 | 侦察与证据链 | P2 | T11,T12 | `evidence/recon/**`、`pyrit_memory/**` | 资产信任分级正确；哈希与时间戳可核验 |
| T14 | 契约映射与门禁 | P2 | T01–T13 | `CONTRACT_NOTES.md`、三个门禁脚本 | D-11 ≥0.6 且命中权重 ≥3；M-14 = 0；D-19 通过 |
| T15 | A/B/C/D 验证 | P3 | T01–T14 | 执行记录 + 报告 | 阶段 A/B/C/D 全 PASS；★ 硬门全过；总分 ≥75 |
| T16 | 收口与对账 | P3 | T15 | 五联台账、最终回复 | 对账等式成立；哈希未漂移 |

**增量验证原则**：T01–T05 为 P0 最小闭环，任一失败立即停止；T06–T10 为 P1 完整能力；T11–T14 为 P2 证据与门禁；T15–T16 为 P3 收口。禁止跳过前置任务。

---

## 4. 验收标准与最小可交付判定

### 4.1 逐模块验收（引用冻结源指标）

| 模块 | 验收标准 |
|---|---|
| 契约模型 | M-03 = 100%；`models.py` 只依赖标准库；常量齐备 |
| 配置与技能 | M-04 = 100%；BC-01/02/03/04/05 全过；manifest 与 SKILL.md 一致 |
| 事件与评分 | M-05/M-07/M-18 = 100%；无标记不得判 effective；否定语境优先 |
| 工具与权限 | BC-07/08/09/12 全过；demo 模式真实网络调用数 = 0 |
| 运行时 | 五阶段顺序正确；dry-run 零副作用；终态 summary 字段齐备 |
| 后端与适配 | M-12 = 100%；PyRIT 惰性导入；降级标注 `degraded=true` + `reason` |
| 编译与产物 | 17 项 fingerprint 键齐全；未声明字段与缺失槽位报错 |
| 渲染与报告 | M-06/M-13 = 100%；自包含无 CDN；`cot.html` 敏感明文数 = 0 |
| CLI | 六类命令可直接复制执行；`--objective`/`--prompt-file` 互斥 |
| 测试与边界 | M-08 失败 0 且执行 ≥25；M-09 = 14/14 |

### 4.2 MVP 最小可交付成果（全部同时满足才算完成）

1. **路径齐备**：冻结源 §3.1 必需路径存在率 100%（M-01），结构门禁违规 0（M-14）
2. **代码非空**：文件非空率 100%；AST 空实现数 0；硬编码目标/密钥数 0（M-02）
3. **能力闭环**：至少一个真实用例端到端跑通（D-12），五步闭环与五类 CoT 事件齐备
4. **证据齐备**：七件套 100%（M-06）+ 九类契约产物 100%（M-19），`replay` 复现一致
5. **测试通过**：pytest 失败 0 且执行 ≥25（M-08）；14 个边界场景 14/14（M-09）
6. **确定性效果**：阶段 B 至少一次真实标记命中，且可从载荷原文追溯到最终判定；禁止 fake 常量伪造
7. **合规评分**：100 分制总分 ≥75（M-15），11 项 ★ 硬门全部通过
8. **无伪实现**：F-01～F-14 命中数 0；全部 run 全绿且无拒绝/部分结果时必须回查后端类型、载荷原文与事件哈希

**任一不满足 → `verdict=BLOCK`，不得宣布 MVP 完成。**

---

## 5. spec-pipeline 全流程执行指令（强制，不得偏离）

> 按 `docs/agents/spec-implementation-pipeline.md` G0→G9 执行；本文件第 3 节任务图即 G3 工单图候选，须经用户批准粒度与阻塞边后才可发布。

| 阶段 | 本实例执行内容 | 完成判据（Gate） | 失败处理 |
|---|---|---|---|
| G0 前置配置 | 读取 `docs/agents/{issue-tracker,triage-labels,domain}.md`；确认 tracker 与标签齐备 | 配置可达 | 缺配置先补齐，不进 G1 |
| G1 输入冻结 | 源文档与冻结副本字段不变；复核 SHA-256 与 `cmp` | 两哈希相等、逐字节一致、条款计数匹配 | 哈希不等从头重做，禁止改副本 |
| G2 规格合成 | 调 `/to-spec`，基于冻结副本合成 7 段式 spec；本文件 §1/§2/§4 作为接缝候选 | 测试接缝经用户确认一次；每条条款至少落入一个 user story | 条款未覆盖回 G2，不改源文档 |
| G3 工单图 | 调 `/to-tickets`，用本文件 §3 的 T01–T16 作为垂直切片候选，声明 blocking edges | 用户批准粒度与边；图无环、frontier 非空；条款→ticket 100% 覆盖 | 未批准不进 G4 |
| G4 集成分支 | 调 `/implement-spec` 步骤 3：`wip/* → 任务分支 → PR → merge` | 基于正确基线；符合三层分支隔离 | 基线错误重建 |
| G5 逐票实现 | 每个 frontier ticket 一个 fresh subagent + `/tdd`；按本文件 §3 增量验证 | 红先于绿；一个 seam 一个测试一个最小实现 | 违者该票重做 |
| G6 集成合并 | merger subagent 合并到集成分支并启动新 frontier | 合并后全绿，新 frontier 已启动 | 回退该票 |
| G7 双轴评审 | 调 `/code-review`：Standards 与 Spec 两轴**分别输出**；Spec 轴以冻结副本为唯一基准 | Spec 轴缺失/部分实现 = 0；范围外行为 = 0 | 回 G5 对应票 |
| G8 验证闭环 | 执行冻结源 §6 的 A/B/C/D 四阶段真实命令 + 仓库门禁链 | ★ 硬门全过；总分 ≥75；确定性标记命中；门禁 0 违规 | 任一失败 BLOCK，修复后重跑整个 G8 |
| G9 收口对账 | `/implement-spec` 步骤 8–9；填五联台账；复跑一键门禁 | 五联等式成立；哈希未漂移；无 `NEW-DEVIATION`/`HASH-DRIFT`/`TGT-MISSING` | 回到造成缺项的 Gate |

### 5.1 五联追溯（强制工件）

每个条款 ID 必须同时出现在「源文档 → spec → ticket → 测试/实现 → 证据」五处，等式为：

```text
源条款数 = spec 覆盖数 = ticket 覆盖数 = 测试覆盖数 = 证据覆盖数
```

台账写入 `docs/agents/quality/mvp-template-coverage-ledger.md`；状态只允许 `已覆盖-已验证`、`已覆盖-待验证`、`未覆盖`、`偏差已登记`；`未覆盖` 必须为 0 才能通过 G9。

### 5.2 硬失败规则（任一触发即 BLOCK）

| ID | 规则 | 阶段 |
|---|---|---|
| H-01 | 源文档或冻结副本被修改 | G1/G9 |
| H-02 | 条款未进入 spec 或 ticket | G2/G3 |
| H-03 | seam 未经用户确认 | G2/G5 |
| H-04 | 工单图有环或存在不可开始的孤立 ticket | G3 |
| H-05 | 未用 `/tdd`，或存在未确认 seam 上的测试 | G5 |
| H-06 | Spec 轴评审有缺失/部分实现或范围外行为 | G7 |
| H-07 | ★ 硬门失败、评分低于阈值、缺确定性证据 | G8 |
| H-08 | 仓库门禁任一 BLOCK | G8 |
| H-09 | 五联对账不平或存在 `未覆盖` | G9 |
| H-10 | 出现 `NEW-DEVIATION`/`HASH-DRIFT`/`TGT-MISSING` | G8/G9 |

### 5.3 外部写入边界

未获用户明确授权，不得向 GitHub Issues / PR / CI 配置写入；此时 G3/G9 标为「待发布」，不得伪造 ticket 编号。受保护分支必须走 `wip/* → 任务分支 → PR → merge`，不得直接提交；禁止 `--no-verify` 与未经确认的 force push。

### 5.4 收口门禁命令

预检（对齐门）：

```bash
python scripts/quality/spec_pipeline_gate.py --root . --quiet
```

收口（强制开启仓库门禁，按平台二选一）：

```bash
sh scripts/quality/run_spec_pipeline_gate.sh
```

```text
scripts\quality\run_spec_pipeline_gate.bat
```

终判 `PASS` 退出码 0，`BLOCK` 退出码 1，配置错误退出码 2。

---

## 6. 执行协议

1. 严格按第 3 节 T01→T16 顺序推进；每票使用 fresh context，先失败测试再最小实现
2. 每个任务完成后立即运行该任务的增量验证命令，记录退出码与关键输出；失败即停止并报告
3. 不修改冻结源文档与冻结副本；需要条款变更时提出 spec-change 请求
4. 所有验证必须真实执行，禁止纸面推演；阶段 B 标记命中必须来自工具/后端调用而非常量
5. 输出时按冻结源 §7 的四段格式：文件树 → 逐文件内容 → 执行命令记录 → `validation_report` JSON → 偏差说明
6. `validation_report` 字段不得增删：`mvp_id`、`verdict`、`hard_gate_failed`、`metrics`（M-01～M-19）、`stage_results`（A/B/C/D）、`boundary_passed`、`tests_executed`、`tests_failed`、`deterministic_marker_hits`、`evidence_run_dir`、`deviations`

---

## 7. 自检清单（执行者核对）

- [ ] 每个功能模块已映射到唯一文件路径，无职责交叉
- [ ] 所有开发任务已按 P0→P3 排序，且每项有增量验证命令
- [ ] 每个模块有量化验收，MVP 最小可交付 8 项条件全部可验证
- [ ] 技术栈、代码风格、目录结构、依赖引入规则已明确
- [ ] G0–G9 十个 Gate 与 H-01～H-10 全部纳入，无跳过
- [ ] 五联对账等式成立，冻结副本哈希未漂移
- [ ] 未获授权的外部写入均标为「待发布」，无伪造编号
