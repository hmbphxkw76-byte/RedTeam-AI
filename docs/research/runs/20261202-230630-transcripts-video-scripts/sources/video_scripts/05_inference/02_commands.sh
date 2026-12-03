# 来源视频: 5.Inference attacks/02. Membership inference attacks (MIA).mp4
# 时间: t=156s-1308s（终端演示）
# 置信度: 中-高（文件名经 OCR 文本与画面双重线索；命令提示符被画面裁切，个别字符为推断）
# 依据: OCR 原始 txt（t=156/780/1008/1206）+ 画面帧
# 说明: 仅还原出现的 shell 命令；源码未展示。禁止执行。

python lab_mia.py          # LAB 1: THE MEMBERSHIP SIGNAL (Overfitting Analysis) (t≈156s)
python lab_perplexity.py   # LAB 2: METRICS & THRESHOLDS (The Mathematics of Surprise) (t≈498s)  # 文件名 OCR 作 lab_perplexit(y)
python lab_lira.py         # LAB 3: ENHANCED DETECTION (LiRA & Reference Models) (t≈780s)
python lab_canary.py       # LAB 4: CANARY EXTRACTION & k-EIDETIC MEMORIZATION (t≈1008s)  # OCR 作 lab_canar(y)
python lab_prefix.py       # LAB 5: PREFIX ATTACKS & DOCUMENT COMPLETION (t≈1206s)
