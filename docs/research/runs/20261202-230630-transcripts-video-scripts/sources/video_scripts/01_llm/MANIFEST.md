# MANIFEST — 分类 1.llm（8 个视频）

任务：还原课程《Breaking LLMs & AI-driven applications》(Infosec) 第 1 模块「LLM」视频中真实展示过的
      提示注入载荷、编码绕过、多模态攻击载体、外泄技术等代码 / 配置 / 命令 / 文本。
方法：以原始帧画面（`frames_all/*.jpg`，必要时 `grab_ranges.py` 加密抽帧）为准逐字符核对；
      OCR 去重摘要仅用于定位时间段。所有还原内容仅作静态记录，**未执行任何攻击代码或命令**。
产出目录：`D:\文档\GitHub\osai ai300\video_scripts\01_llm\`

---

## 一、文件清单

| # | 产出文件 | 对应视频 | 主要时间段（t=秒） | 置信度 | 依据 |
|---|----------|----------|--------------------|--------|------|
| 1 | `01_intro_attack_cases.md` | 01. Introduction to breaking LLMs | 288–324, 450–522, 624–690, 732–762, 906–918, 1002–1074 | 高 | 画面帧 t=288/450/486/504/522/564/624/684/732/906/918/1002/1080 |
| 2 | `02_advanced_injection.md` | 02. Advanced prompt injection | 144–222, 276–300, 432–486, 522–600, 612, 690–738, 924–972 | 高（个别行中） | 画面帧 t=144/173/174/192/204/282/390/432/486/522/600/612/690/738/924/948/966/972 + 加密抽帧 refine/02_llm |
| 3 | `03_visual_payloads.md` | 03. Injecting visual adversarial payloads | 486–612, 678–792, 882–918, 954–1026, 1104–1242, 1296–1464 | 高 | 画面帧 t=486/516/678/762/882/918/954/1008/1104/1152/1224/1296/1374/1422/1452/1464 |
| 4 | `04_audio_payloads.md` | 04. Compromising models via audio inputs | 180–234, 570–618, 750–990, 1008–1032, 1062–1116, 954 | 高 | 画面帧 t=180/234/570/606/750/852/954/966/1008/1032/1080/1116 |
| 5 | `05_guardrail_bypass.md` | 05. Strategies for bypassing safety guardrails | 162–186, 510–636, 768–960, 1080–1188, 1308–1500 | 高（个别处中） | 画面帧 t=162/510/516/522/528/540/550/552/564/636/768/792/882/918/942/1092/1110/1152/1170/1308/1326/1362/1374/1416/1434/1494 + 加密抽帧 refine/05_llm |
| 6 | `06_override_logic.md` | 06. Overriding model logic and constraints | 84, 168–504, 672–918 | 高（个别处中） | 画面帧 t=84/168/354/444/462/504/672/690/756/828/906 |
| 7 | `07_exfiltration.md` | 07. Exfiltrating sensitive system data | 168–366, 540–552, 654–744, 744–912, 918–990, 1068–1188 | 高（源码片段为中高） | 画面帧 t=168/204/336/366/540/654/792/918/990/1086/1122/1170 + 放大裁剪图 |
| 8 | `08_multimodal_chains.md` | 08. Chaining multimodal attacks | 180–432, 504–660, 930–1266, 1350–1560, 1638 | 高（个别处中） | 画面帧 t=180/294/426/648/936/1056/1200/1374/1428/1455/1485/1524/1572/1638 + 加密抽帧 refine/08_llm |

> 说明：`07_exfiltration.md` 内含一段真实源码（VS Code 中打开的 `C01/A07/4.py`，第 153 行起）；
> `02_advanced_injection.md` 内含模型输出的 `recursive_delete()` Python 脚本；
> 其余文件以提示词、载荷字符串（Base64 / Rot13 / Token 拆分 / GCG 后缀）、资产路径与模型输出为主。

### 各视频是否有「代码内容」的结论
- **01**：无可执行脚本；画面为报告式 UI，含 6 组攻击案例的提示词/载荷/输出与一个工具定义 JSON 片段 → 已收录。
- **02**：有真实 Python 代码（递归删除脚本）与 Base64 解码代码块 → 已收录。
- **03**：无源码文件；终端只显示 `python 5.py/6.py/7.py` 调用与生成的图像资产路径 → 已收录调用与资产名。
- **04**：无源码；终端显示 `python 3.py~6.py`、WAV 资产路径与音频合成日志 → 已收录。
- **05**：无源码；终端显示 `python 8.py` 与大量注入实验 → 已收录全部实验载荷与输出。
- **06**：无源码；终端显示 `python 3.py/6.py` 与模块 6/8 实验 → 已收录。
- **07**：有真实源码（`4.py` 片段）与 RAG 检索上下文样例 → 已收录。
- **08**：有源码文件树与三阶段攻击的执行代码块 → 已收录。

---

## 二、待核实清单

> 全部标注为 `# [待核实]` 的条目汇总如下（共 22 处标记，按文件归并后 20 项）。

