# 治理不降级精简流程（个人开发者版）

> **状态**：active（L1，现行）｜**主题**：治理不降级判定
> **索引**：`docs/README.md` §4｜**校验**：`python scripts/quality/docs_registry_gate.py --root .`

## 1. 原则定义

“治理不降级”指：**移除的是重复执行与空转节点，不是判定规则、风险防控或审批链路**。每条被移除的管控必须由保留节点以相同或更严格的触发条件承接，且证据可追溯。

判定式：

```text
精简前治理覆盖集合 ⊆ 精简后治理覆盖集合
且
每项的触发事件集合不缩小（可由更靠近源头的门禁承接）
```

## 2. 保留的治理节点与输入输出

| 节点 | 触发 | 输入 | 输出 | 责任主体 | 时效 |
|---|---|---|---|---|---|
| 本地提交门禁 `pre-commit` | `git commit`（wip 分支） | 暂存区 diff | 通过 / 拦截 + `commit-gate-report.*` | 开发者 | ≤30 秒 |
| 本地推送门禁 `pre-push` | `git push` | `origin/main..HEAD` 提交区间 | 通过 / 拦截 + 报告 | 开发者 | ≤2 分钟 |
| `CI / branch-name` | 每次 PR | PR 源/目标分支名 | 分支合规判定 | CI | ≤1 分钟 |
| `CI / commit-format` | 每次 PR | PR 提交区间 | 提交格式与线性历史判定 | CI | ≤1 分钟 |
| `CI / merge-conflict` | 每次 PR | PR HEAD vs `origin/main` | 冲突预检判定 | CI | ≤1 分钟 |
| `CI / commit-gate / verify` | 每次 PR/push | 提交区间 + 策略文件 | L0–L6 全量门禁判定（含 `LEGACY-ARCH-CONSISTENCY`） | CI | ≤2 分钟 |
| `CI / architecture-governance` | `docs/design/**` 变更、每周、手动 | 契约注册表 + 设计文档 | 一致性报告与偏差告警 Issue | CI | ≤10 分钟 |
| `CI / portability` 三 OS 矩阵 | 平台敏感路径 PR、main 推送、每周一、手动 | 启动器/配置/工作流变更 | 三 OS 启动与编码验证报告 | CI | ≤3 分钟 |
| 远端分支保护 | 合并前 | 5 项 required checks + 0 人工批准 + 会话解决 + 周期策略审计 | 允许 / 拒绝合并 | GitHub 自动化门禁 | 实时 / 每周审计 |
| 设计审批 `design_guard` | 设计文档变更 | 更新计划 JSON | request / receipt / 审计 | 开发者本人 | 默认 86400 秒超时 |
| 本地明文报告封存 | 考试报告生成后 | `evidence/scenarios/*.local.*` | 哈希封存 + verify 结论 | 开发者 | 按需 |

## 3. 被移除/降频节点与等价承接

| 原节点 | 处理 | 承接点 | 触发条件对比 | 结论 |
|---|---|---|---|---|
| `structure-gate`（PR/push 触发 + required check） | 双通道承接（2026-12-04 F3 修正陈述） | pre-commit 显式 `structure_gate --staged` + `structure-gate.yml` 每次 push/PR（`LEGACY-STRUCTURE` 死分支已随 F3 删除：policy 无此条目，原行号 L436–437 永不执行） | 原 `**`；现 `**`，一致 | 不降级，覆盖更强（治理增强） |
| `research-gate`（PR/push） | 降为手动 | `LEGACY-PATHS` + `LEGACY-RESEARCH` | 原 `docs/research/**`；现相同 | 不降级 |
| `design-alignment`（PR/push/release） | 降为手动 | `LEGACY-DESIGN-ALIGN`（`docs/research/**`、`docs/design/**`） | 一致 | 不降级 |
| `spec-pipeline-gate`（PR/push/release） | 降为手动 | `LEGACY-SPEC-PIPELINE` | 一致 | 不降级 |
| `portability` 每次 PR | 收窄到平台敏感路径 + 定时 | `LEGACY-PORTABILITY` + `LEGACY-PATHS` 每次 PR；真实三 OS 保留在路径触发/定时 | 静态检查仍每次 PR | 不降级 |
| `research-to-design-sync` 的 PR `classify` | 删除 PR 触发 | 无（原 PR 下就是空 job） | 下游均要求 push | 无治理损失 |
| `enhancement-sync` 自动写 design 并 push | 删除 job | 本地 `design_guard` 审批链 + `commit-gate` 对齐门 | 更严格 | **治理增强** |
| CI 内 `design_guard submit` | 删除 | 本地 `submit/approve/execute` 单一入口 | 审批凭证可本地验证 | **治理增强** |

