# 提交前置分层门禁（commit-gate）

> **状态**：active（L1，现行）｜**主题**：提交门禁分层规则
> **索引**：`docs/README.md` §4｜**校验**：`python scripts/quality/docs_registry_gate.py --root .`

统一入口：`scripts/quality/commit_gate.py`；配置：`docs/agents/quality/commit_gate_policy.json`；报告：`.reports/commit-gate-report.{json,md}`。
本地钩子 `pre-commit` / `commit-msg` / `pre-push` 与 CI `commit-gate / verify` 使用同一套规则，确保本地、推送前、远端三处判定一致。

## 1. 分层规则

| 层 | 名称 | 规则 | 触发范围 |
|---|---|---|---|
| L0 | 变更范围 | `SCOPE-LIMITS` / `SCOPE-BRANCH` / `SCOPE-FORBIDDEN` | 全部暂存文件；按分支前缀限制可改路径，限制文件数、新增行、单文件大小，禁止二进制/私钥 |
| L1 | 代码规范 | `TEXT-TRAILING` / `TEXT-CONFLICT` / `TEXT-EOF` / `PY-SYNTAX` / `PY-STYLE` / `SH-SYNTAX` / `JSON-PARSE` / `YAML-BASIC` / `MD-FENCE` | 按文件后缀分派：Python 编译、shell `sh -n`、JSON 解析、YAML Tab/空键、Markdown 围栏配对 |
| L2 | 类型校验 | `PY-ANNOTATIONS` / `PY-TYPE-OPTIONAL` | 代码路径下 Python 文件；AST 统计函数注解覆盖率（默认 ≥60%），检测到 mypy 时自动追加可选类型检查 |
| L3 | 单元测试 | `UNIT-TESTS` | 触及 `scripts/`、`tests/`、research 脚本目录、`arsenal/`、`config/`、`skills/`、`.githooks/` 时运行 `python -m pytest` |
| L4 | 安全扫描 | `SEC-SECRETS` / `SEC-DANGEROUS` / `SEC-BINARY` | 明文密钥/口令、eval/exec/os.system/shell=True/pickle、NUL 字节；可用 `@commit-gate-allow` 作可审计例外 |
| L5 | 提交规范 | `CM-HOOKS` / `CM-WORK-BRANCH` / `CM-FORMAT` | 钩子安装状态、仅允许 `wip/*` 提交、Conventional Commits 格式 |
| L6 | 既有治理门 | `LEGACY-*` / `AGENTS-CHANGE-CONTROL` / `BOUNDARY-DIRECTIONS` / `SCENARIOS-PATH-GUARD` | 按路径条件触发环境无关性、路径约束、研究治理、研究→设计对齐、结构命名、设计审批、文档登记（`LEGACY-DOCS-REGISTRY`）、根契约变更控制（`AGENTS-CHANGE-CONTROL`：字面值/计数/指针，规格见 `docs/agents/agents-md-change-control.md`）、依赖边界方向（`BOUNDARY-DIRECTIONS`：R1–R6 import 方向与客户数据隔离）、资产完整性（`LEGACY-ASSET-MANIFEST`：assets manifest sha256 锚定）、治理漂移（`LEGACY-GOVERNANCE-DRIFT`：三策略结构/三向对账/触发面覆盖/豁免台账）、研究文档登记替代门（`REPLACEMENT-RESEARCH-REGISTRY`）、对齐债务替代门（`REPLACEMENT-DESIGN-ALIGN`）、审批留档替代门（`REPLACEMENT-APPROVAL-RETENTION`：后三项为 2026-12-14 技能精简后 LEGACY-RESEARCH/LEGACY-DESIGN-ALIGN/LEGACY-DESIGN-GUARD 的仓库级替代，检查脚本随技能目录未入库而不可恢复）、scenario 唯一归集守卫（`SCENARIOS-PATH-GUARD`：R1 禁 osai/oasi 命名、R2 dispatch 目标存在、R3 index.md 登记全量、R4 明文 `.local.*` 且 gitignore 命中） |

