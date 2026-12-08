# CI/CD 质量门禁配置方案（蓝图留档）

> **状态**：active（L4，历史蓝图留档：2026-12-08 C3 确认后按 `docs/README.md` §8.2 迁入；GE-01/GE-05 与本批次落地，GE-02/GE-03/GE-04 已由阶段 1/2 工作单 PR #270 实施（两脚本与 REG-TOPIC-DRIFT 均已交付），落点见 §4）｜ **主题**：CI/CD 门禁配置蓝图记录 ｜ **登记**：docs_registry.json ｜ 现行权威：`docs/agents/quality/architecture-ci-cd.md`
> **三要素**：每表含执行标准（触发/命令）、校验规则（阻断行为）、责任边界（RACI）。

## 1. Workflow 目标态清单（12 → 10，GE-01）

| Workflow | 现行触发 | 目标态 | 执行命令（核心） | 阻断行为 | 实测耗时 | 责任 |
|---|---|---|---|---|---|---|
| commit-gate | PR/push 必需检查 | 不变 | docs_registry_gate → protocol_sync_check → commit_gate run | L0–L6 任一违规阻断 | 15–26s | CI(A)/开发者(R) |
| structure-gate | push/PR | 不变（增量 --since） | structure_gate --since $BASE | FO 规则违规阻断 | 秒级 | CI(A) |
| branch-guard | PR（3 job） | 不变 | branch_guard / commit_guard / merge_guard | 分支/格式/冲突阻断 | ≤1min | CI(A) |
| architecture-governance | design 变更+每周+手动 | 不变 | architecture_consistency_gate + directory health_gate + apply_remote_policy --check | 契约漂移告警 Issue；PR 侧由 LEGACY-ARCH-CONSISTENCY 阻断 | 10–13s | CI(A) |
| skill-alignment-gate | skills 路径触发 | 不变 | skill_alignment_gate --quiet + pytest tests/skill-alignment | 模板四强制缺项阻断 | 秒级 | CI(A) |
| research-to-design-sync | push（docs/research） | 不变 | classify_research_change + notify | CI 只分类通知；架构变更本地 design_guard | 秒级 | CI(I)/开发者(A) |
| portability | 平台敏感路径+每周+手动 | 不变 | 三 OS 启动器 smoke | 启动失败阻断（静态检查由 LEGACY-PORTABILITY 每次承接） | ≤3min | CI(A) |
| document-retirement-scan | 每月 1 日+手动 | 不变（零自动删除） | document_retirement scan / verify | verify 不一致阻断；scan 只读出库 .reports/ | 未到期 | CI(I)/用户(A) |
| release | tag v* | 不变（休眠登记，首个发布前复核） | gen_release_notes + pytest | tag 语义校验 | 0 次运行 | 开发者(R) |
| **governance-reports.yml（新）** | 仅手动（workflow_dispatch 参数选 job） | **替代 3 个手动 workflow** | spec_pipeline_gate / design_alignment verify / research_gate（同命令） | 报告 job 失败不出证；PR/push 阻断由 L6 承接 | 预计 ≤2min | 开发者(R) |
| ~~research-gate.yml~~ | 仅手动（最后运行 12-03） | **删除，并入上** | 同上 job 1 | 同上 | — | — |
| ~~design-alignment.yml~~ | 仅手动（12-04） | **删除，并入上** | 同上 job 2 | 同上 | — | — |
| ~~spec-pipeline-gate.yml~~ | 仅手动（12-03） | **删除，并入上** | 同上 job 3 | 同上 | — | — |

**合并前置**：覆盖集合 diff = ∅（三门命令能力 1:1 保留；PR/push 阻断本就由 commit-gate L6 的 LEGACY-RESEARCH / LEGACY-DESIGN-ALIGN / LEGACY-SPEC-PIPELINE 承接，nondegradation §3.1 已登记）。

## 2. Policy JSON 规则映射（数值权威，7 份）

