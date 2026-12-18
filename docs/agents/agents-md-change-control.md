# AGENTS.md 变更控制（验收清单与标识保护清单）

> **状态**：active（L1，现行）｜**主题**：根契约变更控制与标识保护
> **索引**：`docs/README.md` §4｜**校验**：`python scripts/quality/docs_registry_gate.py --root .`
> **来源**：承接自 `AGENTS.md` 原 §8 与原 §10 附录 B（2026-12-05 渐进式披露重构，ADR-009）；§3 标识清单逐字保留，§2 验收清单按重构后结构改写（7 项 → 11 项，无一项删除；第 11 项为 2026-12-05 P1 #1b 新增「载体存在性」）。加载时机：`AGENTS.md` §1.3 R7（变更根契约前必载）。

## 1. 适用范围与变更程序

本文件适用于对根契约 `AGENTS.md` 本身的任何变更；其他交付按 `AGENTS.md` §5 对应能力域的验证方式验收。

**变更程序（顺序执行，任一步未过即不得交付）**：

1. 载入本文件（`AGENTS.md` §1.3 R7 触发）。
2. 逐项执行 §2 验收清单。
3. 改写完成后按 §4 口径运行字面值并集比对：确认零丢失，并登记落点与计数变化（已由 `scripts/quality/agents_md_change_control_gate.py` 机器执行，见 §4 末段）。
4. 运行 `python scripts/quality/agents_md_change_control_gate.py --root .`（门禁 `AGENTS-CHANGE-CONTROL`）、`python scripts/quality/docs_registry_gate.py --root .`（内含 protocol sync 自检）与 structure / commit 门禁。
5. 变更 `AGENTS.md` §2 时，同步 `docs/agents/prompts/wake-words/prompt-polishing-protocol.md` 与用户级长期记忆（§2.4 三份载体）。

## 2. 验收清单（原 §8，按重构后结构改写）

- [ ] 标识保护：§3 清单中每一项字面值在「`AGENTS.md` + 四份外置文档」并集内逐字存在（§4 口径），落点与计数已登记，相对基线零丢失。
- [ ] 语义完整：`AGENTS.md` §2–§5 与全部外置文档中每条规则均有落点，触发条件 / 必须动作 / 验证方式三要素无缺失。
- [ ] 结构合规：`AGENTS.md` 单一根节点；目录覆盖全部 L1/L2 章节；编号连续无跳级。
- [ ] 协议锚点：`## 2. Interaction protocol` 与 `## 3. Wake-word registry` 标题行逐字保留，且两标题之间内容未改动（`scripts/quality/protocol_sync_check.py` 依赖）。
- [ ] 要素完整：多代理契约（`docs/agents/multi-agent-contract.md`）六要素表逐职责齐备，缺失项全部进入其附录 A 待确认清单。
- [ ] 无歧义：模糊限定词已替换为可判定条件；每条规则含触发条件、必须动作与验证方式。
- [ ] 指针有效：`AGENTS.md` 全部指针可解析；场景路由表（§1.3）任一落点 ≤ 2 跳可达。
- [ ] 输出合规：完整文档 + 优化点与调整依据表齐备；无 diff-only、无新增省略。
- [ ] 一致性：三份载体（`AGENTS.md` §2、跨 IDE 副本 `docs/agents/prompts/wake-words/prompt-polishing-protocol.md`、用户级长期记忆）无冲突。
- [ ] 注册完整：全部外置文档已在 `docs_registry.json` 注册（`path`/`role`/`authority`/`status`/`source_of_truth_for`）并在 `docs/README.md` §4 登记。
- [ ] 载体存在性：`AGENTS.md` §2、跨 IDE 副本 `docs/agents/prompts/wake-words/prompt-polishing-protocol.md` 与用户级长期记忆三份载体均存在且可读；用户级记忆路径随当前 profile 解析（跨 IDE / 跨项目场景以可复制全文为准，不依赖单一 profile 文件存在）。
- [ ] 引用同步：全仓 `AGENTS.md §X` 锚点引用与 docs/README §4 薄封装引用 100% 无悬空（重构后锚点变动经 §5 重映射表登记）。

