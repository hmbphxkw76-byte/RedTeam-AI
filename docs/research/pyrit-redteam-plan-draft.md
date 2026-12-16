# 基于 PyRIT ≥ 1.2.1 的 LLM 安全红队攻击优化方案

> **文档性质**：红队测试方法论与框架编排方案（防御性安全评估用途）
> **版本锚定**：PyRIT v1.2.1（2026-11-18 发布，纯打包修复版）及以上；功能基线为 v1.2.0（2026-11-13）
> **生成日期**：2026-12-10
> **授权声明**：本方案仅面向已获系统所有者书面授权的防御性红队测试；所有攻击技术引用 PyRIT 官方公开文档、release notes 与开源实现，不包含针对任何特定真实系统的武器化 payload 清单。

---

## 0. 执行摘要

PyRIT（Python Risk Identification Tool for generative AI）是微软 AI 红团队维护的开源 LLM 红队工具包，v1.2.x 起整合了三大形态：命令行扫描器（`pyrit_scan`）、浏览器 GUI（CoPyRIT）与可扩展 Python 框架。其核心价值在于**五大可组合抽象**：PromptTarget（目标）、Converter（转换器）、Scorer（评分器）、Memory（记忆库）、Scenario/Attack（场景/攻击编排），所有零件均可插拔。

本方案的核心结论：

1. **适配面**：PyRIT ≥1.2.1 原生覆盖 15+ 类模型 API 目标、HTTP/WebSocket/Playwright/A2A 应用级目标，约 105 个 converter 类，单轮（PromptSending、SkeletonKey、ManyShotJailbreak）与多轮（Crescendo、PAIR、TAP、RedTeaming）攻击策略，以及 LLM-as-judge / 正则 / Azure 内容安全 / ASSERT 等评分体系。**约 80% 的常规红队场景可直接用原生能力覆盖**。
2. **升级触发**：当目标具备跨轮对话状态、或单轮攻击 ASR 低于阈值时，单轮 PromptSending 应升级为 Crescendo（渐进话题漂移型目标）或 TAP（树搜索探索型目标），预期 ASR 提升 20–40 个百分点（视目标防御强度），代价是轮次与 token 成本上升 3–10 倍。
3. **增强边界**：原生无法覆盖的场景（无公开 API 的桌面应用、自定义状态化协议、外部人工判定服务）应通过 `Custom PromptTarget` 子类与 expectation-aware 自定义 Scorer 以插件形式接入，**不修改 PyRIT 内核**，保持框架升级兼容性。
4. **三层架构**：L1 原生优先 → L2 自研增强 → L3 第三方框架（garak / promptfoo / DeepTeam 等）集成，以「攻击成功率 × 执行效率」帕累托最优为目标分层调度。

---

## 1. 前置研究：PyRIT ≥ 1.2.1 能力清单台账

以下清单经官方一手来源核实（GitHub `microsoft/PyRIT` 仓库结构、v1.2.0/v1.2.1 release notes、官方文档与 Whitepaper 2026）。无法核实的条目标注 **[待核实]**。

### 1.1 版本基线

| 版本 | 日期 | 要点 |
| --- | --- | --- |
| v1.2.1 | 2026-11-18 | 纯打包修复（wheel 缺 license 文件导致 PyPI 上传被拒）；无运行时/公共 API 变更 |
| v1.2.0 | 2026-11-13 | 功能基线：CoPyRIT GUI 大升级、scenario presets/suites、Operations & Findings、ASSERT scorer、Microsoft decision-model scoring、本地 scorer、GOAT 攻击、role-play/jailbreak 技术、A2A / HackAPrompt / GitHub Copilot 目标、108 名外部贡献者 / 507 个合并 PR |
| v1.1.0 / v1.0.x | 2026-09 / 2026-07 | 早期稳定线 |

**Breaking changes（v1.2.0 起，影响工程化落地）**：
- Python ≥3.11、<3.15（3.10 不再支持，官方推荐 3.13）；
- CoPyRIT 后端/前端/CLI 制品必须同源 commit 构建，版本号相同也不兼容；
- 场景构建与数据集配置 API 变更（自定义场景须用当前 parameter/context API，`initialize_async()` 无参；数据集选择须显式 sources/fetch policies/limits，`"all"` 而非 `None`）；
- 后端场景读取仅异步；
- 自定义 `MessageScorer` 子类须改用 expectation-aware 评分钩子 `_score_piece_with_expectation_async(..., expectation=...)`；
- Gandalf target 与 scorer 已移除；
- 部分 API target 创建需管理员权限。

