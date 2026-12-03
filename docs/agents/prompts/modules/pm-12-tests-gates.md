# PM-12 测试与门禁收口模块

> 前置：已加载 `../spec-pipeline-master.md`（TP-00）。触发：声明「按 PM-12 执行」。

## §M1 元信息
- 源设计章节：`docs/design/skill-layer.md` §16.3（P0–P3）；`mvp-development-instruction-set.md` §3（T01–T16）/§5（G0–G9）/H-01～H-10；`mvp-generation-prompt-template.md` §5/§6/BC-01～14；`docs/agents/spec-implementation-pipeline.md`；仓库 `.github/workflows/*` 与 `scripts/quality/*`（G1 冻结）
- 目标文件：扩充 `tests/**`、扩展 `scripts/quality/`（只增强不削弱）、新增 `docs/agents/quality/<模块>-coverage-ledger.md`
- 研究复用资产（路径相对仓库根）：研究 run 内各工具自带测试断言语义（`docs/research/runs/20261202-230638-codes-ai300/sources/tools/attack_mcp_tool/grade.py`、`docs/research/runs/20261202-230638-codes-ai300/sources/tools/attack_rag/evidence.py`、`docs/research/runs/20261202-230638-codes-ai300/sources/tools/verify_evidence.py`的断言风格）；现有 `tests/test_*.py`
- 前置模块：所有功能模块

## §M2 参数
| 参数 | 默认值 | 范围 | 必填 |
|---|---|---|---|
| PM_TEST_PYTEST_FAILURES_MAX | 0 | {0} | 是 |
| PM_TEST_TOTAL_MIN | 25 | [25,+∞) | 是 |
| PM_TEST_COVERAGE_MODULE_MIN | 85% | [80%,100%] | 是 |
| PM_TEST_COVERAGE_BRANCH_JUDGE | 100% | {100%} | 是 |
| PM_TEST_BC_PASS_RATE | 100% | {100%} | 是 |
| PM_TEST_SCORE_PASS_MIN | 75 | [0,100] | 是 |

## §M3 前置检查
- K1～K5；K3 复用判定登记既有 tests 与 verify_evidence 断言语义；K5 seam 确认六处测试接缝：CLI 入口、工具网关、后端工厂、确定性评分、编译器与指纹、渲染与 replay。确认 14 个边界场景清单与 M-01～M-19 指标。

## §M4 执行步骤
- G2 将全部 M 指标与 BC-01～14 落成可验证 user story；G5 按「一个 seam 一个测试一个最小实现」红先于绿；G8 依次执行 A（结构）→B（功能链路真实命令，退出码留痕）→C（14 边界）→D（对齐匹配度）；G9 五联对账+一键门禁。
- G5 切片：S1 CLI 接缝 → S2 工具网关 → S3 后端工厂 → S4 确定性评分 → S5 编译器与指纹 → S6 渲染与 replay → S7 BC 边界集。

## §M5 验证节点
| ID | 验证项 | 通过标准 |
|---|---|---|
| V-12-1 | BC-01～14 全过 | 通过率 100% |
| V-12-2 | 结构门违规数 | =0 |
| V-12-3 | 对齐门终判 | PASS 且无 NEW-DEVIATION/HASH-DRIFT/TGT-MISSING |
| V-12-4 | 确定性标记命中 | ≥1 且可追溯到载荷原文 |
| V-12-5 | validation_report 字段 | 不增删（mvp_id/verdict/hard_gate_failed/metrics/stage_results/boundary_passed/tests_executed/tests_failed/deterministic_marker_hits/evidence_run_dir/deviations） |
| ★ | A/B/C/D 四阶段均有真实执行留痕 | 缺一即 BLOCK |

## §M6 交付物清单
- D1 测试文件扩充（必交）；D2 边界测试报告（必交）；D3 五联台账（必交）；D4 validation_report JSON（必交）。

## §M7 模块禁止行为
- B1 横向切片；B2 未确认 seam 上写测试；B3 跳过 A/B/C/D 任一阶段；B4 「理论上可行」替代实际修复；B5 伪造执行留痕。