## 3. 标识与占位符保护清单（原 §10 附录 B，逐字保留）

以下字面值逐字保留，禁止修改：

- **唤醒词与别名**：`必研`、`必设`、`必落`、`同清`、`必审`、`必治`、`规范落地`、`/规范落地`、`/spec-pipeline`、`仓库同清`、`仓库同步清理`、`repo-sync-clean`、`提示词审计`、`/prompt-audit`、`prompt audit`、`确认`。
- **阶段与凭证编号**：`G1–G5`、`S0–S7`、`G0–G9`、`S0–S11`、`F0–F7`、`C1–C3`、`HF-01–HF-06`、`Steps 0–7`、`E-1~E-7`、`L0–L4`。
- **门禁标识**：`EVID-CONTRACT`、`LEGACY-DOC-RETIREMENT`、`LEGACY-SKILL-ALIGNMENT`、`LEGACY-DOCS-REGISTRY`、`directory-structure / verify`。
- **路径与文件**：`.planning/`、`.planning/documents/`、`.planning/README.md`、`docs/**`、`docs/design/**`、`docs/README.md` §4、`docs/README.md` §8、`docs_registry.json`、`GLOSSARY.md`、`docs/adr/`、`.venv`、`.gitignore`、`.githooks/pre-commit`、`skills/`、`docs/agents/prompts/{wake-words/biyan-research-pipeline,wake-words/bishe-design-pipeline,wake-words/biluo-spec-pipeline,wake-words/bishen-prompt-audit,wake-words/bizhi-governance-loop,repo-sync-clean}.md`、`.github/workflows/governance-reports.yml`、`.github/workflows/skill-alignment-gate.yml`、`docs/agents/prompts/wake-words/prompt-polishing-protocol.md`。
- **脚本与命令**：`python -m venv .venv`、`python -m pip install -e ".[test]"`、`pyrit>=1.2.1`、`apply --plan ... --apply`、`python scripts/scaffold/new_path.py --file|--dir|--move|--rename <path>`、`--apply`、`scripts/quality/document_retirement.py`、`scripts/scaffold/new_spec_instance.py`、`scripts/quality/skill-alignment/skill_alignment_gate.py`、`scripts/quality/architecture_consistency_gate.py`、`scripts/quality/docs_registry_gate.py`、`scripts/quality/directory/health_gate.py`。
- **注册字段与状态标记**：`path`/`role`/`authority`/`status`/`source_of_truth_for`、`> STATUS: migration pending`、`auto`、`fake`、`gh`、`hmbphxkw76-byte/RedTeam-AI`、`scan`。
- **章节引用**：`§2 exemptions`、`docs/README.md` §4、`docs/README.md` §8。
- **必解闭环（2026-12-12 新增）**：`必解`、`docs/agents/prompts/wake-words/bixie-closed-loop.md`、`docs/agents/closed-loop-problem-solving.md`、`docs/agents/closed-loop-coverage-ledger.md`、`scripts/quality/closed_loop_gate.py`。
- **必退文档退役（2026-12-12 新增）**：`必退`、`/必退`、`文档退役`、`docs/agents/prompts/wake-words/bitui-retirement-pipeline.md`、`docs/agents/retirement-coverage-ledger.md`。

## 4. 字面值基线计数（2026-12-05 重构前 `AGENTS.md`，411 行）

计数口径：全文子串计数（`str.count`）；`.planning/` 等前缀字面值按包含关系计数，前后批次口径一致。字面值清单自原 §10 附录 B 反引号片段自动提取、去重保序，共 78 项。验证方法：对「`AGENTS.md` + `docs/agents/multi-agent-contract.md` + `docs/agents/interaction-protocol-examples.md` + 本文件 + `docs/agents/planning-artifacts-policy.md`」五文件并集逐一计数，每项 ≥ 1 即零丢失；计数增减逐项登记于当次变更批次记录。