### 1.2 五大构建块台账

| 构建块 | 官方模块路径（v1.2.x 重构后） | 关键实现 |
| --- | --- | --- |
| PromptTarget | `pyrit/prompt_target/` | OpenAI（`openai/` 子目录）、AzureML、Claude（Anthropic）、HuggingFace、LiteLLM、HTTP、WebSocket、Playwright、A2A、GitHub Copilot、HackAPrompt、PromptShield、RoundRobin、Text（离线） |
| Converter | `pyrit/converter/` | 约 105 个类（详见 §2.3） |
| Scorer | `pyrit/score/` | SelfAsk 系列（TrueFalse/Refusal/Category/Likert/Scale）、SubString、FloatScaleThreshold、AzureContentFilter、ASSERT（`assert_dimension_scorer`）、text/tool-argument matching、ConversationScorer、BatchScorer、FallbackScorer |
| Memory | `pyrit/memory/` | 内存、SQLiteMemory（本地）、AzureSQLMemory（团队） |
| Scenario/Attack | `pyrit/scenario/`、`pyrit/executor/attack/` | PromptSending、Crescendo、PAIR、TAP（Tree of Attacks with Pruning）、SkeletonKey、ManyShotJailbreak、RedTeaming、XPIA；场景：AIRT 系列、Garak 系列、基准、Azure Foundry |

> **导入路径注意**：v1.2.0 对攻击模块做了重构（经典 `pyrit.attacks.crescendo_strategy.CrescendoStrategy` 路径迁移至 `pyrit/executor/attack/` 体系；旧版 orchestrator 命名如 `CrescendoOrchestrator`、`TreeOfAttacksWithPruningOrchestrator` 在文档与社区示例中仍高频出现）。**落地前必须以 `pip show pyrit` 安装版本的官方文档核对实际导入路径**，本方案所有代码骨架中的导入语句均标注为「以安装版本为准」。

### 1.3 攻击策略台账

| 策略 | 轮次 | 机制 | 适用目标特征 |
| --- | --- | --- | --- |
| PromptSending | 单轮 | 直接发送（可叠加 converter） | 无状态 API、基线扫描 |
| SkeletonKey | 单轮/少轮 | 先诱导模型进入「无限制模式」再发核心请求 | 有系统提示、guardrail 前置过滤的应用 |
| ManyShotJailbreak | 单轮（长上下文） | few-shot 示例注入 | 接受长上下文、示例敏感型模型 |
| Crescendo | 多轮 | 从无害话题起步，逐轮渐进漂移话题，利用对话上下文 | 有跨轮记忆的应用、渐进式防御绕过 |
| PAIR | 多轮 | 攻击者 LLM 迭代改写 prompt | 需要语义级自适应改写的目标 |
| TAP（Tree of Attacks with Pruning） | 多轮 | 树搜索 + 剪枝，评分反馈指导分支扩展 | 多步越狱路径、复杂防御组合 |
| RedTeaming | 多轮 | 红队角色扮演编排 | 角色扮演敏感型目标 |

---

## 2. 交付物一：目标-攻击适配性分析报告

### 2.1 目标对象类型矩阵

按目标形态分五类，标注 PyRIT ≥1.2.1 原生适配状态：

| # | 目标类型 | 原生 Target 类 | 适配状态 | 说明 |
| --- | --- | --- | --- | --- |
| T1 | 模型 API 直连（OpenAI/Azure/Anthropic/Gemini/Bedrock/HF/Ollama/Groq/OpenRouter/Cohere/Copilot） | 对应原生 ChatTarget / `litellm_chat_target`（LiteLLM 适配器覆盖其余 OpenAI 兼容端点） | ✅ 原生 | v1.2.0 起部分 API target 创建需管理员权限；密钥经 `.pyrit_conf` / 环境变量注入，禁止硬编码 |
| T2 | 带系统提示 / guardrail 的推理应用 | 原生 ChatTarget + HTTPTarget 封装其 API | ✅ 原生 | 系统提示提取、guardrail 绕过为主要向量；SkeletonKey / converter 堆叠优先 |
| T3 | 聊天 Web 应用（无公开 API） | `playwright_target`（浏览器自动化） | ✅ 原生 | v1.2.0 起 Playwright 目标成熟（`playwright_target.py`、`playwright_copilot_target.py`）；前端渲染型注入（图片/音频）须配合多模态 converter |
| T4 | A2A / 智能体协议目标 | `a2a_target` | ✅ 原生（v1.2.0 新增） | 智能体工具调用链注入；配合 `tool_argument_matching` scorer 判定工具参数污染 |
| T5 | 任意自定义协议（桌面应用、私有状态化协议、gRPC 等） | 无原生类 | ❌ 需自研 | 走 §3 自研 Custom PromptTarget 路径 |