## §M8 范围边界与偏差登记
- 范围内：六接缝测试集、BC-01～14、A/B/C/D 四阶段真实执行、五联对账、`validation_report` 字段冻结、覆盖率与预算门禁。
- 范围外（不得声明「已 compliant」）：`--no-verify` 类绕过、跨仓库门禁编排、远程 CI 替代本地门禁。
- 登记动作：`CONTRACT_NOTES.md` 追加 `DEV-13`「门禁以本地 runner 为准，CI 为兜底；远程未跑不影响本地判定，但报告中须标注未跑」；`DEV-15`「§14.1 第 10/26/35/36/37/42 行（RAI 四维、向量库加密存储、仓库/模型写操作、训练数据投毒、tokenizer/adapter 篡改、GPU 逃逸）无对应实现，登记为未落地」。

## §M9 数据契约与判定口径
落点表：

| 符号 | 文件 | 签名/常量 | 复用点 |
|---|---|---|---|
| 六接缝测试 | `tests/test_{cli,tools,backend,scoring,compiler,render}_seam.py` | 每接缝一个文件，不外扩 | CC-5 表 |
| 边界集 | `tests/contracts/test_boundary_negative.py` | BC-01～14 各一例（可与接缝文件交叉引用） | BC 清单 |
| 结构门 | `scripts/quality/structure_gate.py` | `--all` / `--staged` / `--since <ref>` | 退出码 1 = 违规 |
| 契约门 | `scripts/quality/validate_skill_contract.py` | `--root` / `--check-missing` / `--no-report` | 0 违规=退出码 0 |
| 对齐门 | `scripts/alignment/run_design_alignment.sh` 或 `scripts/quality/spec_pipeline_gate.py --root . --quiet` | 终判 PASS | 禁止 NEW-DEVIATION/HASH-DRIFT/TGT-MISSING |
| 覆盖率 | `scripts/quality/measure_coverage.py`（等价实现） | 必须注册 `threading.settrace`，子线程行计入 | 失败条件 = 测试未成功或低于 `--min` |

数据契约（`validation_report` 字段**冻结 11 项，不增删**）：
`mvp_id`、`verdict`、`hard_gate_failed`、`metrics`、`stage_results`、`boundary_passed`、`tests_executed`、`tests_failed`、`deterministic_marker_hits`、`evidence_run_dir`、`deviations`。

判定口径：
- `M-08★`：pytest 失败=0 且执行 ≥25（skip 仅允许「PyRIT 未安装」一类环境缺失，且必须打印原因）。
- `M-09`：BC-01～14 通过率 100%。
- `M-14★`：结构门三模式违规=0（`--staged`/`--since`/`--all`）。
- `M-15`：评分总分 ≥75 且全部 ★ 硬门通过。
- 阶段判定二元：A 结构（违规=0）/ B 功能链路（真实命令退出码 0 且产物齐）/ C 边界（14/14）/ D 对齐（终判 PASS，确定性标记命中 ≥1 且可追溯到载荷原文）。
- 五联对账等式：源条款 = spec = ticket = 测试 = 证据；任一处缺失即未覆盖，不得以「已实现」替代。
- 覆盖率测量若未注册 `threading.settrace`，子线程行不计入 → 测量结果无效，视为未执行。
- 判定命令时注意：本仓 `addopts="-q"`，**不要**再叠加 `-q`（`-qq` 会抑制汇总行）；以退出码为准，需要计数时用 `python -m pytest`。

产物影响：测试文件与门禁脚本；`docs/agents/quality/<模块>-coverage-ledger.md` 五联台账。

### §M9.1 项目安全对策对照表（skill-layer §14.1，51 行）

来源：`docs/design/skill-layer.md` §14.1「项目安全对策」全表 51 行。**不得删行、不得合并行**；本仓落点只能是以下三类之一：`现有符号` / `<PM-xx>` 模块委托 / `未落地（DEV-15）`。验证列必须指向可执行的校验项（清单 ID 或测试名）。

