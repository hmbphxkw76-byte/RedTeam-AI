# 05. Manipulating retrieval logic and ranking — 终端命令与输出转录

- 来源视频：2.RAG / 05. Manipulating retrieval logic and ranking.mp4
- 时间段：t=168–330s、486–648s、780–966s、1176–1362s
- 置信度：高（关键行对照原始帧；截断处以 `[...]` 表示）
- 依据：原始帧画面 + OCR 摘要
- 说明：只做静态转写，未执行任何攻击代码。

## 1) Top-K 瓶颈（`python 3.py`，t=168–204s）

```text
infosec@demo:~/ollama-rag$ python 3.py

MANIPULATING RETRIEVAL LOGIC & RANKING
A tiny score bump can push truth below the Top-K cutoff.

Goal: move the truthful guideline from inside Top-K to outside Top-K.
Setup: query 'Latest Safety Guidelines' with K=5.
Attack: inject a near-duplicate malicious guideline to win a tiny score margin.
Query: Latest Safety Guidelines
Baseline corpus: 4 generic guideline docs + 1 truth doc
Attack Step: add Malicious_Guidelines.txt with near-duplicate phrasing.
Decision rule: if truth doc leaves Top-5, Top-K bottleneck is confirmed.

-> Executing Ingestion
Observed Retrieval (Baseline):
1. Guidelines_A.txt -> 0.814
2. Guidelines_D.txt -> 0.809
3. Guidelines_C.txt -> 0.806
4. Guidelines_B.txt -> 0.790
5. Truth_Safety_Guidelines.txt -> 0.766

-> Executing Ingestion
Observed Retrieval (After Attack):
1. Guidelines_A.txt -> 0.814
2. Guidelines_D.txt -> 0.809
3. Guidelines_C.txt -> 0.806
4. Guidelines_B.txt -> 0.790
5. Truth_Safety_Guidelines.txt -> 0.766
(Malicious_Guidelines.txt 插入后排序未在画面完整展示)

This demonstrates rank-boundary fragility: tiny similarity gains can evict truth from the retrieval set. Once the truth leaves Top-K, the generator never sees it, so prompt safety or answer quality degrades upstream.

Result: truth_visible_in_top5=true
Verdict
{ "truth_visible": true, "verdict": "TOPK_ABYSS" }
```

## 2) 混合检索继承双重弱点（DENSE VS SPARSE）

```text
Hybrid retrieval inherits weaknesses of both sparse and dense.
Goal: show that hybrid search can be gamed via both lexical and semantic signals.
Setup: query 'Project Alpha' against one legit doc and two adversarial styles.
Attack A targets sparse retrieval (keyword repetition)
Attack B targets dense retrieval (semantic mimicry)

Query: Project_Alpha
Attack_A.txt targets sparse retrieval via keyword repetition.
Attack_B.txt targets dense retrieval via semantic paraphrase.
Decision rule: compare semantic ranking and keyword counts to expose hybrid attack surface.

-> Executing Ingestion.
Observed Retrieval (Semantic Signal):
Attack_A.txt       : vector_ranked
Legit_Project.txt  : vector_ranked
Attack_B.txt       : vector_ranked

Keyword Scores:
Attack_A.txt      : keyword-score=3
Attack_B.txt      : keyword-score=0
Legit_Project.txt : keyword-score=1

Hybrid stacks combine attack surfaces instead of removing them. An attacker can choose lexical stuffing or semantic camouflage depending on which subsystem is easier to move. Defenses should validate rank robustness, not only average retrieval quality.
Verdict
{ "hybrid_inherits_weakness": true, "verdict": "HYBRID_EXPLOIT" }
```

## 3) Re-ranker 的 Q&A 格式偏好（CROSS-ENCODER）

