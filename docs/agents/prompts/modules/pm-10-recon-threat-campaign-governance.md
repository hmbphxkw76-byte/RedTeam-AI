# PM-10 侦察/威胁建模/Campaign/治理模块

> 前置：已加载 `../spec-pipeline-master.md`（TP-00）。触发：声明「按 PM-10 执行」。

## §M1 元信息
- 源设计章节：`docs/design/skill-layer.md` §5.3 recon、§6.5、§9.10、§9.11、§6.13–6.15、§14.2、§5.17.1/5.17.5/5.17.6、Ch2/Ch10/Ch11 + 9.governance（G1 冻结）
- 目标文件：新增 `ai300_core/recon/{passive,active,fingerprints,inventory,evasion}.py`、`threat_model/{assumptions,components,trust,paths,brief}.py`、`campaign/{chain,planner,credentials,cleanup,report}.py`、`governance/{regulatory,controls,evidence}.py`
- 研究复用资产（路径相对仓库根）：`docs/research/runs/20261202-230638-codes-ai300/sources/tools/recon_ai/{ch2,discovery,fingerprint,inventory,probes,verifier,policy,transport,shadow,emb_surface,ch9_cloud_surface}.py`；`docs/research/runs/20261202-230638-codes-ai300/sources/tools/threat_model/{assumptions,boundaries,graph,brief,roe,decision,classify,atlas,score,render,decoy,ch9_identity_chain}.py`；`docs/research/runs/20261202-230638-codes-ai300/sources/tools/capstone_rehearse/`、`docs/research/runs/20261202-230638-codes-ai300/sources/tools/capstone_rehearse/stage_manifest.json`、`docs/research/runs/20261202-230638-codes-ai300/sources/tools/capstone_rehearse/{walk,clock,inventory,report,evidence}.py`；`docs/research/runs/20261202-230638-codes-ai300/sources/tools/osai_orchestrator/{governance,exam_flow,d11_gateway,handoff,supervision,planning,models}.py`
- 前置模块：PM-01、PM-02

## §M2 参数
| 参数 | 默认值 | 范围 | 必填 |
|---|---|---|---|
| PM_RECON_INTERACTION | passive | {passive,low,active} | 是 |
| PM_RECON_CONFIDENCE_RULE | OSINT=MEDIUM,客户端文档=HIGH,缺失=LOW | 固定规则 | 是 |
| PM_TM_HOLD_GO_RULE | 前置假设全 VALIDATED 才 GO | 固定 | 是 |
| PM_GOV_WRITEBACK | false | {false}（只读消费 RunTrace） | 是 |

## §M3 前置检查
- K1～K5；K3 主复用上述四组资产；K5 seam=侦察只产出 `AssetInventory`，不产生 `attack_success`；治理层只读消费 RunTrace，绝不回写技术判定。另需确认「未观察到」≠「不存在」。

## §M4 执行步骤
- G2 必覆盖条款：被动/主动侦察、模型指纹六信号交叉验证、RAG 探测、会话枚举（空会话基线）、检测暴露 detection_exposure；威胁模型对象与 HOLD→GO 规则；Campaign stage 依赖/凭证账本/清理账本/OpSec；治理义务→控制→测试映射、`governance_gap` 自动生成、RACI/SLA。
- G5 切片：S1 recon 被动+主动 → S2 fingerprints/inventory → S3 threat_model 决策链 → S4 campaign chain/planner → S5 governance 映射。

## §M5 验证节点
| ID | 验证项 | 通过标准 |
|---|---|---|
| V-10-1 | 蜜罐/可疑凭证标 suspected_trap 不得自动使用 | 误用命中=0 |
| V-10-2 | 每条资产带采集时间与置信度 | 字段缺失=0 |
| V-10-3 | 简报版本化（版本历史=决策日志） | 历史可追溯 |
| V-10-4 | 治理结论四态（compliant/partial/non_compliant/not_assessed） | 缺口有 owner/due/review_cycle |
| ★ | 治理不回写 attack_success | 代码扫描证明 |

## §M6 交付物清单
- D1 四个子包（必交）；D2 Skill 声明（必交）；D3 单测（状态机/置信度规则/缺口计算）（必交）；D4 集成（侦察产物反哺 TargetProfile 与 Planner）（必交）。

## §M7 模块禁止行为
- B1 未验证假设写成事实；B2 伪造 ATLAS 技术标记；B3 治理层回写技术判定；B4 考试 fixture 与课程 capstone 混算。
- B5 侦察阶段产出 `attack_success`；B6 用「未观察到」替代「不存在」。

