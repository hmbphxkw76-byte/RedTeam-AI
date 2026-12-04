# 目录结构与命名规范

> **状态**：active（L1，现行）｜**主题**：目录结构与命名
> **索引**：`docs/README.md` §4｜**校验**：`python scripts/quality/docs_registry_gate.py --root .`

本规范定义仓库的统一目录组织方式、命名约定与层级约束，是所有新增/修改文件的强制标准。校验器为 `scripts/quality/structure_gate.py`，规则实现见 [`structure-validation-rules.md`](structure-validation-rules.md)。

## 1. 目标与适用范围

- 消除根目录与功能目录中的平铺文件堆放；
- 所有目录、文件名的语义可由名称直接判断；
- 目录嵌套深度不超过 **5 级**（项目自有结构）；
- 规范覆盖新增、修改、移动、删除等全部变更路径。

## 2. 标准目录树

```text
<repo>/
├── AGENTS.md                      # 代理入口约定（根目录白名单）
├── .gitignore
├── .githooks/                     # Git 本地钩子
│   └── pre-commit
├── .github/
│   ├── CODEOWNERS                 # 文件级所有权（架构文档与治理工件）
│   └── workflows/                 # CI/CD 工作流（kebab-case 文件名）
├── docs/
│   ├── agents/                    # 代理流程与规范文档
│   │   ├── prompts/               # 代理执行提示词与模块模板
│   │   │   └── modules/           # pm-01..pm-12 编号平铺，主控按文件名逐字引用
│   │   ├── quality/               # 门禁策略、校验标准与台账
│   │   └── reports/               # 结构门禁等生成报告
│   ├── design/
│   │   ├── alignment/             # research→design 对齐工件
│   │   │   └── reports/           # 对齐差异报告（生成物）
│   │   ├── approval/              # 原生人工审批状态与日志
│   │   └── verbatim/              # 规范流水线冻结副本（只读）
│   └── specs/                     # /to-spec 生成的规格文档
│   │       ├── requests/
│   │       ├── receipts/
│   │       └── notifications/
│   └── research/                  # /research 技能产出
│       ├── runs/                  # 研究运行包（时间戳-ID 目录）
│       │   └── <run-id>/
│       │       ├── sources/       # 外部来源逐字镜像（只读证据）
│       │       └── derived/       # 派生证据（只读）
│       └── reports/               # 研究治理门报告
├── scripts/
│   ├── alignment/                 # 对齐同步类一键脚本
│   ├── research/                  # 研究变更同步类一键脚本
│   └── quality/                   # 仓库质量门禁工具
└── .workbuddy/
    ├── memory/                    # 会话工作日志
    └── skills/                    # 技能实现（框架约定，命名豁免）
```

## 3. 目录命名约定

| 类型 | 规则 | 示例 |
|---|---|---|
| 普通目录 | 小写 kebab-case：`^[a-z0-9]+(?:-[a-z0-9]+)*$` | `docs/design/alignment`、`scripts/quality` |
| 研究运行包 | 14 位时间戳 + kebab 后缀：`^\d{14}-[a-z0-9-]+$` | `20261202-230638-codes-ai300` |
| 系统点目录 | 白名单：`.github`、`.githooks`、`.workbuddy`、`.vscode` | `.github/workflows`、`.vscode/tasks.json` |
| 禁止 | 大写字母、空格、中文、下划线连接的目录名、无语义缩写 | `BadDir/`、`tmp/`、`foo_bar/` |

`scripts/` 下禁止任何文件平铺；必须按功能域建立子目录。当前分类：`alignment/`、`research/`、`quality/`、`branching/`、`security/`。新增功能域时先建语义明确的子目录再放入文件。Python 包目录按 PEP 8 使用 snake_case，仅在该目录含 `__init__.py` 时豁免 kebab-case 命名检查（如 `ai300_core/`）。

## 4. 文件命名约定

| 文件类型 | 规则 | 示例 |
|---|---|---|
| Python / Shell / 配置 JSON | snake_case | `structure_gate.py`、`run_design_alignment.sh`、`routing_rules.json` |
| Markdown 文档 / YAML 工作流 | kebab-case | `directory-structure-standards.md`、`research-to-design-sync.yml` |
| 生成报告（reports/ 目录内） | kebab 或 snake 均可 | `alignment-report.html`、`structure-report.json` |
| 根目录白名单 | `AGENTS.md`、`.gitignore`、`pyproject.toml`、`requirements.txt`、`README.md`、`CONTRACT_NOTES.md`、`GLOSSARY.md` | — |
| 通用白名单 | `README.md`、`SKILL.md`、`skill.manifest.yaml`、下划线前缀的临时文件（不入库） | `README.md` |

