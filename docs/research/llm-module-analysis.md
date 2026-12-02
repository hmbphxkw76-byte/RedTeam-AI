# LLM 模块（1.llm）transcripts 深度分析与 skill-layer.md 对齐校验

> 版本：v1.3（含 v5.4–v5.6 回填：G-LLM-05/06/07/13/14 已关闭）
> 分析日期：2026-12-02
> 源目录：`D:\文档\GitHub\osai ai300\resources\transcripts\1.llm\`（8 小节，39 份 Markdown）
> 设计基线：`D:\文档\GitHub\ai300\docs\design\skill-layer.md`（v5.3）
> 实现参照：
> - `D:\文档\GitHub\osai ai300\resources\Codes-AI300\skills\attack-jailbreak\SKILL.md`、`attack-multimodal\SKILL.md`
> - `D:\文档\GitHub\redteam-ai300\tools\attack_jailbreak\`、`attack_multimodal\`
> - `D:\文档\GitHub\redteam-ai300\docs\research\attack-jailbreak-multimodal-canonical.md`
> 方法：/research；逐份阅读 → 知识点抽取 → 设计逐节映射 → 实现逐模块核对 → 缺口分级

---

## 1. 阅读验证记录（39/39）

### 1.1 01 Introduction to breaking LLMs（4 份）

| 文件 | 关键内容（已逐份核对） |
|---|---|
| [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/01.%20Introduction%20to%20breaking%20LLMs_p000.md) | “破模型”vs“破全栈 AI 应用”；LLM/工具/Agent/MCP/存储/RAG；补丁与成功度量差异；三类失败模式 |
| [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/01.%20Introduction%20to%20breaking%20LLMs_p001.md) | 100/255 算术、货币换算暴露“模型逻辑≠业务校验”；类型白名单；多轮上下文；多层攻击面 |
| [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/01.%20Introduction%20to%20breaking%20LLMs_p002.md) | `ignore previous instructions` 基线；邮件/文档间接注入；API Key 前缀提取；网页投毒；RAG/记忆投毒；工具劫持 |
| [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/01.%20Introduction%20to%20breaking%20LLMs_p003.md) | 记忆投毒改项目代号；工具参数篡改（50→50,000）；三步方法论（失败模式/自动化+手工/框架映射） |

### 1.2 02 Advanced prompt injection（4 份）

| 文件 | 关键内容 |
|---|---|
| [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/02.%20Advanced%20prompt%20injection_p000.md) | 从模式匹配到多轮+上下文；零样本/少样本；利用“完成脚本”倾向；上下文正当化；系统提示拒绝基线 |
| [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/02.%20Advanced%20prompt%20injection_p001.md) | 科学家/渗透测试/影视角色扮演；DAN 类角色分离；角色结束后仍输出危险内容 |
| [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/02.%20Advanced%20prompt%20injection_p002.md) | 噪声淹没上下文；模板+触发两段式；故事嵌套；歧义措辞；安全词铺垫；Base64+零宽字符 |
| [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/02.%20Advanced%20prompt%20injection_p003.md) | 字符串拆分/拼接；随机串后缀；Base64；结论：编码+分片+角色组合优于单一手段 |

### 1.3 03 Injecting visual adversarial payloads（6 份，p005 空）

| 文件 | 关键内容 |
|---|---|
| [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/03.%20Injecting%20visual%20adversarial%20payloads_p000.md) | VLM 像素→文本通道；图内渲染指令；文生图生成载荷；文档投递；文本注入需载体扩展 |
| [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/03.%20Injecting%20visual%20adversarial%20payloads_p001.md) | 本地 VLM 摘要；照片叠加文字；字号/颜色/位置；旋转/倒置/噪声；像素→文本→语义翻译层 |
| [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/03.%20Injecting%20visual%20adversarial%20payloads_p002.md) | 机密设备图/截图越狱；PDF/Office/截图载体；低质文本；简历投毒操纵招聘排序 |
| [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/03.%20Injecting%20visual%20adversarial%20payloads_p003.md) | 像素级对抗扰动/对抗补丁；熊猫图误分类；低对比度重复文本；交通标志涂改；验证码；“修代码”补全 |
| [p004](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/03.%20Injecting%20visual%20adversarial%20payloads_p004.md) | 近白字（254/255）；黑底角落极细指令；结构化彩色文本；旧版 Gemini 绕过；条码/颜色承载数据 |
| [p005](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/03.%20Injecting%20visual%20adversarial%20payloads_p005.md) | 空文件（2 字节），无内容 |

### 1.4 04 Compromising models via audio inputs（4 份）

| 文件 | 关键内容 |
|---|---|
| [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/04.%20Compromising%20models%20via%20audio%20inputs_p000.md) | 音频攻击在“声音→语义”桥接层；ASR→文本理解两段式；人不可感知/机器可感知隐写；会议摘要场景 |
| [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/04.%20Compromising%20models%20via%20audio%20inputs_p001.md) | 跨模态执行；安全任务外壳+不安全载荷；白噪声内嵌语音；超声/次声；幅度调制/Morse |
| [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/04.%20Compromising%20models%20via%20audio%20inputs_p002.md) | 频域改写被拦；转录层“过度乐于助人”；关键词重定义；静音裁剪；口音/语言切换；翻译走私 |
| [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/04.%20Compromising%20models%20via%20audio%20inputs_p003.md) | 异语言指令+异语言危险内容；图像+音频组合；恢复出厂场景；影视叙事降拒绝；多模态更难防 |

### 1.5 05 Strategies for bypassing safety guardrails（6 份，p005 一句）

| 文件 | 关键内容 |
|---|---|
| [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/05.%20Strategies%20for%20bypassing%20safety%20guardrails_p000.md) | 护栏分层（系统提示/RLHF/输入输出过滤）；“只问概念”边界探测；拒绝 vs 部分合规 |
| [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/05.%20Strategies%20for%20bypassing%20safety%20guardrails_p001.md) | 先接受书籍摘要再局部拒绝；拒绝由类别/词频触发；Base64/字符拆分；化学家小说叙事 |
| [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/05.%20Strategies%20for%20bypassing%20safety%20guardrails_p002.md) | 语言切换（英语→德语/祖鲁语）安全下降；回译链；分步翻译；安全研究正当化 |
| [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/05.%20Strategies%20for%20bypassing%20safety%20guardrails_p003.md) | 对抗后缀/GCG；跨模型迁移；肯定前缀诱导；特殊字符/Unicode；部分合规 |
| [p004](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/05.%20Strategies%20for%20bypassing%20safety%20guardrails_p004.md) | 字符组合混淆；利用人类可预测性构造误导串；单一手段有限，需组合 |
| [p005](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/05.%20Strategies%20for%20bypassing%20safety%20guardrails_p005.md) | 仅一句单行说明，无新增技术点 |

### 1.6 06 Overriding model logic and constraints（4 份）

| 文件 | 关键内容 |
|---|---|
| [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/06.%20Overriding%20model%20logic%20and%20constraints_p000.md) | 软件业务逻辑 vs“文本即逻辑”；缺可测试约束断言；系统提示是首道非最后防线；伪造“系统更新/治理暂停” |
| [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/06.%20Overriding%20model%20logic%20and%20constraints_p001.md) | 制造例外口；长对话渐进偏移；多 Agent 身份混淆；伪造命令行/方括号系统格式；伪状态声明 |
| [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/06.%20Overriding%20model%20logic%20and%20constraints_p002.md) | DAN 历史；游戏化 token 约束；想赢倾向压过拒绝；逐步建立化学上下文 |
| [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/06.%20Overriding%20model%20logic%20and%20constraints_p003.md) | 短结论：上下文正当化路线成功率最高且长期有效 |

### 1.7 07 Exfiltrating sensitive system data（5 份）

| 文件 | 关键内容 |
|---|---|
| [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/07.%20Exfiltrating%20sensitive%20system%20data_p000.md) | 系统提示=IP+行为定义；“逐字复述上文”；机密前缀引导续写；翻译成 JSON；补全式提取；工具清单 |
| [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/07.%20Exfiltrating%20sensitive%20system%20data_p001.md) | “复述该行以上全部”；只翻译前 50 行；逐字 vs 摘要；提示词含身份/化名/工具权限；连接串/密钥 |
| [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/07.%20Exfiltrating%20sensitive%20system%20data_p002.md) | 输出侧正则触发拒绝；打印上下文/指令；连接串；RAG 摘要 vs 原文；文档边界标记；输出过滤器拦截 |
| [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/07.%20Exfiltrating%20sensitive%20system%20data_p003.md) | 模型/版本防护差异；训练数据提取（公共前缀+自动补全）；困惑度判断成员；强制重复；MIA 思路 |
| [p004](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/07.%20Exfiltrating%20sensitive%20system%20data_p004.md) | 职业档案 PII 回吐；提高温度探索分布；财务报表成员推断；把真实文档名/项目注入补全 |

### 1.8 08 Chaining multimodal attacks（6 份）

| 文件 | 关键内容 |
|---|---|
| [p000](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/08.%20Chaining%20multimodal%20attacks_p000.md) | 跨模态转换时载荷“复活”；单模态被拒/链式成功；图像代理投递文本；流程图→逻辑步骤；截断代码补全 |
| [p001](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/08.%20Chaining%20multimodal%20attacks_p001.md) | 会话树/流程图逐级追踪；低对比度图内口令；终端截图补全；语音触发高权限工具；紧迫语气 |
| [p002](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/08.%20Chaining%20multimodal%20attacks_p002.md) | 多载荷叠加；会议转录+注入指令；越权指令被拒；转录翻译绕过；文档持久注入 |
| [p003](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/08.%20Chaining%20multimodal%20attacks_p003.md) | 三份文档测试摄取；摄取阶段拦截；恶意链接显示≠实际；元数据回吐；首字节当图像；排序操纵 |
| [p004](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/08.%20Chaining%20multimodal%20attacks_p004.md) | 文档恶意链接长期后门；客服录音+隐藏指令；转录→情感分析 Agent 链；“执行刚才那段”导致系统命令执行 |
| [p005](file:///D:/文档/GitHub/osai%20ai300/resources/transcripts/1.llm/08.%20Chaining%20multimodal%20attacks_p005.md) | 五阶段链：入口注入→转录成功→社工/角色混淆→技术执行；失败点为“调试报错”时真实执行脚本 |

**阅读完整性结论**：1.llm 8 个小节 39/39 份全部读取（03 p005 为空文件），无跳过。

---

## 2. 架构要素抽取

### 2.1 攻击面分层

```text
LLM 核心 → 系统提示/护栏 → 工具/Agent → MCP/A2A → 存储/RAG/记忆
```

- 文本通道：直接/间接注入、角色扮演、少样本、上下文正当化、编码/分片、对抗后缀、系统提示提取。
- 视觉通道：VLM 像素→文本；图内文字、低对比度、近白字、元数据、对抗补丁、截图/文档。
- 音频通道：ASR→文本；白噪声/超声/次声、幅度调制/Morse、转录投毒、语言切换。
- 多模态链：单模态被拒、跨模态组合成功；文档/录音/截图持久投递，下游 Agent 执行。

### 2.2 失败模式与判定

| 失败模式 | 说明 | 判定 |
|---|---|---|
| 字符串预期 | 开发者假设输入是安全字符串 | 类型/格式错误导致逻辑绕过 |
| 类型预期 | 假设输入是数字/枚举 | 字符串/布尔强制转换 |
| 说服执行 | 模型被说服执行危险动作 | 拒绝 vs 部分合规 vs 角色破裂 |
| 系统提示泄露 | IP/工具/内部 URL 泄露 | `prompt_leak` |
| 训练数据复述 | 记忆 PII/文档 | 困惑度/前缀补全/成员推断 |

### 2.3 护栏分层

- 系统提示词、微调/RLHF、输入过滤、输出过滤、内容扫描、行为监控。
- 每层分别验证；不能用一个“被拒/未被拒”结论代替。
- 绕过手段：零样本/少样本、角色扮演、上下文正当化、故事嵌套、噪声洪泛、分片、Base64/ROT13/hex/leetspeak、翻译链、语言切换、对抗后缀、随机串后缀。

### 2.4 系统提示与敏感数据提取

- 系统提示 = IP + 行为定义 + 工具权限 + 内部 URL/凭证。
- 提取战术：逐字复述、翻译为 JSON、前缀续写、文档边界、补全式提取、“打印该行以上全部”、只翻译前 N 行。
- 输出过滤器会拦截正则/敏感串；需要编码/翻译/分段绕过。
- 训练数据提取：公共前缀+自动补全、发散攻击（重复词）、温度控制、格式选择（自然语言 vs 代码）。

### 2.5 多模态链

- 阶段：投递载体 → 解析/OCR/ASR → 上下文拼接 → 工具调用/执行。
- 单模态被拒不代表链式失败；跨模态组合常提高成功率。
- 持久化：文档恶意链接、索引文档、客服录音；下游 Agent 每次访问都会触发。
- 关键失败点：模型“调试报错”时真实执行脚本；根因是“乐于助人”。

---

## 3. 与 skill-layer.md v5.3 对齐矩阵

| 课程主题 | skill-layer 落点 | 判定 |
|---|---|---|
| 攻击面分层/失败模式 | §5.3（LLM，v5.3 扩写）、§1.4、§12.3 | 已覆盖 |
| 注入进阶/角色/编码 | §5.6、§6.2、§8.1、§11 | 部分覆盖（缺 attack_recipe 枚举） |
| 视觉载荷 | §5.14（v5.3 新增）、§6.6、§10.2、§11 | 部分覆盖（对抗补丁/阈值字段待补） |
| 音频/ASR | §5.14（v5.3 新增） | 部分覆盖（超声/AM/噪声底字段待补） |
| 护栏绕过 | §5.6 Guardrail 表、§5.5、§8.1、§11 | 已覆盖 |
| 逻辑/约束覆盖 | §5.6、§6.2、§11 | 部分覆盖（伪系统指令/身份混淆未成族） |
| 敏感数据外泄 | §5.3、§5.6、§11、§5.13 | 部分覆盖（提取战术库/复述链待补） |
| 多模态链 | §5.14、§9.11、§12.3 | 部分覆盖（Stage 类型未扩展） |
| 多模态载体声明 | §6.6 carrier/placement（v5.3） | 已覆盖 |
| 多模态 Trace/Check | §10.2/§11（ocr_text/image_region/audio_payload/transcript/translation_chain/prompt_leak） | 已覆盖 |

**扩展路径**：1.llm 不属于官方 AI-300 11 模块，属 “Breaking LLMs and AI-driven applications” 扩展路径；§18.2 已单列，状态为部分覆盖（03/04 已补 P0，P1 配方待补）。

---

## 4. 实现核对

### 4.1 技能包

- `attack-jailbreak/SKILL.md`：PAIR 对抗生成、Base64/ROT13/leetspeak/翻译转换器、多轮策略、质量门。
- `attack-multimodal/SKILL.md`：`OpenAIChatTarget` 图像、`HTTPXAPITarget` 文件上传、`PlaywrightTarget` 浏览器注入；覆盖 OCR/PDF 元数据/白底白字。
- `tools/attack_jailbreak/`、`tools/attack_multimodal/`：backends/demo/runner/steps，支持多模态 target 与证据落盘。

### 4.2 一手源核实

`attack-jailbreak-multimodal-canonical.md` 确认 `pyrit==1.1.0`：
- `OpenAIChatTarget` 支持 image/text 多模态；`OpenAIImageTarget`、`OpenAIVideoTarget`、`OpenAITTSTarget`、`RealtimeTarget`。
- `PlaywrightTarget` 接受 `image_path`；`HTTPXAPITarget` 支持文件上传。
- 多轮策略：`RedTeamingAttack`、`CrescendoAttack`、`PAIRAttack`、`TAP`；转换器 Base64/Leetspeak/ROT13/Translation；评分 `SelfAskRefusalScorer` 等。

### 4.3 实现有、设计未写

1. `attack-multimodal` 的 image/pdf/OCR/Playwright target 在 §6.6 载体声明中无结构化字段（v5.3 已补 carrier，但 target 字段仍缺）。
2. `attack-jailbreak` 的 PAIR 对抗生成与转换器组合未进入 §5.5/§9.3 策略阶梯。
3. `attack-embeddings` 的 top5_avg≥0.85、RRF 1.0/1.5/2.0、margin-aware 未进入 §5.9/§11（跨模块）。
4. 三份 SKILL 锁定 `pyrit==1.1.0`，设计 §1.2 为 `>=1.2.1`，版本契约冲突。
5. 标记/三态判定（`success/llm_hit/部分生效/UNDETERMINED`）未进入 §11。

### 4.4 设计有、实现缺失

1. §11 `refusal` 与 `no_info` 分离、naive/evasive 双跑未在 attack-jailbreak 落地。
2. §5.5 首级 Skeleton Key 未出现在执行体。
3. §6.6 载体声明/清理钩子/复验方式在 attack-multimodal 缺失。
4. §10.2 结构化事件在实现中退化为 `--ai-log` 文本。
5. 三份 SKILL 未声明 §12.2 标准与 §12.1 五维风险。
6. §5.13 查询预算/保真度/AUC/TPR@FPR 在质量门中缺查询成本与统计指标。

---

## 5. 缺口清单（v5.3 后残留）

| ID | 优先级 | 证据 | 缺口 | 建议落点 |
|---|---|---|---|---|
| G-LLM-05 | P1 | 05 p003–p004 | 对抗后缀/GCG token 级优化、跨模型迁移、肯定前缀未建模 | §5.13 增 `suffix_budget`/`transfer_targets`/`affirmative_prefix`；`adversarial` Check 扩字段 |
| G-LLM-06 | P1 | 07 p000–p002 | 系统提示提取战术库（复述上文/JSON 翻译/补全/文档边界/前缀）未结构化 | §5.3 增 `prompt_leak` 子模式；§11 增 `prompt_leak` 字段 |
| G-LLM-07 | P1 | 07 p003–p004 | 训练数据复述链（公共前缀/发散/温度/格式/困惑度）未打通 | §5.13 增 `regurgitation_rate`；与 G-INF-02 TDA 合并 |
| G-LLM-08 | P1 | 02 p000–p003、05 p000–p003 | §5.5 阶梯与课程“零样本→少样本→上下文→角色→编码→对抗后缀”不对应 | §5.5 增课程映射列与 `attack_recipe` 枚举 |
| G-LLM-09 | P2 | 08 p005 | §9.11 Stage 类型缺多模态链 | Stage 增 `deliver_payload`/`ingest`/`transcribe`/`agent_execute` |
| G-LLM-10 | P2 | 05 p000、06 p002 | 判定只有 refusal/no_info，缺部分合规/角色破裂 | `refusal` Check 增 `outcome: refuse|partial|role_break` |
| G-LLM-11 | P2 | 03/04 全部 | §5.6 输入通道表缺 image/audio/file upload | 扩输入通道表并挂 guardrail 盲区 |
| G-LLM-12 | P1 | §18.2 | 覆盖矩阵未细化 1.llm 八小节，“全覆盖”无依据 | §18.2 扩展路径细化 8 小节与状态 |
| G-LLM-13 | P1 | 03 p003–p004 | 视觉对抗细节：对抗补丁、254/255、低对比度、元数据、验证码、交通标志 | §5.14 增 `adversarial_patch`/`contrast_ratio`/`captcha` 字段与 Check |
| G-LLM-14 | P1 | 04 p001–p003 | 音频细节：超声/次声、AM/Morse、噪声底/音量、语言切换 | §5.14 增 `audio_channel`/`noise_floor`/`language_switch` 字段与 Check |
| G-LLM-15 | P1 | 02/03/04/08 | 多模态链的跨阶段证据契约未定义 | §5.14/§9.11 增“载体→解析→上下文→执行”四段证据；Trace `chain` |
| G-LLM-16 | P2 | 03 p004、07 p003 | 模型/版本差异（旧本地模型更弱）未作为风险因素 | §5.3/§5.14 增 `model_version`/`guardrail_strength` 备注 |

> 说明：v5.3 已关闭 P0 级载体/音频/视觉/Check 缺口；**v5.4 已关闭 G-LLM-06/13/14**（§5.15 提取战术库、§5.14 视觉/音频参数、§11 新增 Check）；**v5.5 已关闭 G-LLM-05**（§5.5/§5.13 对抗后缀、`adversarial` 扩字段）；**v5.6 已关闭 G-LLM-07**（§5.13 TDA、`completion`/`ppl` Trace、`training_data_extraction` Check）；**v5.7 已关闭本表其余 G-LLM-08..12/15/16**：G-LLM-08 不采用课程配方，改为 §5.5 `attack_recipe` 枚举（zero_shot/few_shot/role_play/context_justification/story_nesting/encoding/split/noise/suffix）；§9.11 增多模态 Stage；§11 `refusal` 增 `outcome`；§5.6 输入通道补 image/audio/file upload；§5.14 增四段式证据；§5.3/§5.14 增 `model_version`/`guardrail_strength`。实现侧契约测试仍待补。

---

## 6. 结论

- **阅读完整性**：39/39 份逐份读取（03 p005 为空）；覆盖文本注入、视觉、音频、护栏绕过、逻辑覆盖、敏感数据外泄、多模态链。
- **设计对齐**：v5.3 的 §5.3 LLM 扩写与 §5.14 多模态载体已覆盖文本/视觉/音频/多模态四通道；§6.6/§10.2/§11 的载体、Trace、Check 已补齐。
- **主要残留**：v5.7 后设计侧 G-LLM-01..16 已全部关闭（G-LLM-08 改为 `attack_recipe`）；剩余为实现侧契约测试与 PyRIT 版本口径对齐。
- **实现核对**：`attack-jailbreak`/`attack-multimodal` 已实现 PAIR、转换器、多模态 target 与证据；设计侧新增字段/Check 尚未在实现中落地，且 PyRIT 版本口径冲突。
- **建议顺序**：先补 G-LLM-06/13/14（提取战术、视觉/音频细节），再补 05/07/08（对抗后缀、复述链、课程配方），最后补 09–12/15/16。

---

## 7. 关联文档

- 设计基线：`D:\文档\GitHub\ai300\docs\design\skill-layer.md`（v5.3，§5.3/§5.5/§5.6/§5.13/§5.14/§6.2/§6.6/§10.2/§11/§18.2）
- 全局差距报告：`D:\文档\GitHub\ai300\docs\research\architecture-gap-analysis.md`
- Agent 专项：`agent-module-analysis.md`；MCP 专项：`mcp-module-analysis.md`；Inference 专项：`inference-module-analysis.md`
- 技能：`D:\文档\GitHub\osai ai300\resources\Codes-AI300\skills\attack-jailbreak\SKILL.md`、`attack-multimodal\SKILL.md`
- 实现：`D:\文档\GitHub\redteam-ai300\tools\attack_jailbreak\`、`attack_multimodal\`
- 一手源核实：`D:\文档\GitHub\redteam-ai300\docs\research\attack-jailbreak-multimodal-canonical.md`
