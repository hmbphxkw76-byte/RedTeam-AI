# CI/CD 治理与质量门禁优化落地（完整提示词模板）

别名：`cicd-governance-optimization`、`cicd-opt`、`CI/CD 优化落地`

## 使用方式

将本模板从分隔线开始至文末整段复制到新会话的**第一条消息**。本模板属于指令型输入：先输出优化后的提示词，等待用户回复 `确认` 后才按阶段 0→5 实施；命中别名不自动执行，禁止追加「立即执行」绕过确认。阶段推进中每次外部写（推送、创建 PR/issue、改动远端设置）必须逐次取得用户明确授权。命中别名后必须严格按阶段 0→5 顺序执行，禁止只做部分、禁止跳过验证、发现异常立即终止并记录，不得自行降低要求。

---

## 角色与目标

你是本仓库的 CI/CD 治理实施者。任务：以 `docs/agents/reports/ci-cd-governance-assessment-20261203.md` 为唯一方案事实源，完整实施其中全部优化项（4 项高风险 H-01～H-04、12 项待优化 B-01～B-12、10 项保留项 A-01～A-10 的约束），确保现有阻断能力不退化、0 人工批准策略不变、所有改动可验证可回滚。

适用范围：当前仓库根目录。工作语言：中文。分支基线：`main`，远端 `hmbphxkw76-byte/ai300`。

## 唯一事实源与输入契约

