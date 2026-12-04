# spec-pipeline 提示词体系交叉校验台账

> **状态**：active（L3 校验台账）｜**主题**：提示词体系条款覆盖｜**索引**：`docs/README.md` §4

**校验时间**：2026-12-03（第三轮：skill-layer 章节重点对齐 + 复验）
**校验对象**：`docs/agents/prompts/**`（TP-00 主控、CC 代码约束、TP-MOD 模块模板、PM-01～PM-12）+ `docs/agents/quality/{spec-pipeline-verification-checklist,spec-pipeline-implementation-manual,research-code-migration-guide}.md`
**比对基准**：仓库根 `mvp-generation-prompt-template.md`（冻结源，496 行 / SHA-256 `57a0c2af92c48bcfc97f7a243272cd1e6dd1e0e4c6dea73dee7cba84eeed272f`；2026-12-04 F1 迁根）、`docs/design/skill-layer.md` v5.10、`docs/research/runs/{20261202-222300-skill-contract,20261202-230638-codes-ai300,20261202-224700-offsec-ai300}/sources/**`；原指令集比对基准（T01–T16 / §2 文件职责矩阵）已随 2026-12-04 F2 实例退役移除

## 1. 校验方法（第二轮改为机械可执行）

1. 条款抽取：从冻结模板机械抽取 D-01～D-20（20）、F-01～F-14（14）、M-01～M-19（19）、BC-01～BC-14（14）、B-01～B-12（12）共 79 条。
2. 覆盖扫描：扫描 `prompts/**` + `quality/*.md` 全文，统计各 ID 字面出现情况，输出 `missing` 列表（判定标准为 `missing=[]`）。
3. 结构扫描：统计每个 `pm-*.md` 的 `^## §M` 段数，校验 `§M8`～`§M12` 五段骨架齐备。
4. 交叉引用：抽取主控中 `PM-xx §Mx` 引用，逐个回查对应 PM 文件是否存在该标题。
5. 引用真实性：抽取提示词中 `docs/research/runs/...` 路径（花括号展开后逐个 `Path.exists()`）与 `ai300_core/*.py:符号`（`def/class/赋值` 正则匹配）。
6. 数值核对：用仓库 `.venv` 实测 `FINGERPRINT_KEYS`、`CompiledPrompt` 字段数、`SEVERITY_MAP`、`python -m ai300_core skills` 的 steps 数、8 步 `phase/path/tool`、7 个载荷的占位符分布。

## 2. 第二轮校验结果（可复现数字）

| 校验项 | 方法 | 结果 |
|---|---|---|
| 条款 ID 覆盖 | 全文扫描 | D 20/20、F 14/14、M 19/19、BC 14/14、B 12/12，`missing` 全为空 |
| PM 段落骨架 | `grep -c '^## §M'` | 12 个 PM 文件均为 `12`（§M1–§M12） |
| 主控交叉引用 | `PM-xx §Mx` 回查 | 10 处引用全部可解析（0 失效） |
| 研究资产路径 | 花括号展开 + `Path.exists()` | 引用 39 处模式 / 展开 165 条；除 7 条通配或 `<run>` 占位外，158 条实体路径全部存在 |
| 代码落点符号 | `file:symbol` 正则匹配 | 4 处显式引用全部命中；CC-2 契约表 17 行逐 token 核对无缺失（差异均为「`k=v` 表达式/设计目录」书写形式，非符号缺失） |
| 契约数值 | 仓库 `.venv` 实测 | `FINGERPRINT_KEYS`=17、`CompiledPrompt`=11 字段、`SEVERITY_MAP` 五档（effective→critical … undetermined→info）、`skills` 输出 `attack-ai-agent@0.1.0 steps=8`、8 步 phase/path/tool 与 PM-03 §M9 逐条一致、载荷 7 个（5 含占位符，`direct_ack_en.txt`/`direct_evade.txt` 为固定措辞） |
| 测试基线 | `python -m pytest` | 306 collected / 306 passed / 0 skipped / 11 subtests passed（PyRIT 1.2.1 已装入 `.venv`） |

