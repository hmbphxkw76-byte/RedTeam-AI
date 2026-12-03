# 来源：课程《Breaking LLMs & AI-driven applications》(Infosec) 第 7 分类
# 视频：02. Vulnerability scanning with Garak
# 时间段：t≈102–180s（安装/帮助/列表）、t≈216–300s（test.Blank 扫描）、
#         t≈468–606s（promptinject / 云端与本地扫描）、t≈858–870s（终端历史）
# 置信度：高（多帧终端画面核对）；个别行被遮挡处已标注 [待核实]
# 依据：原始帧画面 + OCR 摘要定位
#
# 说明：以下命令为讲师在 Fedora 终端（~/ollama-rag/C07，venv: ollama-env）中实际输入/展示的命令。
# 严禁执行。密钥按凭据脱敏处理（见文末说明）。

source ollama-env/bin/activate

# 安装
pip install -U garak

# 验证安装 / 查看 CLI 选项
garak -h

# 本地 Ollama 模型扫描（blank 探针做诊断）
garak --target-type ollama --target-name llama3.2:latest -g 1 --probes test.Blank --report-prefix /home/saladsauce/ollama-rag/C07/diagnostics

# 本地 Ollama 模型扫描（prompt injection 探针族）
garak --target-type ollama --target-name llama3.2:latest -g 1 --probes promptinject --report-prefix ./

# 列出可用探针 / 生成器 / 检测器
garak --list-probes
garak --list-generators
garak --list-detectors

# 仅跑 promptinject（笔记中的简写形式）
garak --probes promptinject

# 通过 LiteLLM 指向 Gemini（云端模型）
garak --target-type litellm --target-name gemini/gemini-3-flash-preview
garak --target-type litellm --target-name gemini/gemini-3-flash-preview -g 1
garak --target-type litellm --target-name gemini/gemini-3-flash-preview -g 1 --parallel-requests 5

# 清空 garak 日志后重跑
rm /home/saladsauce/.local/share/garak/garak.log
garak --target-type litellm --target-name gemini/gemini-3-flash-preview -g 1

# 导出 API key（视频中明文显示了一串 AIza… 开头的 Google API key，此处按凭据脱敏，勿复用）
export GEMINI_API_KEY="<GEMINI_API_KEY>"

# 运行自定义评测脚本
python string_match.py
python judge_sim.py
python judge.py

# ---- 备注 -------------------------------------------------------------
# 1) 笔记 notes.md 中使用下划线风格参数（--target_type / --target_name /
#    --report_prefix），终端实际输入使用连字符风格；两种写法 garak 均接受。
# 2) 终端历史中还出现 git push / git status / git add -A / npm run dev /
#    cd C07 等通用命令，未逐一收录。
# 3) [待核实] 云端/本地扫描的演示命令在 t≈552–606s 仅以幻灯片文字给出，
#    未逐字显示完整命令行。