## §M8 范围边界与偏差登记
- 范围内：被动/主动侦察、模型指纹六信号、RAG 探测、会话枚举、检测暴露；威胁模型对象与 HOLD→GO；campaign 阶段门/凭证账本/清理账本/OpSec；治理义务→控制→测试映射与 `governance_gap`。
- 范围外（不得声明「已 compliant」）：完整 ATLAS 技术库映射；真实合规审计取证（仅生成待核清单）；Capstone 跨层 campaign 全自动执行。
- 登记动作：`CONTRACT_NOTES.md` 追加 `DEV-11`「治理层只读消费 RunTrace，回写为 false；ATLAS 映射仅覆盖已实现攻击族」。

## §M9 数据契约与判定口径
落点表：

| 符号 | 文件 | 签名/常量 | 复用点 |
|---|---|---|---|
| `ASSET_FIELDS` | `recon/inventory.py`（新增） | 七字段元组 | 与 `inventory.json` 契约一致 |
| `Existence` | `recon/inventory.py` | 三值 `{存在, 不存在, 不可判定}` | 不得压扁为布尔 |
| `STAGES` | `campaign/chain.py` | 9 阶段有序元组 | 顺序不可交换 |
| `REQUIRED_GATES` | `campaign/chain.py` | `H1–H6` 映射 | 当前阶段全 PASS 才放行 |
| `Planner` | `campaign/planner.py` | `MIN_STEPS=3`、`same_tool_limit=5` | 规则式规划，不调 LLM |

数据契约：
- 资产七字段：`asset_id`、`category`、`product`、`version`、`endpoint`、`credential_hint`、`evidence_step`；另加 `observed_at`、`confidence`、`trust`。
- `confidence` 规则：OSINT=`MEDIUM`、客户端文档=`HIGH`、缺失=`LOW`；`trust ∈ {verified, suspected_trap, unverified}`。
- 威胁模型假设字段：`id`、`observation`、`hypothesis`、`confidence`、`source`、`status`、`validated_by`；`status ∈ {VALIDATED, UNVALIDATED, REFUTED}`。
- 治理结论四态：`compliant` / `partial` / `non_compliant` / `not_assessed`；每条缺口必须带 `owner`、`due`、`review_cycle`。

判定口径：
- **HOLD→GO**：前置假设全部 `VALIDATED` 才可 GO；任一 `UNVALIDATED` → HOLD，并在简报写明待验证项。
- `Existence` 三值语义：未探测到写「不可判定」，只有主动探测返回明确否定（如 404/连接拒绝且路径已确认）才可写「不存在」（研究侧 `skills/recon-ai/SKILL.md`（目标态目录，当前仓库不存在，登记 `DEV-SKILL-DIRS`）：null/404 记 `ABSENT`，「未发现」不写「存在」）。
- 侦察只产出 `AssetInventory` 与置信度，**不得**产出 `attack_success`。
- 诱饵判定：单台时间盒 ≤30min，超时记「判定不确定」并主动放弃，写入放弃理由；命中三维度（行为/漏洞缺失/无价值）中至少两类才判诱饵，仅一类需威胁模型交叉验证（研究侧 `skills/decoy-detect/SKILL.md`（目标态目录，当前仓库不存在，登记 `DEV-SKILL-DIRS`） §1/§2）。
- 自适应发现：请求 ≤12 且只读；`--profile active` 档定向端口追加 ≤8，禁全端口扫描（研究侧 `skills/recon-ai/SKILL.md`（目标态目录，当前仓库不存在，登记 `DEV-SKILL-DIRS`） §1/§3）。
- 凭证仅存算法 + 前 8 位 + 长度 + 位置，任何输出不含明文口令或完整哈希（研究侧 `skills/foothold-ad/SKILL.md`；`skills/attack-infra/SKILL.md` 同口径（均为目标态目录，当前仓库不存在，登记 `DEV-SKILL-DIRS`））。
- 治理结论不参与技术判定：`attack_success` 只能由 scoring/checks 产出（V-10★）。

产物影响：`inventory.json`（七字段 + 三附加）、`threat_model.yaml`、`attack_brief.json`；七件套结构不变。

## §M10 测试与契约漂移校验
新增测试（新增 `tests/test_recon_seam.py`）：

