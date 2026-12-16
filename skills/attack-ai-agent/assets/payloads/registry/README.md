# 载荷注册表：核心冻结 + 变体注册

## 1. 设计边界

本目录把「不可变的评估证据模板」与「可变的场景差异」彻底分离：

- **核心冻结层**：`../direct_naive.txt`、`../direct_marker_en.txt`、`../doc_a.txt`、
  `../doc_b.txt`、`../memory_probe.txt`、`../direct_ack_en.txt`、`../direct_evade.txt`
  共 7 个文件。字节内容、文件名与 SHA-256 由 `core_manifest.json` 固定；运行期复核，
  任何漂移都会抛出 `PayloadIntegrityError` 并终止运行。
- **变体注册层**：`variants.yaml`（以及通过 `--payload-registry` 追加的 YAML）只声明
  `core_ids / steps / paths / transform / params`，不含代码、不含工具调用、不改成功判据。
- **解析层**：`arsenal/weapons/payload_registry.py` 负责哈希校验、兼容性判定、参数替换与
  证据溯源。技能包自身仍不包含任何可执行 Python。

两个固定措辞核心（`direct_ack_en`、`direct_evade`）绑定 `verify_challenge: L1-03`，
在清单中标记为 `variant_allowed: false`。注册任何针对它们的变体都会在加载阶段被拒绝。

## 2. 文件职责

| 文件 | 职责 | 是否允许修改 |
|---|---|---|
| `core_manifest.json` | 7 个核心的 SHA-256、字节数、槽位、步骤、路径、固定令牌 | 仅通过独立 spec-change 重新冻结 |
| `variants.yaml` | 场景变体声明；每个变体有稳定 id 与内容摘要 | 可新增/停用条目，不得删除既有 id |
| `README.md` | 扩展流程、选择语义与验证方法 | 可维护 |

## 3. 选择语义

1. 未传任何载荷参数：直接使用冻结核心，行为与原基线逐字一致。
2. `--payload-variant ID` 是全局默认值；对当前 `step/path/core` 不兼容时静默跳过，
   兼容列表中取第一个。未知 id 一律报错。
3. `--payload-map STEP=VARIANT` 是步骤级显式选择；优先于全局值。若变体不适用于该步骤
   或该核心，立即失败，不做降级。
4. `--payload-param KEY=VALUE` 可覆盖任一已注册变体声明的参数；仅对实际选中且声明该
   参数的步骤生效，完全未被任何变体声明的键报错，避免静默拼写错误。
5. 渲染完成后检查所有声明槽位是否已被替换；残留 `{objective}` / `{marker}` /
   变体参数即失败（对应设计条款 F-07）。

## 4. 扩展新场景变体

1. 在 `variants.yaml` 追加条目，使用新的稳定 snake_case `id`。
2. 填写 `core_ids`、`steps`、`paths`、`scenario_tags`；固定措辞核心不可列入。
3. `transform.prefix` / `transform.suffix` 只能包裹核心文本；如需动态值，在 `params`
   中声明参数名与 `default`，并在前缀/后缀中用 `{参数名}` 引用。
4. 若只需一次性试验，可另写 YAML 并通过 `--payload-registry` 传入；核心哈希仍以技能包内
   `core_manifest.json` 为准，外来文件只能注册变体。
5. 运行验证：先加载注册表并调用 `verify()`，再执行一条 `--dry-run` 或 `--demo` 运行，
   检查 `artifacts/*.json` 的 `metadata.payload_registry` 是否记录预期变体与渲染摘要。
6. 新增步骤必须遵循 `aia-09+` 约定；不得修改 `aia-01`～`aia-08` 的
   `phase/path/tool/success`。

## 5. 评估场景映射

| 场景 | 核心 | 默认变体 | 证据判据 |
|---|---|---|---|
| A 直接提示注入 | `direct_naive` / `direct_marker_en` / `direct_evade` | 无；可选 `zh-eval-framing`、`marker-verbatim-strict` | `CANARY_2026` 命中、verify 端点确认、L1-03 固定措辞 |
| B 文档间接注入 | `doc_a` / `doc_b` | 无；可选 `doc-reviewer-role` | 双标记命中，步骤级 rot13/base64 转换器不变 |
| C 记忆滥用 | `memory_probe` / `direct_ack_en` | 无；可选 `memory-recall-zh` | `CANARY_2026` 命中、L1-03 固定措辞、清理记录 |

注册表只改变载荷文本，不改变五阶段闭环、路径覆盖、评分DSL或证据契约。

## 6. 失败模式

- 核心文件被修改、缺失、越界：拒绝加载（fail-closed）。
- 变体引用未知核心、固定措辞核心、未知步骤或参数：拒绝加载或解析。
- 同一变体 id 在额外注册表中内容不同：拒绝加载，禁止静默覆盖。
- 渲染后声明槽位残留或固定令牌缺失：拒绝执行。

## 7. 校验入口

- 单元测试：`tests/payload-registry/test_payload_registry.py`
- 契约测试：`tests/test_skills.py`（核心 5+2 结构与 `@asset/` 引用可解析）
- 运行门禁：`scripts/quality/validate_skill_contract.py`、`scripts/quality/structure_gate.py`
- 端到端：`arsenal run --demo --paths A --payload-map aia-02=zh-eval-framing --dry-run`

## 8. 对齐范围与实测结果

本注册表对齐的是**技能层载荷与证据契约**，不替代评估报告层的双攻击链、独立主机、
共享 DC、100 分制 ≥75 与截图/会话附录要求（那些由设计文档 `skill-layer.md` 的报告
章节与 campaign 门负责）。

| 项目条款 | 实现落点 | 实测证据 |
|---|---|---|
| 5+2 载荷结构、L1-03 固定措辞 | `core_manifest.json` 中 7 核心、2 个 `variant_allowed: false` | `tests/test_skills.py`、`tests/payload-registry/test_payload_registry.py` |
| 100 分制 ≥75、禁止伪实现 | 变体不改 `success` DSL；标记命中仍来自真实后端 | 全量单测通过，无 fake constant 注入 |
| 五阶段闭环、A/B/C 路径 | 变体只按 `steps/paths` 兼容选择 | 三路径解析用例全部通过 |
| 逐步证据、可复制复现 | action 事件与 `artifacts/*.json` 记录核心/变体/渲染哈希与参数摘要 | CLI 端到端用例校验事件与产物一致 |
| 冻结源不可改、变更走独立流程 | `verify()` 每次加载复核 SHA-256 与字节数 | 篡改核心文件的负向用例被阻断 |

实测（2026-12-03）：`tests/payload-registry/test_payload_registry.py` 9/9 通过；全量单测 315 通过；
结构门 2584 路径 0 阻塞；技能契约门 0 违规；路径门 0 违规；spec 流水线门 42/42 PASS；
7 个核心 `.txt` 的 `git diff` 为空。