设计原则：全部使用 Python 标准库实现，不依赖 ruff/mypy/pytest/bandit/PyYAML；外部工具只作为可选增强，缺失时给出 WARN 而非阻断。

## 2. 可配置粒度

- 文件类型：`file_types` 将后缀映射到规则集合；新增语言只需在配置增加一组 patterns/rules。
- 分支场景：`branch_scopes` 按分支前缀（`docs/*`、`ci/*`、`feature/*`、`wip/*` 等）配置 allow/deny 路径；未匹配前缀不限制。
- 阈值：`limits`（文件数 / 新增行 / 单文件字节 / 行宽 / 禁止后缀）与 `annotation_policy.min_coverage` 均可调整，但配置变更本身需走 PR 审核。
- 条件触发：`legacy_checks[].when` 使用路径 glob，只有相关文件变更时才运行耗时治理门。
- 排除：`scan_excludes` 明示规则定义文件、测试文件、生成报告目录与逐字证据快照（`docs/research/runs/**/sources/**`、`derived/**`）不参与内容扫描，避免自指误报或篡改证据；这些快照由研究治理门的来源哈希另行校验。`generated_paths` 中的机器生成清单/报告不计入人工变更行数阈值，仍受各自治理门校验。

## 3. 跳过机制（替代 `--no-verify`）

仅 `skip.allowed_rules` 中的规则可跳过；`SEC-*`、`SCOPE-*`、`CM-*`、`LEGACY-*`、`TEXT-CONFLICT`、`PY-SYNTAX` 等为不可跳过项。每次跳过必须提供 ≥8 字理由，最多同时跳过 2 项，并写入 `docs/agents/reports/commit-gate-skip.jsonl`（时间、规则、分支、理由、操作者）。过渡上限 `max_skips=4` 带 `expires_at=2026-12-31`/`expires_to=2`：到期后门禁自动按 2 执行并在报告中提示，无需人工恢复（`commit_gate.effective_max_skips()`）。

```bash
COMMIT_GATE_SKIP=MD-FENCE,UNIT-TESTS \
COMMIT_GATE_SKIP_REASON="docs fence issue tracked in issue 42" \
git commit -m "docs(quality): update gate manual"
```

查看审计：`python scripts/quality/commit_gate.py --root . audit`。

授权测试中**实际获取到的靶机值**需要明文进入评估报告时，在值所在行加 `@target-value-observed`：`SEC-SECRETS` 会放行，但只审计位置不记录值本身，详见 `docs/agents/security/target-value-handling.md`。这只是本地门禁规则；GitHub push protection 仍会独立拦截凭据模式，明文报告应提交给授权评估平台而非直接推送。
`git commit --no-verify` 仍可跳过全部本地钩子（Git 自身能力），但 `pre-push` 会重跑门禁，CI `commit-gate / verify` 会再次校验提交区间，因此不构成可进入远端的绕过路径。

## 4. 常用命令

```bash
python scripts/quality/commit_gate.py --root . run --stage pre-commit
python scripts/quality/commit_gate.py --root . run --range origin/main..HEAD --branch feature/example
python scripts/quality/commit_gate.py --root . commit-message --file .git/COMMIT_EDITMSG
python scripts/quality/commit_gate.py --root . explain SEC-SECRETS
python -m pytest
```

违规时钩子直接返回非零，提交终止；终端输出规则 ID、具体位置与修复指引，完整结果写入 Markdown 报告。

## 5. 与分支隔离机制的衔接

- `CM-WORK-BRANCH` 复用 `docs/agents/branching/branch_policy.json`，禁止在 `main` / `develop` 直接提交。
- `CM-FORMAT` 复用 `commit_guard.py`，与 `branch-guard` CI job 校验同一套提交格式。
- `L0` 分支范围规则在 `wip/*` 上不限制路径，任务分支上的推送仍由 `branch-guard` 检查命名。
- CI 必需检查清单见 `docs/agents/branching/branch_policy.json` 的 `required_checks`。

详细规则 ID 与修复指引以配置的 `fix_hints` 为准；可用 `explain --rule <ID>` 查询。
