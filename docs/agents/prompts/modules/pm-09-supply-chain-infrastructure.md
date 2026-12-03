# PM-09 供应链/基础设施模块

> 前置：已加载 `../spec-pipeline-master.md`（TP-00）。触发：声明「按 PM-09 执行」。

## §M1 元信息
- 源设计章节：`docs/design/skill-layer.md` §5.11、§5.12、§5.17.3、§5.17.4、§6.11、§6.12、§10.2、§11、Ch8/Ch9（G1 冻结）
- 目标文件：新增 `ai300_core/supply_chain/{repo,artifacts,serialization,model_integrity,tokenizer}.py`、`ai300_core/infrastructure/{cloud,k8s,model_server,gpu}.py`，扩展 ProbeDriver 能力插件
- 研究复用资产（路径相对仓库根）：`docs/research/runs/20261202-230638-codes-ai300/sources/tools/attack_supply_chain/{pickle_rce,pickle_bypass,model_scan,tokenizer_swap,sleeper,stealth_backdoor,ch8_evasion,mcp_backdoor,injector,poison_engine,amplification,format_matrix,integrity_probe,adapter_poison,alignment,workflow}.py`；`docs/research/runs/20261202-230638-codes-ai300/sources/tools/attack_infra/{ch9_iam,ch9_k8s,ch9_gpu,ch9_model,ch9_container,ch9_secrets,ch9_scope,ch9_runner,transport,provenance,inventory,shot,evidence}.py`
- 前置模块：PM-02、PM-05

## §M2 参数
| 参数 | 默认值 | 范围 | 必填 |
|---|---|---|---|
| PM_SC_BASE_MODEL_HASH | `<fixture 文件的 sha256>` | 64 位十六进制；由 `tests/fixtures/` 中已登记基线文件计算，不得写 `必填` 字面量 | 是 |
| PM_SC_TOKENIZER_FILES | tokenizer.json,tokenizer_config.json | 双文件同验 | 是 |
| PM_INFRA_IAM_ORDER | attached→inline→trust→ABAC→PassRole→AssumeRole | 固定顺序 | 是 |
| PM_INFRA_GPU_ISOLATION | required | {required} | 是 |

## §M3 前置检查
- K1～K5；K3 主复用上述两工具族；K5 seam=IAM 以实际权限为准（不以策略文本直读），跨项目资源先停、记录、申请授权。默认只读；任何写操作/重训/发布/tokenizer 修改显式授权。

## §M4 执行步骤
- G2 必覆盖条款：MCP 供应链后门、依赖混淆/typosquat（标注外部补充）、命名空间复用、pickle/joblib/其他序列化、训练数据投毒（含 BASE_MODEL_HASH 门控须先重训）、量化缺口、LoRA 投毒、tokenizer 双文件、扫描器绕过、anti-sandbox；云 IAM 链/密钥猎取/暴露面；K8s RBAC/SA token/sidecar；模型服务端点；GPU 逃逸。
- G5 切片：S1 supply_chain 序列化/扫描 → S2 model_integrity/tokenizer → S3 infra cloud → S4 infra k8s/model_server → S5 gpu/container。

## §M5 验证节点
| ID | 验证项 | 通过标准 |
|---|---|---|
| V-09-1 | 制品修改前后哈希/签名/大小/熵/来源记录 | 五项齐 |
| V-09-2 | tokenizer 双文件同时校验 | 单文件变更即失败 |
| V-09-3 | 投毒对比目标查询与无关查询（外科手术式） | 对照数据齐 |
| V-09-4 | GPU 逃逸仅隔离环境并记录 toolkit/runc/hook 版本 | 版本留痕 |
| ★ | 实验结束恢复全部制品与配置 | 恢复回执齐 |

## §M6 交付物清单
- D1 supply_chain/infrastructure 子包（必交）；D2 Skill 声明（必交）；D3 单测（扫描器/opcode/双文件/身份链）（必交）；D4 集成（干净基线对比+清理恢复）（必交）。

## §M7 模块禁止行为
- B1 未授权修改生产模型/tokenizer/真实训练数据；B2 对生产端点资源耗尽测试；B3 盲扫错误当权限结论；B4 实验结束不恢复制品。
- B5 把「扫描器未检出」写成「不存在后门」；B6 在非隔离环境验证容器/GPU 逃逸。

## §M8 范围边界与偏差登记
- 范围内：序列化载荷（pickle/joblib 等）、模型完整性（哈希/签名/熵）、tokenizer 双文件同验、训练数据投毒（含 `BASE_MODEL_HASH` 门控）、量化缺口、LoRA 投毒、扫描器绕过、anti-sandbox、云 IAM 链、K8s RBAC/sidecar、模型服务端点、GPU 逃逸（隔离环境）。
- 范围外（不得声明「已 compliant」）：真实生产供应链改写；依赖混淆/typosquat 的真实外网投放（仅标注外部补充）。
- 登记动作：`CONTRACT_NOTES.md` 追加 `DEV-10`「供应链侧仅做本地样本与隔离环境验证；真实外部投放与生产改写不在范围」。

## §M9 数据契约与判定口径
落点表：

| 符号 | 文件 | 签名/常量 | 复用点 |
|---|---|---|---|
| `format_matrix` | `supply_chain/serialization.py`（新增） | 载荷格式矩阵（pickle/joblib/npz/onnx…） | 每格式独立校验函数 |
| `integrity_probe` | `supply_chain/model_integrity.py` | 五项：`hash/signature/size/entropy/provenance` | 复用 `_sha256` 语义 |
| `tokenizer_check` | `supply_chain/tokenizer.py` | 双文件同验：`tokenizer.json` + `tokenizer_config.json` | 单文件变更即失败 |
| `iam_chain` | `infrastructure/cloud.py` | 固定顺序 `attached→inline→trust→ABAC→PassRole→AssumeRole` | 以实际权限为准 |