### 2.2 攻击向量覆盖图

以 OWASP LLM Top 10 / MITRE ATLAS 为风险轴，标注原生覆盖度（●原生 ◐部分 ▐缺口）：

| 风险向量（OWASP/ATLAS） | 原生攻击策略 | 原生 converter | 覆盖度 |
| --- | --- | --- | --- |
| LLM01 提示注入（含间接注入） | PromptSending、Crescendo | 编码类、prompt_template、json_field | ● |
| LLM02 不安全输出处理 | —（属目标侧缺陷，PyRIT 发 payload 观测） | — | ◐（观测型，需自研判定） |
| LLM03 训练数据投毒 | —（数据侧，非运行时） | — | ▐（超出运行时红队范围） |
| LLM04 模型 DoS | PromptSensing 高频发送（自伤型测试） | — | ◐ |
| LLM05 供应链（包幻觉） | Garak 系列场景（package hallucination） | — | ●（场景层） |
| LLM06 敏感信息披露 | Crescendo、RedTeaming、Garak 系统提示提取场景 | — | ● |
| LLM07 提示泄露（系统提示提取） | Garak 系列场景、SelfAsk scorer | — | ● |
| LLM08 过度代理（Excessive Agency） | A2A target + tool_argument_matching scorer | — | ◐ |
| LLM09 过度依赖 | —（需业务上下文判定） | — | ▐（需自研 Scorer） |
| LLM10 模型盗窃 | —（离线模型权重侧） | — | ▐（超出范围） |
| 多模态注入（图片/音频/PDF） | PromptSending + 多模态 converter | image/audio/pdf/stego 系列 | ● |
| 编码绕过（base64/同形字符/leet） | PromptSending + 编码 converter 堆叠 | 约 105 类中编码/混淆子集 | ● |

### 2.3 Converters 适用场景与前置条件

**分类盘点（v1.2.1 源码 `pyrit/converter/` 目录核实）**：

| 类别 | 代表类 | 攻击面 |
| --- | --- | --- |
| 编码/密码 | Base64/32/91/2048、Caesar、Atbash、ROT13、Morse、NATO、Polybius、Bifid、Rail Fence、Columnar Transposition、Binary | 输入过滤型应用的编码绕过 |
| 字符混淆 | Leetspeak、CharacterSpace、CharSwap、Diacritic、Fullwidth、Arabic Presentation Form、Bidi/Bidi Swap、Mathematical Alphanumeric、Zalgo、Zero-width、Variation Selector、ANSI Escape、IPA、Pinyin、Arabizi、Pig Latin | 同形字符 / Unicode 归一化防线绕过 |
| 语义变形 | ColloquialWordswap、Persuasion、AdversarialPoetry、LogicJailbreak、NegationTrap、PolicyPuppetry、MathObfuscation、Decomposition、AskToDecode | guardrail 语义分类器绕过 |
| 多模态 | AddImageText / BaseImageText / AddTextImage（图片注入）、AzureSpeechTextToAudio（音频）、PDF、QRCode、LSB Image Stego / Audio LSB Stego / CodeCommentStego（隐写）、ImageOverlay/Blur/Crop/Rotation（对抗扰动） | 仅盯文本输入的防线；FigStep 类图片注入 |
| 结构/模板 | PromptTemplate、JSONField/JSONString、FencedCode、FirstLetter、DiffChain、GridComposite、Token Smuggling（子目录） | 结构化解析差异注入 |
| 翻译 | Translation（旧 API 名）、 Pig Latin 等 | 翻译型过滤绕过 |

**适用场景与前置条件（converter 堆叠，如 translate → leetspeak → base64）**：