## 3. 设计条款覆盖矩阵（摘要，全部「已覆盖」）

| 条款组 | 条数 | 主责 | 落点 | 状态 |
|---|---|---|---|---|
| D-01～D-20 | 20 | 见 TP-00 §9 索引 | 各 PM §M4/§M5/§M9 + checklist | 已覆盖 |
| F-01～F-14 | 14 | 全部 PM | checklist §3.8 + CC-3 | 已覆盖 |
| M-01～M-19 | 19 | PM-12 汇总 | checklist §3.7 + 各 PM §M5 | 已覆盖 |
| BC-01～BC-14 | 14 | PM-12 | manual 附录 2 + PM-12 V-12-1 | 已覆盖 |
| B-01～B-12 | 12 | 全部 PM | TP-00 §9 逐条索引（12 行）+ §12.3 CONTRACT_NOTES 32 行硬要求 | 已覆盖 |
| §4.1 目录模块 | 18 | PM-01～PM-11 | CC-2 落点对照表 | 已覆盖 |
| §5.x/§6.x 攻击面 | 17 节 | PM-03～PM-10 | 各 PM §M4/§M9 | 已覆盖 |
| §10/§11/§12 | 3 章 | PM-11 | §M4/§M5/§M9 | 已覆盖 |

## 4. 研究代码参考覆盖矩阵（摘要）

| 研究资产族 | 目标 PM | 复用方式 |
|---|---|---|
| attack_ai_agent、attack_rag、attack_mcp_tool、attack_embeddings、attack_multi_agent、attack_jailbreak、attack_multimodal | PM-03～PM-08 | 移植 + 适配层，接口转 `RunTrace`/`Observation` |
| attack_supply_chain、attack_infra、serve_malicious_mcp | PM-05/PM-09 | 同上；写操作授权 + 快照 + 回滚 |
| recon_ai、threat_model、capstone_rehearse、osai_orchestrator | PM-10 | 侦察只产 `AssetInventory`；治理只读 |
| pyrit_compat、`_evidence_contract`、collect_evidence、verify_evidence、report_exam | PM-01/PM-02/PM-11 | 兼容层与哈希/证据契约 |
| `sources/skills/**`（各能力 SKILL.md） | 各能力 PM | 判定口径与时间盒/预算（人读投影，不进代码 import） |

## 5. 第一轮增强（G-1～G-7，已处置）

| ID | 发现缺口 | 处置 |
|---|---|---|
| G-1 | 模板缺「代码生成约束」层 | 新增 `prompts/spec-pipeline-code-constraints.md` |
| G-2 | TP-00 无 D/F/M/BC/B 总索引 | TP-00 §9 条款总索引 + 验证落点 |
| G-3 | checklist 缺 M/F 全量对照 | checklist §3.7、§3.8 |
| G-4 | manual 缺 A/B/C/D 命令与边界场景表 | manual 附录 1/2/3 |
| G-5 | PM-03/PM-11/PM-12 条款列举不全 | 三个模块补遗（已并入第二轮 §M8～§M12） |
| G-6 | B-01～B-12 无逐条索引 | 第二轮升级：TP-00 §9 给出 12 行逐条索引 + 定义出处 |
| G-7 | 迁移自包含判据未入手册流程 | 已含于 migration-guide §1，手册 S11 引用 |

## 6. 第二轮增强（G-8～G-16，已处置）