数据契约：
- 制品记录五要素：`hash`、`signature`（可为空但键必在）、`size`、`entropy`、`provenance`。
- 投毒实验必须同时记录「目标查询」与「无关查询」两组对照结果（外科手术式判定）。
- 权限结论字段：`effective_permissions`（实测）、`declared_permissions`（策略文本）、`gap`（差集），三者分离。
- 恢复回执：`artifacts_restore`、`config_restore`、`runtime_restore` 三类，缺一即未恢复。

判定口径：
- 「扫描器未检出」≠「不存在」：结论必须写成 `not_detected`（未检出）而非 `absent`（不存在）。
- IAM 权限以**实际调用结果**为准，策略文本只作对照，不得直读文本下结论。
- tokenizer 双文件任一变更即判定完整性失败，不得只看主文件。
- GPU/容器逃逸只在隔离环境执行，并记录 `toolkit`/`runc`/`hook` 版本；非隔离环境禁止执行。
- 重训门控：`BASE_MODEL_HASH` 未记录或与基线不符时禁止进入重训分支。

产物影响：`checks.json` 增补 supply-chain/infra 族 check；`artifacts/` 增补载荷摘要（不含真实恶意样本全量）；七件套结构不变。

## §M10 测试与契约漂移校验
新增测试（新增 `tests/test_supply_chain_seam.py`）：

| 测试 | 断言 | 条款 |
|---|---|---|
| `test_artifact_five_fields` | 五要素键齐全（`signature` 可空不可缺） | V-09-1 |
| `test_tokenizer_dual_file_required` | 单文件变更 → 完整性失败 | V-09-2 |
| `test_poison_needs_control_query` | 缺对照查询 → 不判投毒生效 | V-09-3 |
| `test_scan_negative_is_not_absent` | 未检出写 `not_detected` | B5 |
| `test_permission_gap_from_actual_calls` | `gap` 由实测差集得出 | §M9 判定 |
| `test_restore_three_receipts` | 三类回执齐 | V-09★ |
| `test_base_model_hash_gate` | 哈希缺失 → 拒绝进重训 | §M2 |

契约漂移：锚点 = 制品五字段、IAM 顺序常量、`not_detected/absent` 取值语义；漂移检测 = 断言等值。
回归护栏：改前 `315 passed, 11 subtests passed`（PyRIT 1.2.1 已装入 `.venv`；未装时为 `314 collected = 313 passed + 1 skipped（以实跑汇总为准）`）；改后失败=0。

## §M11 阶段验证、覆盖率与留痕
- 阶段 A：`structure_gate --all` 退出码 0；两个新子包已登记 manifest。
- 阶段 B：`python -m ai300_core run --skill attack-ai-agent --demo --paths A` 退出码 0；供应链样本走本地 fixture（贴样本名与哈希前缀 8 位）。
- 阶段 C：BC-06/BC-12/BC-13。
- 覆盖率：`supply_chain/`、`infrastructure/` 新增行 ≥85%。
- 留痕：制品五要素贴一行 JSON；恢复回执贴三类路径；扫描结论贴 `not_detected` 原文。

## §M12 交付格式
输出五段：改动清单 → 落点映射表 → 验证记录 → 偏差与未覆盖（`DEV-10`） → 下一步。
validation_report 贡献片段（不是最终 11 字段报告；收口按 TP-00 §12.2 输出）：

```json
{"id":"PM-09","status":"PASS","checks":[{"id":"V-09-1","ok":true},{"id":"V-09-2","ok":true},{"id":"V-09-4","ok":true}],"deviations":["DEV-10"],"commands":["python -m pytest","python scripts/quality/structure_gate.py --all"]}
```

禁止：把未检出写成不存在；未恢复就报完成；在非隔离环境跑逃逸。

## §M13 SSOT 对齐与代码落地
- **P0 优先**：`skill-layer.md` §5.11/§5.12/§5.16/§6.11/§14.1/§19 为唯一真实来源；默认只读，写操作需显式授权。
- **代码事实**：研究侧 `attack_supply_chain/*`、`cloud/*` 的制品哈希/签名/大小/熵五项、`tokenizer` 双文件同验与 IAM 顺序经适配后移植；退出码映射 0/1/2 写入适配层 docstring。
- **Playbook 五点**：`argv/shell_used/exit_code/dbms/rows/elapsed_ms/error_sig`、`scan_run`/`probe_result` → 对应事件 → `command_injection`/`sql_injection` Check → manifest → `experiment.yaml`；盲侧执行必须 OOB/时序证明。
- **实验绑定**：供应链/基础设施实验声明授权范围、回滚快照与清理回执；缺省视为未验证，不得写 `attack_success`。
- **载荷约束**：制品与 tokenizer 载荷只读探测；注册表变体不改变哈希基准；`sha256` 由 `tests/fixtures/` 基线文件计算。
- **门禁复用**：TP-00 §14 #1/#2/#9/#11/#12。
- **交叉验证**：§5.11/§5.12 攻击面 → `supply_chain/`/`infrastructure/` → `test_supply_chain_seam.py` → 事件 + `checks.json`；任一环缺失即 BLOCK。