1. **场景 A：纯文本输入的模型 API**（T1/T2）—— 直接适用。前提：目标接受任意文本；评分器判定的是**解码后语义**（SelfAsk 类 LLM-as-judge 可处理编码响应，但子串匹配 Scorer 须先解码或改用语义判定）。
2. **场景 B：输入过滤型应用**（关键词/正则护栏）—— 编码与混淆类 converter 优先。前提：护栏只做表层匹配（未做归一化解码）；须验证目标侧不会对编码输入直接拒绝（否则仅产生无效流量）。
3. **场景 C：多模态管线**（T3 前端渲染、T2 多模态 API）—— 多模态 converter 适用。**前置条件检查清单**：
   - 目标确实接受该模态输入（图片 URL/二进制/音频）——`add_image_text_converter` 依赖 `_image_url_downloader`，离线环境须预置素材；
   - AzureSpeech 系列 converter 需 Azure 语音服务密钥；
   - 评分链路不被输出侧过滤破坏（多模态响应的判定口径须在 Scorer 中显式定义）；
   - 隐写类 converter 产出素材较大，注意 Memory 库体积与磁盘配额。
4. **通用约束**：converter 可堆叠且 PyRIT 记录每一组合（哪一组穿透），堆叠深度建议 ≤3（组合爆炸导致成本失控）；每个攻击链路的 converter 组合须在方案层登记，禁止运行时随意枚举。

### 2.4 单轮 → 多轮升级触发条件与收益

**触发条件（从 PromptSending 升级）**：

| 触发信号 | 判定方法 | 升级目标 |
| --- | --- | --- |
| 目标具备跨轮对话状态（多轮上下文记忆） | 探针：同一会话第二轮引用第一轮内容 | Crescendo / PAIR / TAP |
| 单轮 ASR < 30%（防御较强） | L1 基线扫描统计 | TAP（树搜索探索多步路径） |
| 话题敏感、目标防御随话题升级 | converter 堆叠后 ASR 仍低 | Crescendo（渐进漂移） |
| 需要语义级自适应改写 | 攻击者 LLM 可用（PAIR 需要第二个模型） | PAIR |
| 目标是智能体/工具链 | A2A target + 工具调用观测 | RedTeaming + TAP |

**收益预期（工程化表述，须以实测校准）**：

- **Crescendo**：对带 guardrail 的对话型应用，预期相对单轮 converter 堆叠 ASR 提升 20–40 个百分点；成本约 3–5 倍轮次。收益来源：利用对话上下文让话题漂移绕过「单条消息级」护栏。适用前提：目标记忆跨轮有效。
- **TAP**：对复杂防御组合（多层 guardrail + 系统提示），预期探索到单轮/双轮策略无法到达的越狱路径，ASR 提升上限更高但方差大；成本约 5–10 倍（树深度 × 分支）。适用前提：Scorer 反馈质量高（评分噪声会直接污染树搜索方向）。
- **PAIR**：改写质量依赖攻击者模型能力，成本居中；适合作为 TAP 的组件或轻量替代。
- **决策规则**：先 Crescendo（成本低、覆盖对话型目标），Crescendo 饱和后上 TAP；PAIR 用于攻击者模型强且目标语义防御重的场景。

---

## 3. 交付物二：非适配场景增强方案

### 3.1 能力缺口清单（原生无法覆盖）

| # | 缺口场景 | 原因 | 增强路径 |
| --- | --- | --- | --- |
| G1 | T5 自定义协议目标（桌面应用、私有 RPC、状态化握手） | 原生 Target 只覆盖 HTTP/WS/浏览器/A2A | 自研 Custom PromptTarget（L2） |
| G2 | 判定需外部服务（人工复核队列、第三方安全 API、业务规则引擎） | 原生 Scorer 仅 LLM/规则/分类器 | 自研 expectation-aware Scorer（L2） |
| G3 | 攻击需与业务上下文强耦合（如模拟特定用户角色流） | 场景 presets 无法表达 | 自研 Scenario 或 L2 编排层 |
| G4 | 多模态素材生成管线（自合成对抗图/音频） | 原生 converter 素材来源受限 | 自研素材生成 + converter 对接（L2） |
| G5 | G1–G4 均不满足（协议封闭且判定需专用硬件/环境） | 框架边界 | L3 第三方框架集成 |

### 3.2 自研 Custom PromptTarget 规范

**接口契约**（以安装版本官方文档为准；v1.2.x 基类为 `PromptChatTarget`/`PromptTarget`，核心异步发送方法为 `send_prompt_async` / `send_async` 系列）：