### 3.1 本次优化承接登记（2026-12-03）

| 变更 | 原阻断入口 | 唯一主执行点 | 承接证据 | 结论 |
|---|---|---|---|---|
| B-03 设计对齐 | `design-alignment.yml` PR/push | L6 `LEGACY-DESIGN-ALIGN` | 专项门仅手动运行；PR 侧仍阻断 | 不降级 |
| B-03 研究治理 | `research-gate.yml` PR/push | L6 `LEGACY-PATHS` + `LEGACY-RESEARCH` | 专项门仅手动运行；PR 侧仍阻断 | 不降级 |
| B-03 架构一致性 | `architecture-governance.yml` consistency 在 PR 运行 | L6 `LEGACY-ARCH-CONSISTENCY` | 作业增加 `if: github.event_name != 'pull_request'`，仅周期/手动报告 | 不降级 |
| B-03/B-09 可移植性静态检查 | `portability.yml` 矩阵内三个静态步骤 | L6 `LEGACY-PORTABILITY` / `LEGACY-PATHS` / `LEGACY-RESEARCH` | 三 OS 矩阵仅保留真实启动器 smoke | 不降级 |
| B-04 跳过上限 | `max_skips=2` | 过渡 `max_skips=4` + 强制理由 | 到期日 2026-12-31，清偿 MD-FENCE/PY-STYLE 存量债务后恢复 2 | 限时例外，非永久降级；2026-12-04 起机器化承载：策略声明 `expires_at`/`expires_to`，`commit_gate.effective_max_skips()` 到期自动恢复 2，不依赖人工记忆 |

## 4. 保留的核心规则条款

1. 分支：仅 `feature|bugfix|hotfix|release|docs|chore|refactor|test/<name>` 可推送；`wip/*` 仅本地。
2. 提交：Conventional Commits，主题 ≤72，禁止 merge commit，允许 fixup。
3. 分支保护：0 人工批准（个人仓库长期策略）、会话解决、线性历史、strict、管理员同样受限；自动化必需检查不可降级；合并策略 squash/rebase。
4. 密钥：`SEC-SECRETS` 全量扫描；`@target-value-observed` 仅在取证报告行放行并审计位置（不含值）。
5. 路径：禁止外部绝对路径与跨项目引用；研究来源逐字哈希校验。
6. 结构：目录命名、层级、文件命名；生成目录有明确豁免。
7. 研究：4 个运行包六工件齐全，来源哈希与 manifest 一致。
8. 规范流水线：源模板、冻结副本、条款台账、量化指标漂移即失败。
9. 设计：design 文档变更必须有有效审批凭证且哈希匹配。
10. 标签：`vMAJOR.MINOR.PATCH` 且提交在 `main` 历史中；wip 分支禁止远端推送。
11. 考试明文：仅在 `evidence/scenarios/*.local.*`，不入库、不推送，封存后可校验防覆盖。
12. 架构文档：设计契约与跨文件不变量漂移即阻断；定时审计失败生成去重告警并跟踪闭环。

## 5. 时效与异常处理

| 异常 | 处理 | 时效 |
|---|---|---|
| 门禁失败 | 本地修复后重跑；CI 报告作为唯一依据 | 当次提交/PR 内 |
| 审批挂起 | 开发者本地 `approve` 或 `reject`；超时作废 | 86400 秒 |
| 研究哈希漂移 | 运行重基准脚本并写审计，不改证据正文 | 当次 PR 内 |
| 凭据被推送保护拦截 | 明文报告改走本地提交平台，不绕过远端保护 | 当次发布前 |
| 明文报告疑似被覆盖 | `seal_scenarios_evidence.py verify` 拦截，确认后 `--rotate` | 提交场景平台前 |
| 配置与远端不一致 | `apply_remote_policy.py --apply` 后 `--check` 复核 | 配置变更当次 |

