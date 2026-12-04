# CI/CD 流程梳理与整合优化报告

> **状态**：historical（L4 变更记录）｜**主题**：—｜**现状权威**：`docs/agents/quality/architecture-ci-cd.md`
> **索引**：`docs/README.md` §4。本文是 2026-12-03 的优化过程记录，不作为当前 CI 配置依据。

> 生成日期：2026-12-03。范围：`.github/workflows/**` 全部 10 条流水线、`commit_gate_policy.json` 的 L6 治理门、本地 Git 钩子。
> 优化原则：覆盖范围不缩小（`docs/agents/quality/governance-nondegradation-flow.md` §3），同一规则只在一个主执行点产生阻断，其余入口只生成报告或按需诊断。

## 1. 优化前基线

| 流水线 | 原触发 | 原职责 | 问题 |
|---|---|---|---|
| `branch-guard.yml` | PR + push | 分支名、提交格式、冲突、标签 | 正常，保留 |
| `commit-gate.yml` | PR + push | L0–L6 全部门禁，必需检查 | L6 含 `LEGACY-STRUCTURE`，与结构门形成双入口 |
| `structure-gate.yml` | 仅 dispatch | 结构报告 | 不参与 PR 阻断，结构校验只能间接通过 L6 生效，可见性差 |
| `portability.yml` | PR（路径过滤）+ push main + 周 + 手动 | 三 OS 矩阵、可移植性、路径、研究门 | 与 L6 `LEGACY-PATHS/PORTABILITY` 及 `research-gate.yml` 重复 |
| `architecture-governance.yml` | PR/push（路径）+ 周 + 手动 | 架构一致性、设计对齐、告警 | 无目录健康度周期扫描 |
| `skill-alignment-gate.yml` | 所有 PR + push | 技能对齐门 + pytest 契约测试 | 与 L6 `LEGACY-SKILL-ALIGNMENT` 重复，且无关 PR 也启动 |
| `spec-pipeline-gate.yml` | 仅 dispatch | 对齐门 + `--with-repo-gates` | 手动时重复执行路径门与结构门 |
| `design-alignment.yml` | 仅 dispatch | 设计对齐报告 | 正常，保留 |
| `research-gate.yml` | 仅 dispatch | 路径检查 + 研究治理门 | 路径检查与 `portability.yml`、L6 重复 |
| `research-to-design-sync.yml` | push `docs/research/**` | 变更分类与 Issue 通知 | 正常，保留 |

## 2. 本次变更

### 2.1 结构校验提升为显式必需检查

- `structure-gate.yml`：由 dispatch-only 改为 **PR（4 类事件）+ push + dispatch**，作业名 `directory-structure / verify`。
- `branch_policy.json::required_checks` 新增该作业名；失败时在 PR 汇总中直接输出 `structure-report.md` 整改指引。
- `commit_gate_policy.json`：从 L6 `rules` 与 `legacy_checks` 移除 `LEGACY-STRUCTURE`，消除 CI 中同一脚本的第二次执行。
- `.githooks/pre-commit`：显式调用 `structure_gate.py --staged`，本地阻断能力不退化。

### 2.2 重复检查合并与触发收敛

| 重复项 | 处置 | 覆盖承担者 |
|---|---|---|
| `research-gate.yml` 的 `check_paths.py` | 从该作业移除 | L6 `LEGACY-PATHS`（PR/push）+ `portability.yml` 三 OS 矩阵 |
| `spec-pipeline-gate.yml --with-repo-gates` | 改为只跑规范流水线对齐 | L6 `LEGACY-PATHS`、`LEGACY-STRUCTURE` 已移除，改由 `directory-structure / verify` 承担 |
| `skill-alignment-gate.yml` 全量 PR/push | 增加路径过滤，仅技能相关变更触发 | L6 `LEGACY-SKILL-ALIGNMENT` 仍覆盖所有技能相关变更；pytest 契约测试保留在专项作业 |
| L6 层清单缺 `LEGACY-ARCH-CONSISTENCY` | 补入 `layers[L6].rules` | 修复策略漂移，与 `INV-CI-003` 一致 |

### 2.3 周期治理合并

- `architecture-governance.yml` 新增 `directory-health / scan` 作业， Cron `0 3 * * 1`（周）与 `0 4 1 * *`（月）共用同一实现，不新增独立流水线。
- 作业运行 `scripts/quality/directory/health_gate.py`，刷新 `directory-health-report.{json,md}` 与 `directory-remediation.jsonl`，上传证据产物。
- 路径过滤新增目录规范、策略与校验器路径，使规范变更能即时触发全量健康扫描。

## 3. 覆盖不退化证明