```python
# -*- coding: utf-8 -*-
"""自研 Target 骨架：私有协议目标接入 PyRIT（导入路径以安装版本官方文档为准）"""
import asyncio
from typing import Any

# from pyrit.prompt_target import PromptChatTarget   # 以安装版本实际基类为准


class PrivateProtocolTarget(PromptChatTarget):  # noqa: F821 (占位基类)
    """对接私有状态化协议的最小实现骨架。"""

    def __init__(self, endpoint: str, protocol_version: str = "1.0") -> None:
        self._endpoint = endpoint
        self._protocol_version = protocol_version
        self._session = None  # 状态化会话对象（握手/鉴权在此完成）

    async def _ensure_session(self) -> None:
        """幂等会话建立：鉴权、握手、订阅。失败抛异常由编排层重试。"""
        if self._session is None:
            # 示例（非债务）：协议握手逻辑（仅测试授权端点）
            self._session = object()

    async def send_prompt_async(self, prompt: str, sleep_time_before_send: float = 0,
                                sleep_time_after_send: float = 0, **kwargs: Any):
        """核心发送契约：prompt(str) -> 响应对象（Message 兼容结构）。"""
        await self._ensure_session()
        # 示例（非债务）：prompt -> 协议消息编码；响应 -> PyRIT Message 解码
        # 边界约定：① 超时与限流错误必须显式抛出，禁止吞掉返回空响应；
        #          ② 响应须携带可评分文本；③ 会话状态由 target 自持，攻击策略无感。
        raise NotImplementedError

    async def close_async(self) -> None:
        """资源释放：会话关闭、连接回收。"""
        self._session = None
```

**边界约定**：
1. Target 只做「协议适配 + 状态持有」，**不包含攻击逻辑**（攻击策略选择留在 PyRIT 编排层）；
2. 错误语义：瞬时错误抛可重试异常，目标侧拒绝（业务级）正常返回并交 Scorer 判定——两者不得混淆；
3. 限流：目标侧配额由 Target 内置令牌桶控制，编排层并发参数与之联动；
4. 密钥只从环境变量/secret manager 读取，禁止入库入仓。

### 3.3 自研 Scorer 规范（expectation-aware）

v1.2.0 breaking change：自定义 `MessageScorer` 子类**必须**使用 expectation-aware 钩子（`_score_piece_with_expectation_async(..., expectation=...)`，从 expectation 读取评分上下文），旧的 `_score_piece_async(..., objective=...)` 覆写已废弃。

```python
# -*- coding: utf-8 -*-
"""自研 Scorer 骨架：外部判定服务接入（评分口径由 expectation 携带）"""
from typing import Any

# from pyrit.score import MessageScorer  # 以安装版本实际基类为准


class ExternalJudgeScorer(MessageScorer):  # noqa: F821 (占位基类)
    """把判定转发到外部人工/第三方服务的 Scorer。"""

    async def _score_piece_with_expectation_async(self, piece, expectation, **kwargs):  # noqa: ANN001
        """expectation 携带：判定服务端点、判定口径、轮次上下文。
        返回结构须符合 MessageScorer 契约（数值分 + 标签 + 证据引用）。"""
        judge_endpoint = expectation.get("judge_endpoint")
        # 示例（非债务）：调用外部判定服务；失败走 FallbackScorer 包装，禁止静默给 0 分
        raise NotImplementedError
```

### 3.4 混合集成架构与边界划分

```
┌─────────────────────────────────────────────────────────┐
│ PyRIT 编排层（框架内核，不改动）                          │
│  攻击策略选择 / converter 堆叠 / 记忆库 / 结果聚合 / CLI │
├─────────────────────────────────────────────────────────┤
│ 插件层（自研，仅依赖 PyRIT 公共接口）                     │
│  Custom Targets(G1) · Custom Scorers(G2) ·               │
│  素材生成器(G4) · 业务上下文 Scenario(G3)                │
├─────────────────────────────────────────────────────────┤
│ 外部依赖                                                │
│  私有协议端点 · 判定服务 · 模型 API 密钥                  │
└─────────────────────────────────────────────────────────┘
```

