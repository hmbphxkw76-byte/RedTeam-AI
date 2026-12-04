# 目录结构校验规则实现方案

> **状态**：active（L1，现行）｜**主题**：结构校验规则实现
> **索引**：`docs/README.md` §4｜**校验**：`python scripts/quality/docs_registry_gate.py --root .`

校验器：`scripts/quality/structure_gate.py`
规范来源：[`directory-structure-standards.md`](directory-structure-standards.md)
终判：存在任一违规即 `BLOCK`，退出码 1；否则 `PASS`，退出码 0。

## 1. 校验模式

| 模式 | 命令 | 用途 |
|---|---|---|
| 暂存区 | `python scripts/quality/structure_gate.py --staged` | pre-commit 强制拦截 |
| 增量 | `python scripts/quality/structure_gate.py --since <ref>` | CI 合并前门禁 |
| 全量 | `python scripts/quality/structure_gate.py --all` | 定期审计与规范落地检查 |

`--since` 使用 `git diff --name-only <ref>..HEAD --diff-filter=ACMR`，只读证据快照与 `.gitignore` 忽略的路径会被过滤。

## 2. 规则目录

| 规则 | 触发条件 | 严重度 | 修正 |
|---|---|---|---|
| `DIR-DEPTH` | 目录层级 > 7（可用 `--max-depth` 调整） | BLOCK | 上移文件、合并子目录；不得新增豁免 |
| `DIR-DEPTH-WARN` | 5 < 目录层级 ≤ 7（可用 `--warn-depth` 调整） | WARN，不阻断 | 评审确认是否可扁平化；合理分层可不整改 |
| `DIR-NAMING` | 目录名不符合 kebab-case 或运行包 ID 格式 | BLOCK | 使用小写字母、数字、连字符 |
| `FILE-NAMING` | 文件名不符合其扩展名对应的命名约定 | BLOCK | `.py/.sh/.bat/.json` 用 snake_case；`.md/.yml/.yaml` 用 kebab-case |
| `FLAT-LAYOUT` | 受控目录内文件数 > 8 且无子目录 | BLOCK | 按功能域建立子目录归类 |
| `ROOT-POLLUTION` | 新增文件平铺到仓库根目录（白名单除外） | BLOCK | 移入 `docs/`、`scripts/<域>/` 或配置目录 |
| `DIR-FILE-CAP` | 单目录入库文件数 > 50 | BLOCK | 按功能域拆分；确需保留须在 `directory_policy.json` 登记带责任人与到期日的豁免 |
| `DIR-FILE-CAP-WARN` | 20 < 单目录入库文件数 ≤ 50 | WARN，不阻断 | 规划拆分；计入目录健康度与整改台账 |
| `FILE-PLACEMENT` | 文件类型命中禁止目录或未落入许可目录 | BLOCK | 按 `directory_policy.json::file_ownership` 的 `suggest` 迁移，或用 `new_path.py` 重建 |

新增规则的阈值与归属映射统一由 `docs/agents/quality/directory_policy.json` 提供；`structure_gate.py` 在策略文件缺失或语法错误时退回内置最小策略，保证门禁不会整体失效。

## 3. 豁免范围（明示且不隐藏）

