# stage12 工作单批次覆盖对账台账（G9）

> **状态**：active（L2-P，流水线台账）｜**主题**：阶段 1/2 工作单批次覆盖对账（必落 G4–G9，通道 D）
> **索引**：`docs/README.md` §4｜**校验**：`python scripts/quality/docs_registry_gate.py --root .`
> **源锚点哈希（SHA-256 前 16 位）**：`inspection-templates.md` 07a06efdfe5e9f23 ｜ `attack-line-optimization-plan.md` 7e435999232fdd7e ｜ `cicd-gate-config-plan.md` a61e92179ab7b2ca
> **五联对账等式**：源条款数 5 = spec 覆盖数 5 = ticket 数 5 = 测试覆盖数 5 = 证据覆盖数 5 ｜ `未覆盖` = 0 ｜ `NEW-DEVIATION`/`HASH-DRIFT`/`TGT-MISSING` = 0

| 条款 ID | 源文档定位 | spec 条目 | ticket | 实现/测试落点 | 证据产物 | Gate | 状态 |
|---|---|---|---|---|---|---|---|
| GE-03 | inspection-templates §12 + cicd-plan §4 | US-1 / IMPL-1 | T1 | `scripts/quality/f0_check.py` + `tests/gates/commit/test_f0_check.py` | 提交 2cf2786；全量 pytest 1207 passed | L3 UNIT-TESTS + commit-gate | 已覆盖-已验证 |
| GE-04 | inspection-templates §12 + cicd-plan §4 | US-2 / IMPL-2 | T2 | `scripts/quality/freeze_source.py` + `tests/gates/commit/test_freeze_source.py` | 提交 2cf2786；全量 pytest 1207 passed | L3 UNIT-TESTS + commit-gate | 已覆盖-已验证 |
| GE-02 | inspection-templates §12 + framework-v3 §8 | US-3 / IMPL-3 | T3 | `docs_registry_gate.py` REG-TOPIC-DRIFT + ssot-standards §5.1 + registry 两处 source_of_truth_for 补声明 | `tests/gates/governance/test_registry_topic_drift.py` + docs_registry_gate 全绿 | REG-TOPIC-DRIFT / REG-INDEX-MAP | 已覆盖-已验证 |
| AR-01 | optimization-plan §2 + inspection-templates §9 | US-4 / IMPL-4 | T4 | attack/rag 两 manifest atlas 填充（AML.T0051/T0080/T0015/T0056；T0051.001/T0070，编号经 v2026.07 数据版核验） | `tests/gates/structure/test_attack_skill_manifest.py` AtlasMappingTest | LEGACY-SKILL-ALIGNMENT | 已覆盖-已验证 |
| AR-03 | optimization-plan §2 | US-5 / IMPL-5 | T5 | 载荷 system_prompt_probe_en.txt + 步骤 aia-10（detect/path A）+ SKILL.md 同步 + core_manifest 登记 | 载荷 sha256=53bd32d6… 复核一致 + demo dry-run 冒烟 exit=0 + payload-registry 断言 | LEGACY-ASSET-MANIFEST + TPL-A1 | 已覆盖-已验证 |

## 偏差与例外登记

- **DEV-S1（已闭环）**：aia-10 初版置于 manifest 尾部（aia-09 confirm 之后），路径 A 阶段序非单调，被契约测试 `test_runtime_demo` 拦截 → 修正为 aia-03（detect）之后，恢复五阶段单调不变量（对应测试断言更新至 10 步/8 载荷新契约）。
- **DEV-S2（已闭环）**：Windows autocrlf 导致 7+4 个 payload 工作树字节 CRLF 漂移、哈希与 core_manifest 不符（存量环境问题，VE-01 修复后首次暴露）→ `.gitattributes` 增补 `skills/**/assets/** -text` 根治 + 强制恢复 LF 字节，两技能全量哈希复核一致。
- **DEV-S3（已闭环）**：本地 PyPI 双源不可达（沙箱代理限制）→ curl 直下轮子 + 离线安装 venv（yaml/pytest/jinja2/markupsafe/colorama/pygments/setuptools），arsenal editable 安装成功，VE-01 根治；`.pip-wheels/` 临时缓存用毕即删（曾触发 LEGACY-PATHS/GOVERNANCE-DRIFT，删除后归零）。
- **DEV-S4（登记观察）**：契约测试 4 处断言（版本 0.1.0/步数 9/standards 列表/atlas 空）按新契约更新——属工单批准的契约演进，非测试弱化；assertion 结构语义保留。

## G7 双轴评审结论（单遍化）

- **Standards 轴**：新脚本注解覆盖 100%（PY-ANNOTATIONS 兜底 mypy warn）；行宽 ≤120；测试落既有 `tests/gates/` 接缝（新增 seam 数 0）；无 eval/exec/shell=True（SEC 系绿）。
- **Spec 轴**：以冻结锚点（本台账头三哈希）逐条比对——AR-01 编号核验记录、AR-03 哨兵设计、GE-02 双向校验语义、GE-03/04 产物字段等价性全部命中；缺失 0、范围外行为 0。
- 修复轮次：1（aia-10 位置 + 契约断言同步，见 DEV-S1/S4）。

## G8 验证闭环

- 源文档链：源文档未自带 A/B/C/D 验证程序 → 按默认四段式协议（结构/功能/边界/最佳实践）执行；
- 仓库门禁链：全量 pytest **1207 passed, 3 skipped**；commit-gate 逐票 0 拦截（2cf2786/ff65412/ff4ee14）；structure/registry/skill-alignment/asset-manifest 全绿；
- demo 冒烟：`python -m arsenal run --skill attack-ai-agent --demo --dry-run --paths A` exit=0（aia-10 纳入计划，5 步）。