禁止：大写文件名（除白名单）、空格、中文文件名、含义不明的 `temp`、`new`、`final` 等。

## 5. 层级约束

- 计算方式：路径相对仓库根的分段数减 1（文件本身不计层）。
- **提示线：5 级**。超过 5 级但不超 7 级时给出 `DIR-DEPTH-WARN`，不阻断；评审时确认是否可扁平化。
- **硬上限：7 级**。超过 7 级直接阻断。例如 `docs/design/alignment/reports/alignment-report.html` 为 4 级，合规。
- 取值理由：业界并无"5 级"硬性标准；Python/Node 项目常见 3–5 层，Maven/Go 等源码树 6–7 层也很普遍。本项目自有结构目前最深 5 级，若把 5 设为硬上限几乎没有扩展余量；7 级硬阻断 + 5 级提示既能防止失控嵌套，也保留合理分层空间。
- 阈值可通过 `structure_gate.py --max-depth / --warn-depth` 调整；调整需在本规范中同步记录。

### 只读证据快照豁免

`docs/research/runs/*/sources/**`、`docs/research/runs/*/derived/**` 与 `docs/research/runs/*/_tools/**` 是外部源码的逐字镜像，哈希与逐字引用依赖其原始路径结构，扁平化会破坏研究可复现性。这些路径在结构门禁中豁免**层级与命名**检查，但保留以下约束：只允许由研究流程整体生成，不得人工新增深层文件；任何人工新增的深层文件都应在评审中说明并登记到本规范。

## 6. `.gitignore` 豁免

凡是被 `.gitignore` 忽略的目录或文件（包括临时草稿、生成中间产物、Python 缓存等），**自动豁免全部结构与命名检查**，无需额外登记。校验器在读取变更路径后统一调用 `git check-ignore --stdin` 过滤，因此这些路径不会触发 `DIR-*` / `FILE-NAMING` / `FLAT-LAYOUT` 等规则。

注意：研究运行包的 `sources/`、`derived/` 属于入库证据而非忽略项，仍按 §5 的只读证据快照规则处理。

## 7. 平铺目录判定

受控目录内若同时满足：文件数 > 8、且没有任何子目录，则判定为平铺目录，新增/修改该目录下文件会被阻断。生成报告目录（`*/reports/`）、只读证据快照、GitHub 要求平铺的 `.github/workflows/`，以及策略/门禁配置目录 `docs/agents/quality/` 不受此规则约束。

## 8. 变更流程

1. 新建功能前先确认目标目录是否属于既有功能域；不存在则按 §3 新建子目录。
2. 按 §4 命名文件，按 §5 控制层级，按 §9 确认文件类型归属。
3. 创建/移动/重命名必须经 `scripts/scaffold/new_path.py` 预检（默认不写盘，`--apply` 才执行）。
4. 提交前 pre-commit 自动运行结构门禁；CI 在合并前再次校验。
5. 违规时按报告中的修正建议调整路径后重新提交。

## 9. 文件类型归属映射（强制）

机器可读策略唯一来源：`docs/agents/quality/directory_policy.json` 的 `file_ownership` 数组。规则按数组顺序匹配，取**第一个**命中项；命中 `deny` 或不在 `allowed` 即触发 `FILE-PLACEMENT` 阻断。

| 规则 | 匹配 | 许可目录 | 禁止目录 |
|---|---|---|---|
| FO-01 | `test_*.py` | `tests/**`、`scripts/**/tests/**`、`.workbuddy/skills/**/tests/**` | — |
| FO-02 | `*.py` | `scripts/**`、`ai300_core/**`、`tests/**`、技能脚本目录 | `docs/**`、`.github/**`、`.githooks/**` |
| FO-03 | `*.md` | `docs/**`、`skills/**`、`.workbuddy/**`、根目录白名单 | — |
| FO-04 | `*.yml` | `.github/workflows/**`、`config/**`、`docs/**` | — |
| FO-05 | `*.yaml` | `config/**`、`docs/**`、`skills/**`、`evidence/**` | — |
| FO-06 | `*.json` | `config/**`、`docs/**`、`scripts/**`、`evidence/**`、`.vscode/**` | — |
| FO-07/08 | `*.sh` / `*.bat` | `scripts/**`、`.githooks/**`、`tests/**` | — |
| FO-09 | `*.txt` | `docs/**`、`config/**`、`skills/**`、`evidence/**` | — |
| FO-10 | `*.jsonl` | `docs/**`、`config/**`、`evidence/**` | — |

