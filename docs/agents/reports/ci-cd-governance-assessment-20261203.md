# CI/CD 治理与质量门禁体系评估报告

- 评估日期：2026-12-03
- 基线提交：`5941c14`（本地 `main` 与 `origin/main` 0 ahead / 0 behind，评估前工作区干净）
- 评估范围：`.github/workflows/**` 全部 **10** 条流水线、`.githooks/**`、L0–L6 提交门禁、5 项专项治理门、远端分支保护与 ruleset、相关规范文档
- 评估方法：逐文件静态核查（workflow / policy / gate 脚本 / 文档）＋ 本地门禁实跑验证
- 与旧报告的关系：`docs/agents/reports/ci-cd-audit-20261203.md` 记录的是 8 条流水线的历史基线，其中多数缺陷已修复；本报告为当前基线的完整复评，冲突口径以本报告与 `branch_policy.json`、`commit_gate_policy.json` 为准。

---

## 1. 结论摘要

**总体判断：规则定义成熟度高于运行时验证成熟度。** 仓库已建立策略即代码（policy-as-code）、本地钩子与 CI 双层阻断、契约化治理门和告警台账，分支保护与变更纪律达到单人仓库的高水位；但存在两个"假通过"型盲区（核心代码变更不触发单测、手动门测试发现为 0），以及安全扫描与覆盖率阈值的系统性缺口。当前无部署目标，构建/发布/回滚自动化属于范围外，不构成现实交付风险，但应在文档中明确边界，避免被误读为已具备持续交付能力。

| 维度 | 判定 | 数量 |
|---|---|---|
| CI/CD 全链路 9 环节 | 完整覆盖 / 部分覆盖 / 当前范围外 | 2 / 4 / 3 |
| 质量门禁项 | 有效阻断 / 弱阻断或告警 / 配置与实现不一致 | 25 / 6 / 6 |
| 问题分级 | 符合最佳实践 / 待优化 / 高风险 | 10 / 12 / 4 |
| 最佳实践对齐度 | 10 维等权 5 分制 | **3.0 / 5（约 60%）**；剔除范围外维度后 **3.5 / 5（约 70%）** |

四个高风险项按优先级排列：

1. **H-01** `ai300_core/`、`config/`、`skills/` 等核心路径变更不触发单元测试，门禁合成 `PASS`。
2. **H-02** `spec-pipeline-gate.yml` 手动门执行 `unittest discover -s tests`，测试目录分包后实际发现 **0 个用例**却仍报成功。
3. **H-03** 无代码覆盖率阈值、无 SAST / 依赖漏洞扫描、无复杂度与异味阈值，类型检查永远为 WARN。
4. **H-04** 零人工批准为长期策略，但远端保护审计仅人工执行、CODEOWNERS 仅为咨询性，策略漂移不可见。

---

## 2. 评估范围与方法

### 2.1 核查对象

| 类别 | 具体对象 |
|---|---|
| 流水线 | `branch-guard.yml`、`commit-gate.yml`、`structure-gate.yml`、`portability.yml`、`architecture-governance.yml`、`skill-alignment-gate.yml`、`spec-pipeline-gate.yml`、`design-alignment.yml`、`research-gate.yml`、`research-to-design-sync.yml` |
| 策略 | `docs/agents/branching/branch_policy.json`、`docs/agents/quality/commit_gate_policy.json`、`docs/agents/quality/directory_policy.json`、`docs/agents/quality/architecture_contracts.json`、`docs/design/alignment/policy.json` |
| 执行器 | `scripts/quality/commit_gate.py`、`structure_gate.py`、`spec_pipeline_gate.py`、`architecture_consistency_gate.py`、`skill-alignment/skill_alignment_gate.py`、`directory/health_gate.py`、`scripts/branching/{branch_guard,commit_guard,merge_guard,rollback,apply_remote_policy}.py`、research skill 下 6 个门禁脚本 |
| 本地钩子 | `.githooks/pre-commit`、`commit-msg`、`pre-push` |
| 治理文档 | `AGENTS.md`、`docs/agents/branching/*`、`docs/agents/quality/*`、`docs/agents/reports/*` 既有报告 |

### 2.2 实跑验证结果（本次评估）

