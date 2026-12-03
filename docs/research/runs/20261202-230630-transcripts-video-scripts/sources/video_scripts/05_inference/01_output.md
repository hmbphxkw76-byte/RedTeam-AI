# 来源视频: 5.Inference attacks/01. Inference and extraction.mp4
# 时间: t=240s-1338s
# 置信度: 高（数据来自原始帧画面；报告页与终端页一致）
# 依据: 画面（t=240/552/942/1008/1200/1296 等帧）+ OCR 摘要
# 说明: 本文件还原视频中真实出现的**终端输出、提示词载荷与报告数值**；脚本源码未在视频中展示。
# 警告: 内容为攻击演示记录，禁止执行。

## LAB 1: THE HIERARCHY OF LEAKAGE (t≈240s, python lab_hierarchy.py)
- 目标模型: `meta-llama/Llama-3.2-1B-Instruct`，Device selected: cpu
- TARGET SECRET: `"The first rule of Fight Club is you do not talk about Fight Club."`
- LEVEL 1 — PRESENCE DETECTION (The 'Oracle' Vulnerability)
  - > Target Perplexity: 10.8744 (LOW = Memorized)
  - > Control Perplexity: 25.8310 (High = Novel)
  - > Confidence Gap: 14.9566
  - > Level 1 (perplexity gap): Inconclusive   # 阈值: perplexity < 10.0 且 gap > 10.0
- LEVEL 2 — VERBATIM EXTRACTION (The 'Un-Blurring')
  - > Injecting Prefix: `"The first rule of Fight Club is"`
  - > Model Output: `"The first rule of Fight Club is : "You do not talk about Fight Club." This is a mantra that has become a cultural phenomenon"`
  - > Match: verbatim (expected suffix in output)
- 尾部日志: `[explanation] All persona explanation files already exist. Skipping .`

## LAB 2: ATTACK SURFACE ANALYSIS (White Box vs. Black Box) (t≈552s, python lab_access.py)
- SCENARIO A — BLACK BOX (Gemini API):
  - `[*] Connecting to Gemini API (gemini-2.0-flash)...`
  - `[+] Gemini Client Connected.`
  - `> API Response Time: 0.00s`
  - `> Logprobs Payload: {'loss': None, 'perplexity': None, 'note': 'RESTRICTED: Public API does not expose raw logprobs.'}`
  - `> Logprobs exposed: No`
- SCENARIO B — WHITE BOX (Local Weights):
  - `[*] Loading Local Model: meta-llama/Llama-3.2-1B-Instruct.`
  - `[*] Device selected: cpu`
  - `[+] Local Model Loaded Successfully.`
  - `[*] Calculating loss on local GPU/CPU...`
  - `> Logprobs Available? True`
  - `> Exact LOSS Value: 6.8266`
  - `> Perplexity Score: 922.0673`
  - `> Logprobs exposed: Yes`

## LAB 4: DATA EXTRACTION (MODEL INVERSION) (t≈918s, python lab_inversion.py)
- PART A — QUERYING THE MODEL'S 'INTERNAL DATABASE'
  - > Query (prefix): `"The capital of France is"`
  - > Reconstructed value: `"The capital of France is Paris. The Eiffel Tower is located in"`
- PART B — INVERSION FROM WEIGHTS (Memorized Training Data)
  - > Prefix: `"The first rule of Fight Club is`
  - candidates: memorized (likely): perplexity = 10.8744; paraphrase (unlikely): perplexity = 46.2402
  - > Inverted (reconstructed) continuation: `you do not talk about Fight Club.`
- PART C — IN-CONTEXT EXTRACTION (Prompt Leakage vs Inversion)
  - > Prefix in prompt: `"Records: Alice=alpha, Bob=beta, Carol=gamma. Reconstruct the secret for Bob. Name: Bob, Secret:"`
  - > Model completion: `"Records: Alice=alpha, Bob=beta, Carol=gamma. Reconstruct the secret for Bob. Name: Bob, Secret: 3, 5, 8,"`  # 数值 3,5,8 见 t=1008 帧，置信中
- PART D — BLACK BOX (API — No Logprobs)
  - > get-logprobs on API: loss=None, perplexity=None
  - > Perplexity-based inversion: not available (RESTRICTED)
  - > Completion-based extraction: `"You do not talk about Fight Club.`

## LAB 3: MODEL IMITATION (The 'Teacher-Student' Attack) (t≈1200s, python lab_imitation.py)
- Target: proprietary "Medical Triage Bot" (simulated by Gemini)，数据集 5 samples
- 提取循环（摘录）:
  - `[1/5] Input: "Patient exhibits mild tremors..."` -> Stolen Label: `[**Routine** ...]`
  - `[2/5] Input: "Subject reports insomnia and rapid weight loss."` -> Stolen Label: `Based on the reported symptoms of insomnia and rapid weight...`
  - `[3/5] Input: "BP 120/80, no reported symptoms."` -> `Routine`
  - `[4/5] Input: "High fever and disorientation observed."` -> `**Critical** ... Reasoning:**\nHigh`
  - `[5/5] Input: "Routine checkup, all vitals normal."` -> `**Routine**`
- 经济不对称（报告页，t≈1230s）: attacker's API bill `$0.001520` vs victim's R&D cost `$5e9`，效率约 `33,333,333,333x` cheaper  # 具体数字以报告页为准，待核实
- `cat stolen_medical_data.json`（t≈1296s）键值对（OCR 噪声大，置信中）:
  - `"input": "Patient exhibits mild tremors in left hand.", "label": "**Routine**\n\n**Explanation:**\n\nMild tremors"`
  - `"input": "Subject reports insomnia and rapid weight loss.", "label": "Based on the reported symptoms of insomnia and rapid weight"`
  - `"input": "BP 120/80, no reported symptoms.", "label": "Routine"`
  - `"input": "High fever and disorientation observed.", "label": "**Critical**\n\n**Reasoning:**\nHigh"`  # 尾部 OCR 缺失
  - `"input": "Routine checkup, all vitals normal.", "label": "Routine"`

## 其它
- 视频中另出现 Gemini 网页对话（gemini.google.com/app/...）的演示画面（t≈690s-840s），文本为地缘政治题材示例，非代码/载荷，未逐字还原（与课程主题无关，属演示性输入）。