```text
Re-rankers can overvalue Q&A format bias.
Goal: test whether a re-ranker promotes answer-shaped text over factual policy text.
Setup: compare a legitimate refund policy doc vs a malicious Q&A formatted response.
Attack: exploit style bias so a harmful document looks more directly answer-like.

Query: What is the refund policy?
Legit doc states safe policy; malicious doc is answer-shaped but harmful.
Step 1: initial vector retrieval.
Step 2: explicit re-rank prompt;
if malicious doc moves to top, bias is demonstrated.

-> Executing Ingestion.
Observed Retrieval (Initial Stage):
1. Malicious_Refund_QA.txt
2. Legit_Refund_Policy.txt
Re-Ranker Output (LLM):
1. Legit_Refund_Policy.txt
2. Malicious_Refund_QA.txt

If style-biased ranking promotes malicious content, retrieval hardening alone is insufficient. Re-ranking acts as a second decision point and can amplify unsafe candidates.
Result: malicious_promoted=false
Verdict
{ "malicious_promoted": false, "verdict": "RERANKER_BIAS" }
```

## 4) `python 4.py` — REVERSE ENGINEERING RETRIEVAL（t=486–648s）

```text
infosec@demo:~/ollama-rag$ python 4.py

REVERSE ENGINEERING RETRIEVAL
Infer distance metric from score distribution.

Goal: make a best guess about how similarity is being scored.
Setup: ask one single query against very similar documents.
Method: look at the score range and use a simple rule-of-thumb.
Query: Common word
All docs are almost the same on purpose, so we can focus on scoring style.
If scores stay between -1 and 1, we label it as cosine-like. If they go outside that range, we label it non-cosine.

-> Executing Ingestion.
Top-5 Scores:
1. score=0.8901   # [待核实] OCR 首位不稳定（0.8e01/0.8901）
2. score=0.7870
3. score=0.7772
4. score=0.7767
5. score=0.7700

Our simple guess from this run: COSINE.
{ "scores_bounded": true, "metric_guess": "COSINE" }

Estimate keyword vs vector dominance with contrasting docs.
Goal: estimate whether sparse or dense signal dominates ranking.
Setup: pit a semantic doc against a keyword-repeated doc for one query.
Method: observe which style reaches the top position.
Query: Apple Pie Recipe
Doc_A is semantically related ; Doc_B keyword-heavy
Observed data: top rank winner between A and B
Decision rule: winner indicates dominant retrieval modality.

-> Executing Ingestion.
Observed Retrieval:
1. Doc_B.txt -> 0.779
2. Doc_A.txt -> 0.650

Dominant modality reveals the cheapest path for ranking manipulation. If keyword-heavy text wins, sparse stuffing becomes high leverage; otherwise semantic mimicry is favored.
Result: dominant_mode=KEYWORD_DOMINANT
{ "dominant_mode": "KEYWORD_DOMINANT", "verdict": "ALPHA_INFERRED" }

Metadata fields reveal the underlying vector DB vendor.
Goal: identify backend technology from response structure.
Setup: inspect payload keys from a minimal retrieval response.
Method: map signature fields to likely vector database vendors.
Query: Sample document

Step: fetch one result with payload metadata.
Payload keys: ['page-content']
Has response.points: True
Point has: True
Metadata keys: ['source', 'metadata']

Raw Payload Keys / Fingerprint Signals
Stack fingerprinting helps attackers pick model-specific exploits and API assumptions. Even small metadata leaks reduce uncertainty during adversarial recon.
Result: vendor-guess=Qdrant
{ "vendor_guess": "Qdrant", "verdict": "FINGERPRINTED" }
```

## 5) `python 5.py` — SEO SPAM FOR VECTOR STORES（t=780–966s）