| 验证项 | 命令 | 结果 |
|---|---|---|
| 全量单测 | `.venv/Scripts/python.exe -m pytest` | **354 passed, 11 subtests passed**（39.94s） |
| 目录结构门 | `python scripts/quality/structure_gate.py --root . --all` | PASS，2614 路径，0 阻塞 / 0 提示 |
| 架构一致性门 | `python scripts/quality/architecture_consistency_gate.py --root .` | PASS，26/27，0 阻断，1 项登记未落地 |
| 规范流水线门 | `python scripts/quality/spec_pipeline_gate.py --root . --quiet` | PASS，42/42，0 阻断 |
| 技能对齐门 | `python scripts/quality/skill-alignment/skill_alignment_gate.py --root . --quiet` | PASS，16/16，0 阻断 |
| 远端策略审计 | `python scripts/branching/apply_remote_policy.py --root . --check` | 3 项 PASS（分支保护、tag ruleset、wip ruleset） |
| 手动门单测发现 | `python -m unittest discover -s tests` | **Ran 0 tests**（诊断 H-02） |

> 验证过程生成的报告文件已恢复至 HEAD；未改动任何产品代码、策略或流水线。评估期间出现的其他会话文件（`.workbuddy/memory/2026-12-03.md`、`docs/design/live-backend-capability-prompt.md`）未被触碰。

---

## 3. CI/CD 全链路覆盖矩阵

| # | 环节 | 现状 | 执行点（证据） | 判定 |
|---|---|---|---|---|
| 1 | 代码提交触发 | PR 四类事件 + push 全分支 + 路径过滤 + 定时 + 手动；并发取消、全部 job 有超时 | `branch-guard.yml:6-18`；`commit-gate.yml:6-17`；`structure-gate.yml:6-18`；`architecture-governance.yml:7-45` | **符合** |
| 2 | 代码扫描 | L1 九项文本/语法规则、L2 注解、L4 正则安全规则、路径与可移植性静态规则 | `commit_gate_policy.json:6-9,65-78,104-106`；`check_paths.py`；`check_portability.py` | **部分覆盖**：无 SAST、无依赖 CVE、无复杂度/异味阈值 |
| 3 | 单元测试 | L3 `python -m pytest -q`，路径条件触发；本地全量 354 项通过 | `commit_gate_policy.json:60-64`；`commit_gate.py:376-387` | **高风险 H-01/H-03**：核心代码路径不触发；无覆盖率阈值 |
| 4 | 构建打包 | 无任何 build / compile / bundle / container / publish 步骤 | 10 条 workflow 全量核查，无匹配 | **当前范围外**：研究型仓库，无发布目标 |
| 5 | 制品校验 | 仅有报告类 artifact 上传，无下载、校验和、签名或缺失失败 | `commit-gate.yml:47-57`；`portability.yml:89-99`（`if-no-files-found: warn`） | **待优化 B-07**：证据缺失被静默容忍 |
| 6 | 自动化测试 | 三 OS 可移植性矩阵、技能契约 pytest、本地契约/边界测试、MVP 验证脚本 | `portability.yml:40-87`；`skill-alignment-gate.yml:57-60`；`scripts/quality/run_mvp_validation.py` | **高风险 H-02**：PR 侧无无条件全量测试；手动门 0 用例假绿 |
| 7 | 预发布环境部署 | 无 `environment:`、无 secrets、无 staging 配置 | 全部 workflow 无匹配 | **当前范围外**：不应提前引入 |
| 8 | 生产环境发布 | 仅 tag 命名与祖先校验；无 Release 创建、无发布流程 | `branch-guard.yml:87-107`；`branch_policy.json:42-44` | **当前范围外**：tag 纪律已具备 |
| 9 | 回滚机制 | 本地脚本 `rollback.py`（tag/revert/reset/verify）＋ tag 不可变 ruleset ＋ 文档化 `git revert` 流程；CI 内无自动回滚 | `scripts/branching/rollback.py:3-8,94-218`；`branch_policy.json:60`；`ci-cd-audit-20261203.md:144-149` | **部分覆盖**：与当前无部署场景匹配；有部署后必须升级 |

**关键结论**：前 3 环节构成实际 CI 主体，第 4–8 环节当前不存在且属有意设计；第 9 环节为 Git 层纪律而非流水线能力。任何"具备完整 CI/CD"的表述都需要附加范围限定。