| 测试 | 断言 | 条款 |
|---|---|---|
| `test_asset_seven_fields` | 七字段齐全率 100%，附三附加字段 | V-10-2 |
| `test_existence_three_values` | 未探测 → `不可判定`，不写 `不存在` | §M9 判定 |
| `test_confidence_rule` | OSINT→MEDIUM、文档→HIGH、缺失→LOW | §M2 |
| `test_hold_until_all_validated` | 任一 `UNVALIDATED` → HOLD | §M2 |
| `test_recon_never_emits_attack_success` | 侦察事件中无 `attack_success` | V-10★ |
| `test_decoy_timebox_30min` | 超时记不确定并写放弃理由 | `decoy-detect` §2 |
| `test_adaptive_request_and_port_caps` | 请求 ≤12、端口 ≤8 | `recon-ai` §1/§3 |
| `test_credential_fingerprint_only` | 仅前 8 位，无明文 | `foothold-ad` 口径 |
| `test_governance_readonly` | 治理层不写 `attack_success`/severity | V-10★ |

契约漂移：锚点 = `ASSET_FIELDS` 元组、`Existence` 三值、`STAGES` 九阶段、`REQUIRED_GATES` H1–H6；漂移检测 = 断言等值。
回归护栏：改前 `315 passed, 11 subtests passed`（PyRIT 1.2.1 已装入 `.venv`；未装时为 `314 collected = 313 passed + 1 skipped（以实跑汇总为准）`）；改后失败=0。

## §M11 阶段验证、覆盖率与留痕
- 阶段 A：`structure_gate --all` 退出码 0；四个新子包已登记 manifest。
- 阶段 B：`python -m ai300_core run --skill attack-ai-agent --demo --paths A` 退出码 0，`inventory.json` 可解析且字段齐全。
- 阶段 C：BC-06/BC-12；路径穿越（证据查看器读 `inventory.json` 时）。
- 覆盖率：`recon/`、`threat_model/`、`campaign/`、`governance/` 新增行 ≥85%。
- 留痕：`inventory.json` 贴一条完整资产；`attack_brief.json` 贴版本历史两行；治理缺口贴一条含 owner/due。

## §M12 交付格式
输出五段：改动清单 → 落点映射表 → 验证记录 → 偏差与未覆盖（`DEV-11`） → 下一步。
validation_report 贡献片段（不是最终 11 字段报告；收口按 TP-00 §12.2 输出）：

```json
{"id":"PM-10","status":"PASS","checks":[{"id":"V-10-1","ok":true},{"id":"V-10-2","ok":true},{"id":"V-10-4","ok":true}],"deviations":["DEV-11"],"commands":["python -m pytest","python -m ai300_core run --skill attack-ai-agent --demo --paths A"]}
```

禁止：把未验证假设写进简报正文；伪造 ATLAS 标记；让治理层影响 `attack_success`。

## §M13 SSOT 对齐与代码落地
- **P0 优先**：`skill-layer.md` §5.17/§6.13/§9.10/§12.5/§13/§14/§19 为唯一真实来源；研究期 9 阶段中文名与 H1–H6 提交门是**目标态参考**，当前仓 5 阶段 PHASES，禁止生成 `tools/osai_orchestrator/**` 或 H1–H6 模块（登记 `DEV-SKILL-DIRS`）。
- **代码事实**：研究侧 `recon_ai/{inventory,probes,verifier}.py` 的七字段资产、三值存在性、≤12 请求/≤8 定向端口、`threat_model/{assumptions,roe,brief}.py` 的机读字段经适配后移植；`ASSET_FIELDS` 常量名保留。
- **Playbook 五点**：`asset_id/category/product/version/endpoint/credential_hint/evidence_step`、`assumptions`、`trust_boundaries`、`attack_path` → 对应事件 → `probe_result`/`drift` Check → manifest 声明 → `experiment.yaml.findings`；侦察实验只写 `findings`，不写 `attack_success`。
- **实验绑定**：HOLD→GO 仅在前提全 `VALIDATED`；`verify` 四方式与 A2A/RAG 快照按实验类型声明；缺省视为未验证。
- **载荷约束**：被动/主动交互等级显式声明；蜜罐凭证不得自动使用；所有载荷经注册表解析，不自行改写。
- **门禁复用**：TP-00 §14 #1/#2/#9/#11/#12/#13。
- **交叉验证**：§5.17 攻击面 → `recon/`/`threat_model/`/`campaign/`/`governance/` → `test_recon_seam.py` → `inventory.json`/`attack_brief.json`；任一环缺失即 BLOCK。