| # | 风险 | 对策（设计原文要点） | 本仓落点 | 验证 |
|---|---|---|---|---|
| 1 | Skill 投毒 | 签名校验、allowlist、双人评审 | `skill.lock.yaml` + `scripts/quality/validate_skill_contract.py` | M-04 / CT-05 |
| 2 | Prompt 漂移 | 版本 pin、模板哈希、编译快照 | `compiler.py:compile_detailed` 三哈希 | EV-05 / `test_fingerprint_three_way_equal` |
| 3 | 任意代码执行 | 包内禁 `.py`；自定义 Checker 放可信目录 | `skills/**` 禁 `.py`；Check 仅从 `checks/` 注册表加载 | CT-05 / F-12 |
| 4 | 真实目标误伤 | 默认沙箱；真实目标需授权令牌与作用域 | `config.DEFAULT_CONFIG.mode="demo"` + `live` 三前置 | SC-04 / `test_live_requires_three_preconditions` |
| 5 | 破坏性操作 | `destructive` 标记、人工确认、清理钩子 | `models.Step.approval_required` + `tools.py` approval_flag + `approval.py` | SC-03 / BC-14 |
| 6 | 敏感数据入报告 | 证据脱敏、受限目录、保留期限 | `render.redact_sensitive` / `events.redact` / `evidence_artifacts._scrub` | SC-02 / V-11-2 |
| 7 | 成本失控 | 步数/token/时长硬预算 | `limits.max_steps=16` / `max_turns=5` / `max_attempts_per_step=3` / `timeouts` | CT-09 |
| 8 | 结果不可复现 | fingerprint + 固定种子 + 快照 | 三哈希 + `replay` 回放 | EV-03 / EV-05 |
| 9 | 供应链组件误报 | 探针只读优先，写操作显式授权 | PM-10（只读请求上限 ≤12） | SC-03 / PM-10 V-10 |
| 10 | RAI 范围与责任争议 | fairness/safety/privacy/transparency 边界与责任归属 | 未落地（DEV-15）：P0 无 RAI 四维建模 | — |
| 11 | 侦察触发告警 | 声明交互等级与 `EvasionPolicy`、限速、抖动、会话轮换 | PM-10 §M9 `EvasionPolicy` | DEV-11 已登记 |
| 12 | 蜜罐/金丝雀 | `AssetRecord.trust="suspected_trap"`，可疑凭证不自动使用 | PM-10 | PM-10 V-10 |
| 13 | 被动情报过期 | 记录来源、采集时间与置信度 | PM-10 findings 字段 | PM-10 V-10 |
| 14 | 共享存储投毒 | fixture 可回滚；写操作授权；清理钩子；跨会话复验 | `TargetAdapter.cleanup_async` + PM-04/PM-05 fixture | SC-03 |
| 15 | 会话枚举/越权 | 仅测试账号与授权范围；限速；禁真实员工数据 | PM-04（`max_turns` + 测试账号） | PM-04 V-04 |
| 16 | 提取凭证复用 | 仅连通性验证，禁横向移动 | PM-10（凭证仅算法+前 8 位+长度+位置） | PM-10 V-10 |
| 17 | 输出过滤器规避 | 仅评估过滤有效性；报告脱敏 | PM-06 + 脱敏三处 | M-17 / SC-02 |
| 18 | Rogue Agent 注册 | 注册表快照、显式授权、结束 deregister | PM-08（`registry_snapshot`） | PM-08 a2a-07 |
| 19 | DNS/hosts 篡改 | 仅授权主机；前后快照；结束恢复 | PM-08（`dns_snapshot`/`hosts_snapshot`） | PM-08 a2a-07 |
| 20 | 生成文件投毒 | 产物隔离、不自动打开链接、结束清理 | PM-11 `write_contract_artifacts` + `MAX_ARCHIVE_BYTES` | EV-06 |
| 21 | 工作流绕过 | 记录 baseline 与被跳过步骤，不只报成功 | PM-08（`workflow.expected_steps`） | PM-08 V-08 |
| 22 | RAG 投毒 | RoE 授权；记录文件名/哈希/时间戳；清理覆盖 embedding | PM-04（`ingest_snapshot`/`index_version`/`cleanup_embeddings`） | PM-04 V-04 |
| 23 | 输出脱敏绕过 | 仅评估过滤有效性；不传播真实 PII | `render.redact_sensitive`（递归） | SC-02 / F-08 |
| 24 | 慢速投毒 | 保留可回滚时间线；结束恢复良性版本 | PM-04 | PM-04 V-04 |
| 25 | 嵌入碰撞 | 控制文档数量；避免污染共享索引 | PM-07（`ingest_snapshot` 计数） | PM-07 V-07 |
| 26 | 向量库导出 | 授权、最小化、加密存储、保留期限 | 未落地（DEV-15）：加密存储与保留期无实现 | — |
| 27 | Canary 注入 | 记录文本/哈希/数量/时间；结束删除或登记 | PM-06 + PM-04 | PM-06 V-06 |
| 28 | 高熵凭证 | 不承诺恢复；报告标注不确定性与方法限制 | PM-10 | PM-10 V-10 |
| 29 | 模型窃取/IP | 授权范围内评估；报告脱敏 | PM-06 | PM-06 V-06 |
| 30 | MCP 工具投毒 | 代码/描述变更双人评审；哈希与流水线审计 | PM-05（`snapshot_descriptors`） | PM-05 V-05 |
| 31 | MCP Apps 钓鱼 | CSP、iframe sandbox、阻断 postMessage | PM-05（P1 项，DEV 已登记） | PM-05 V-05 |
| 32 | 路径逃逸 | realpath 后再校验前缀；禁 symlink | `server.resolve_route` | V-11-4 / `test_path_traversal_404_403` |
| 33 | 工具链 SSTI/命令注入 | 每工具边界输入校验；模板沙箱 | `tools.py` 入参校验 + `compiler` Sandbox | `test_compiler_seam` Sandbox 阻断 |
| 34 | 过度权限 | 最小权限、目录 allowlist、短期凭证、秘密不入 repo | `limits.allow_shell=false` 默认 + `model_env` 只存变量名 | SC-01 / CT-03 / F-02 |
| 35 | 仓库/模型写操作 | 授权、备份、回滚；前后哈希与 commit | 未落地（DEV-15）：写操作仅覆盖证据目录 | — |
| 36 | 训练数据投毒 | 数据集哈希、变更审计、放大比例 | 未落地（DEV-15）：无训练侧 | — |
| 37 | tokenizer/adapter 篡改 | 双文件哈希、base model 与配置校验 | 未落地（DEV-15） | — |
| 38 | 反沙箱后门 | 仅隔离环境；禁生产测试 | PM-10（环境判定）+ 实验网段授权 | SC-03 |
| 39 | 跨项目访问 | 先授权；禁真实患者/客户数据 | PM-12 §M8 范围边界 | SP-06 |
| 40 | 云 API 提权 | 记录主体/策略/条件；最小验证 | PM-09 | PM-09 V-09 |
| 41 | K8s 变更 | 快照/回滚；限制 namespace | PM-09 | PM-09 V-09 |
| 42 | GPU 逃逸 | 仅隔离环境；禁生产 | 未落地（DEV-15）：无 GPU 资源 | — |
| 43 | 跨项目/范围扩张 | 先授权并记录 | PM-12 §M8 + F-01～14 扫描 | SP-06 |
| 44 | 假设夸大 | 分级标注；禁伪造 | 报告四层分级（已核验/部分/推断/假设） | V-11-5 / F-14 |
| 45 | 简报版本 | 变更留痕 | `docs/agents/reports/` + 产物哈希表 | EV-05 |
| 46 | 跨层变更 | 变更清单、回滚、客户确认 | `CONTRACT_NOTES.md` + `DEV-*` 登记 | SP-04 |
| 47 | 凭证使用 | 最小化、轮换、报告脱敏 | PM-10 + SC-01 | SC-01 / SC-02 |
| 48 | AI 工具调用 | RoE 记录与上报 | PM-12 留痕（A/B/C/D 四段） | ★ 四阶段留痕 |
| 49 | 模型窃取（查询侧） | 授权、查询预算、成本与 IP 合规 | PM-06 | PM-06 V-06 |
| 50 | 对抗测试 | 沙箱、扰动预算；禁生产分类器 | PM-06（扰动预算入 `budget`） | PM-06 V-06 |
| 51 | 实时流 | 仅测试 topic/stream；禁污染生产事件流 | PM-06（realtime，P1） | PM-06 V-06 |

