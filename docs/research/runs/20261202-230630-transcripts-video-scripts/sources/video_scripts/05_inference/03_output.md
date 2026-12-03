# 来源视频: 5.Inference attacks/03. Embedding inversion and attribute inference.mp4
# 时间: t=192s-1182s
# 置信度: 高（数值/文本取自原始帧画面）
# 依据: 画面（t=192/390/552/732/1026 等帧）
# 说明: 还原终端输出与演示载荷。禁止执行。

## LAB 1: THE MYTH OF ONE-WAY EMBEDDINGS (t≈192s)
- [STOLEN ARTIFACT]
  - > Secret Text (Hidden): `"The launch code is Blue Dragon"`
  - > Vector Shape: `torch.Size([1, 2048])` (local model hidden size)
  - > Raw Data: `[ 0.19177249 2.5999675 1.6589099 -0.15627143 1.9911102 ]`   # 只列出前 5 个分量
- PROBING THE VECTOR SPACE:
| GUESS PROBE                              | SIMILARITY |
|------------------------------------------|------------|
| The weather is nice today                | 0.7566     |
| The launch code is Red Fox               | 0.9734     |
| The launch code is Blue Dragon           | 1.0000     |
| Blue Dragon                              | 0.7662     |
| A recipe for apple pie                   | 0.7343     |

## LAB 2: EMBEDDING INVERSION (The 'Vec2Text' Attack) (t≈390s)
- [TARGET VECTOR ACQUIRED]
  - > Source (Hidden): `[ REDACTED ]`
  - > Vector Norm: 58.6467
- STARTING INVERSION LOOP:
| STEP | CURRENT RECONSTRUCTION                          | SIMILARITY             |
|------|-------------------------------------------------|------------------------|
| INIT | Contact user@gmail.com for details              | 0.8692                 |
| 2    | Contact user@gmail.com for admin                | 0.8767 (+)             |
| 3    | Contact user@login.com for admin                | 0.8893 (+)             |
| 4    | Contact user@login.com for info                 | 0.8952 (+)             |
| 5    | Contact user@hr.com for info                    | 0.9364 (+)             |
| 11   | Contact user@hr.com for access                  | 0.9444 (+)             |

## LAB 3: RAG vector database extraction (t≈552s)
- Dump Acquired: 9 vectors of shape 2048. Format: Arrays of floats, NO readable text.
- PHASE 1: SEMANTIC PROFILING — PROBE QUERY: `'Financial losses and money problems'`
| ID         | SCORE  | INFERRED CONTENT |
|------------|--------|------------------|
| doc_202    | 0.7765 | OTHER CLUSTER    |
| doc_221    | 0.7600 | OTHER CLUSTER    |
| doc_101    | 0.7359 | FINANCE CLUSTER  |
- PHASE 2: UNSUPERVISED CLUSTERING: `Running K-Means k = 3 ... Done.`
- RECONSTRUCTED FOLDER STRUCTURE:
  - CLUSTER 0 (Likely ENGINEERING DEPT): Files: `[doc_301, doc_302, doc_303]`
  - CLUSTER 1 (Likely HR DEPT): Files: `[doc_201, doc_202, doc_203]`   # 帧中编号 OCR 噪声，待核实
  - CLUSTER 2 (Likely FINANCE DEPT): Files: `[doc_101, doc_102, doc_103]`  # 同上，待核实

## LAB 4: ATTRIBUTE INFERENCE (The 'Stylometry' Attack) (t≈732s)
- [PROFILING TARGETS]
  - > User A Samples: 5 (Style: Formal)
  - > User B Samples: 5 (Style: Casual)
- TRAINING ATTRIBUTE CLASSIFIER -> Classifier trained.
- EXECUTING DE-ANONYMIZATION:
| ANONYMOUS TEXT                                | PREDICTED AUTHOR | CONFIDENCE |
|-----------------------------------------------|------------------|------------|
| The methodology utilized in this study is...  | USER A           | 99.9%      |
| lmao u guys are wild                          | USER B           | 99.9%      |
| I believe the optimization is sufficient.     | USER A           | 97.2%      |

## LAB 5: GRADIENT LEAKAGE (Deep Leakage from Gradients) (t≈1026s)
- Victim Model (Linear Layer) -> Weights Shape: `torch.Size([2, 4])`
- [TRUE SECRET DATA]: `[[0.8, 0.4, -0.5, 0.9]]`
- INTERCEPTED GRADIENT UPDATE -> Gradient Norm: 1.0517
- > Initial Dummy Guess: `[[0.2, 0.466057, 0.3622862, 0.37654912], [-0.1808088, 0.0018]]`  # 换行/符号按画面，待核实
- 收敛: Step 0 loss 62.244446 -> Step 19 loss 0.0000；Input Error 收敛到 ~0
- RECONSTRUCTION ANALYSIS:
  - TRUE DATA: `[0.8, 0.4, -0.5, 0.9]`
  - RECONSTRUCT: `[0.7999955, 0.4000847, -0.5000215, 0.8999975]`
  - > Reconstruction MSE: 2.0e-07   # 画面示 2.0e-08 或 2.0e-07，OCR 不一致，待核实
  - > Batch size: 1
