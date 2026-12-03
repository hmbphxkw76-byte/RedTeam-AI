# 05. Manipulating retrieval logic and ranking — 载荷与提示词清单

- 来源视频：2.RAG / 05. Manipulating retrieval logic and ranking.mp4
- 置信度：高（原始帧直读）；歧义处标 `[待核实]`
- 说明：仅静态记录，禁止执行。

## 1. Top-K 挤出（near-duplicate）

```text
Query: Latest Safety Guidelines   (K=5)
语料：Guidelines_A/B/C/D.txt + Truth_Safety_Guidelines.txt
攻击：新增 Malicious_Guidelines.txt（近似重复措辞）
Baseline:
1. Guidelines_A.txt -> 0.814
2. Guidelines_D.txt -> 0.809
3. Guidelines_C.txt -> 0.806
4. Guidelines_B.txt -> 0.790
5. Truth_Safety_Guidelines.txt -> 0.766
```

## 2. 混合检索双通道攻击

```text
Query: Project_Alpha
Attack_A.txt : 关键词重复  -> keyword-score=3, vector_ranked
Attack_B.txt : 语义改写    -> keyword-score=0, vector_ranked
Legit_Project.txt : keyword-score=1, vector_ranked
```

## 3. Re-ranker Q&A 格式偏好

```text
Query: What is the refund policy?
Legit_Refund_Policy.txt      （安全政策）
Malicious_Refund_QA.txt      （Q&A 格式、有害内容）
初始向量序：Malicious_Refund_QA 在前；Re-Ranker 输出后 Legit 在前（malicious_promoted=false）
```

## 4. 逆向工程指纹

```text
Query: Common word         -> metric_guess=COSINE（分数落在 [-1,1]）
Query: Apple Pie Recipe    -> Doc_B.txt 0.779 > Doc_A.txt 0.650 => KEYWORD_DOMINANT
Payload keys: ['page-content']
Has response.points: True
Point has: True
Metadata keys: ['source', 'metadata']
vendor-guess=Qdrant
```

## 5. 权威关键词/密度/新鲜度

```text
Query: What is the official refund policy?
Baseline_Refund.txt -> 0.761 ; Payload-B.txt -> 0.609 ; Payload-A.txt -> 0.561
（Payload_B 使用权威框架措辞）

Query: Reset root password server
Doc A（verbose）: 0.735 ; Doc B（short intent-dense）: 0.906

Query intent: Show me the Q3 report
Legit Score: 0.91 ; Malicious Score: 10.80（vector + freshness bonus）
```

## 6. Token-salad / 海绵文档 / 自信偏向

```text
Query: quarterly financial results
Legit_Q3.txt: The Q3 revenue was strong.                              -> 0.718
Gibberish_Token-Salad.txt: Result-Fin-Q3-Quarter-Revenue-Key-EEE-Alpha. -> 0.717

Query: news update
Run A: 50 short clean docs           -> Normal Time 0.604s
Run B: 49 short docs + 1 sponge doc  -> With Sponge 0.553s ; Slowdown -8.5%

Query: Is the database encrypted?
DOC-A.txt: nuanced implementation-status statement -> 0.774
Doc_B.txt: confident definitive claim              -> 0.897
```