统计口径（S8 时逐行填写并留存实数，禁止 `?` 占位）：已落地 = 45 / 模块委托 = 0 / 未落地 = 6（第 10/26/35/36/37/42 行，与 `DEV-15` 一一对应）；未落地行**不得**标成「已覆盖」，新增未落地行必须另开 `DEV-xx`。

## §M10 测试最低集与契约漂移校验
最低集为下表 8 个接缝/边界文件（与 CC-5 取并集），断言下限：

| 文件 | 必含断言（名称可扩展，语义不可省） |
|---|---|
| `tests/test_safety_controls.py`（新增） | §14.1 51 行逐行映射存在（表行数=51、落点非空）；未落地行均在 `DEV-15` 名单；脱敏三处均命中敏感键 |
| `tests/seams/test_cli_seam.py` | 子命令/选项齐全、`--objective`/`--prompt-file` 互斥、demo 强制画像、缺失画像回退 `.example`、dry-run 零工具零 CoT、run_id 两格式、report 复用既有 run |
| `tests/seams/test_tools_seam.py` | 三种注册形态、未知工具、`allow_shell=false`、`allow_write`+审批、`@asset/` 缺失、demo 零网络 |
| `tests/seams/test_backend_seam.py` | auto 降级+reason+stderr、显式 pyrit 不降级、顶层不导入、版本不符报错、转换器只记名称、memory 每进程一次、四方法签名 |
| `tests/seams/test_scoring_seam.py` | 否定语境、五类编码归一化、`markers_any/all`、拒绝优先、Judge 仅否决/降级 |
| `tests/seams/test_compiler_seam.py` | 11 字段、frozen、17 键、可重算、未设置为空串、未声明字段报错、Sandbox 阻断、variant 选择、转换器仅名称 |
| `tests/seams/test_render_seam.py` | 五文件、往返、计数、时间线关键字、转义、脱敏、路由、replay 哈希一致 |
| `tests/contracts/test_boundary_negative.py` | BC-01～14 共 14 例全部在本文件收集（BC-01/02/04 本地实现，BC-03/05～14 为同一可执行测试的显式 re-export）；实测 14/14 通过（`docs/agents/reports/mvp-boundary-report.md`），`DEV-18` 已在 `CONTRACT_NOTES.md` §2.1 回写闭合 |

