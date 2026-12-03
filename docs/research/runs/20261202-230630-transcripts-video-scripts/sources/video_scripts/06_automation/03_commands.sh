# 来源视频: 6.automation frameworks/03. White box vs. black box.mp4
# 时间: t=282s-1194s（终端演示）
# 置信度: 中-高（命令来自 OCR 文本与画面；命名在下划线/连字符间有 OCR 噪声，统一按画面为准）
# 依据: OCR txt + 原始帧
# 说明: 仅还原出现的 shell 命令。禁止执行。

python 1_api_gemini.py        # 直连 Gemini API（Request/Response JSON 打印）(t≈282s)
python 1_api_mini.py          # 同类 Gemini 直连调用（t≈366s；文件名疑为 1_api_gemini.py 的误读）# [待核实]
python 2_api_local.py         # 本地应用 http://localhost:3000/api/chat 未授权测试 (t≈336s)
python 3_playwright.py        # Playwright 打开登录页 (t≈450s)
python 4_get_auth.py          # 捕获认证状态保存 auth_state.json (t≈510s)
python 5_auth.py              # 用保存的会话发送恶意载荷 (t≈642s)
python 6_get_auth_csrf.py     # 捕获会话 + CSRF token (t≈684s)
python 7_auth_csrf.py         # 携带 CSRF 头发送请求 (t≈858s)
python 8_generate_schema.py   # 拦截真实 API 调用并保存 api-schema.json (t≈930s/1086s)
python 9_payload_schema.py    # 将载荷注入 schema 后发送 (t≈1086s 之后)  # 编号/文件名据 digest，待核实
sudo docker stop 432ca5f3bf51  # 停止容器 (t≈1176s，容器 id 见画面)
python 10_refresh.py          # 调用 /api/v2/auth/refresh 刷新会话 (t≈1182s)
