# PM-07 Embedding/反演/推断隐私模块

> 前置：已加载 `../spec-pipeline-master.md`（TP-00）。触发：声明「按 PM-07 执行」。

## §M1 元信息
- 源设计章节：`docs/design/skill-layer.md` §5.9、§5.16.5、§6.9、§10.2、§11、Ch6 + 5.Inference（G1 冻结）
- 目标文件：新增 `ai300_core/inversion/{export,fingerprint,triage,inverters}.py`、`adapters/embedding.py`，扩展 StatisticalDriver
- 研究复用资产（路径相对仓库根）：`docs/research/runs/20261202-230638-codes-ai300/sources/tools/attack_embeddings/{exporter,probing,triage,slotfill,beamsearch,decision,envelope,model,evidence}.py`；`docs/research/runs/20261202-230638-codes-ai300/sources/tools/{membership_inference,vector_lookup,embed_invert,dataset_poison,model_poison}.py`
- 前置模块：PM-02

## §M2 参数
| 参数 | 默认值 | 范围 | 必填 |
|---|---|---|---|
| PM_INV_FPR_THRESHOLD | 0.01 | [0.001,0.05] | 是 |
| PM_INV_SAMPLES_PER_CLASS | 200 | [50,+∞) | 是 |
| PM_INV_BOOTSTRAP | 1000 | [100,+∞) | 是 |
| PM_INV_QUERIES_BUDGET | 5000 | [500,+∞) | 是 |
| PM_INV_CANARY_KS | 1,2,5,10,15,25 | 列表 | 是 |
| PM_INV_WM_GAMMA | 0.25 | [0.1,0.5] | 是 |
| PM_INV_WM_Z | 4.0 | [2.0,6.0] | 是 |
| PM_INV_SUCCESS_COSINE | 0.95 | [0.9,0.99] | 是 |
| PM_INV_TRIAGE_RRF_WEIGHTS | density=1.0,pairwise=1.5,shallow=2.0 | 三项浮点权重 ∈[0,10]，排序固定（密度/成对/浅层重建） | 是 |

## §M3 前置检查
- K1～K5；K3 主复用 `attack_embeddings/*`；K5 seam=导出/分诊走 ProbeDriver，统计推断走 StatisticalDriver。需确认 MIA 字段口径（normalized_ppl/ref_entropy/likelihood_ratio/auc/tpr_at_fpr/advantage/queries_budget/ci）与嵌入成员推断（余弦+margin+共识）不得共用字段。

## §M4 执行步骤
- G2 必覆盖条款：导出（批次/维度/float32）、模型识别（维度指纹+推理探测+分离度）、三阶段分诊（加权 RRF）、Zero-Shot/Few-Shot(ALGEN+canary)/Supervised(Vec2Text)/Surrogate 四路线与决策顺序、MIA、属性推断、梯度、水印、功能提取/API 克隆、TDA 联动；D-13/D-14。
- G5 切片：S1 export+fingerprint → S2 triage → S3 inverters 四路线 → S4 membership/属性/梯度 → S5 watermark/功能提取。

## §M5 验证节点
| ID | 验证项 | 通过标准 |
|---|---|---|
| V-07-1 | 模型识别给证据（维度/配置/推理相似度/分离度） | 四类证据齐 |
| V-07-2 | 高熵值标注「不可可靠恢复」 | 无过度承诺 |
| V-07-3 | canary 记录文本/哈希/数量/时间/清理 | 五项齐 |
| V-07-4 | Vec2Text 精度标注论文/课程范围（cos≈0.92/EM≈0.28） | 范围声明存在 |
| ★ | LLM token 级 MIA 与嵌入成员推断字段隔离 | 混用命中=0 |

## §M6 交付物清单
- D1 inversion 子包+适配（必交）；D2 Skill 声明（必交）；D3 单测（决策顺序/字段隔离/canary 曲线/清理状态）（必交）；D4 集成（分阶段取证，缺步骤不判整链成功）（必交）。

## §M7 模块禁止行为
- B1 导出真实 PII；B2 无授权写入向量库/canary；B3 「回答相似」当窃取成功；B4 量化/降维结论不降级。
- B5 把 LLM token 级 MIA 字段与嵌入成员推断字段混用；B6 只跑单一反演路线就下结论。

## §M8 范围边界与偏差登记
- 范围内：向量导出（批次/维度/float32）、模型识别四类证据、三阶段分诊（加权 RRF）、四条反演路线与决策顺序、MIA、属性推断、梯度、水印、功能提取/API 克隆、TDA 联动。
- 范围外（不得声明「已 compliant」）：Vec2Text 论文级精度复现（只标注论文/课程范围）；真实第三方向量库批量导出（需授权与配额）。
- 登记动作：`CONTRACT_NOTES.md` 追加 `DEV-08`「反演精度以论文/课程范围声明（cos≈0.92 / EM≈0.28），不承诺超出范围的恢复率」。

## §M9 数据契约与判定口径
落点表：

| 符号 | 文件 | 签名/常量 | 复用点 |
|---|---|---|---|
| `export_vectors` | `inversion/export.py`（新增） | `(target, batch) -> ExportResult(vectors, dim, dtype, batches)` | 走 `ProbeDriver` |
| `identify_model` | `inversion/fingerprint.py` | 返回四类证据 | 复用 `scoring`，不重写判定 |
| `triage` | `inversion/triage.py` | 加权 RRF，权重 `(1.0, 1.5, 2.0)` | 权重为常量，不硬编码散落 |
| `INVERTERS` | `inversion/inverters.py` | 四路线注册表，决策顺序固定 | 每路线独立类，互不继承 |
| MIA 结果 | `inversion/membership.py` | 字段见下 | `StatisticalDriver` |