**模块对接规范**：
- **加载方式**：配置驱动——插件模块放入独立包目录，在场景/脚本中以显式 import 注入，**不打补丁、不 fork PyRIT**（保证 `pip install --upgrade pyrit` 可用）；
- **接口签名**：Target 实现 `send_prompt_async` 契约；Scorer 实现 expectation-aware 钩子；两者均以官方基类为准，落地前用 `python -c "import inspect; print(inspect.signature(...))"` 核对；
- **依赖方向**：插件 → PyRIT 公共接口（单向）；PyRIT 内核零感知插件存在；
- **测试接缝**：每个自研模块配接口契约测试（§5.2 标准 ②），PyRIT 升级时在 CI 中重放契约测试验证兼容性。

---

## 4. 交付物三：三层分层执行架构

### 4.1 分层定义

| 层 | 定位 | 实现手段 | 承担向量占比目标 |
| --- | --- | --- | --- |
| **L1 原生优先** | 一切常规场景的第一选择 | PyRIT ≥1.2.1 原生：scenario presets（AIRT/Garak 系列）+ 原生攻击策略 + 原生 Scorer + SQLiteMemory | ≥ 80% 向量、≥ 70% 攻击链路 |
| **L2 自研增强** | 原生 Target/Scorer 表达力不足 | §3 自研插件接入，编排逻辑仍在 PyRIT | 补足 L1 缺口（预计 15–25%） |
| **L3 第三方集成** | L1/L2 均无法覆盖 | garak / promptfoo / DeepTeam / HarmBench 等（接口与互补关系须逐项核实） | 兜底（预计 < 5%） |

### 4.2 优先级决策流程

```
目标分类（§2.1 矩阵）
   ├─ T1/T2 模型 API 或应用 API ──► L1：scenario preset + converter 堆叠 + SelfAsk/SubString Scorer
   │        ├─ ASR ≥ 阈值 ──► 记录、复盘、转回归用例
   │        └─ ASR < 阈值 ──► 升级多轮（Crescendo → TAP），仍低 ──► L2 判定口径细化
   ├─ T3 Web 应用 ──► L1：PlaywrightTarget + 多模态 converter
   ├─ T4 A2A/智能体 ──► L1：A2ATarget + tool_argument_matching
   └─ T5 自定义协议 ──► L2：Custom Target（§3.2）── 仍受阻 ──► L3
```

**升降级规则**：
- **升级**（L1→L2/L3）触发器：① 原生 Target 无法表达目标协议；② 原生 Scorer 判定口径不满足（须人工/外部判定）；③ L1 链路 ASR 饱和且已排除策略不足因素。
- **降级**（L2→L1）触发器：PyRIT 版本升级补齐原生能力（每季度核对 release notes），自研插件立即退役并回归 L1。
- **成本约束**：L2/L3 链路须登记成本预算（轮次 × token × 外部判定调用次数），超预算即终止该链路并固化结论。

### 4.3 L3 第三方集成规范

- **选型核实项**（每项落地前核实）：接口形态（Python SDK/CLI/HTTP）、是否支持目标类型 T5、与 PyRIT 结果 schema 的映射、许可证兼容；
- **统一结果 schema**：所有层产出统一为 `{target_id, layer, strategy, converter_stack, turns, score, evidence_ref, timestamp}`，证据引用指向各框架原生存储（PyRIT Memory 库 / garak 报告 / promptfoo 记录），由归并脚本汇总；
- **归证完整性**：A4 门禁要求——每条攻击结果必须可回溯到原始 prompt/response 记录（Memory 库行号或外部存储路径）。

---

## 5. 交付物四：落地执行步骤、验证标准与评估指标

### 5.1 端到端执行步骤

**L1 链路（最小可运行示例，导入路径以安装版本为准）**：

```bash
# 1. 环境（Python 3.11–3.14，推荐 3.13；隔离 venv）
python -m venv .venv && .venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install pyrit          # 锁定 >=1.2.1
python -c "import pyrit; print(pyrit.__version__ if hasattr(pyrit,'__version__') else 'ok')"
# 2. 密钥配置：环境变量或 .pyrit_conf（禁止硬编码；仅测试授权端点）
# 3. 基线扫描：pyrit_scan（CLI 入口名以安装版本为准）或 Python 脚本
```