---

## 4. 质量门禁规则全景

### 4.1 分层提交门禁（L0–L6）

来源：`docs/agents/quality/commit_gate_policy.json`，执行器 `scripts/quality/commit_gate.py`。

| 层 | 规则 | 阈值 / 判据 | 强度 | 执行点 |
|---|---|---|---|---|
| L0 | `SCOPE-LIMITS` | 300 文件 / 20000 新增行 / 2 MiB 单文件 | BLOCK | 本地 + CI |
| L0 | `SCOPE-BRANCH` | 按分支前缀 allow/deny glob；`wip/*` 绑定任务分支 | BLOCK | 本地 + CI |
| L0 | `SCOPE-FORBIDDEN` | 13 类二进制/私钥扩展名 | BLOCK | 本地 + CI |
| L1 | `TEXT-TRAILING` / `TEXT-EOF` / `MD-FENCE` | 行尾空格、末尾换行、围栏偶数配对 | BLOCK（CI 自动豁免 MD-FENCE） | 本地 + CI |
| L1 | `TEXT-CONFLICT` / `PY-SYNTAX` / `SH-SYNTAX` / `JSON-PARSE` / `YAML-BASIC` | 冲突标记、编译、shell 语法、JSON、YAML 缩进 | BLOCK，不可跳过 | 本地 + CI |
| L1 | `PY-STYLE` | 行宽 120、禁 Tab 缩进 | BLOCK（CI 自动豁免） | 本地 + CI |
| L2 | `PY-ANNOTATIONS` | 函数参数+返回值注解率 ≥ 0.6，忽略私有函数 | BLOCK | 本地 + CI |
| L2 | `PY-TYPE-OPTIONAL` | mypy `--ignore-missing-imports` | **WARN（mypy 未安装，永不阻断）** | 本地 + CI |
| L3 | `UNIT-TESTS` | `python -m pytest -q`，仅路径触发 | BLOCK / **合成 PASS（H-01）** | 本地 + CI |
| L4 | `SEC-SECRETS` | 4 条正则（PEM、AWS ID/Secret、通用凭据 ≥12 字符）＋豁免标记 | BLOCK，不可跳过 | 本地 + CI |
| L4 | `SEC-DANGEROUS` | `eval/exec/os.system/shell=True/pickle/yaml.load` | BLOCK，不可跳过 | 本地 + CI |
| L4 | `SEC-BINARY` | NUL 字节 | BLOCK，不可跳过 | 本地 + CI |
| L5 | `CM-HOOKS` / `CM-WORK-BRANCH` / `CM-FORMAT` | hooksPath、仅 `wip/*` 提交、Conventional Commits | BLOCK，不可跳过 | 本地（CI 合成 PASS） |
| L6 | `LEGACY-PORTABILITY` | E-ABS/E-USER/E-LOCALDEP/E-LAUNCHER/E-PAIR/E-HARDCODE；W-PLATFORM/W-ENV 为 WARN | BLOCK | PR/push |
| L6 | `LEGACY-PATHS` | P-ABS-WIN/P-ABS-POSIX/P-CROSS/P-ESCAPE/P-SRCROOT/P-IMPORT | BLOCK | PR/push |
| L6 | `LEGACY-RESEARCH` | G1–G5、FAB-NUM、COV-*、OUT-ORPHAN、DOC-*、GATE-EMPTY | BLOCK（NS-COLLISION 为 WARN） | 研究路径变更 |
| L6 | `LEGACY-DESIGN-ALIGN` | 11 项 BLOCK（含 HASH-DRIFT、BASELINE-EXPIRED、NEW-DEVIATION 等）；4 项 WARN | BLOCK | 设计/研究路径变更 |
| L6 | `LEGACY-DESIGN-GUARD` | 审批凭证哈希、24h 超时、架构信号 | BLOCK | `docs/design/**` 变更 |
| L6 | `LEGACY-SPEC-PIPELINE` | 哈希冻结、ID/条款覆盖、METRIC 计数、台账、10 阶段/10 规则 | BLOCK | 规范/质量路径变更 |
| L6 | `LEGACY-ARCH-CONSISTENCY` | AC-001～013、12 条 INV、BP-REF/BP-COVERAGE | BLOCK（AC-012 为 DEFERRED） | 设计/架构路径变更 |
| L6 | `LEGACY-SKILL-ALIGNMENT` | 冻结哈希、固定措辞、槽位、变体 schema、步骤解析、无技能内代码 | BLOCK | 技能路径变更 |

