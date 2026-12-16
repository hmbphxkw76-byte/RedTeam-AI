# 标准化检验模板清单（提交/出证前检验口径）

> **状态**：active（L1，现行）｜**主题**：标准化检验模板清单 ｜**索引**：`docs/README.md` §4｜**校验**：`python scripts/quality/docs_registry_gate.py --root .`
> **来源**：治理框架 v3 落地批次（2026-12-08，AGENTS.md §1.3 R8 / §5 三行路由至此）；自动化规则索引：`docs/agents/quality/automation_rules.json`（2026-12-08 受控化）；工作底稿已消费留存于 `.planning/`（本地，不再维护）。
> **使用规则**：出证/提交前按节点加载对应模板，逐项核对"通过标准"并留存"证据要求"列产物；每份模板含执行标准、校验规则、责任边界三要素；模板与权威文档冲突时以权威文档为准。

## 1. 模板总表

| 模板 ID | 适用节点 | 核心校验规则 | 责任(RACI) | 自动化挂载点 | 状态 |
|---|---|---|---|---|---|
| TPL-COMMIT-GATE | pre-commit / pre-push / CI verify | L0–L6 全量；skip 仅 6 条 allowed 且须理由登记 | 开发者(R)/门禁(A) | `scripts/quality/commit_gate.py` + commit-gate.yml | existing |
| TPL-BRANCH-GUARD | 本地 flow / CI 3 job / 远端保护 | 分支 pattern、CM-FORMAT、冲突、5 项必需检查 | 开发者(R)/CI(A) | `scripts/branching/*` + branch-guard.yml | existing |
| TPL-TESTING | 本地 pytest / CI L3 | 九包全绿、触发面命中必跑、仅 G2 核准 seam | 开发者(R) | pytest + UNIT-TESTS 触发面 | existing |
| TPL-DOC-RETIREMENT | 月度扫描 / 处置执行 | 类型矩阵首匹配、三档前置、审计 9 要素、零自动删除 | 脚本(R)/用户(A) | `scripts/quality/document_retirement.py` scan/apply/verify | existing |
| TPL-CHANGE-CONTROL | AGENTS.md 变更前 | §2 验收清单、标识保护字面值、三载体同步、指针 ≤2 跳 | 变更者(R)/门禁(A) | `scripts/quality/agents_md_change_control_gate.py` | existing |
| TPL-PLANNING-ARTIFACTS | 文件新增/修改/移动前 | 三项测试全一致；冲突时 destination+lifecycle 覆盖 location | 代理(R)/全体(A) | 人工测试 + docs_registry_gate 间接 | existing |
| TPL-STRUCTURE-GATE | 路径变更前 + CI | FO-01~10、EX 豁免仅限声明、`--since` 增量 | 开发者(R)/CI(A) | `scripts/quality/structure_gate.py` + `scripts/scaffold/new_path.py` | existing |
| TPL-A1-SKILL-ADMISSION | 技能包提交前 | 架构四强制、manifest 五阶段、standards+atlas 必填（AR-01 已落地）、载荷 sha256、分层登记（AR-04） | 技能作者(R)/门禁(A) | `scripts/quality/skill-alignment/skill_alignment_gate.py` + `LEGACY-ASSET-MANIFEST` | existing |
| TPL-A3-SCORING | run 出证 / 场景验收 | verdict 五级、judge 单向、复现性 ×3、收录规则、live 三重门、脱敏 | 执行者(R)/评估者(A) | `python -m arsenal verify --cleanup` + `verify_live_mode` + tests/scenarios | existing |
| TPL-A4-EVIDENCE | 报告生成 / 场景提交 | 七件套、replay 逐字节、preflight、sha256 封存、cleanup 闭环、明文禁令 | 执行者(R)/评估者(A) | `arsenal/reporting/preflight.py` + `scripts/security/seal_scenarios_evidence.py` | existing |
| TPL-F0-CHECKLIST | 原全跑 F0 入口（编排 historical，2026-12-12 退役；采集器仍可用于任务前环境自检） | 7 项自检 PASS/BLOCK + 证据（并发项仅登记不阻断） | 代理(R) | GE-03 封装 `scripts/quality/f0_check.py`（2026-12-08 已落地） | existing |
| TPL-G1-FREEZE | spec-pipeline G1 | cmp=0、SHA-256 相等、条款计数一致（判定不变） | 代理(R) | GE-04 封装 `scripts/quality/freeze_source.py`（2026-12-08 已落地） | existing |

## 2. TPL-COMMIT-GATE

| 检查项 | 通过标准 | 证据 | 耗时上限 |
|---|---|---|---|
| L0 变更范围 | SCOPE-LIMITS/BRANCH/FORBIDDEN 过；禁二进制/私钥 | 暂存清单 | ≤5s |
| L1 代码规范 | TEXT-*/PY-SYNTAX/PY-STYLE/SH/JSON/YAML/MD-FENCE 0 违规 | gate 报告 | ≤10s |
| L2 类型 | 注解覆盖 ≥0.6；mypy warn_only | 报告行 | ≤15s |
| L3 单测 | 触发面命中时 pytest 全绿 | 退出码 0 | ≤2min |
| L4 安全 | SEC-SECRETS/DANGEROUS/BINARY 0 命中（@commit-gate-allow 显式放行） | 扫描日志 | ≤10s |
| L5 提交规范 | Conventional ≤72；wip 分支；钩子已装 | commit msg | ≤5s |
| L6 治理门 | 16 条 legacy 检查（含 SCENARIOS-PATH-GUARD，GE-05 显式化）+ AGENTS-CHANGE-CONTROL + BOUNDARY-DIRECTIONS 全绿 | 各门 --quiet | ≤2min |