| 原检查 | 优化后执行点 | 阻断强度 |
|---|---|---|
| 目录/命名/平铺/归属 | `directory-structure / verify`（必需检查）+ pre-commit | 不变量：本地与 CI 同时阻断 |
| 可移植性与路径引用 | L6 `LEGACY-PORTABILITY`、`LEGACY-PATHS` + `portability.yml` 矩阵 | 不变量：静态 + 三 OS 真实执行 |
| 研究治理 | L6 `LEGACY-RESEARCH`（路径过滤）+ `research-gate.yml` + 矩阵 | 不变量：PR 阻断 + 按需报告 |
| 技能架构对齐 | L6 `LEGACY-SKILL-ALIGNMENT` + `skill-alignment-gate.yml`（路径过滤，含 pytest） | 不变量：PR 阻断 + 契约测试 |
| 规范流水线对齐 | L6 `LEGACY-SPEC-PIPELINE` + dispatch 专项作业 | 不变量：PR 阻断 + 按需深度报告 |
| 架构一致性 | L6 `LEGACY-ARCH-CONSISTENCY` + `architecture-governance.yml` | 不变量：PR 阻断 + 周期告警 |

## 4. 效率收益

1. **CI 脚本调用次数下降**：结构门在每个 PR 由两次降为一次；`research-gate.yml` 与 `spec-pipeline-gate.yml` 各减少一次重复脚本调用；`skill-alignment-gate.yml` 对无关 PR 不再启动完整作业。
2. **checkout/setup-python 次数下降**：技能对齐作业由全量 PR 收敛为路径过滤触发。
3. **周期作业复用**：周/月目录健康扫描复用 `architecture-governance.yml` 的权限与告警体系，不新增流水线与令牌权限。
4. **无新增必需检查开销净增**：结构门虽新增一个必需检查，但同时从 `commit-gate / verify` 中移除 `LEGACY-STRUCTURE` 子步骤，总执行量下降且失败定位更明确。

## 5. 验证

- `INV-CI-001`：新增必需检查 `directory-structure / verify` 必须映射到工作流作业——由架构一致性门自动验证。
- `INV-CI-004`：锁定规范流水线手动门必须使用 `python -m pytest` 且不得残留 `unittest discover`（H-02）。

## 6. 本轮决策记录（2026-12-03）

- **H-04 周期策略审计**：`architecture-governance.yml` 新增 `policy_audit` 与 `policy_alert` 两个作业，复用已有每周 cron（`0 3 * * 1`）；只执行 `apply_remote_policy.py --check`，禁止自动 `--apply`，不授予 `contents: write`。远端实触发验收需用户明确授权，未授权时仅完成本地静态验证。
- **B-11 action SHA 固定**：个人仓库暂缓固定 SHA 与 Dependabot 接入，理由是当前无部署目标、无外部写授权；供应链加固触发条件为出现真实发布目标或与外部仓库协同时，作为独立 PR 实施。
- **H-03 第二步**：覆盖率阈值 `fail_under` 与 `pip-audit` 阻断属于证据前置项，须先完成连续 2 周报告型基线采集；当前仅落地报告型作业，未设置任何无依据阈值。
- `INV-AUDIT-003`：锁定整改台账字段（责任人、优先级、截止时间）。
- `INV-POLICY-001`：锁定深度硬上限与规范文档一致。
- 本地复核命令：`python scripts/quality/architecture_consistency_gate.py --root . --quiet`。

## 7. 偏差闭环（2026-12-03 第二轮）

- **H-04 本地化验收**：`apply_remote_policy.py` 新增离线 `--fixture <path>` 模式（与 `--apply` 互斥、不调用 `gh`、不写远端），并把判定收敛到单一 `finish()`；新增 `tests/gates/test_apply_remote_policy.py` 覆盖分支保护、版本标签 ruleset、wip ruleset 三类共 7 组漂移，以及 fixture 模式退出码 0/1/2。远端实触发验收仍需改动远端设置，未执行。
- **H-03 证据链**：`architecture-governance.yml` 新增 `supply_chain_audit`（`pip-audit`，退出非 0 仅 `::warning`，不阻断）；覆盖率作业改用 `scripts/quality/collect_coverage_baseline.py`，把 `{ts, commit, targets, pytest_exit, coverage_percent}` 追加到 `docs/agents/reports/coverage-baseline.jsonl`，未设 `fail_under`。`mypy` 增补 `warn_only: true` 并由 `commit_gate.py` 读取该字段，声明与实现一致。
- **spec-pipeline G0/G1**：`spec_pipeline_policy.json` 注册 `cicd-governance-assessment` 实例，源为 `docs/agents/reports/ci-cd-governance-assessment-20261203.md`，逐字冻结副本与台账位于 `docs/agents/quality/`；`spec_pipeline_gate.py --instance cicd-governance-assessment` 14 项全 PASS。**停在 G1**，G2 及之后需独立授权。
- 本轮验证：`pytest` 397 passed + 15 subtests；结构门 2625 检查 0 阻塞；路径门 3299 文件 0 违规；架构 27/28（0 阻断）；spec 56 检查 0 阻断；技能 16/16；目录健康 100%；远端策略 3 PASS。