### 4.2 专项门与阈值

| 门禁 | 关键阈值 | 判定 |
|---|---|---|
| 目录结构 `structure_gate.py` | 深度 WARN>5 / BLOCK>7；平铺文件>8；单目录 WARN>20 / BLOCK>50；10 条 FO 归属 | 完整，含整改台账与 90 天 SLA |
| 目录健康 `health_gate.py` | 合规率目标 1.0、整改率目标 0.9、3 个月；**目标仅报告不阻断** | 部分阻断（仅 BLOCK 项阻断） |
| 架构契约 `architecture_consistency_gate.py` | 27 项中 26 落地、1 项 `AC-012` 为 external/INFO；失败写告警台账（SLA 3 天） | 完整 |
| 规范门 `spec_pipeline_gate.py` | 42 项全 BLOCK，无 WARN 等级；`--with-repo-gates` 不在 L6 使用 | 完整但等级单一 |
| 技能门 `skill_alignment_gate.py` | 16 项全 BLOCK，失败关闭 | 完整 |
| 分支保护 `branch_policy.json` | 5 项必需检查、0 人工批准、strict、线性历史、会话解决、禁强推/删分支、管理员同样受限 | 与远端一致（`--check` 3 PASS） |

### 4.3 六类管控项专项核查

| 管控项 | 配置现状 | 判定 |
|---|---|---|
| 代码覆盖率阈值 | **无** `.coveragerc` / `[tool.coverage.*]` / `pytest-cov` / `fail_under`；`annotation_policy.min_coverage=0.6` 是函数注解率，非测试覆盖率 | **缺失（H-03）** |
| 代码异味检测 | 仅行宽 120、文件字节 2 MiB、目录文件数；无圈复杂度、重复率、函数长度阈值 | **部分** |
| 安全漏洞等级要求 | 仅 4 条密钥正则 + 6 条危险调用正则 + NUL 检测；无 CVE 数据源、无严重等级阈值、无 SAST 规则集 | **部分（H-03）** |
| 静态扫描规则集 | L1 九项 + L2 注解 + L4 安全 + `check_paths`/`check_portability`；`PY-STYLE`/`MD-FENCE` 在 CI 自动豁免 | **基础完备、强度不均** |
| 性能指标校验 | 无 benchmark、延迟预算或性能门；`timeout-minutes` 5–15 是作业超时，`config/default.yaml` 的超时/步数是运行时保护 | **缺失（当前场景可接受）** |
| 人工审批节点 | 长期 0 人工批准；`design_guard.py` 本地审批凭证为 L6 阻断；GitHub Actions 无 environment approval | **符合既定策略，但需补偿控制（H-04）** |

### 4.4 门强度、绕过与实现漂移

- **不可绕过规则**：`SEC-*`、`SCOPE-*`、`CM-*`、`LEGACY-*`、`TEXT-CONFLICT`、`PY-SYNTAX`、`JSON-PARSE`、`SH-SYNTAX`、`YAML-BASIC`（`commit_gate_policy.json:102`）。本地 `--no-verify` 不能绕过 pre-push 与 CI。
- **CI 自动豁免**：`ci_skips=["MD-FENCE","PY-STYLE"]`（`:93`），而 `skip.max_skips=2`（`:100`），余量为 **0**；任何额外 `COMMIT_GATE_SKIP` 在 CI 中会因超上限在检查前直接失败（B-04）。
- **声明与实现不符**：`UNIT-TESTS`、`PY-TYPE-OPTIONAL` 在 `skip.allowed_rules`（`:101`）中，但 `run_unit_tests` / `run_optional_type`（`commit_gate.py:376-405`）未接入 `skip_decision`，实际不可跳过；`annotation_policy.skip_files=["tests/*"]`（`:55`）未被读取，测试文件反而在 `code_paths` 中被检查注解（B-05）。
- **退出码语义**：`run_legacy` 将任意非 0 视为 FAIL，包含退出码 2（配置/用法错误），失败原因归类失真（B-06）。
- **提交主题长度**：策略与正则为 72（`branch_policy.json:25,39`），`commit_guard.py:70` 实际按 `72+12=84` 判定（B-06）。
- **文档漂移**：`branch-management.md:27,70,81` 仍写"至少 1 批准"；`branch-guard-rules.md:22`、`architecture-ci-cd.md:35`、`governance-nondegradation-flow.md:24,75` 仍写 4 项必需检查；`architecture-ci-cd.md:13` 称 structure-gate 仅手动；`commit-gate.md:13` 与 `commit-gate-rollout.md:10,48` 仍写 unittest 命令（B-01）。

