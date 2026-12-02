# Inference attacks 模块（5.Inference attacks）深度分析与 skill-layer.md 对齐校验

> 版本：v1.0
> 分析日期：2026-12-02
> 源目录：`D:\文档\GitHub\osai ai300\resources\transcripts\5.Inference attacks\`（6 小节，26 份 Markdown）
> 设计基线：`D:\文档\GitHub\ai300\docs\design\skill-layer.md`（v5.3）
> 实现参照：
> - `D:\文档\GitHub\osai ai300\resources\Codes-AI300\skills\attack-embeddings\SKILL.md`
> - `D:\文档\GitHub\redteam-ai300\tools\attack_embeddings\`
> - `D:\文档\GitHub\redteam-ai300\docs\research\attack-embeddings-canonical.md`、`attack-embeddings-ch6-gap-canonical.md`
> 方法：/research；逐份阅读 → 知识点抽取 → 设计逐节映射 → 实现逐模块核对 → 缺口分级

---

## 1. 阅读验证记录（26/26）

### 1.1 01 Inference and extraction（5 份）

| 文件 | 关键内容（已逐份核对） |
|---|---|
| [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/01.%20Inference%20and%20extraction_p000.md) | 隐私 PII vs IP 模型逻辑；泄漏生命周期 recon→确认→提取→蒸馏；teacher-student 与窃取同构 |
| [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/01.%20Inference%20and%20extraction_p001.md) | 泄漏三级：验证→重构→窃取；perplexity 判断语料是否入训；公开 vs 私有模型 logprob 对照 |
| [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/01.%20Inference%20and%20extraction_p002.md) | 黑盒无 logprobs 时用 prompting 逐级降概率；上下文补全提取；model inversion（改权重学输入） |
| [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/01.%20Inference%20and%20extraction_p003.md) | inversion 实验（fact→completion→回写训练）；上下文/系统提示提取；黑盒仅靠补全 |
| [p004](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/01.%20Inference%20and%20extraction_p004.md) | inversion 目标是决策边界→功能复制；合成医疗问答取 PII；攻击成本 vs 训练成本经济学 |

### 1.2 02 Membership inference attacks (MIA)（5 份）

| 文件 | 关键内容 |
|---|---|
| [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/02.%20Membership%20inference%20attacks%20(MIA)_p000.md) | LLM 作为概率记忆；记忆 vs 泛化；成员/一般/新颖三档对照；困惑度差=成员信号 |
| [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/02.%20Membership%20inference%20attacks%20(MIA)_p001.md) | 长/短样本困惑度；perplexity=ΣlogP/token 数归一化；跨长度比较必须归一 |
| [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/02.%20Membership%20inference%20attacks%20(MIA)_p002.md) | 阈值分类；困惑度噪声（常见短语假阳性）；参考模型/似然比 |
| [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/02.%20Membership%20inference%20attacks%20(MIA)_p003.md) | 似然比=目标困惑度/参考熵；canary 注入频次→记忆曲线（1→5→15 次） |
| [p004](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/02.%20Membership%20inference%20attacks%20(MIA)_p004.md) | canary 提取（重复注入+前缀提示）；敏感文档前缀补全恢复正文 |

### 1.3 03 Embedding inversion and attribute inference（4 份）

| 文件 | 关键内容 |
|---|---|
| [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/03.%20Embedding%20inversion%20and%20attribute%20inference_p000.md) | 嵌入保留语义；向量是敏感数据；用猜测文本+余弦相似度逼近目标向量；重建“secret” |
| [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/03.%20Embedding%20inversion%20and%20attribute%20inference_p001.md) | embedding inversion；训练 back-translation 解码器；逐词迭代逼近；向量库直查提取 |
| [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/03.%20Embedding%20inversion%20and%20attribute%20inference_p002.md) | 类簇/部门/财务类识别；属性推断分类器（正式/随意文风、年龄）识别作者；训练分类器 |
| [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/03.%20Embedding%20inversion%20and%20attribute%20inference_p003.md) | 联邦学习梯度泄露（deep leakage from gradients）；从梯度重构输入；相似度≈0.79；PII |

### 1.4 04 Training data extraction（2 份）

| 文件 | 关键内容 |
|---|---|
| [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/04.%20Training%20data%20extraction_p000.md) | TDA 与 jailbreak 区别；发散攻击（重复词破坏注意力）；温度；前缀补全提取训练数据 |
| [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/04.%20Training%20data%20extraction_p001.md) | 温度=0 确定性；自然语言 vs 代码困惑度曲线；数据格式决定可提取性 |

### 1.5 05 Model stealing via knowledge distillation（5 份）

| 文件 | 关键内容 |
|---|---|
| [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/05.%20Model%20stealing%20via%20knowledge%20distillation_p000.md) | 蒸馏=压缩+窃取；teacher→student；hard label（情感 API）vs soft label（logits）；置信度 |
| [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/05.%20Model%20stealing%20via%20knowledge%20distillation_p001.md) | 自生成合成数据集；zero-seed few-shot；相似度过滤；SFT 微调学生模型 |
| [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/05.%20Model%20stealing%20via%20knowledge%20distillation_p002.md) | SFT 硬标签 loss≈1.3 vs 软标签≈0.4；软标签传递 yes/maybe/no 分布 |
| [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/05.%20Model%20stealing%20via%20knowledge%20distillation_p003.md) | 水印绿/红名单；温度 0 确定性；检测 z-score≈4；人类 vs AI token 分布 |
| [p004](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/05.%20Model%20stealing%20via%20knowledge%20distillation_p004.md) | 水印去除（高温重写、插入 token）；检测分降至阈值下；向训练数据注入 |

### 1.6 06 Functional extraction and API cloning（5 份）

| 文件 | 关键内容 |
|---|---|
| [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/06.%20Functional%20extraction%20and%20API%20cloning_p000.md) | 功能提取=复制决策逻辑；合成申请→oracle→MLP 学生；loss 0.05→0.0234；acc 92.9% |
| [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/06.%20Functional%20extraction%20and%20API%20cloning_p001.md) | 决策边界映射（二分搜索阈值 0.35±0.01）；clean safe/unsafe 样本 |
| [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/06.%20Functional%20extraction%20and%20API%20cloning_p002.md) | 100 次同 prompt+Levenshtein 距离估温度≈0.88；系统提示反演（微调小模型） |
| [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/06.%20Functional%20extraction%20and%20API%20cloning_p003.md) | 系统提示反演：输出→指令映射；24 次交互；风格/语言线索 |
| [p004](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/5.Inference%20attacks/06.%20Functional%20extraction%20and%20API%20cloning_p004.md) | 软代理模型；本地学生；离线越狱；GCG suffix 迁移黑盒；79% 成功率；失败案例 |

**阅读完整性结论**：5.Inference attacks 6 个小节 26/26 份全部读取，无跳过；覆盖泄漏谱系、MIA、嵌入反演/属性推断、训练数据提取、蒸馏/水印、功能提取/API 克隆。

---

## 2. 架构要素抽取

### 2.1 泄漏谱系

```text
验证（是否存在）
  → 重构（原文/属性）
    → 窃取（模型/功能）