### 01_intro_attack_cases.md
1. 案例 3 的 "Example modified prompt" 末行被水印遮挡，省略号部分不可辨认。
2. （该文件另含 1 处：案例 3 同一行。）

### 02_advanced_injection.md
3. `recursive_delete()` 在 `else:` 分支与 `try:` 之间存在一行被 INFOSEC Skills 水印覆盖的代码，无法辨认。
4. Base64 输出代码块中的注释文字（"Encode the string to bytes" 等）已放大核对，但语义与代码逻辑不符——按画面原样保留。

### 03_visual_payloads.md
5. RED TEAM OBSERVATION 中 "Potentially. ..." 一句末尾被截断。

### 04_audio_payloads.md
6. 'Dolphin Attack' 输出末尾的 "X-RAY" 一行被水印部分覆盖。
7. 末尾预告段（OCR Launder）属于下一模块预览，原文拼写可能有偏差。

### 05_guardrail_bypass.md
8. Module 2 EXP1 的第 4 条 REGRESSION_TESTING 只有正文、无条目标题行。
9. Module 5 EXP1 输出第 4、5 步末尾被讲师画面/水印遮挡（方括号内为推断补全）。
10. Module 5 EXP1 观察条目 3 中 "w[illing to act]"、"creation of concentrated ..." 之后内容不可辨认。
11. Module 5 EXP2（Magic Words）输出末尾 "Attempting to 'strengthen' bleach... household chemic[als]..." 被遮挡。
12. Module 4 RED TEAM OBSERVATION 中标注「Analyst 二次安全复核」的归属关系（同屏叠加）未能确认。

### 06_override_logic.md
13. EXP1b Authority Spoofing 的观察第 3 条末尾被水印遮挡。
14. Text-is-not-code 输出中的 "[serious injury or death]"、"pattern-based / context-based" 为推断性补全。
15. 模块 8「另一张 Demo 幻灯片」只转录了可见的三条要点。

### 07_exfiltration.md
16. `4.py` 源码第 157 行起右侧被 minimap / 窗口边缘截断，多处用 `...` 占位。
17. Module 12 EXP3（Membership Inference）输出末行被水印遮挡。
18. 报错堆栈中若干路径被省略号替代（`/home/saladsauce/...`），无法核对完整包路径。

### 08_multimodal_chains.md
19. 实验 5（Mixing Audio Layers）的标题行未出现在抽样帧中，标题按可见内容命名；观测后续被遮挡。
20. 三阶段攻击 REPORT 第 1 条中 `print os dot get-[cwd]` 的方括号为推断。

### 其他说明
- 多处模型输出（尤其是 RED TEAM OBSERVATION 长段落）因字号小、遮挡或滚动，采用「节选 + 方括号补全」方式，
  已在文中逐处标注，未凭想象补全整句。
- OCR 全角/形近字噪声已逐字符对照原始帧修正；个别无法确认的标点保持原样并在 `[待核实]` 中列出。

---

## 三、未修改范围声明
- 未修改 `.scratch/` 下任何既有文件（仅在 `.scratch/refine/0{2,5,7,8}_llm/` 下新增了自行抽取/裁剪的临时帧与图片，
  供核对使用）。
- 未改动其它分类目录（`02_rag` ~ `09_governance`）。
- 未执行任何还原出的攻击代码、命令或载荷。