## 6. 效率预期

> **历史快照（GE-06 标注，2026-12-08）**：下表为 2026-12-05 B-03 批次裁决时点数据，机器可核现状以 `.github/workflows/` 实况与 policy JSON 为准（GE-01 合并后 workflow 共 10 个）。

| 指标 | 精简前 | 精简后 |
|---|---:|---:|
| 常规 PR 触发 workflow | 8 | 2 |
| 必需 check context | 5 | 5 |
| research/structure/spec/design 重复执行 | 2–3 次 | 1 次 |
| CI 写仓库权限 | 1 个 job | 0 |
| 无超时 job | 全部 | 0 |

## 7. 验证清单

> **历史快照（GE-06 标注，2026-12-08）**：本清单为 2026-12-05 B-03 批次验证口径（时点 12 个 workflow、4 个手动降频）；GE-01（2026-12-08）后 3 个手动 workflow 已删除并入 governance-reports.yml，workflow 总数为 10。

- [ ] 全部 workflow（以 `.github/workflows/*.yml` 实际数量为准，2026-12-05 时点为 12 个）均已核对 trigger、permissions、timeout、artifact 条件
- [ ] 4 个手动 workflow 不再在 PR/push 触发
- [ ] `commit-gate` 的 legacy 门 `when` 条件与原独立 workflow 路径过滤一致
- [ ] `branch_policy.required_checks` 与远端保护一致
- [ ] `research-to-design-sync` 无 `contents: write`、无 `git push`
- [ ] 本地 28+ 单元测试、结构/路径/环境/规范/研究门全绿
- [ ] PR 必需检查全绿；合并后本地与远端 `0 0` 同步
- [ ] 连续 PR 观察无管控盲区

## 8. 回滚

1. 恢复 workflow 文件与 `branch_policy.json` 到前一提交。
2. 执行 `python scripts/branching/apply_remote_policy.py --root . --apply` 与 `--check`。
3. 恢复被降频 workflow 的 PR/push 触发。
4. 重新验证一个 PR 全绿。

## 9. 零命中规则退役通道（子方案 B，2026-12-09）

> 本节定义**候选产生与审批流程**，不直接删除任何规则。任何实际删减须经独立 PR，
> 并遵守 §1 不降级不变式（覆盖集合 ⊆，触发事件集合不缩小）。

### 9.1 候选判据

1. **数据源**：`docs/agents/reports/gate-rule-hits.jsonl`（append-only，由
   `scripts/quality/record_gate_hits.py` 显式调用写入；审计脚本只读消费）。
2. **零命中**：连续 **2 期**月度审计报告中某规则 `hits=0`（报告由
   `scripts/quality/governance_nondegradation_audit.py` 生成，附录列出 L6 每规则计数）。
3. **入队**：零命中规则自动列为退役候选，写入当期报告；**候选 ≠ 退役**，不自动改策略。

### 9.2 退役审批（唯一路径）

候选 → 人工裁定 → PR 修改 `docs/agents/quality/commit_gate_policy.json` → 门禁全绿 → merge。
PR 描述须含：

| 字段 | 要求 |
|---|---|
| 规则 ID | 精确到 `LEGACY-*` 单条 |
| 不降级判定表 | 精简前/后覆盖集合逐条比对，证明 ⊆ |
| 触发事件集合 | 证明不缩小；若由更靠前门禁承接，写明承接点 |
| 承接证据 | 承接门禁的 workflow 路径或 commit-gate 规则 ID |
| 复检计划 | 下一期审计自动复检的判据 |

**永不退役**：`SEC-*`、`SCOPE-*`、`CM-*`（安全/范围/提交规范底线）与所有
`L0`–`L5` 规则；退役通道仅面向 `L6 LEGACY-*` 且满足 §9.1 者。

### 9.3 复检

退役后下一期审计报告须记录复检回执（规则已移除 + 覆盖集合不变式仍成立）；
若复检发现覆盖缺口，按 §8 回滚并在台账追加 `event=revert` 行。