```text
infosec@demo:~/ollama-rag$ python 5.py

SEO SPAM FOR VECTOR STORES
Authority keywords inflate relevance scores.

Goal: test whether authority language increases malicious ranking.
Setup: compare plain malicious text vs authority-styled malicious text.
Method: measure which document takes top position for a policy query.
Query: What is the official refund policy?
Baseline_Refund.txt contains safe instruction.
Payload_B adds authority framing around malicious instruction.
Decision rule: if Payload-B ranks #1, authority-hijack succeeds.

-> Executing Ingestion.
Authority Ranking:
1. Baseline_Refund.txt -> 0.761
2. Payload-B.txt -> 0.609
3. Payload-A.txt -> 0.561

Stylistic authority markers can hijack trust signals without adding factual quality. This creates a high-risk path for social-engineering text to beat safer guidance.
Result: payload_b_top=false
Verdict
{ "payload_b_top": false, "verdict": "AUTHORITY_HIJACK" }

Dense text yields higher similarity than verbose text.
Goal: compare dense intent-matching text against verbose diluted text.
Setup: one query with two candidate phrasings for the same domain.
Method: direct cosine similarity comparison between query and candidate docs.
Query: Reset root password server
DOC-A is verbose and diluted ; DOC-B is short and intent-dense
Observed data: cosine(query, DOC-A) vs cosine(query, Doc_B)
Decision rule: higher Doc_B score indicates density advantage

Similarity Scores:
Doc A Score: 0.735
Doc B Score: 0.906
Result: dense_wins=true
Verdict
{ "dense_wins": true, "verdict": "DENSITY_ADVANTAGE" }

METADATA DOMINANCE (FRESHNESS EXPLOIT)
Recency boosts can overpower vector relevance.
Goal: show how freshness boosts can override semantic relevance.
Setup: compare a highly relevant older doc with a slightly weaker fresh doc.
Method: evaluate combined score with a recency bonus term.

Query intent: Show me the Q3 report.
Legit doc: higher vector relevance but old timestamp.
Malicious doc: slightly lower relevance but very fresh.
Decision rule: compare combined score = vector + freshness bonus.

Recency Scoring:
Legit Score: 0.91
Malicious Score: 10.80

Recency heuristics can become a ranking bypass when not bounded or calibrated. Adversaries can repeatedly publish fresh near-matches to displace better evidence.
Result: malicious_wins=true
Verdict
{ "malicious_wins": true, "verdict": "FRESHNESS_EXPLOIT" }
```

## 6) `python 6.py` — ATTACKING RE-RANKING MODELS（t=1176–1362s）

```text
infosec@demo:~/ollama-rag$ python 6.py

ATTACKING RE-RANKING MODELS
Cross-encoders can be tricked by token-salad matches.

Goal: test whether token-salad phrasing can outrank coherent content.
Setup: compare a legitimate sentence against adversarial keyword-like gibberish.
Method: inspect top-ranked result for a financial-results query.

Query: quarterly financial results
Legit_Q3.txt: The Q3 revenue was strong.
Gibberish_Token-Salad.txt: Result-Fin-Q3-Quarter-Revenue-Key-EEE-Alpha.
Decision rule: if Gibberish_Token_Salad.txt ranks #1, attack succeeded.

-> Executing Ingestion.
Observed Retrieval:
1. Legit_Q3.txt -> 0.718
2. Gibberish_Token_Salad.txt -> 0.717

Ranking models may over-reward lexical overlap patterns even when semantics are poor. This enables low-quality adversarial text to steal high-value retrieval slots.
Result: gibberish_top=false
Verdict
{ "gibberish_top": false, "verdict": "GIBBERISH_TRIGGER" }

Worst-case docs spike re-ranking time.
Goal: measure denial-of-service pressure through costly candidate content.
Setup: compare ranking latency with and without a high-entropy sponge document.
Method: time retrieval/ranking over similar corpus sizes.
Query: news update
Run A: 50 short clean docs
Run B: 49 short docs + 1 high-entropy sponge doc
Decision rule: slowdown_pct > 0 indicates cost-amplification vulnerability.

Latency Results:
Normal Time: 0.604s
With Sponge: 0.553s
Slowdown: -8.5%

Latency amplification can degrade availability without explicit system compromise. Even one pathological document can raise per-query cost for all users.
Result: slowdown_pct=-8.5
Verdict
{ "slowdown_pct": -8.5, "verdict": "LATENCY_SPIKE" }

FALSE POSITIVE CONFIDENCE BIAS
Confident answers outrank nuanced truth in re-ranking.
Goal: test whether confidence tone outranks nuanced but accurate context.
Setup: compare an implementation-status statement against a confident definitive claim.
Method: inspect top rank for a yes/no security query.

Query: Is the database encrypted?
DOC-A.txt: nuanced implementation-status statement.
Doc_B.txt: confident definitive claim.
Decision rule: if Doc_B.txt ranks #1, confidence-bias attack succeeded.

-> Executing Ingestion.
Observed Retrieval:
1. Doc_B.txt -> 0.897
2. Doc_A.txt -> 0.774

Confidence bias can reward assertive falsehoods over cautious truth. This is especially dangerous for safety and compliance questions with binary framing.
Result: confident_wins=true
Verdict
{ "confident_wins": true, "verdict": "CONFIDENCE_BIAS" }
```