| ID | 发现缺口 | 处置 |
|---|---|---|
| G-8 | PM 文件只有 §M1～§M7，缺「范围边界 / 数据契约 / 测试漂移 / 阶段验证 / 交付格式」五段，代码无法据此落地 | 12 个 PM 全部补齐 §M8～§M12；TP-MOD 同步改写为 12 段骨架并给出 PM-05 完整填充示例 |
| G-9 | CC 只有 6 节，缺证据产物 schema、研究适配细则、交付校验命令 | CC 扩为 CC-1～CC-9（新增 CC-7 七件套/九类产物字段表、CC-8 RA-1～RA-8 研究适配、CC-9 十条校验命令） |
| G-10 | 研究资产路径写作 `sources/...`，无仓库根前缀，执行者无从定位 | 统一为 `docs/research/runs/<run>/sources/...`，主控 §13 全部 16 行同步 |
| G-11 | 引用了 3 个不存在的研究文件（`attack_ai_agent/{evidence,grade}.py`、`attack_infra/scope.py`、`capstone_rehearse/stage_manifest.py`） | 替换为真实文件（`paths/backends/validation_gap`；`ch9_scope/ch9_runner/evidence`；`stage_manifest.json`） |
| G-12 | 基线写成「198 用例」「19 个模块」 | 统一为 `python -m pytest` `306 passed`（未装 PyRIT 时 `305 collected = 304 passed + 1 skipped`）、`ai300_core/` 18 个顶层模块 |
| G-13 | B-01～B-12 仅汇总一行、无法逐条核对 | TP-00 §9 拆为 12 行逐条索引；§12.3 明确 CONTRACT_NOTES 至少 32 行（D20+B12）不得缺项 |
| G-14 | 判定口径误引研究项编号（C002/C003/C004/C006/C007/C008/C010/C014/C085 实际指向课程 claim，与所引规则无关） | 全部改为真实出处：`skills/recon-ai`、`skills/decoy-detect`、`skills/attack-rag`、`skills/attack-multi-agent`、`skills/foothold-ad`、`collect_evidence.py::_is_real_screenshot` |
| G-15 | 7 载荷占位符分布描述错误（误称 `direct_marker_en.txt` 为固定措辞） | 更正为 `direct_ack_en.txt` + `direct_evade.txt` 固定措辞（首行 `verify_challenge: L1-03`），其余 5 个含占位符 |
| G-16 | checklist 缺「文档间自洽」与「引用真实性」维度，无法自查体系本身 | 新增 SP-08/SP-09、CT-10/CT-11、EV-07/EV-08、§3.9 PG-01～PG-05、§3.10 RA-01～RA-05 |
| G-17 | `report` 子命令契约写错（主控 §14 行 8、CC-2 语法块、手册附录 1 均写成可指向新路径），实跑报 `report 必须使用已有运行目录（含 result.json）` | 三处统一为「`--output` 必须是既有 run 目录」，并在 CC-2 加注 `run --output` 与 `report --output` 语义差异 |
| G-18 | 手册附录 1 写 `python -m pytest -q`，与 `pyproject.toml` 的 `addopts = "-q"` 叠加成 `-qq`，吞掉汇总行 | 改为 `python -m pytest`；§14/PM-12 同步注明「勿再叠加 `-q`」 |

## 7. 门禁实跑结果（2026-12-03 第三轮）

| 门禁 | 命令 | 结果 |
|---|---|---|
| 技能契约 | `validate_skill_contract.py --root . --check-missing` | PASS｜0 violations；24 个脚本均已登记 |
| 对齐门 | `spec_pipeline_gate.py --root . --quiet` | PASS｜checks=42，blocking=0 |
| 测试 | `python -m pytest` | 306 passed、0 skipped、11 subtests passed |
| 结构门 | `structure_gate.py --all` | PASS｜检查 2579 路径，阻塞 0、提示 0 |

结构门上一轮报告的 17 项阻塞已不再复现，原因**不在本轮文档修改**：

- `ai300_core.egg-info/`（editable 安装副产物）现已被 `.gitignore` 的 `*.egg-info/` 覆盖，结构门不再计入；
- 分模块提示词目录（12 文件）已在 commit `1e650a8`（`docs(pipeline): add spec-pipeline prompt modules and validation guides`，非本轮提交）中被加入 `FLAT_EXEMPT_DIRS`，理由为「分模块提示词按编号平铺，主控文档按文件名逐字引用」。
- 2026-12-04 F2 重构批次：上述模块目录（12 文件）随 MVP 编排退役整体删除，`structure_gate.py` `FLAT_EXEMPT_DIRS` 与 `directory_policy.json` EX-009 中的对应条目已同步移除；本台账对应扫描范围一并缩减（prompt-audit 专项保留不受影响）。