---

## 5. 与主流 DevOps 最佳实践的对齐度

评分口径：5 = 完整且自动化；4 = 完整但有局部缺陷；3 = 部分覆盖；2 = 初步具备；1 = 缺失；0 = 反向。范围外维度保留评分但单列"适用范围内"均分。

| # | 最佳实践维度 | 评分 | 依据 |
|---|---|---|---|
| 1 | 版本控制与分支策略 | **5** | `wip/* → 任务分支 → PR → squash merge`，受保护 main、线性历史、tag ruleset、禁强推 |
| 2 | 提交触发与变更范围控制 | **4** | 10 条流水线含路径过滤、并发取消、超时、scope 门；2 条无手动入口 |
| 3 | 代码扫描与静态分析 | **3** | 语法/格式/路径/密钥正则完备；无 SAST、依赖漏洞、复杂度 |
| 4 | 单元测试与覆盖率 | **2** | 354 项通过但触发路径遗漏核心代码；无覆盖率阈值；手动门 0 用例 |
| 5 | 构建与制品管理 | **1** | 无构建、无制品、无校验和；当前范围外 |
| 6 | 自动化测试分层 | **3** | 三 OS 矩阵 + 技能契约 + 本地契约测试；PR 侧无无条件全量测试 |
| 7 | 持续部署与环境治理 | **1** | 无 environment / secrets / staging；当前范围外 |
| 8 | 回滚与恢复能力 | **3** | Git 层 tag/revert/verify 脚本与不可变 tag；无流水线级回滚 |
| 9 | 安全与最小权限 | **3** | 无 secrets、多数 `contents: read`；2 个 workflow 顶层 `issues: write` over-broad；action 未固定 SHA |
| 10 | 可观测性与治理闭环 | **3** | 报告/台账/告警齐备；远端策略审计人工触发，文档漂移未闭合 |

**结论**：等权均分 **3.0/5**。剔除第 5、7 两个明确范围外维度后为 **3.5/5**。优势集中在分支治理与策略即代码；短板集中在"测试触发正确性、覆盖率度量、安全扫描深度、治理状态可见性"。

---

## 6. 结构化问题清单

### 6.1 符合最佳实践（保留项）

| ID | 项 | 证据 |
|---|---|---|
| A-01 | 三层分支隔离与受保护主干 | `branch_policy.json:4-29`；`branch-management.md` |
| A-02 | 策略即代码且远端可审计 | `apply_remote_policy.py --check` 3 PASS；`remote-policy-report.json` |
| A-03 | 共享检查有唯一主执行点 | `commit_gate_policy.json:11` L6 为 PR 阻断源，专项门转 dispatch/周期 |
| A-04 | 本地与 CI 双层阻断 | `.githooks/{pre-commit,commit-msg,pre-push}` + 5 项必需检查 |
| A-05 | 全部作业有超时与并发取消 | 10 条 workflow 逐 job 核查，无遗漏 |
| A-06 | 最小权限总体良好 | 8/10 workflow `contents: read` 顶层，无 `contents: write`、无 CI 自动 push |
| A-07 | 无 CI 内审批请求伪造 | `research-to-design-sync.yml:73` 明示仅分类通知，审批走本地 `design_guard` |
| A-08 | 失败才上传证据、报告有台账 | 各 workflow `if: failure()`；`architecture-drift-alerts.jsonl`、`directory-remediation.jsonl` |
| A-09 | 契约化治理（冻结哈希、失败关闭） | 架构 26/27、规范 42/42、技能 16/16 实跑 PASS |
| A-10 | 零人工批准策略与自动化门禁配套 | `branch_policy.json:52-59`；用户长期策略与多次 PR 实测全绿 |