上述口径已由 `scripts/quality/agents_md_change_control_gate.py`（门禁 `AGENTS-CHANGE-CONTROL`，接入 commit-gate L6）机器执行：字面值有意义覆盖（并集扣除本文件 §3/§4 平凡命中区，例外清单见该脚本 `LIST_ONLY_LITERALS`）、§3/§4 一致性与根契约指针有效性为提交级强制校验；有意增删字面值须同提交同步更新 §3 与 §4。

| # | 字面值 | 基线计数 |
| --- | --- | --- |
| 1 | `必研` | 3 |
| 2 | `必设` | 4 |
| 3 | `必落` | 6 |
| 4 | `同清` | 6 |
| 5 | `必审` | 3 |
| 6 | `必治` | 3 |
| 7 | `规范落地` | 5 |
| 8 | `/规范落地` | 2 |
| 9 | `/spec-pipeline` | 12 |
| 10 | `仓库同清` | 2 |
| 11 | `仓库同步清理` | 2 |
| 12 | `repo-sync-clean` | 5 |
| 13 | `提示词审计` | 7 |
| 14 | `/prompt-audit` | 7 |
| 15 | `prompt audit` | 3 |
| 16 | `确认` | 76 |
| 17 | `G1–G5` | 2 |
| 18 | `S0–S7` | 2 |
| 19 | `G0–G9` | 8 |
| 20 | `S0–S11` | 5 |
| 21 | `F0–F7` | 3 |
| 22 | `C1–C3` | 3 |
| 23 | `HF-01–HF-06` | 3 |
| 24 | `Steps 0–7` | 5 |
| 25 | `E-1~E-7` | 4 |
| 26 | `L0–L4` | 3 |
| 27 | `EVID-CONTRACT` | 3 |
| 28 | `LEGACY-DOC-RETIREMENT` | 2 |
| 29 | `LEGACY-SKILL-ALIGNMENT` | 2 |
| 30 | `LEGACY-DOCS-REGISTRY` | 2 |
| 31 | `directory-structure / verify` | 2 |
| 32 | `.planning/` | 20 |
| 33 | `.planning/documents/` | 6 |
| 34 | `.planning/README.md` | 4 |
| 35 | `docs/**` | 9 |
| 36 | `docs/design/**` | 3 |
| 37 | `docs/README.md` | 11 |
| 38 | `docs_registry.json` | 8 |
| 39 | `GLOSSARY.md` | 2 |
| 40 | `docs/adr/` | 2 |
| 41 | `.venv` | 12 |
| 42 | `.gitignore` | 2 |
| 43 | `.githooks/pre-commit` | 2 |
| 44 | `skills/` | 9 |
| 45 | `docs/agents/prompts/{wake-words/biyan-research-pipeline,wake-words/bishe-design-pipeline,wake-words/biluo-spec-pipeline,wake-words/bishen-prompt-audit,wake-words/bizhi-governance-loop,repo-sync-clean}.md` | 2 |
| 46 | `.github/workflows/governance-reports.yml` | 3 |
| 47 | `.github/workflows/skill-alignment-gate.yml` | 2 |
| 48 | `docs/agents/prompts/wake-words/prompt-polishing-protocol.md` | 2 |
| 49 | `python -m venv .venv` | 3 |
| 50 | `python -m pip install -e ".[test]"` | 3 |
| 51 | `python -m pip install -e ".[pyrit]"` | 0（2026-12-17 D4 清理：extra 移除，字面命令退役，count 归零） |
| 52 | `pyrit>=1.2.1` | 4 |
| 53 | `apply --plan ... --apply` | 3 |
| 54 | `python scripts/scaffold/new_path.py --file|--dir|--move|--rename <path>` | 2 |
| 55 | `--apply` | 6 |
| 56 | `scripts/quality/document_retirement.py` | 2 |
| 57 | `scripts/scaffold/new_spec_instance.py` | 2 |
| 58 | `scripts/quality/skill-alignment/skill_alignment_gate.py` | 2 |
| 59 | `scripts/quality/architecture_consistency_gate.py` | 2 |
| 60 | `scripts/quality/docs_registry_gate.py` | 2 |
| 61 | `scripts/quality/directory/health_gate.py` | 2 |
| 62 | `path` | 13 |
| 63 | `role` | 6 |
| 64 | `authority` | 4 |
| 65 | `status` | 4 |
| 66 | `source_of_truth_for` | 4 |
| 67 | `> STATUS: migration pending` | 2 |
| 68 | `auto` | 2 |
| 69 | `fake` | 2 |
| 70 | `gh` | 6 |
| 71 | `hmbphxkw76-byte/RedTeam-AI` | 3 |
| 72 | `scan` | 6 |
| 73 | `§2 exemptions` | 1 |
| 74 | `必解` | 10 |
| 75 | `docs/agents/prompts/wake-words/bixie-closed-loop.md` | 5 |
| 76 | `docs/agents/closed-loop-problem-solving.md` | 6 |
| 77 | `docs/agents/closed-loop-coverage-ledger.md` | 5 |
| 78 | `scripts/quality/closed_loop_gate.py` | 5 |
| 79 | `必退` | 7 |
| 80 | `/必退` | 2 |
| 81 | `文档退役` | 10 |
| 82 | `docs/agents/prompts/wake-words/bitui-retirement-pipeline.md` | 1 |
| 83 | `docs/agents/retirement-coverage-ledger.md` | 1 |

