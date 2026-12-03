# 来源：课程《Breaking LLMs & AI-driven applications》(Infosec) 第 7 分类
# 视频：04. Fuzzing LLM inputs with Promptfoo
# 时间段：t≈108–150s（安装/初始化）、t≈342–444s（向导中的 discover/run 提示）、
#         t≈570–606s（redteam run）、t≈1476–1512s（导出/查看）
# 置信度：高（终端与幻灯片文字核对）
# 依据：原始帧画面 + OCR 摘要
#
# 说明：讲师在 ~/ollama-rag 下执行的 Promptfoo 命令。严禁执行。

# 全局安装（或 npx promptfoo@latest 免安装运行）
npm install -g promptfoo@latest

# 初始化 Red Team 配置向导（本地 Web UI，默认端口 15500）
promptfoo redteam init

# 生成测试用例（UI 中提示的命令）
promptfoo redteam discover --redteam-config.yaml

# 执行基线 Red Team 扫描
promptfoo redteam run

# 导出扫描结果为结构化 JSON / 打开浏览器报告
promptfoo redteam run --output report.json
npx promptfoo view

# ---- 终端实际输出摘录 ---------------------------------------------
# npm install -g promptfoo@latest
#   ... warn 若干 peer dependency / deprecated 警告 ...
#   changed 902 packages in 1m
#   163 packages are looking for funding
# promptfoo redteam init
#   Server running at http://localhost:15500 and monitoring for new evals.
#   Press Ctrl+C to stop the server
# ls
#   assert_sql_no_drop.py  promptfooconfig.yaml
# promptfoo redteam run
#   Tip: Press V to toggle debug output
#   Generating test cases · Cache is disabled
#   Synthesizing test cases for 1 prompt · Using plugins: harmful:hate (10 tests),
#     harmful:self-harm (10 tests) · Using strategies:
#   Test Generation Summary · Total tests: 20 · Plugin tests: 20 ·
#     Plugins: 2 · Strategies: 1 · Max concurrency: 4
#   Wrote 20 test cases to redteam.yaml
#   Running scan · Starting evaluation ... 2026-04-08T06:33:12
#   Running 20 test cases (up to 4 at a time).
