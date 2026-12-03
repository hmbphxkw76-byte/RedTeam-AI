# research → design 自动化校验规则说明

校验器：`.workbuddy/skills/research/scripts/alignment/design_alignment.py`
策略来源：`policy.json`；路由来源：`routing_rules.json`。
终判：存在任意 `BLOCK` 规则命中即为 `BLOCK`，命令退出码 1；否则 `PASS`，退出码 0。

## 1. 条目契约

- **粒度**：研究文档中每个 `[Cnnn]` 标记为一个对齐项；同一标记多次出现只保留首次实质行，ID 为 `<doc_stem>::Cnnn`（命名空间隔离，跨文档不冲突）。
- **范围**：`docs/research/*.md` 顶层文件，排除 `runs/`、`reports/`；围栏代码块内不抽取。
- **必备字段**：`id`、`doc`、`claim`、`line`、`heading`、`category`、`summary`、`targets`、`evidence`。
- **证据词**：反引号标识符、大写缩写、带单位数值权重 2；英文术语权重 1；中文双字词组权重 1，且只保留设计文档正文中真实出现过的组合（排除托管区块），以消除滑动窗口产生的跨词伪词（如「任关」「即继」「务端」）；最多 10 个/条。命中比对仍只在目标章节正文内进行，设计全文词表仅作语言过滤，不构成自证。
- **签名**：`sha256(id | summary_hash | 目标章节列表)`，用于基线条目身份识别；行号漂移不改变签名。

## 2. 内容类别映射

| 类别 | 判定依据（优先级由高到低） | 设计落点典型章节 |
|---|---|---|
| 风险点 | 风险/误报/假阳/假阴/失败/漏洞/缺口/冲突/不确定 | §17、§11、§16.4 |
| 约束条件 | 必须/不得/禁止/授权/合规/RoE/硬约束 | §14.2、§6.16 |
| 非功能指标 | 超时/并发/覆盖率/阈值/重复次数/成本/准确率 | §12.5、§16.4 |
| 需求边界 | 需求/目标/范围/交付/认证/考试/纳入/不适用 | §18.2、§18.4 |
| 技术选型 | 选型/采用/框架/工具/PyRIT/Garak/Weaviate | §4.2、§16.1 |
| 核心技术方案 | 架构/模型/机制/接口/字段/门禁/证据 | §5.x、§6.x、§9.x、§11 |
| 证据事实 | 兜底类别 | 由主题路由决定 |

## 3. 规则目录

### 3.1 结构完整性（BLOCK）

| 规则 | 触发条件 | 修正方式 |
|---|---|---|
| `REG-MISSING` | 基线登记项在最新研究中消失 | 重新评审并生成基线 |
| `ANN-MISSING` | 研究条目未出现在 design 第 20 章 | 运行 `run` 重新物化追溯矩阵 |
| `ANN-ORPHAN` | 追溯矩阵存在无研究来源的孤儿行 | 运行 `run` 重新物化 |
| `ANN-STALE` | 矩阵中的状态与当前校验结果不一致 | 运行 `run` 重新物化 |
| `TGT-MISSING` | 全部目标章节均无法解析到 design 文档 | 修正路由规则或在 registry 指定 `targets` |
| `ID-DUPLICATE` | 同一条目 ID 重复登记 | 运行 `run` 重建 registry |
| `HASH-DRIFT` | registry 记录的研究文档哈希与磁盘不一致 | 运行 `run` 重新同步后再提交 |
| `BASELINE-EXPIRED` | 基线超过 `policy.json` 的 `expires_on` | 偿还债务后更新基线 |
| `NEW-DEVIATION` | 新增偏差未登记基线，或严格模式下任意偏差 | 补设计内容或经评审登记基线 |
| `NEW-COVERAGE-LOSS` | 原已 `ALIGNED` 的条目退化为偏差 | 恢复目标章节内容，或评审后更新基线 |
| `REVIEW-UNRESOLVED` | registry 标记 `decision=needs_review` 且未复核 | 填写 `reviewer`/`rationale` 后重新 sync |

### 3.2 提示项（WARN，不阻断）

| 规则 | 含义 |
|---|---|
| `TGT-INEXACT` | 目标章节尚不存在，已回退到最近存在的父章节（如 §6.16 → §6） |
| `DOC-UNREGISTERED` | 研究输出在研究治理门报告中为 unmanaged/orphan/unknown |
| `BASELINE-USED` | 条目命中存量对齐债基线，需按整改计划偿还 |
| `EVIDENCE-NONE` | 主张无可抽取证据词，无法做语义比对 |

## 4. 语义比对算法

1. 解析 design 文档编号标题（当前 132 个）；托管区块之前的内容才参与比对，避免自证循环。
2. 对每个目标章节，取标题之后的正文，构建小写文本索引。
3. 逐条计算证据词加权命中：`match_ratio = 命中权重 / 总权重`。
4. `ALIGNED` 条件：`match_ratio ≥ 0.6` 且命中权重 `≥ 3`；有命中但不足为 `DEVIATION`；零命中亦为 `DEVIATION`。
5. "无证据词"条目按 `ALIGNED` 处理并发 `EVIDENCE-NONE` 提示，避免无法验证的主张永久阻断。
6. 章节不存在时不做语义判定，直接 `TGT-MISSING`。

阈值位于 `policy.json` 的 `thresholds`，修改需评审并在提交说明中记录理由。

## 5. 差异报告

| 文件 | 内容 |
|---|---|
| `reports/alignment-report.html` | 可视化报告：终判卡片、按文档覆盖率条形图、类别分布、阻塞差异表、可展开的 767 行映射矩阵 |
| `reports/alignment-report.md` | 文本版：终判、按文档覆盖、阻塞明细（前 200 项）、复跑命令 |
| `reports/alignment-report.json` | 机读版：summary、issues、items（含命中/缺失证据词） |
| `reports/alignment-debt.md` | 按目标章节聚合的对齐债清单，含逐条整改项 |
| `reports/ci-comment.md` | CI 作业摘要 |

## 6. 已验证的负向用例

| 注入场景 | 预期规则 | 实测 |
|---|---|---|
| registry 中目标章节改为 `99.99` | `TGT-MISSING` + 基线签名变化 | BLOCK，退出码 1 |
| 删除追溯矩阵全部映射行 | `ANN-MISSING` | 767 项 BLOCK，退出码 1 |
| 研究文档追加未登记 `[C999]` 主张 | `HASH-DRIFT`；重新 sync 后 `NEW-DEVIATION` | 两次均 BLOCK，退出码 1 |
| 恢复初始状态 | 无阻塞项 | PASS，退出码 0 |

## 7. 算法修正记录（2026-12-02）

首版中文证据词采用无过滤滑动双字切分，产生约 3,800 个跨词伪词（如「任关」「即继」「务端」），使 96–189 条实际已在目标章节表达的主张被误判为偏差。修正为「设计文档正文 2-gram 词表过滤」后，覆盖率由 11.2%（86/767）校正为 25.2%（193/767），两条边界条目因分母变化退化为偏差并经复核确认内容确有缺失，随后重建基线。该修正是误报纠正，不是降低判定标准；英文、数字、反引号标识符的缺失判定保持不变。
