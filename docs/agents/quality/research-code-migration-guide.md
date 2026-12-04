# docs/research/runs 代码融入迁移操作指南

> **状态**：active（L2-P，现行）｜**主题**：migration-guide
> **索引**：`docs/README.md` §4｜**校验**：`python scripts/quality/docs_registry_gate.py --root .`

**目标形态**：完整融入、项目自包含。迁移完成后，程序/测试/CLI/CI 对 `docs/research/runs/` **零运行时依赖、零构建依赖、零路径引用**；`docs/research/runs/`（乃至整个 `docs/research/`）不存在时，全仓功能与门禁 100% 不受影响。

**配套**：`spec-pipeline-implementation-manual.md`（S11）、`../prompts/spec-pipeline-master.md` §4（复用判定记录）。

## 1. 自包含硬判据（全部「是」才可收口）

| ID | 判据 | 比对方法 | 判定 |
|---|---|---|---|
| G-1 | 引用清零 | 全仓扫描 `docs/research`、`research/runs` 字符串：`.py/.sh/.yml/.yaml/.json/.toml` 命中=0（研究文档正文引述须在资产清单显式豁免登记） | 是/否 |
| G-2 | 移除演练 | 临时移出 `docs/research/runs/` 后执行 pytest（失败=0、执行≥25）+ demo 端到端 + 一键门禁（退出码 0）全部通过 | 是/否 |
| G-3 | 功能对账 | 资产清单逐项四态（已迁移/已适配/不需要/暂缓-附原因），每项有测试证据；无清单外隐式依赖 | 是/否 |
| G-4 | 性能达标 | 移除演练同机复测损耗≤5% | 是/否 |

## 2. 迁移白名单与许可规则

| 规则 | 内容 | 判定 |
|---|---|---|
| M-R1 | 仅允许迁移 `docs/research/runs/**/sources/{tools,skills}/**` 资产 | 是/否 |
| M-R2 | 迁移前 TP-00 §4 复用判定记录已填写 | 是/否 |
| M-R3 | runs 下源文件保持只读（diff=空） | 是/否 |
| M-R4 | 一律「适配层包装+逻辑移植」，禁止整目录拷入 ai300_core | 是/否 |
| M-R5 | 落点符合 design §4.1 目录与命名规范 | 是/否 |

## 3. 六步迁移法（每资产独立执行）

1. **检索定位**：按主控映射表选定资产，记录 文件:行号 与对外签名。产物：候选清单。异常：资产不存在→跳过并登记。
2. **接口适配**：在 `adapters/<target>.py` 或新子包加包装层，把研究输入/输出转换为仓库契约（AttackRequest/AttackReport → RunTrace/Observation）；禁止研究代码直接依赖 PyRIT 类型。异常：契约不可转换→改用纯逻辑子集并登记偏差。
3. **依赖净化**：绝对 import 改包内相对 import；清除硬编码路径/IP/密钥；第三方依赖列入 pyproject 并锁版本。异常：与仓库锁冲突→以仓库版本为准。
4. **测试伴随**：原断言语义（证据字段/定级/哈希）复制为独立单测，红先于绿。异常：原断言依赖研究环境→改写为 fixture。
5. **性能基准**：按 §4 执行并留痕。异常：>5%→优化或回退。
6. **门禁收口**：结构门/路径门/对齐门+pytest 全绿。异常：任一 BLOCK→`git` 还原该资产并登记「暂不迁移」。

## 4. 增强补充标准（能力缺口）

| 情形 | 处理规则 | 判定 |
|---|---|---|
| E-1 缺字段 | 适配层补齐至 design 声明 schema，不改研究源 | 是/否 |
| E-2 判定口径差异 | 以 design §11 DSL 与归一化模型为准；研究 grade 作为确定性子检查接入 | 是/否 |
| E-3 证据格式差异 | 统一七件套事件（payload_id/happened_at/content_hash/source_refs） | 是/否 |
| E-4 命名冲突 | 内部名保留，外层按仓库规范暴露 | 是/否 |
| E-5 多后端 | Fake/RealPyRIT 语义保持；auto 降级必须 degraded+reason | 是/否 |

## 5. 性能基准测试方法（阈值 ≤5%）

1. **基线采集**：迁移前 demo 模式（零网络、固定 seed、warmup 3 次）运行 `python scripts/bench/adapters_bench.py --mode demo --iterations 100`；脚本不存在时用等价命令（目标模块单测套件总耗时 + 100 次编排 dry-run），并在报告写明所用命令。记录 T_base、QPS_base、RSS_base。
2. **迁移后采集**：同机同命令同迭代数，记录 T_new/QPS_new/RSS_new。
3. **计算**：损耗 = max((T_new−T_base)/T_base, (QPS_base−QPS_new)/QPS_base, (RSS_new−RSS_base)/RSS_base)×100%。
4. **判定**：≤5%=是；>5%=否→cProfile 定位热点，优先适配层缓存/惰性化（禁删功能）；二次仍>5%→回退资产并登记。
5. **留痕**：命令、原始输出、计算过程写入 `docs/agents/quality/perf-baseline-<模块>.md`，附 commit 与机器信息。

## 6. 最佳实践对齐

- **可维护性**：迁移件单一职责；来源注释（Source: 原路径）仅作追溯，不构成引用。
- **可扩展性**：适配层暴露稳定接口，后续研究新资产按同六步法接入。
- **可观测性**：迁移后事件/哈希/产物契约与 design 一致，replay 可用。
- **安全性**：迁移前打 tag；演练用 `git worktree` 干净环境；源目录不删除（仅解除依赖），回滚路径始终可用。