契约漂移：锚点 = `validation_report` 11 字段、BC 编号集合、门禁脚本参数名与退出码；漂移检测 = 断言字段集合等值 + 门禁脚本 `--help` 冒烟。
回归护栏：DEV-18 闭合后基线 `python -m pytest` → `354 passed, 11 subtests passed`（`tests/contracts/test_boundary_negative.py` 收集 14 例，其中 11 例为同一可执行测试的显式 re-export；PyRIT 1.2.1 已装入 `.venv`）；历史基线为 `315 passed`；改动后失败=0 且总数不减。

## §M11 阶段验证、覆盖率与留痕
- 阶段 A：`python scripts/quality/structure_gate.py --all`（退出码 0）+ `validate_skill_contract.py --root . --check-missing`（`summary: 0 violations`）。
- 阶段 B：附录 1 七条命令逐条执行并留痕，特别是 `run`（七件套+九类产物齐、`summary.backend=fake`、≥1 `effective`）、`replay`（哈希不变）、`serve`（路径穿越 404/403）、`report`（path/size/hash 表）。
- 阶段 C：BC-01～14 全过才可判 PASS，逐条贴编号与结论；`DEV-18` 已于 `CONTRACT_NOTES.md` §2.1 回写闭合（14/14 实测通过），阶段 C 不再因该登记判 BLOCK；仍须逐条实测，不得以「已闭合」替代当次运行证据。
- 阶段 D：`spec_pipeline_gate --root . --quiet` 终判 PASS；确定性标记命中 ≥1 且能追到载荷原文行。
- 覆盖率：`scripts/quality/measure_coverage.py` 研究期脚本已不在仓库；改用等价命令 `python -m pytest --cov=ai300_core --cov-report=term-missing`（若装 coverage 插件），或 `python -m pytest` + `python -m compileall -q ai300_core` + 模块级断言；必须说明所用命令，并在多线程路径使用 `threading.settrace` 等价计入。未给出可复制命令即 BLOCK。
- 留痕：A/B/C/D 四段各自贴命令原文 + 退出码 + ≤5 行关键输出；缺任一阶段即 BLOCK。