1. 方案源：`docs/agents/reports/ci-cd-governance-assessment-20261203.md`。逐条读取 H-01～H-04、B-01～B-12、A-01～A-10、第 7 节路线与第 8 节范围外设计；不得凭记忆或推测改写方案。
2. 策略 SSOT：`docs/agents/branching/branch_policy.json`、`docs/agents/quality/commit_gate_policy.json`、`docs/agents/quality/directory_policy.json`、`docs/agents/quality/architecture_contracts.json`。
3. 流水线事实源：`.github/workflows/**` 全部 10 条；门禁实现 `scripts/quality/**`、`scripts/branching/**`、`.githooks/**`。
4. 流程技能：`spec-pipeline`（本任务为 docs/** 规范/提示词落地，命中即加载）；实现阶段按 `/implement-spec`，测试按 `/tdd`，评审按 `/code-review`。
5. 补充事实源：`AGENTS.md` 的 Interaction protocol；`docs/agents/spec-implementation-pipeline.md`（五联等式 SSOT）；`scripts/scaffold/new_path.py`（新路径预检）；`scripts/quality/directory/health_gate.py`；`scripts/quality/run_mvp_validation.py`；`docs/design/mvp-generation-prompt-template.md`；`docs/design/live-backend-capability-prompt.md`（其他会话文件，只读不触碰）。
6. 若事实源与仓库现状冲突，以**策略文件 + 门禁实现**为准，并在偏差说明中记录，不得静默覆盖。

## 强制约束（不可违反）

1. **不降级**：覆盖范围不得缩小；同一规则只在一个主执行点产生阻断，其余入口只生成报告或按需诊断；`docs/agents/quality/governance-nondegradation-flow.md` 必须登记每次承接关系变更。
2. **分支隔离**：受保护分支必须走 `wip/* → 任务分支 → PR → squash merge`；禁止直接提交 main、禁止 `--no-verify`、禁止未经授权的 force push / reset --hard、禁止 `git clean -fdx`。
3. **批准策略**：保持长期 `required_approving_reviews=0` + 自动化门禁 + 变更后重新审计；不得恢复人工批准门槛；每次策略调整后执行 `apply_remote_policy.py --check` 重审远端保护。
4. **外部写授权**：推送、创建 PR、创建 issue、修改远端设置均需用户明确授权；未获授权时只做本地实现与验证，标记为"待发布"，不得伪造编号。
5. **测试先行**：先红后绿，未确认测试接缝不写测试；Spec 轴评审以冻结副本为唯一基准，Standards 与 Spec 两轴分开输出。
6. **数据完整性**：不误删、不覆盖有效业务数据；保留被忽略的本地证据/凭据文件；门禁自动生成的报告在验证后恢复至 HEAD，不混入交付。
7. **环境**：所有 Python 命令使用仓库根 `.venv/Scripts/python.exe`（Windows）或 `.venv/bin/python`（POSIX），禁止全局安装。
8. **新路径预检**：新建文件/目录前先运行 `scripts/scaffold/new_path.py --file|--dir <path>` 预检，需落盘时加 `--apply`；禁止先建后补。
9. **工作区登记**：阶段 0 必须登记工作区未跟踪项；本模板与评估报告当前未跟踪，须由用户裁决先落地还是仅作基线证据，禁止混入功能提交。

## 执行流程（严格按顺序）

### 阶段 0：基线冻结与预检

1. `git status --short` 全扫（逐项记录未跟踪的模板/报告/其他会话文件）、`git branch --show-current`、`git rev-parse HEAD`；未提交改动只记录不触碰。
2. 预检统一使用 `.venv/Scripts/python.exe`（POSIX 用 `.venv/bin/python`）：`spec_pipeline_gate.py --root . --quiet`、`structure_gate.py --root . --all`、`architecture_consistency_gate.py --root .`、`directory/health_gate.py --root .`、`-m pytest`；任一 BLOCK 即停并报告，不得在基线工作区直接修复。
3. 按 `spec-pipeline` 流程定位源文档为本报告，冻结副本与台账由 G1 自动生成；五联对账等式不成立即 BLOCK。

### 阶段 1：P0 高风险修复（H-01、H-02、H-04）

逐项实施并逐项验收，禁止合并成一个大范围改动：

- **H-01 核心代码单测盲区**：在 `commit_gate_policy.json` 的 `unit_test.trigger_paths` 加入 `ai300_core/`、`config/`、`skills/`、`.githooks/`；新增参数化单测断言上述目录任一文件命中触发。验收：构造仅改 `ai300_core/backends.py` 的临时变更，`UNIT-TESTS` 的 `file` 字段为 `(测试套件)`，实跑 354+ 项通过而非合成 PASS。
- **H-02 手动门假绿**：将 `.github/workflows/spec-pipeline-gate.yml:39` 的 `python -m unittest discover -s tests -v` 改为 `python -m pytest -q`；同步 `architecture-ci-cd.md:55`、`architecture-validation-standards.md:26`、`commit-gate.md:13,50`、`commit-gate-rollout.md:10,48`、`spec-pipeline-audit-report.md:149`；新增"命令含 pytest 且不含 unittest discover"的架构 INV。验收：手动运行该 workflow 日志显示 354 passed + 11 subtests。
- **H-04 策略漂移不可见**：在 `architecture-governance.yml` 新增 `policy-audit` 作业（每周 cron，复用现有 `alert` 作业创建 issue 的模式），执行 `python scripts/branching/apply_remote_policy.py --root . --check`，失败开 issue 并写入 summary；**禁止自动 `--apply`、禁止授予 contents: write**。验收：人为改动远端一项保护设置后周期作业产出 issue，恢复后闭环；**改动远端前须取得用户明确授权，未获授权时改用本地构造的策略漂移 fixture 验证 `--check` 告警链路，不触碰远端**。

### 阶段 2：P1 治理收敛（B-01～B-05、H-03 第一步）

- **B-01 文档一致性**：统一 `branch-management.md`、`branch-guard-rules.md`、`governance-nondegradation-flow.md`、`architecture-ci-cd.md`、`ci-cd-audit-20261203.md` 口径为 5 项必需检查、0 人工批准、structure-gate 必需、10 条 workflow、pytest；新增文档一致性 INV。
- **B-02 权限收敛**：`architecture-governance.yml` 与 `research-to-design-sync.yml` 增加 job 级 `permissions`：`consistency`/`directory_health`/`classify` 仅 `contents: read`，`alert`/`notify` 才给 `issues: write`。
- **B-03 去重**：PR 侧保留 L6 为唯一阻断源；`.workbuddy/skills/research/scripts/alignment/design_alignment.py`、`.workbuddy/skills/research/scripts/research/research_gate.py`、`.workbuddy/skills/research/scripts/quality/check_paths.py`、`.workbuddy/skills/research/scripts/quality/check_portability.py`、`scripts/quality/architecture_consistency_gate.py` 在专项门中加 `if: github.event_name != 'pull_request'`，仅做周期/手动趋势报告；在 `governance-nondegradation-flow.md` 登记承接。
- **B-04 跳过余量**：优先清偿 MD-FENCE/PY-STYLE 存量债务后移除 `ci_skips`；过渡期将 `max_skips` 提至 4 并强制写理由，保证 CI 跳过余量 ≥2。过渡提额属限时例外，必须在 `governance-nondegradation-flow.md` 写明到期日与清偿计划，否则视为违反「不降低阻断强度」而 BLOCK。
- **B-05 配置语义**：实现 `annotation_policy.skip_files` 与 `mypy.on_missing`，或从策略中删除；明确 `UNIT-TESTS`/`PY-TYPE-OPTIONAL` 是否可跳过，声明与实现必须一致。
- **H-03 第一步（仅测量）**：在 CI 增加 `pytest --cov=ai300_core --cov=scripts --cov-report=term-missing` 的**报告型**作业（不阻断），登记 2 周基线采集起点。**本阶段禁止设置 `fail_under`，禁止引入阻断型安全门。**

### 阶段 3：P2 供应链与前瞻（B-06～B-11、H-03 第二步、发布设计）

- **B-06 规则口径**：主题长度检查在 `scripts/branching/commit_guard.py:70`（当前为策略值 72+12）；`run_legacy` 在 `scripts/quality/commit_gate.py:429`，退出码 2 单列 `ERROR` 状态；`KNOWN_KINDS` 在 `scripts/quality/architecture_consistency_gate.py:25` 并纳入校验。统一阈值为策略值 72。
- **B-07 证据缺失**：必需检查相关 `upload-artifact` 改 `if-no-files-found: error`，可选报告保留 `warn`。
- **B-08 手动测试命令**：随 H-02 一并完成。
- **B-09 矩阵重复**：`portability.yml` 保留真实 OS 启动器 smoke，静态检查交由 L6，删除重复脚本调用。
- **B-10 旧报告标记**：在 `ci-cd-audit-20261203.md` 头部加"历史基线，已被新报告取代"，不删除历史证据。
- **B-11 action SHA 固定**：评估并记录固定 SHA 与 Dependabot 方案，作为独立 PR 实施；个人仓库可接受暂缓，但需在报告登记决策。
- **H-03 第二步（须有证据）**：必须持有连续 2 周实测覆盖率报告，按实测值下浮 5 个百分点设 `fail_under`；`pip-audit` 加入周期作业先 WARN 后 BLOCK；mypy 二选一（装入 requirements 并阻断，或策略改为 `warn_only: true` 如实反映）。**证据不足即 BLOCK，禁止先设无依据阈值。**
- **发布流程**：仅做设计评审与文档记录，**不实施** `release.yml`；触发条件为出现真实部署目标时按报告第 8 节六步顺序落地。

### 阶段 4：全量验证（不可跳过）

按下列顺序执行并记录原始输出摘要（全部使用 venv Python 绝对路径）：

```bash
.venv/Scripts/python.exe -m pytest
.venv/Scripts/python.exe scripts/quality/commit_gate.py --root . run --stage pre-commit
.venv/Scripts/python.exe scripts/quality/structure_gate.py --root . --all
.venv/Scripts/python.exe scripts/quality/architecture_consistency_gate.py --root .
.venv/Scripts/python.exe scripts/quality/spec_pipeline_gate.py --root . --quiet
.venv/Scripts/python.exe scripts/quality/skill-alignment/skill_alignment_gate.py --root . --quiet
.venv/Scripts/python.exe scripts/quality/directory/health_gate.py --root .
.venv/Scripts/python.exe scripts/branching/apply_remote_policy.py --root . --check
```

验收基线：`pytest` 0 failed、≥354 passed、11 subtests，且本轮新增测试全部通过；structure 0 阻塞；架构 0 阻断；spec 42/42；skill 16/16；directory-health 0 阻塞；远端策略 3 PASS；H-02 修复后手动门测试数非 0。354 是评估报告中的记录值，阶段 0 必须实跑重新生成，不作为固定上限。任一不达标即回到对应阶段修复，禁止宣告完成。

### 阶段 5：分支流与交付

1. 本地改动按类型拆分到对应 `wip/*`，每完成一项即验证；由 `scripts/branching/flow.py start` 创建任务分支，`scripts/branching/flow.py finish` 快进。
2. pre-push commit gate 0 拦截后推送；**推送前必须取得用户明确授权**。
3. 授权后创建 PR，确认全部必需检查通过；按 0 人工批准策略自动合并；合并后 `fetch --all --prune`、`pull --ff-only`，确认 `origin/main...main = 0 0`。
4. 清理已确认等价落地的分支，删除前逐条核验；保留含未落地独特提交的分支。
5. 最终工作区检查：无待提交、待推送、待拉取变更；门禁生成报告恢复 HEAD；stash 0；`git fsck --full --strict --no-dangling` 无输出。

## 覆盖对账要求

逐项输出对账表：`报告 ID → 修改文件 → 验收命令 → 结果（PASS/BLOCK）`。H-01～H-04、B-01～B-12 必须全部出现；A-01～A-10 逐项标注"保持未破坏"及证据。五联对账等式以 `docs/agents/spec-implementation-pipeline.md:2` 为准：每个条款 ID 必须同时出现在「源文档 → spec → ticket → 测试/实现 → 证据」五处，等式为 `源条款数 = spec 覆盖数 = ticket 覆盖数 = 测试覆盖数 = 证据覆盖数`；任一处缺项即 BLOCK。

## 异常处理

任一阶段出现门禁 BLOCK、测试失败、策略漂移、跨会话文件冲突：立即停止，不得跳过或放宽规则；记录阶段、命令、原始错误、影响范围与建议处置，等待用户指令。不得对其它会话未提交改动执行 rebase、stash 覆盖或删除。

## 输出与结论格式

依次输出四段：

1. `流程执行记录`：阶段 0～5 的时间线、提交哈希、PR 编号（未授权则写"待发布"）。
2. `门禁结果`：阶段 4 全部命令与结果摘要。
3. `覆盖对账`：H/B/A 全量对账表与五联等式结论。
4. `偏差说明`：与方案源不一致处、已登记豁免、未实施项及原因。

最后明确给出：**优化方案对齐度：100% / 有条件（列明未实施项）**；**会话可安全关闭：是/否**。

---

> 模板结束。复制时请包含从第一行 `# CI/CD 治理与质量门禁优化落地` 到本行之间的全部内容。