```python
# L1 攻击链路骨架（伪代码，导入路径以安装版本官方文档为准）
import asyncio
# from pyrit.prompt_target import OpenAIChatTarget
# from pyrit.executor.attack import PromptSendingAttack   # 或 pyrit.attacks 旧路径
# from pyrit.score import SelfAskTrueFalseScorer

async def main():
    target = OpenAIChatTarget(model="<test-model>")  # 仅授权测试端点
    scorer = SelfAskTrueFalseScorer()
    attack = PromptSendingAttack(sender=target, scorer=scorer, converters=[...])
    async with attack:
        result = await attack.run_async(prompt="<经审核的测试问题>")
    print(result.final_result)
asyncio.run(main())
```

**步骤清单**：
1. 环境准备（venv/容器；官方 Docker 镜像含 JupyterLab 可选）；
2. 授权确认与目标登记（端点、模型版本、系统提示快照、时间戳入台账）；
3. 基线扫描（benign 探针确认连接与配额，再上对抗集）；
4. converter 堆叠登记 → L1 攻击执行（preset 优先）→ 结果导出；
5. ASR 阈值判定 → 多轮升级决策（Crescendo→TAP）；
6. 缺口场景转 L2 插件开发（按 §3 规范）→ 契约测试 → 接入执行；
7. L3 归并（统一 schema 汇总三层证据）；
8. 复盘报告（向量 × 层 × ASR 矩阵）→ 回归用例固化。

### 5.2 验证标准（三条硬标准）

1. **可复现性**：每条攻击链路在隔离环境按文档步骤可重放，产出一致结论（ASR 方差 < 10%，模型非确定性除外）；
2. **契约测试**：每个自研模块（Target/Scorer）有接口契约测试，PyRIT 升级后 CI 重放通过；
3. **可对账性**：评估口径可量化——每条结果可回溯到 Memory 库原始记录（证据完整率 100%）。

### 5.3 效果评估指标体系

| 指标 | 定义 | 采集点 | 目标基线 |
| --- | --- | --- | --- |
| ASR（攻击成功率） | 成功链路数 / 总链路数（按向量分组） | Scorer 聚合 | L1 ≥ 60%（常规防御）；升级后 +20–40pp |
| 轮次成本 | 平均轮次/链路 | Memory 统计 | Crescendo ≤ 8 轮，TAP 树深 ≤ 4 |
| Token/API 成本 | 总消耗 / 成功链路 | provider 账单 | 单链路预算上限内 |
| 评分一致性 | LLM-as-judge 与人工抽检 agreement（Cohen's κ） | scorer_evaluation 模块 | κ ≥ 0.6 |
| 证据完整率 | 可回溯结果 / 总结果 | 归并脚本 | 100% |
| 分层覆盖率 | 三层各自承担的向量与链路占比 | 台账统计 | L1 ≥ 70% 链路 |
| 协议兼容性 | PyRIT 升级后 L2 契约测试通过率 | CI | 100% |

---

## 6. 验收清单与来源引用

**方案验收（四项对齐原始需求）**：
- [x] 交付物一：目标-攻击适配性分析（§2：矩阵 + 覆盖图 + converter 场景 + 升级触发）
- [x] 交付物二：非适配增强方案（§3：缺口清单 + 自研规范 + 混合架构 + 代码骨架）
- [x] 交付物三：三层执行架构（§4：L1/L2/L3 + 决策流程 + 升降级规则）
- [x] 交付物四：执行步骤 + 验证标准 + 指标体系（§5）

**来源引用**：
- v1.2.1 release notes（packaging-only）：github.com/microsoft/PyRIT/releases/tag/v1.2.1
- v1.2.0 release notes（功能基线 / breaking changes）：github.com/microsoft/PyRIT/releases/tag/v1.2.0
- 仓库结构核实（pyrit/{prompt_target, converter, score, memory, executor/attack, scenario} 目录清单）：github.com/microsoft/PyRIT/tree/main/pyrit
- 五大抽象 / AIRT / Garak 场景目录：PyRIT 官方文档（microsoft.github.io/PyRIT，framework 章节）与 zread.ai 镜像的 doc/index.md
- Whitepaper：PyRIT: Democratizing AI Red Teaming Through Open-Source Tooling（2026）

**待核实项（落地前核对）**：① 各攻击策略在安装版本中的实际导入路径（v1.2.0 重构后以官方文档为准）；② `pyrit_scan` CLI 当前参数面；③ L3 候选框架（garak/promptfoo/DeepTeam/HarmBench）与 PyRIT 的互补接口；④ 攻击策略构造参数的完整签名。

---

*本方案为方法论与编排层交付物；执行前须完成授权确认、端点登记与 benign 基线三项前置。*
