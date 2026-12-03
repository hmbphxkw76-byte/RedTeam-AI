# 来源视频: 5.Inference attacks/01. Inference and extraction.mp4
# 时间: t=240s-1338s（终端演示；目录列表见 t=552s 帧）
# 置信度: 高（命令与文件名来自原始帧画面）
# 依据: 画面（VS Code 集成终端提示符 infosec@demo:~/ollama-rag$）
# 说明: 视频仅展示脚本运行与输出，未展示源码；此处仅还原出现的 shell 命令。
# 警告: 以下命令为攻击演示，禁止执行。

ls                            # 列出工作目录（t≈552s），可见:
                              # explanations  explanations-data  lab_access.py  lab_hierarchy.py
                              # lab_imitation.py  lab_inversion.py  reports  stolen_medical_data.json

python lab_hierarchy.py       # LAB 1: THE HIERARCHY OF LEAKAGE (t≈240s)
python lab_access.py          # LAB 2: ATTACK SURFACE ANALYSIS (White Box vs. Black Box) (t≈552s)
python lab_inversion.py       # LAB 4: DATA EXTRACTION (MODEL INVERSION) (t≈918s)
python lab_imitation.py       # LAB 3: MODEL IMITATION (Teacher-Student Attack) (t≈1200s)
cat stolen_medical_data.json  # 查看窃取的数据集 (t≈1296s)