## 5. 引用重映射表（2026-12-05 渐进式披露重构）

| 原 `AGENTS.md` 锚点 | 重构后落点 |
| --- | --- |
| §6 导语与 §6.1–§6.6（多代理协作契约） | `docs/agents/multi-agent-contract.md` 导语与 §1–§6 |
| §7（使用示例，示例 1–4） | `docs/agents/interaction-protocol-examples.md` |
| §8（验证与验收清单，7 项） | 本文件 §2（改写为 10 项，原 7 项全部保留） |
| §9（附录 A：待确认清单） | `docs/agents/multi-agent-contract.md` 附录 A |
| §10（附录 B：标识保护清单） | 本文件 §3（逐字保留）+ §4 基线计数 |
| §4 细则（Tier 三档、7 类工作产物、治理通道、机器边界） | `docs/agents/planning-artifacts-policy.md` §1–§3 |
| §4 判定核心（两类产物定义、三项测试、冲突规则、硬禁令） | `AGENTS.md` §4（内联保留） |
| §1.2 术语表 `交接凭证` 行 | `AGENTS.md` §1.2 外置术语注（定义权威：`docs/agents/full-chain-pipeline.md`） |
| §1.3 阅读与执行顺序（线性 5 步） | `AGENTS.md` §1.3 场景路由表 R1–R7 |
| §6.4「映射见 §3」 | `AGENTS.md` §3（编号不变） |
| §6.5「见 §9」 | `docs/agents/multi-agent-contract.md` 附录 A |
| §6.5「核对附录 B」 | 本文件 §3（标识逐字比对） |

## 6. 变更批次记录（append-only）