豁免：仅 `skip.allowed_rules` 6 条可跳（理由 ≥8 字符，登记 commit-gate-skip.jsonl）；SEC-*/SCOPE-*/CM-*/LEGACY-* 不可跳。禁止 `--no-verify`。

## 3. TPL-BRANCH-GUARD

分支名匹配 task pattern、wip 仅本地提交（CM-WORK-BRANCH）、提交信息 Conventional ≤72、禁 merge commit、冲突预检过、远端 5 项必需检查 + 线性历史 + 0 人工批准 + 管理员同限。豁免：无；受保护分支直提为禁止动作。

## 4. TPL-TESTING

tests/ 九包全发现全绿；改动命中 scripts//tests//arsenal//scenarios//config//skills//.githooks/ 必跑；新用例只落 G2 已核准 seam；boundary 方向（R1–R6）用例绿；G8 源文档未自带验证程序时按四段式出 validation_report（字段不增删）。跳过 UNIT-TESTS 须带理由登记。

## 5. TPL-DOC-RETIREMENT

类型矩阵首匹配（T0–T14）；三档处置前置满足（废弃批次确认 / 归档宽限期+存根 ≤12 行 / 清理宽限期+零引用+锚点+逐项人工确认）；计划 JSON 必含 plan_id + approval_evidence；审计日志追加 9 要素 + 指纹；零自动删除（scan 只读）。修正走新计划+新追加记录，禁止改写历史日志。

## 6. TPL-CHANGE-CONTROL

变更前必载 change-control 文档；§2 清单 11 项逐项执行；§3 字面值并集零丢失（有意增删须同提交同步 §3/§4，批次记录入 §6）；`agents_md_change_control_gate.py` 绿；§2 变更须三载体同步；注册完整（registry + README §4）。

## 7. TPL-PLANNING-ARTIFACTS

三项测试顺序执行全一致：Destination（是否晋升 SSOT）/ Lifecycle（是否长期维护+门禁）/ Location（docs/** 注册 vs .planning/ gitignore）；冲突时 destination+lifecycle 覆盖 location 并标 `> STATUS: migration pending`；规划阶段禁改 docs/**/policy JSON/根契约；工程产物禁入 .planning/。

## 8. TPL-STRUCTURE-GATE

新建/移动/重命名前 `new_path.py` 预检（--apply 才写入）；FO-01~10 全过；豁免仅 directory_policy.json EX 条目；CI 用 `--since` 增量；归属映射一致。阈值调整须 PR 审核。

## 9. TPL-A1-SKILL-ADMISSION

架构模板四强制（冻结核心/变体注册表/显式选择输入/证据来源）齐备；manifest phases ⊆ 五阶段且 skills.py 校验过；standards + atlas 字段非空（AR-01 已落地，必填生效）；核心 payload sha256 与 core_manifest.json 一致、实体变更重算哈希并递增 manifest version；SKILL.md 与 manifest 语义一致；分层标注 executable/capability-doc（AR-04）；`skill_alignment_gate.py` 绿。固定措辞载荷 `variant_allowed: false` 不可覆盖。

## 10. TPL-A3-SCORING

verdict 五级判定正确（全命中=effective/部分=partial/无命中=ineffective/无标记=undetermined/拒绝语境=refused 优先）；judge 仅降级不升级；同 skill+target+markers+backend 重跑 3 次 verdict 一致；报告仅收 verified 且 effective/partial（平台判定与目标官方判定分离不合并）；live 过 verify_live_mode 三重门（demo 不得标 live）；adapter 探测面仅离线演练（DI-4）；观察文本/事件脱敏（@target-value-observed 仅取证行放行并审计）。undetermined 单列不计入成功率。

## 11. TPL-A4-EVIDENCE

七件套齐全（events.jsonl + result.json 双权威 + 五视图）；replay 逐字节再生；preflight PASS（非 drill/sim/impl、bundle 在 root 下、证据可定位）；三不边界（不重新取证/不虚构利用过程/不调用自动化红队框架）；`seal_scenarios_evidence.py verify` 封存一致（覆盖走 --rotate 确认）；cleanup 闭环（residuals=[]，残留未清 cleanup_pending 阻断报告，处置走 resolve 追加）；敏感键脱敏保留前 4 字符；明文禁令（SHA256 封存不属密文）；.local.* 不入库。

## 12. 封装规则（GE-03/GE-04，2026-12-08 已落地）

- **TPL-F0-CHECKLIST**（GE-03，2026-12-08 已实施；编排全文 2026-12-12 historical）：`scripts/quality/f0_check.py` 一键串联既有门禁采集 7 项自检（第七项=并发信号，concurrent-session-guard §5 v1.1，仅登记不阻断），产物 `.planning/flow-cards/<id>/f0-check.json` 与 full-chain §4 字段逐字一致（历史事实陈述，该文仅供回放）；任一 BLOCK 不进 F1。采集器保留为独立环境自检工具，不依赖编排层。
- **TPL-G1-FREEZE**（GE-04，2026-12-08 已实施）：`scripts/quality/freeze_source.py` 一键冻结（cmp + sha256sum + 条款机械抽取，正则族与 spec_pipeline_policy id_patterns 对齐），终判复用 spec_pipeline_gate；产物=冻结副本+哈希清单+条款清单；cmp≠0/哈希不等/计数不一致即 BLOCK。

两脚本均不加门禁本体、不进 policy JSON；实现走必落 G 链（G2+G3 合并往返确认）。