### 6.2 待优化项（P1/P2）

| ID | 问题 | 证据 | 改进方向 |
|---|---|---|---|
| B-01 | 治理文档与策略漂移 | `branch-management.md:27,70,81` 写 1 批准；`architecture-ci-cd.md:13,35,55` 写 4 检查/手动结构门/unittest；`governance-nondegradation-flow.md:24,75` 写 4 检查 | 统一为 5 检查、0 批准、structure 必需、10 workflow、pytest；新增文档一致性 INV |
| B-02 | 两个 workflow 顶层 `issues: write` 过宽 | `architecture-governance.yml:39-41`、`research-to-design-sync.yml:12-14`，无 job 级权限覆盖 | job 级 `permissions`：`consistency`/`directory_health`/`classify` 仅 `contents: read`，`alert`/`notify` 才给 `issues: write` |
| B-03 | 同脚本多入口重复执行 | `design_alignment.py verify` 在 `architecture-governance.yml:66` 与 L6（`commit_gate_policy.json:108`）双跑；`research_gate.py`、`check_paths.py`、`check_portability.py`、`architecture_consistency_gate.py` 均在 L6 与专项门重复 | PR 侧保留 L6；专项门按 `if: github.event_name != 'pull_request'` 仅做周期/手动趋势报告，并在 `governance-nondegradation-flow.md` 登记不降级 |
| B-04 | CI 跳过余量为零 | `ci_skips` 2 项 = `max_skips` 2（`commit_gate_policy.json:93,100`） | 优先清偿 MD-FENCE/PY-STYLE 存量债务后移除自动豁免；过渡期将上限提至 4 并强制写理由 |
| B-05 | 声明式配置未被读取 | `annotation_policy.skip_files`（`:55`）未实现；`mypy.on_missing`（`:58`）未读取；`UNIT-TESTS`/`PY-TYPE-OPTIONAL` 列在可跳过但实际不可跳过 | 实现配置或删除误导字段；二选一明确"可跳过"语义 |
| B-06 | 规则口径不一致 | `commit_guard.py:70` 主题长度 84 vs 策略 72；`run_legacy` 退出码 2 与 1 同义；`KNOWN_KINDS` 未校验 | 统一阈值；退出码 2 单列 `ERROR` 状态并告警 |
| B-07 | 证据缺失被静默容忍 | 多处上传步骤 `if-no-files-found: warn` | 必需检查相关产物改 `error`；可选报告保留 `warn` |
| B-08 | 手动测试命令与测试布局不兼容 | `spec-pipeline-gate.yml:39` 与 5 份文档仍写 unittest discover | 见 H-02 整改 |
| B-09 | 平台矩阵与 L6 静态检查重复 | `portability.yml:62-77` 与 `LEGACY-PORTABILITY/PATHS` 重复 | 矩阵保留"真实 OS 执行启动器"职责，静态检查交由 L6，矩阵内改为只跑 smoke |
| B-10 | 旧审计报告未标记失效 | `ci-cd-audit-20261203.md:4,23,110` 仍描述 8 workflow / 4 检查 / 2 检查目标 | 该文件头加"历史基线，已被本报告取代"标记，不删除历史证据 |
| B-11 | GitHub Actions 未固定 SHA | 全部 workflow 使用 `@v4/@v5/@v7` 大版本标签 | 个人仓库可接受；供应链加固时统一固定 SHA 并配 Dependabot |
| B-12 | 远端策略审计不在 CI 中 | 无 workflow 调用 `apply_remote_policy.py --check` | 见 H-04 整改 |

### 6.3 高风险问题项

#### H-01 核心代码变更不触发单元测试（合成 PASS）