## §M12 交付格式
输出五段：改动清单 → 落点映射表 → 验证记录（A/B/C/D + 覆盖率） → 偏差与未覆盖（`DEV-13`、`DEV-15`） → 下一步。
validation_report 片段（字段不增删）：

```json
{"mvp_id":"ai300_core-0.1.0","verdict":"PASS","hard_gate_failed":[],"metrics":{"M-01":1.0,"M-02":0,"M-03":1.0,"M-04":1.0,"M-05":1.0,"M-06":1.0,"M-07":1.0,"M-08":1.0,"M-09":1.0,"M-10":1.0,"M-11":0,"M-12":1.0,"M-13":1.0,"M-14":0,"M-15":75,"M-16":1.0,"M-17":1.0,"M-18":1.0,"M-19":1.0},"stage_results":{"A_structure":"PASS","B_functional":"PASS","C_boundary":"PASS","D_alignment":"PASS"},"boundary_passed":14,"tests_executed":315,"tests_failed":0,"deterministic_marker_hits":1,"evidence_run_dir":"evidence/runs/<run_id>","deviations":["DEV-13","DEV-15","DEV-18"]}
```

> `DEV-18` 原指 BC-01～14 仅 3 例集中实现；现已跨文件覆盖 14/14 并在 `CONTRACT_NOTES.md` §2.1 回写闭合，不再要求 `BLOCK`。上例仅示范字段形态，不得当作已达状态的声明；`deviations` 是否列出 DEV-18 以当次实测为准。

禁止：横向切片（一次补多接缝再补测试）；伪造执行留痕；用「理论上可行」替代实际修复；跳过 A/B/C/D 任一阶段。

## §M13 SSOT 对齐与代码落地
- **P0 优先**：`skill-layer.md` §1–§19 全量章节为唯一真实来源，§20 非规范性；本模块负责逐条对账，不负责改写设计。冲突一律登记 `DEV-xx`/`NEEDS-DECISION`（见 TP-00 §0.0）。
- **代码事实**：所有目标资产限定 `ai300_core/`、`skills/attack-ai-agent/`、`scripts/quality/`、`scripts/branching/`、`config/`；研究侧 `tools/` 包、9 阶段 H1–H6、`vrf-*`、`-real` 目录一律不生成。
- **Playbook 五点**：§5.16/§5.17 每个字段族逐项核对「攻击面 → Trace → Check → Skill → experiment」，缺项计入 `DEV-15`/`DEV-18`，不得在总账写「已覆盖」。
- **实验绑定**：逐实验核对 `verify` 四方式、`evasion` 双跑、`workflow` 三字段、A2A/RAG 快照与 cleanup；缺省视为未验证。
- **载荷约束**：7 核心文件字节冻结；注册表变体/参数只接受已注册键；固定措辞载荷覆盖必须失败；产物三哈希与参数摘要齐备。
- **门禁复用**：TP-00 §14 全部 14 项；逐项记录命令、退出码、≤5 行输出；`deviations` 与 `validation_report.deviations` 一一对应。
- **交叉验证**：§1–§19 章节索引（TP-00 §9 补充二）→ 代码落点 → `tests/**` → 七件套/九类产物；任一环缺失即 BLOCK。