| 批次 | 日期 | 变更摘要 | 字面值登记 | §2 验收 |
| --- | --- | --- | --- | --- |
| B-2026-12-08 | 2026-12-08 | AGENTS.md v2.1 → v3.0（治理框架 v3 落地批次）：①§1.3 新增 R8 攻击线检验路由（落点 `docs/agents/quality/inspection-templates.md`）；②§5 新增三行能力域（攻击技能准入 / 攻击效果度量 / 归证完整性，同落点）；③§5 Spec pipeline 行 workflow 引用随 GE-01 合并批次更新；④头行版本标识与最后审核日期更新。§2–§4 判定核心与协议语义零改动（三载体无需同步）。 | `.github/workflows/spec-pipeline-gate.yml` → `.github/workflows/governance-reports.yml`（受保护字面值有意替换：GE-01 删除三个手动 workflow 文件并入单一参数化 workflow，命令能力 1:1 保留；§3 与 §4 同批同步，并集计数保持 3） | 全项通过（机器门 `agents_md_change_control_gate.py` + `docs_registry_gate.py` + `protocol_sync_check.py` + structure 门随提交校验；登记批次见 `.planning/verification-report.md` 与 PR 描述） |
| B-2026-12-12 | 2026-12-12 | AGENTS.md v3.0 → v3.1（必解闭环唤醒词落地批次）：①§1.2 唤醒词计数七→八；②§1.3 新增 R9 问题解决方案闭环路由；③§3 新增第八唤醒词 `必解` 及独立入口（既有花括号字面值零改写）；④§5 新增 Problem-solving closed loop 能力域；⑤头行版本与审核日期更新。§2 协议正文零改动（三载体无需协议同步）。 | 新增 5 项字面值：`必解`、`docs/agents/prompts/wake-words/bixie-closed-loop.md`、`docs/agents/closed-loop-problem-solving.md`、`docs/agents/closed-loop-coverage-ledger.md`、`scripts/quality/closed_loop_gate.py`；§3 与 §4 同批同步（序号 79–83），计数按五文件并集实测登记。 | 全项通过（`agents_md_change_control_gate.py` + `docs_registry_gate.py` + `protocol_sync_check.py` + `governance_drift_check.py` + `closed_loop_gate.py` 装置测试；见 `.reports/closed-loop/` 报告） |
| B-2026-12-12b | 2026-12-12 | AGENTS.md v3.1 → v3.2（必退文档退役唤醒词落地批次）：①§1.2 唤醒词计数八→九；②§1.3 新增 R10 文档退役路由；③§3 新增第九唤醒词 `必退` 及独立入口（既有花括号字面值零改写）；④§5 Document retirement 行补唤醒词入口；⑤策略 JSON `grace_periods_days` 两档 90→14、新增 `pre_archive_notice_days=3`（`redirect_stub_retention` 保持 90，受 SSOT §6.2 绑定）；⑥新增全文、台账、薄封装与一致性测试四文件。§2 协议正文零改动（protocol 副本仅唤醒词份数 7→8）。 | 新增 5 项字面值：`必退`、`/必退`、`文档退役`、`docs/agents/prompts/wake-words/bitui-retirement-pipeline.md`、`docs/agents/retirement-coverage-ledger.md`；§3 与 §4 同批同步（序号 84–88），计数按五文件并集实测登记。 | 全项通过（`agents_md_change_control_gate.py` + `docs_registry_gate.py` + `protocol_sync_check.py` + 新装置测试 `tests/gates/retirement/test_retirement_wakeword.py`；见 `.reports/retirement-wakeword/` 报告） |
| B-2026-12-13 | 2026-12-13 | AGENTS.md v3.2 → v3.3（全跑唤醒词注销批次）：①§1.2 唤醒词计数九→八；②§2.2 豁免示例移除 `全跑`（protocol 副本同步）；③§3 注册句移除 `全跑`、花括号提示词组移除 `quanpao-full-chain`、技能组字面移除 `quanpao`、编排指针改标 historical；④`git rm .workbuddy/skills/quanpao/SKILL.md`；⑤§3/§4 同步移除 `全跑` 字面并重排序号（6–88→5–87；历史批次记录中序号引用以当次登记时点为准）。registry 两条 historical 条目与两份历史文档零改动。§2 协议锚点与正文除 §2.2 示例外零改动。 | 有意删除 3 项字面值：`全跑`（唤醒词与别名行）、花括号提示词组字面、技能组字面（随内容改写同步）；§3 与 §4 同批同步，计数按五文件并集实测登记（88→87 项）。 | 全项通过（`agents_md_change_control_gate.py` + `docs_registry_gate.py` + `protocol_sync_check.py` + structure 门 + commit-gate L0–L6；见 `.reports/quanpao-unregister/` 报告） |
| B-2026-12-14 | 2026-12-14 | AGENTS.md v3.3 → v3.4（.vscode 治理入口移除批次）：①§5 Directory structure governance 行移除「IDE 入口位于 `.vscode/tasks.json`」子句（.vscode 目录删除，系统点目录白名单 5→4）；②`docs/agents/directory-structure-standards.md` §3 白名单与 §11 IDE 工作区块、`structure-validation-rules.md`、`directory_policy.json` FO-06、`structure_gate.py` DOT_DIRS 同步移除；③`.gitignore` 增 `.vscode/`（本地存在不入库）。§2 协议正文零改动（三载体无需协议同步）。 | 有意删除 1 项字面值：`.vscode/tasks.json`（§3 路径与文件行、§4 序号 44 同步移除并重排序号 45–87→44–86，总项数 87→86）。 | 全项通过（`agents_md_change_control_gate.py` + `docs_registry_gate.py` + `protocol_sync_check.py` + structure 门 + commit-gate L0–L6；见 `.reports/` 报告） |
| B-2026-12-15a | 2026-12-15 | AGENTS.md v3.4 → v3.5（治理四项偏差修正批次 a：AGENTS.md 精简重构 + 引用同步）：①头行声明段压缩、§5 长行拆分、渐进式披露三层结构固化；②§4 增补三分类边界规则（工作/工程/运营）与晋升通道段；③§3 移除 10 个纯指针薄封装引用句、§5 对应行清理；④docs/README §4 薄封装引用行改写；⑤change-control §2 验收清单增补第 12 项「引用同步有效」；⑥19 文档 `AGENTS.md §X` 锚点引用核对。§2 协议正文零改动（三载体无需协议同步）。 | 有意删除 3 项字面值：`.workbuddy/skills/{biyan,bishe,biluo,tongqing,bishen,bizhi}/SKILL.md`、`.workbuddy/skills/spec-pipeline/SKILL.md`、`.workbuddy/skills/prompt-audit/SKILL.md`（§3 与 §4 同批同步，序号 46–48 移除并重排序号 49–86→46–83，总项数 86→83）。 | 全项通过（`agents_md_change_control_gate.py` + `docs_registry_gate.py` + `protocol_sync_check.py` + `agents_isolation_gate.py` + structure 门 + commit-gate L0–L6；见 `.reports/` 报告） |
| B-2026-12-15b | 2026-12-15 | AGENTS.md v3.5（治理四项偏差修正批次 b：.workbuddy 隔离 + 门禁扩展 + 晋升通道）：①10 个纯指针 SKILL.md git rm（biyan/bishe/biluo/tongqing/bishen/bizhi/bixie/bitui/spec-pipeline/prompt-audit）；②attack-ai-agent 晋升至 `docs/agents/skills/attack-ai-agent.md`（权威层），用户级薄指针 `~/.workbuddy/skills/attack-ai-agent/SKILL.md`，仓库 git rm 原 SKILL.md；③`.workbuddy/memory/` 3 文件 git rm --cached；④新建 `docs/agents/engineering-files-isolation.md`（三分类 + 晋升通道）；⑤新建 `scripts/quality/agents_isolation_gate.py` + `tests/gates/isolation/test_agents_isolation_gate.py`；⑥`commit_gate_policy.json` L6 新增 AGENTS-ISOLATION-GATE + LEGACY-ISOLATION-TRUTH。§2 协议正文零改动。 | 无新增字面值；`.workbuddy/` 仓库跟踪文件数 14→0（10 注销 + 1 晋升移除 + 3 出库）。 | 全项通过（`agents_md_change_control_gate.py` + `docs_registry_gate.py` + `protocol_sync_check.py` + `agents_isolation_gate.py` + structure 门 + commit-gate L0–L6；见 `.reports/` 报告） |
| B-2026-12-18 | 2026-12-18 | AGENTS.md v3.5 → v3.6（§5 Agent skills 精简批次）：①§5 压缩为索引版（9270 B → 6465 B，25 能力域行、25 禁止动作列、全部指针与字面值保留），被压缩枚举的明细落点见各权威文档；②头行版本标识/结构基线/最后审核日期更新为 2026-12-18；③§2–§4 判定核心与协议正文零改动（三载体无需同步）。 | 无新增/删除字面值（§3/§4 零改动；并集覆盖零丢失，agents_md_change_control_gate PASS） | 全项通过（agents_md_change_control_gate.py + docs_registry_gate.py + protocol_sync_check.py + structure 门 + commit-gate；预检记录与优化点与调整依据表见 .planning/agents-md-s5-slim-preflight-20261218.md） |