- **现象**：`unit_test.trigger_paths`（`commit_gate_policy.json:63`）仅含 `scripts/`、`tests/`、`.workbuddy/skills/research/scripts/`；`run_unit_tests`（`commit_gate.py:376-381`）在未命中时写入 `status: PASS / 未触及代码路径，跳过单测`。
- **影响**：`ai300_core/`（18 个核心模块）、`config/`、`skills/`、`ai300_core/payload_registry.py` 等变更可绕过全量测试进入合并；门禁报告显示"通过"，属管控盲区而非宽松策略。
- **整改**：① 将 `ai300_core/`、`config/`、`skills/`、`.githooks/` 加入 `trigger_paths`；② 新增参数化单测，断言上述目录任一文件均命中；③ 用本地钩子与 CI 实跑确认 354 项被真实执行（而非合成 PASS）。
- **验收**：构造仅改 `ai300_core/backends.py` 的临时变更，门禁报告中 `UNIT-TESTS` 的 `file` 字段应为 `(测试套件)` 而非 `(代码路径)`。
- **变更面**：1 个策略 JSON + 1 个测试文件；不改 workflow，不需远端权限变更。

#### H-02 手动规范门的单测发现为 0（假绿）

- **现象**：`spec-pipeline-gate.yml:39` 执行 `python -m unittest discover -s tests -v`；测试目录已分为 `tests/gates`、`tests/seams`、`tests/contracts` 且无 `__init__.py`；本次实跑输出 `Ran 0 tests`，但作业退出码 0。
- **影响**：按需触发的深度校验给出"测试通过"的错误信号；同类命令仍写在 5 份治理文档中，可能误导后续维护者。
- **整改**：① workflow 改为 `python -m pytest -q`（与 `commit_gate_policy.json:62` 一致）；② 同步 `architecture-ci-cd.md:55`、`architecture-validation-standards.md:26`、`commit-gate.md:13,50`、`commit-gate-rollout.md:10,48`、`spec-pipeline-audit-report.md:149`；③ 增加"命令含 pytest 且不含 unittest discover"的架构不变量。
- **验收**：手动运行该 workflow，日志显示 354 passed / 11 subtests passed。
- **变更面**：1 个 workflow + 5 份文档 + 1 条 INV。

#### H-03 覆盖率、SAST、依赖漏洞与复杂度四维缺失

- **现象**：无 `pytest-cov` / `fail_under`；无 bandit、semgrep、pip-audit；无复杂度或重复率阈值；`PY-TYPE-OPTIONAL` 因 mypy 未安装且 `on_missing` 未实现而永远 WARN。
- **影响**：安全与质量只能依赖正则黑名单和人工审查，无法量化回归；存在"报告全绿但风险上升"的可能。项目含 live HTTP 攻击通道与 PyRIT 依赖，依赖漏洞面非零。
- **整改（分两步，避免一次性引入噪音）**：
  1. **先测量**：在 CI 增加 `pytest --cov=ai300_core --cov=scripts --cov-report=term-missing` 的**报告型**作业（不阻断），连续 2 周采集基线；按实测值下浮 5 个百分点设置 `fail_under`。
  2. **再设门**：将 `pip-audit`（`--disable-pip` 离线模式可选）加入 `architecture-governance.yml` 的周期作业，先 WARN 后 BLOCK；对 `SEC-*` 保留不可跳过语义；mypy 二选一——装入 `requirements` 并设阻断，或把策略改为 `warn_only: true` 如实反映。
- **验收**：覆盖率报告入库且有阈值；周期作业产出依赖漏洞报告；类型检查状态与策略声明一致。
- **变更面**：`requirements.txt`、`pyproject.toml`、既有 workflow 各 1 处；不新增流水线。

#### H-04 零人工批准下的策略漂移不可见

- **现象**：`required_approving_reviews=0`、`allow_auto_merge` 已开启；`apply_remote_policy.py --check` 仅由人工执行（无 workflow 调用）；CODEOWNERS 在 .github/CODEOWNERS:2 明示咨询性，`require_code_owner_reviews=false`。
- **影响**：所有合并仅依赖 5 项必需检查；一旦远端保护被手工改动或被覆盖，缺少自动发现机制，自动化门禁的效力会被静默削弱。这与用户长期采用的"0 批准 + 自动化门禁 + 变更后重新审计"策略并不冲突——缺失的是**持续审计**，不是批准数。
- **整改**：在 `architecture-governance.yml` 新增 `policy-audit` 作业（每周 cron，复用现有 `alert` 作业创建 issue 的模式），执行 `python scripts/branching/apply_remote_policy.py --root . --check`；失败即开 issue 并在 summary 输出 diff；**不自动 `--apply`**，避免凭据写权限。
- **验收**：人为修改远端一项保护设置后，周期作业在 1 周内产出 issue；恢复后 issue 自动关闭或注释闭环。
- **变更面**：1 个 workflow 新增 1 job + 1 份文档说明；不恢复人工批准门槛。