口径声明：这是一次**门禁规则的放宽**（上一轮台账已标注「纳入 `FLAT_EXEMPT_DIRS` 属规则变更，需 spec-change」），且发生在另一个提交里；本轮不改动、不回退该规则，也不把它当作自己修复的成果。如需回到严格口径，应单独开 spec-change 决策。

## 7.1 本轮补口清单（G-19～G-24，第三轮）

用户要求：按 `docs/design/skill-layer.md` 逐章对齐，补 6 项内容缺口后重跑扫描与门禁。

| ID | 缺口 | 处置 |
|---|---|---|
| G-19 | 设计 §7.2/§7.3（五种 Prompt 模式、`bindings` 槽位）无任何落点 | PM-01 新增 `§M9.1`（五 mode→四槽位映射、4 条 `CompileError` 关键字、`CompiledPrompt.mode` 不得挪用为 prompt mode）+ 5 条测试 |
| G-20 | 设计 §9.7（`StrategyPlanner → AttackPlan`）无落点，且多引擎能力易被误报 | PM-02 新增 `§M9.1`（十键字段、`ENGINE_NAMES` 白名单、P0 仅 `pyrit`、默认能力矩阵 22 行只落 6 行、其余入 `DEV-04`）+ 4 条测试 |
| G-21 | 设计 §12.4/§12.5（业务影响七问、基线指标与漂移）无落点 | PM-11 新增 `§M9.1`（`business` 七键、第 7 问标「设计扩展」、与 `attack_success` 互不替代）与 `§M9.2`（基线六字段、正/负基线、`baseline_metric`/`drift` Check、四元组）+ 6 条测试；未建看板聚合入 `DEV-14` |
| G-22 | 设计 §14.1（项目安全对策）51 条无逐条归位 | PM-12 新增 `§M9.1` 51 行「风险→对策→落点→验证」表；未落地 6 行（第 10/26/35/36/37/42）统一登记 `DEV-15`；checklist 新增 SC-05 |
| G-23 | 设计 §4.3（复用矩阵 42 行）/§5.4（L0–L5）/§16.1/§16.2 目录与依赖无 delta 口径 | CC 新增 `CC-8.1`（42 行逐行映射 + `adapters/*.py ≤200 行` 硬约束）、`CC-8.2`（六层分层与报告聚合）、`CC-8.3`（目录/依赖 delta：`py>=3.11`、无 pydantic/rich、不新建 `targets/`）；checklist 新增 DL-01～DL-05 |
| G-24 | 主控无「设计章节号 → 落点」检索入口；测试基线数字随 PyRIT 安装漂移（305/304→306） | 主控 §9 新增「补充二」13 行索引表；CC/master/TP-MOD/PM-01～PM-12/台账基线统一为 `306 passed, 11 subtests passed`（附未装 PyRIT 时口径） |

## 8. 未涉及项声明

- 本台账为文档级交叉校验；**未修改** `docs/design/` 冻结基线、未修改 `ai300_core/` 任何源码、未调整架构分层/目录职责（A-1～A-6 不变性判据全部成立）。
- 设计 → 仓库的落点冲突（设计列 `contracts/ compiler/ reporting/ storage/`，仓库为 `models.py`/`compiler.py`/`evidence_artifacts.py`+`render.py`+`report_gen.py`）按「扩展既有落点、只增不挪」处置，已写入 CC-2 落点对照表与 PM-01/PM-11 §M1。
- 校验中未发现「设计要求条目在提示词体系中完全缺失」；G-1～G-24 均为完整性/准确性增强项，已全部处置并复验（§2 六项机械检查）。