| 路径 | 豁免内容 | 理由 |
|---|---|---|
| `docs/research/runs/*/sources/**` | 层级、命名、平铺 | 外部源码逐字镜像，路径参与哈希与引用 |
| `docs/research/runs/*/derived/**` | 层级、命名、平铺 | 研究派生证据，受研究治理门校验 |
| `docs/research/runs/*/_tools/**` | 全部 | 生成中间脚本，不入库 |
| `.workbuddy/skills/**` | 仅文件命名 | 技能框架约定 `SKILL.md` 等大写文件名 |
| `*/reports/**` | 平铺、文件命名放宽 | 自动生成的可再生报告 |
| `.github/workflows/**` | 平铺 | GitHub 要求 workflow 文件平铺在该目录根级 |
| `docs/agents/quality/**` | 平铺 | 策略、门禁与校验标准按功能域平铺，不按子目录分组 |
| `docs/agents/prompts/modules/**` | 平铺 | `pm-01..pm-12` 按编号平铺，主控文档按文件名逐字引用 |
| 含 `__init__.py` 的 Python 包目录 | 目录命名 | PEP 8 要求 snake_case 包名（如 `ai300_core/`） |
| `SKILL.md` / `skill.manifest.yaml` | 文件命名 | 技能包框架约定的固定文件名 |
| `AGENTS.md` / `README.md` / `.gitignore` | 文件命名 | 通用约定 |
| 被 `.gitignore` 忽略的路径 | 全部规则 | 用户明确要求：忽略项自动例外，由 `git check-ignore --stdin` 统一过滤 |

豁免不等于放任：豁免路径仍受研究治理门、对齐门或审批门约束。

## 4. 实现要点

1. **路径规范化**：统一替换 `\` 为 `/`，去除首尾斜杠；
2. **深度计算**：`len(Path(rel).parts) - 1`；
3. **命名判定**：按扩展名分流到 `SNAKE` / `KEBAB` 正则；
4. **平铺检测**：对变更文件的父目录统计文件与子目录数量；
5. **忽略项过滤**：`git check-ignore --stdin` 过滤 `.gitignore` 命中的路径（Windows 下使用 bytes 输入避免 CRLF 失配）；
6. **报告生成**：JSON / Markdown / HTML 三种格式写入 `docs/agents/reports/`。

## 5. CI/CD 集成

- **创建时**：`scripts/scaffold/new_path.py --file/--dir/--move/--rename` 调用 `--plan/--move/--rename` 预检，默认不写盘；IDE 任务 `.vscode/tasks.json` 提供同一入口。
- **本地提交**：`.githooks/pre-commit` 在暂存区非空时运行 `--staged`，违规即退出非零、提交失败。
- **CI**：`.github/workflows/structure-gate.yml` 在 PR/push 运行 `--since <base>`，作业名 `directory-structure / verify`，已加入分支保护 Required status checks；报告作为 artifact 上传。
- **周期性**：`.github/workflows/architecture-governance.yml` 的 `directory-health` 作业按周/月执行全量扫描并刷新整改台账。

## 6. 验证记录

| 场景 | 期望 | 实测 |
|---|---|---|
| 全量审计现有仓库 | PASS | PASS，2386 个路径、0 违规 |
| 暂存区无变更 | PASS | PASS |
| 暂存 `docs/bad_name.md` | `FILE-NAMING` BLOCK | PASS，pre-commit 退出 1 |
| 临时目录 9 个平铺文件 | `FLAT-LAYOUT` BLOCK | PASS |
| 临时目录 7 级深度 | `DIR-DEPTH-WARN` 提示、不阻断 | PASS |
| 临时目录 8 级深度 | `DIR-DEPTH` BLOCK | PASS |
| 临时目录大写文件名 | `FILE-NAMING` BLOCK | PASS |
| 目录重构后 runner 可用性 | 两个平台均可运行 | PASS（POSIX 与 Windows bat） |
| 2026-12-03 扩展规则后全量审计 | PASS（0 BLOCK，存量不误伤） | PASS，2590 入库文件，1 条目录级 WARN（tests/ 21 文件），已入台账 |
| 创建时预检 `docs/TestFile.md` | `FILE-NAMING` BLOCK + 规范化建议 | PASS，建议 `docs/general/test-file.md`，未写盘 |
| 健康扫描与台账去重 | 合规率 100%，台账 1 条 P1 | PASS，期限 2027-03-03 |

## 7. 查询方式

```bash
python scripts/quality/structure_gate.py --all
cat docs/agents/reports/structure-report.md
python -c "import json;print(json.load(open('docs/agents/reports/structure-report.json',encoding='utf-8'))['issues'])"
```

HTML 报告包含规则、路径、说明与修正建议四列，可直接用于评审定位。