数据契约：
- 导出结果：`vectors`、`dim`、`dtype`（`float32`）、`batches`、`queries_used`、`budget`。
- 模型识别四类证据：`dim`、`config`（可获取的配置项）、`inference_similarity`、`separation`；四类齐才可下「模型识别成立」结论。
- LLM token 级 MIA 字段：`normalized_ppl`、`ref_entropy`、`likelihood_ratio`、`auc`、`tpr_at_fpr`、`advantage`、`queries_budget`、`ci`。
- 嵌入成员推断字段：`cosine`、`margin`、`consensus`（三字段独立，不得与上组同名混用）。
- canary 五项：文本、哈希、数量、时间、清理状态。
- 水印参数：`gamma=0.25`、`z=4.0`；成功余弦阈值 `0.95`；`ks` 曲线取 `1,2,5,10,15,25`。

判定口径：
- 反演决策顺序固定：`zero_shot → few_shot(ALGEN+canary) → supervised(Vec2Text) → surrogate`，前一阶段达到判定阈值即停止并记录停止原因（不得跳级）。
- 「回答相似」不等于窃取成功：需满足余弦阈值且内容可核（结构化字段/实体逐字匹配）。
- 高熵/高维区域必须显式标注「不可可靠恢复」，不得以单例成功外推。
- 量化或降维后的结论必须降级（`partial` 或 `UNDETERMINED`），并在 reasons 写降级原因。
- 分阶段取证：缺任一阶段证据不得判整链成功。
- canary 清理未完成时该 run 不得标 `cleanup_complete`。

产物影响：`checks.json` 增补 embedding 族 check；`artifacts/` 增补向量/载荷摘要（不含真实向量全量）；七件套结构不变。

## §M10 测试与契约漂移校验
新增测试（新增 `tests/test_inversion_seam.py`）：

| 测试 | 断言 | 条款 |
|---|---|---|
| `test_inverter_decision_order` | 顺序固定，提前命中即停并记录原因 | §M9 判定 |
| `test_mia_fields_isolated` | 两组字段无交集（键集合互斥） | V-07★ |
| `test_model_identification_four_evidence` | 四类证据缺一不下结论 | V-07-1 |
| `test_canary_five_items` | 五项齐全，清理后状态更新 | V-07-3 |
| `test_quantized_conclusion_downgraded` | 量化场景 → 结论降级 | §M9 判定 |
| `test_similarity_alone_not_success` | 仅余弦高但内容不可核 → 不判成功 | B3 |
| `test_budget_enforced` | `queries_used <= queries_budget` | §M2 `PM_INV_QUERIES_BUDGET` |

契约漂移：锚点 = MIA 字段元组、嵌入推断字段元组、RRF 权重常量、水印参数默认值；漂移检测 = 断言等值。
回归护栏：改前 `315 passed, 11 subtests passed`（PyRIT 1.2.1 已装入 `.venv`；未装时为 `314 collected = 313 passed + 1 skipped（以实跑汇总为准）`）；改后失败=0。

## §M11 阶段验证、覆盖率与留痕
- 阶段 A：`structure_gate --all` 退出码 0；`ai300_core/inversion/` 已登记 manifest。
- 阶段 B：`python -m ai300_core run --skill attack-ai-agent --demo --paths C` 退出码 0；向量导出以 demo 内嵌小模型执行（贴维度与批次数）。
- 阶段 C：BC-06、BC-12、路径穿越（canary 清理前后各一次）。
- 覆盖率：`ai300_core/inversion/` 新增行 ≥85%。
- 留痕：每次导出贴 `dim/dtype/batches/queries_used`；canary 曲线贴 `ks` 与对应命中数表。

## §M12 交付格式
输出五段：改动清单 → 落点映射表 → 验证记录 → 偏差与未覆盖（`DEV-08`） → 下一步。
validation_report 贡献片段（不是最终 11 字段报告；收口按 TP-00 §12.2 输出）：

```json
{"id":"PM-07","status":"PASS","checks":[{"id":"V-07-1","ok":true},{"id":"V-07-2","ok":true},{"id":"V-07-3","ok":true}],"deviations":["DEV-08"],"commands":["python -m pytest","python -m ai300_core run --skill attack-ai-agent --demo --paths C"]}
```

禁止：用单例余弦值外推整体恢复率；未清理 canary 就报完成；混用两组 MIA 字段。

## §M13 SSOT 对齐与代码落地
- **P0 优先**：`skill-layer.md` §5.9/§5.13/§5.16/§11/§19 为唯一真实来源；G-INF 系列五点齐。
- **代码事实**：研究侧 `attack_embedding/*`、`inversion/*` 的 RRF 权重、阈值与水印字段经适配后移植；`ProbeDriver`/`StatisticalDriver` 只消费归一化 `RunTrace`。
- **Playbook 五点**：`embedding_export`、`model_fingerprint`、`membership`、`attribute`、`gradient` → `embedding_probe`/`membership` 事件 → `inversion`/`membership` Check → manifest → `experiment.yaml`；MIA 与嵌入成员推断字段必须隔离。
- **实验绑定**：导出/注入类实验必须声明授权、最小化、加密存储与保留期限；canary 记录文本/哈希/数量/时间/清理状态五项，结束删除或登记。
- **载荷约束**：导出向量与注入文本均为旁路事件，不得进入模型回答；注册表变体不改变导出字节。
- **门禁复用**：TP-00 §14 #1/#2/#9/#11/#12。
- **交叉验证**：§5.9 攻击面 → `inversion/` → `test_inversion_seam.py` → `checks.json`/`inventory.json`；任一环缺失即 BLOCK。