| Policy | 规则面 | 挂载点 | 责任边界 |
|---|---|---|---|
| commit_gate_policy.json | L0×3+L1×9+L2×2+L3×1+L4×3+L5×3+L6×15=36；legacy_checks 16 条（GE-05：EXAM-PATH-GUARD 补入 L6 清单）；skip（6 allowed/9 组不可跳/4→2 过渡）；gitignore_required 19 条 | pre-commit/pre-push/commit-gate.yml | 开发者执行；阈值调整须 PR |
| branch_policy.json | 分支 pattern、5 必需检查、0 批准、线性历史、squash/rebase、tag 规则 | branch-guard.yml + 远端保护 | CI(A)；策略变更走 PR |
| directory_policy.json | FO-01~10 + EX-004N/005~012 | structure-gate.yml + pre-commit + health_gate | 开发者预检 new_path.py |
| spec_pipeline_policy.json | SRC-HASH/FROZEN-HASH/BYTE-EQUAL/ID-*/METRIC-*/LEDGER-*/PIPELINE-*；instance=mvp-generation-prompt | LEGACY-SPEC-PIPELINE + governance-reports job | 代理执行；源变更走 spec-change |
| architecture_contracts.json | AC-001~013 契约 + invariants | LEGACY-ARCH-CONSISTENCY + architecture-governance.yml | 架构负责人；design_guard 前置 |
| document_retirement_policy.json | 类型矩阵 T0–T14 + 处置前置 + 宽限期 + 审计 9 要素 | LEGACY-DOC-RETIREMENT + retirement-scan | 用户终审；零自动删除 |
| docs_registry.json | 84 份登记 + header_scope + generated_globs | docs_registry_gate（GE-02 扩展：README §4 双向机校验） | registry 单源人工维护 |

## 3. 自动化规则接线（docs/agents/quality/automation_rules.json，12 条；2026-12-08 受控化，原 `.planning/automation-rules.json` 工作稿）

- 10 条 existing：TPL-COMMIT-GATE / TPL-BRANCH-GUARD / TPL-TESTING / TPL-DOC-RETIREMENT / TPL-CHANGE-CONTROL / TPL-STRUCTURE-GATE / TPL-PLANNING-ARTIFACTS / TPL-A1-SKILL-ADMISSION / TPL-A3-SCORING / TPL-A4-EVIDENCE——全部绑定现行命令与挂载点，零新增门禁本体。
- 2 条 planned：TPL-F0-CHECKLIST（GE-03）、TPL-G1-FREEZE（GE-04）——落点在本文件 §4 登记，实现后转入 existing。

## 4. GE-03/GE-04 落点与执行标准

- **GE-03 F0 一键采集**：落点建议 `scripts/quality/f0_check.py`；串联 branch/flow 状态、钩子安装（`git config core.hooksPath`）、scripts 可达、config 存在、远端可达、门禁冒烟（commit_gate --dry-run 类轻执行）；输出 `.planning/flow-cards/<id>/f0-check.json`（6 项 PASS/BLOCK+证据，格式与 full-chain §4 逐字段一致）。**判定不变量**：任一 BLOCK 不进 F1。
- **GE-04 G1 一键冻结**：落点建议 `scripts/quality/freeze_source.py`；执行 cmp + sha256sum + 条款 ID 机械抽取（正则族与 spec_pipeline_policy id_patterns 对齐）；产物 = 冻结副本 + 哈希清单 + 条款清单（写 `<文档名>-coverage-ledger.md` 头部）。**判定不变量**：cmp≠0 或哈希不等或计数不一致即 BLOCK，回炉重做。
- **责任边界**：两脚本均不加门禁本体、不进 policy JSON；实现走必落 G 链（G2+G3 合并往返确认）。

## 5. 监控与观测

- CI 时长基线：commit-gate 15–26s / architecture-governance 10–13s（2026-12-08 实测）；门禁耗时非瓶颈（人工确认往返与手工环节为主，见 time-baseline.md）。
- 失败可观测：全部报告出库 `.reports/`（不入库）；required checks 5 项与 branch_policy 一致性由 apply_remote_policy --check 周期审计。
- 豁免台账：commit-gate-skip.jsonl（append-only）；retirement-audit.jsonl（append-only）。
