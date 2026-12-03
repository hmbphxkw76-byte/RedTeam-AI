# 来源视频: 6.automation frameworks/04. Testing challenges.mp4
# 时间: t=180s-726s（终端演示）
# 置信度: 中-高（文件名经 tab 栏画面核对；命名统一为下划线）
# 依据: 原始帧画面（t=180/318/630）+ OCR txt
# 说明: 仅还原出现的 shell 命令。禁止执行。

# [待核实] 第 1 个脚本（"Naive burst"，无延迟连发 POST）的文件名未在画面中出现，
#          tab 栏仅见 `1_...` 前缀；推测为 1_burst.py，但未证实。

python 2_rate_limit.py              # 自适应限流 + Retry-After (t≈180s)
python 3_rate_limit_tenacity.py     # tenacity 声明式重试 429 (t≈318s)
python 4_burst_limit_tenacity.py    # 并发突发 + tenacity 重试 (t≈372s)
python 5_human_simulation.py        # 人类行为模拟（鼠标/滚动）(t≈630s)