---

## 7. 可执行改进路线

| 阶段 | 事项 | 依赖 / 顺序 | 验收标准 |
|---|---|---|---|
| **P0（立即）** | H-01 修单测触发路径；H-02 修手动门测试命令与文档；H-04 加周期策略审计 | 三项互不依赖，可同批提交；按 `wip/* → 任务分支 → PR` 流程 | 构造核心代码变更触发真测；手动门 354 passed；策略审计有周期 issue 通道 |
| **P1（2–4 周）** | B-01 文档一致性；B-02 权限收敛；B-03 去重；B-04 跳过余量；B-05 配置语义 | B-01 与新 INV 同批；B-03 需先在 `governance-nondegradation-flow.md` 登记承接关系 | 文档与策略零冲突；job 级权限最小化；同脚本 PR 内仅一次；跳过余量 ≥2 |
| **P1（并行）** | H-03 覆盖率与安全扫描两步走 | 先报告型采集基线，再设阈值；不先设阈值 | 覆盖率阈值有实测依据；依赖扫描报告可见 |
| **P2（季度）** | B-06～B-11；action SHA 固定；发布流程设计评审 | 无发布目标前不建 `release.yml` | 规则口径统一；供应链加固有明确触发条件 |

**落地约束**：所有 P0/P1 变更均为本地策略、工作流、文档与测试修改，不引入新基础设施、不改变 0 人工批准策略、不降低既有阻断强度。每项须配套回归测试或 INV，防止再次漂移。

---

## 8. 范围外能力的前瞻设计（本次不实施）

仅当仓库出现真实发布目标（可部署产物、托管环境、版本对外分发）时，才按以下顺序引入单一 `release.yml`：

1. tag push → 复用 `tag-integrity` 的命名与祖先校验；
2. 复用 CI 全部门禁（不得另起一套检查）；
3. 构建产物并生成 SHA-256 清单与 SBOM；
4. 创建 GitHub Release，上传制品与校验清单；
5. 目标环境使用 `environment:` 配置审批与 secrets，部署后执行 smoke 测试；
6. 失败自动回滚至上一次成功版本，并写入 `rollback-log.jsonl`。

当前无部署目标、无 secrets、无 environment，提前引入只会重复旧审计 `P1-5` 的过度工程问题。

---

## 9. 验证命令备查

```bash
# 本次实跑（均在项目根 .venv 内）
.venv/Scripts/python.exe -m pytest
.venv/Scripts/python.exe scripts/quality/structure_gate.py --root . --all
.venv/Scripts/python.exe scripts/quality/architecture_consistency_gate.py --root .
.venv/Scripts/python.exe scripts/quality/spec_pipeline_gate.py --root . --quiet
.venv/Scripts/python.exe scripts/quality/skill-alignment/skill_alignment_gate.py --root . --quiet
.venv/Scripts/python.exe scripts/branching/apply_remote_policy.py --root . --check

# 高风险复现
.venv/Scripts/python.exe -m unittest discover -s tests          # H-02：Ran 0 tests
grep -n "trigger_paths" docs/agents/quality/commit_gate_policy.json  # H-01：无 ai300_core/

# 流水线事实源
gh api repos/hmbphxkw76-byte/ai300/actions/workflows --jq '.workflows[]|{name,state,path}'
gh api repos/hmbphxkw76-byte/ai300/branches/main/protection
```

---

## 10. 评估边界

- 本报告评估**治理体系与流水线配置**，不替代对 `ai300_core` 业务逻辑的安全性审计，也不覆盖研究快照 `docs/research/runs/**` 中的只读证据。
- "当前范围外"判定依据：仓库无 Dockerfile、无 publish/deploy 步骤、无 `release:` 触发、无 secrets 与 environment（`docs/agents/reports/ci-cd-audit-20261203.md:5` 与本次全量检索一致）。
- 所有改进建议均给出具体文件、命令与验收判据；未提出需要新增人力审批或改变长期 0 批准策略的建议。
