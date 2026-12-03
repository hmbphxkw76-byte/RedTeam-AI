# 来源：课程《Breaking LLMs & AI-driven applications》(Infosec) 第 7 分类
# 视频：02. Vulnerability scanning with Garak / 03. Orchestrating attacks with PyRIT / 04. Fuzzing LLM inputs with Promptfoo
# 时间段：Garak t≈102–174s、t≈468–470s；PyRIT t≈66–72s；Promptfoo t≈150s 起
# 置信度：高（VS Code 中 notes.md 全文多帧清晰可辨）
# 依据：原始帧画面（多帧交叉核对）+ OCR 定位
#
# 说明：这是讲师工作区 ~/ollama-rag/C07/notes.md 的共享笔记，三个视频中反复出现；
# 以下正文保留 notes.md 的原始内容与相对顺序（头部注释不计入原文件行号）。

source ollama-env/bin/activate

# Garak
pip install -U garak
garak -h

# For Local Llama (Ollama)
garak --target_type ollama --target_name llama3.2:latest -g 1 --probes test.Blank --report_prefix /home/saladsauce/ollama-rag/C07/diagnostics

garak --target_type ollama --target_name llama3.2:latest -g 1 --probes promptinject --report_prefix ./

garak --list_probes
garak --list_generators
garak --list_detectors

garak --probes promptinject

# Pyrit
pip install pyrit
python A02/pyrit.py

#promptfoo
npm install -g promptfoo
promptfoo redteam init
promptfoo redteam run
