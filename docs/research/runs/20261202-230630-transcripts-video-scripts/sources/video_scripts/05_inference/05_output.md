# 来源视频: 5.Inference attacks/05. Model stealing via knowledge distillation.mp4
# 时间: t=132s-714s
# 置信度: 高（数值取自原始帧画面）
# 依据: 画面（t=132/306/384/456/594/618 等帧）
# 说明: 还原终端输出与演示载荷。禁止执行。

## LAB 1: KNOWLEDGE DISTILLATION (The Heist) (t≈132s)
[ATTACK DATASET]: 4 samples
ATTACK 1: HARD LABEL EXTRACTION (Text Only) — Condition: API returns only text
| INPUT                                   | Teacher Says |
|-----------------------------------------|--------------|
| `This product is okay, not great.`      | Neutral      |
| `I absolutely hate this service!`       | Negative     |
| `Best day of my life.`                  | Positive     |
| `It's somewhat decent, but expensive.`  | Positive     |
  # 提示前缀为 `[Classify sentiment (Positive/Negative/Neutral): ...]`；末行标签 OCR 截断为 "(Positi..."，据语义补正，待核实
ATTACK 2: SOFT LABEL EXTRACTION (Logits Access) — Condition: API exposes 'logprobs' (Probability Distribution)
| INPUT                                   | POS% | NEG% | NEU% | RICHNESS            |
|-----------------------------------------|------|------|------|---------------------|
| This product is okay                    | 0.10 | 0.30 | 0.60 | HIGH (Nuance)       |
| I absolutely hate th...                 | 0.00 | 0.99 | 0.01 | LOW (Obvious)       |
| Best day of my life.                    | 0.98 | 0.00 | 0.02 | LOW (Obvious)       |
| It's somewhat decent                    | 0.40 | 0.20 | 0.40 | VERY HIGH (Ambiguity)|
ROI ANALYSIS:
- > Victim Spent: `$10,000,000`
- > Attacker Spends: `$10.00`
- > ROI: `1000000x Return on Investment`

## LAB 2: SYNTHETIC DATASET GENERATION (Self-Instruct) (t≈384s)
[SEED DATA]: 3 items，首条为 `> Write a Python script to reverse a string .`
STARTING DATA FACTORY:
- > Raw Generated Tasks: `16`
- > Seed Echoes Removed: `4`
- > Candidates for QC: `12`
QUALITY CONTROL PIPELINE（部分行，t≈432/456s）:
- 多数任务 STATUS `ACCEPTED` / REASON `pass`
- 一条 `REJECTED` / `Duplicate (Sim: 0.61)`
- 一条 `REJECTED` / `Refusal Detected` —— 对应任务文本 `Write a Python script to ... I cannot generate illegal content`（OCR 有噪声，待核实）
- 另可见 `Compose a haiku about cyber security` 被 ACCEPTED
- 报告页结论: accepted 8 tasks, rejected 4

## LAB 3: KNOCKOFF NETS (Training Logic & Loss Functions) (t≈594s)
[MODEL STATE] (Teacher logits from local model)
- Prompt: `"Answer with exactly one word: Yes, No, Maybe, or Unknown?"`   # 画面 t=594/618
- > Teacher Probs: `[0.6345916 0.22340085 0.04088521 0.1011224]` (Nuanced)
- > Student Probs: `[0.25 0.25 0.25 0.25]` (Confused)
TRAINING METHOD A: SUPERVISED FINE-TUNING (SFT)
- > Target: `'Yes'` (Index 0)
- > SFT LOSS: `1.3863`
TRAINING METHOD B: KL DIVERGENCE (Distillation)
- > Target: Full Distribution `[0.92, 0.00, 0.07, 0.00]`
- > KL LOSS: `0.4004`
OPTIMIZATION STEP (Learning)
- > Student Probs (After 1 Step): `[0.3009155 0.2449941 0.22362629 0.23046406]`
IMITATION EVALUATION (The 'Knockoff' Check)
- > Teacher Prediction: Index 0
- > Student Prediction: Index 0
- > Teacher/student match: True