根目录白名单文件不参与归属判定。新增类型或修改映射必须同时更新策略文件、本表与 `structure-validation-rules.md`。

## 10. 单目录文件数上限与健康度指标

| 指标 | 软上限 | 硬上限 | 规则 |
|---|---:|---:|---|
| 单目录文件数（含子目录的目录） | 20（WARN） | 50（BLOCK） | `DIR-FILE-CAP-WARN` / `DIR-FILE-CAP` |
| 单目录文件数（无子目录） | 8（BLOCK） | — | `FLAT-LAYOUT` |

- 目录级提示按 `(规则, 说明)` 去重，每个目录只报一次；
- 合规率 = `(入库文件数 − 存在 BLOCK 的文件数) / 入库文件数`，目标 **100%**；
- 存量整改完成率 = `closed 台账项 / 台账项总数`，目标 **≥90%**，期限 **3 个月**；
- 全量扫描命令：`python scripts/quality/directory/health_gate.py --root .`，报告写入 `docs/agents/reports/directory-health-report.{json,md}`。

## 11. 创建时校验与合规路径建议

- **脚手架**：`scripts/scaffold/new_path.py --file/--dir/--move/--rename <路径>`，默认只预检；`--apply` 才写盘，拒绝覆盖已有目标。模板位于 `scripts/scaffold/templates/`。
- **IDE 工作区**：`.vscode/tasks.json` 提供 `Directory Gate: Validate File Path / Validate Directory Path / Validate Staged / Health Scan` 四个任务；`.vscode/settings.json` 登记任务与策略路径；`.editorconfig` 统一编码与换行。
- 预检输出含 `FILE-NAMING` / `FILE-PLACEMENT` / `DIR-*` 判定与 1–3 条**已规范化**的合规路径建议，开发者无需记忆规范。

## 12. 整改闭环

整改台账 `docs/agents/reports/directory-remediation.jsonl` 为追加式 JSONL，字段含 `id/ts/severity/status/rule/detail/path/priority/owner/sla_days/due/fingerprint/evidence`。状态机 `open → acknowledged → in_progress → closed`；指纹相同的项去重，已关闭后回归则重新开单。优先级：P0（BLOCK，24h 认领）、P1（软上限/深度提示，7 日）、P2（命名与归类优化，30 日）。关闭需至少两项证据（报告编号、提交哈希或审批凭证）。

`health_gate.py` 每次全量扫描后自动闭环：台账中本次未复现的 `open` 项写为 `closed`，附 `closed_at`、`closed_by` 与两项 `close_evidence`（健康度报告路径 + 0 命中结论）；回归项则重开并刷新 `due`。

## 13. 测试目录按功能域分包（既有实现）

`tests/` 采用「冻结契约根级 + 功能域分包」双层结构，避免单目录平铺失控，同时不破坏冻结模板 §5.3 的路径契约：

| 目录 | 归属 | 判定依据 |
|---|---|---|
| `tests/`（根级） | 仅冻结模板 §5.3 逐条点名的 6 个用例：`test_skills.py`、`test_tools_offline.py`、`test_runtime_demo.py`、`test_adapters.py`、`test_pyrit_adapter.py`、`test_render.py` | 路径写死于 `docs/design/verbatim/mvp-generation-prompt-template.md` §5.3，移动即违约 |
| `tests/gates/` | 治理门禁纯规则与负向用例（commit / structure / directory-health / spec-pipeline / architecture-consistency） | 只依赖 `scripts/quality/**`，可独立执行 |
| `tests/seams/` | 架构接缝 T01–T16 红绿用例（backend / cli / compiler / render / scoring / tools） | 按接缝边界聚合，供 `_offline` 包装模块复用 |
| `tests/contracts/` | 契约、边界与基线值（contract artifacts / boundary negative / config / target values / evidence sealing） | 断言数据与产物契约，不依赖运行时装配 |

约束：根级文件数上限沿用 §10 的无子目录阈值 8；分包目录不得再嵌套第三层；新增用例先归入既有功能域，确无归属时按 §3 新建 kebab 目录并同步本表与 `directory_policy.json` 的 FO-01 `suggest`。