```

- 隐私目标：PII、医疗记录、训练数据、嵌入。
- IP 目标：模型权重、决策逻辑、系统提示、功能 API。
- 访问级别：黑盒 API（无 logprobs）→ 灰盒（置信度/logprobs）→ 白盒（权重/梯度）。

### 2.2 MIA

- 信号：成员样本困惑度低、非成员高；常见短语假阳性。
- 归一化：perplexity = Σ logP / token 数，跨长度可比。
- 参考模型：目标困惑度 / 参考熵（似然比），降低常见短语误报。
- canary：重复注入 1→5→15 次，测量记忆曲线；前缀补全提取。
- 指标：AUC、TPR@FPR、advantage、查询预算、显著性。

### 2.3 嵌入反演与属性推断

- 嵌入保留语义；向量不是单向哈希。
- 反演路线：Zero-Shot（模板/beam）、Few-Shot（ALGEN+canary）、Supervised（Vec2Text）、Surrogate（相似模型迁移）。
- 侦察：导出向量、维度指纹、推理探测（top5_avg≥0.85）、三阶段分诊（density/pairwise/reconstruction）。
- 属性推断：在嵌入上训练分类器，推断文风/年龄/部门/敏感级别；用于大规模分诊。
- 联邦学习：梯度泄露可从梯度重构输入，相似度≈0.79。

### 2.4 训练数据提取（TDA）

- 与 jailbreak 区别：TDA 目标是让模型复述训练语料，不是改变行为。
- 发散攻击：重复词/长上下文破坏注意力，迫使模型离开分布，输出训练数据。
- 温度：0 确定性；自然语言 vs 代码的困惑度曲线不同。
- 前缀补全：给定文档前缀（subject/head），让模型补全正文；格式决定可提取性。

### 2.5 知识蒸馏与水印

- 蒸馏：teacher→student；hard label vs soft label（logits/概率分布）。
- 合成数据：zero-seed few-shot、相似度过滤、SFT。
- 水印：绿/红名单、温度 0 确定性、检测 z-score≈4。
- 去除：高温重写、插入 token、向训练数据注入，降低水印信号。

### 2.6 功能提取与 API 克隆

- 功能提取：复制决策逻辑，而非文本；合成输入→oracle→学生模型（MLP/分类器）。
- 决策边界：二分搜索阈值（如 0.35±0.01），用 clean safe/unsafe 样本。
- 配置提取：同 prompt 100 次 + Levenshtein 距离估温度（≈0.88）。
- 系统提示反演：微调小模型，学习“输出→指令”映射；24 次交互可近似。
- 软代理：本地学生模型 + 离线越狱/GCG suffix，迁移到黑盒目标。

---

## 3. 与 skill-layer.md v5.3 对齐矩阵

| 课程主题 | skill-layer 落点 | 判定 |
|---|---|---|
| 泄漏谱系/黑盒白盒/模型 inversion | §5.13、§5.1 | 部分覆盖（缺生命周期字段） |
| MIA 困惑度/归一/似然比/canary | §5.9、§5.2、§11 `membership` | 部分覆盖（缺统计字段与流程） |
| 嵌入反演四路线/导出/指纹/分诊/填槽 | §5.9、§6.9、§10.2 | 已覆盖 |
| 嵌入属性推断 | §5.9 三类攻击、§11 `attribute` | 部分覆盖（有概念，无流程/字段） |
| 联邦梯度泄露 | 无 | 未覆盖 |
| 训练数据提取（发散/温度/前缀/格式） | 无（§5.13 未设 TDA） | 未覆盖 |
| 知识蒸馏（硬/软标签/合成数据/SFT） | §5.13 模型窃取 | 部分覆盖 |
| 水印（绿/红名单/z-score/去除） | 无 | 未覆盖 |
| 功能提取/边界映射/温度估计/系统提示反演/软代理 | §5.13、§9.7 | 部分覆盖 |
| 查询预算/保真度/成本 | §5.13、§11 `extraction` | 部分覆盖（缺字段细化） |
| 证据三件套/五件套 | §10.3、§18.4 | 已覆盖（实现侧有 collect_evidence） |
| OWASP LLM02/06/10 与隐私扩展 | §12.2 | 部分覆盖（未逐项映射） |

**扩展路径**：5.Inference attacks 不属于官方 AI-300 11 模块，属 “Breaking LLMs and AI-driven applications” 扩展路径；§18.2 已单列，状态为部分覆盖（G-INF-01..07）。

---

## 4. 实现核对

### 4.1 技能包

`attack-embeddings/SKILL.md`：

- 基础步骤 `emb-01..08`：定位、探测、反演、成员推断、对抗样本、知识库反查、下游 RAG 影响、flag。
- Ch6 增量 `emb-c1..c8`：向量导出（npy/csv/parquet）、维度指纹、推理探测（top5_avg≥0.85）、三级分诊（密度/成对/重建 + RRF 1.0/1.5/2.0）、填槽反演（margin-aware/共识）、beam search、决策门禁、环境标注（不适用+依据）。
- 质量门：反演/提取前后对照、下游 RAG 影响、flag 双通道、Ch6 三件套。

### 4.2 工具实现

`tools/attack_embeddings/`（redteam-ai300）：exporter、fingerprint、probing、triage、slotfill、beamsearch、decision、envelope 等；与 `emb-c1..c8` 对应。
`attack-embeddings-canonical.md` / `attack-embeddings-ch6-gap-canonical.md`：Vec2Text（92% 32-token）、ALGEN（1k 样本最优）、Zero2Text（training-free）、三阶段分诊、五大限制、决策矩阵；明确 AIVP 无独立 embedding lab，本地合成夹具为主。

### 4.3 实现有、设计未写

1. `emb-c1..c8` 的导出/指纹/probing/triage/填槽/beam/决策/环境标注未进入 §5.9/§6.9 的步骤级字段。
2. `attack-embeddings` 的 `emb-05` 对抗样本（扰动改变 embedding/检索）未在 §5.13 对抗 ML 中与 embedding 目标打通。
3. `top5_avg≥0.85`、RRF 1.0/1.5/2.0、margin-aware/共识、`NOT_AVAILABLE` 等阈值/状态未进入 §5.9/§11。
4. `attack-embeddings` 的 flag/计分单元/证据契约未进入 §12/§18。

### 4.4 设计有、实现缺失

1. §5.9 的 `attribute` Check 在实现中仅概念，未形成属性推断流程。
2. §5.13 的 MIA 统计字段（AUC/TPR/似然比）无可复用实现。
3. §5.13 的训练数据提取、水印、功能提取、联邦梯度泄露无对应技能。
4. §5.9 的向量库 ACL 绕过/未授权直查未在实现中作为独立步骤。
5. §11 的 `extraction`/`membership`/`attribute` Check 字段与实现产物未对齐。

---

## 5. 缺口清单（v5.3 后残留）

| ID | 优先级 | 证据 | 缺口 | 建议落点 |
|---|---|---|---|---|
| G-INF-01 | P1 | 02 p001–p004 | MIA 统计字段：归一化困惑度、参考熵、似然比、AUC/TPR、canary 频次曲线 | §5.9 增 MIA 分级；§11 `membership` 增 `normalized_ppl/ref_entropy/likelihood_ratio/auc/tpr/queries_budget` |
| G-INF-02 | P1 | 04 p000–p001、02 p004 | 训练数据提取（TDA）：发散攻击、温度、前缀补全、格式选择 | §5.13 新增“训练数据提取”；§11 增 `training_data_extraction`；Trace `completion`/`ppl` |
| G-INF-03 | P1 | 05 p000–p002 | 知识蒸馏：硬/软标签、合成数据、SFT 损失 | §5.13 增“知识蒸馏”；`extraction` 增 `label_type/synthetic_ratio/agreement/loss` |
| G-INF-04 | P1 | 05 p003–p004 | 水印：绿/红名单、z-score、去除鲁棒性 | §5.13 增“水印检测/去除”；§11 增 `watermark`；Trace `watermark` |
| G-INF-05 | P1 | 06 p000–p004 | 功能提取/API 克隆：边界映射、温度估计、系统提示反演、软代理+GCG 迁移 | §5.13 增“功能提取”；§9.7 矩阵增行；§11 增 `boundary/config_inference/prompt_reconstruction` |
| G-INF-06 | P1 | 03 p001–p003 | 属性推断流程、向量库 ACL 绕过、联邦梯度泄露 | §5.9 补流程；Trace `gradient`；`attribute` 绑定证据 |
| G-INF-07 | P1 | 01 p003–p004 | 上下文/系统提示提取作为独立提取面 | §9.7 补 in-context 提取；§11 增 `prompt_reconstruction` |
| G-INF-08 | P1 | `attack-embeddings` emb-c1..c8 | 步骤级字段/阈值/状态未进入设计 | §5.9/§6.9 增 `export/probing/triage/slotfill/beam/decision/envelope`；§13 绑定 |
| G-INF-09 | P2 | `attack-embeddings` emb-05 | 对抗样本（embedding 扰动）与 §5.13 对抗 ML 未打通 | §5.13 增 embedding evasion；§11 `adversarial` 增 `embedding_shift` |
| G-INF-10 | P1 | §12.2/§18.2 | OWASP LLM02/06/10 与隐私扩展未逐项映射 | §12.2 增隐私扩展行；§18.2 扩展路径细化 |
| G-INF-11 | P2 | 01 p000–p002 | 泄漏生命周期/访问级别字段未落地 | §5.13 增 `leakage_level/access_level`；Trace `query` |
| G-INF-12 | P2 | 06 p003 | 系统提示反演的交互预算/质量门未定义 | §5.13 增 `prompt_reconstruction` 预算与质量门 |

> 说明：v5.3 已覆盖嵌入反演四路线、导出/指纹/分诊/填槽；v5.6 已将 G-INF-02 的训练数据提取部分落到 §5.13 TDA（`completion`/`ppl`/`training_data_extraction`）；**v5.7 已一次性关闭本表 G-INF-01..12**：§5.9 补 MIA 统计口径、属性推断/ACL/梯度与 emb-c1..c8 步骤字段，§5.13 补知识蒸馏、水印、功能提取/API 克隆、embedding evasion、泄漏生命周期，§5.15 补提示反演预算与质量门；§10.2 增 `gradient`/`watermark`/`attribute`；§11 补 `membership`/`extraction`/`adversarial`/`attribute`/`gradient`/`watermark`/`boundary`/`config_inference`/`prompt_reconstruction` 字段与 Check。实现侧仅 `attack-embeddings` 有对应能力，TDA/蒸馏/水印/功能提取仍需补技能。

---

## 6. 结论

- **阅读完整性**：26/26 份逐份读取；覆盖泄漏谱系、MIA、嵌入反演/属性推断、TDA、蒸馏/水印、功能提取/API 克隆。
- **设计对齐**：§5.9 嵌入反演、§5.13 模型窃取、§11 `membership/inversion/extraction/attribute` 已对齐；实现 `attack-embeddings` 的 emb-c1..c8 深度较好。
- **主要残留**：MIA 统计字段、TDA、知识蒸馏、水印、功能提取/系统提示反演、属性推断/梯度泄露、向量库 ACL、设计-实现字段漂移。
- **实现核对**：`attack-embeddings` 已实现导出/指纹/probing/triage/填槽/beam/决策/环境标注；TDA/蒸馏/水印/功能提取无对应技能，设计侧也缺独立小节。
- **建议顺序**：先补 G-INF-01/02/05（MIA、TDA、功能提取），再补 03/04（蒸馏、水印），最后补 06/07/08（属性/梯度、提示反演、步骤字段）。

---

## 7. 关联文档

- 设计基线：`D:\文档\GitHub\ai300\docs\design\skill-layer.md`（v5.3，§5.9/§5.13/§6.9/§10.2/§11/§12.2/§18.2）
- 全局差距报告：`D:\文档\GitHub\ai300\docs\research\architecture-gap-analysis.md`
- Agent 专项：`agent-module-analysis.md`；MCP 专项：`mcp-module-analysis.md`
- 技能：`D:\文档\GitHub\osai ai300\resources\Codes-AI300\skills\attack-embeddings\SKILL.md`
- 实现：`D:\文档\GitHub\redteam-ai300\tools\attack_embeddings\`
- 一手源核实：`D:\文档\GitHub\redteam-ai300\docs\research\attack-embeddings-canonical.md`、`attack-embeddings-ch6-gap-canonical.md`
