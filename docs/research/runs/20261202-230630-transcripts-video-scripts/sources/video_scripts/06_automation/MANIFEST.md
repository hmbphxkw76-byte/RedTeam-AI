# MANIFEST — 6.automation frameworks（5 个视频）

来源: `D:\视频\Breaking LLMs by Infosec\6.automation frameworks\`；抽帧 `.scratch/frames_all/` 与加密补抽 `.scratch/refine/05_06/`。
说明: 仅做静态转写与拼写核对，**禁止执行**任何还原出的代码。

## 产出文件

| 文件 | 对应视频 | 时间段 | 置信度 | 依据 |
|------|----------|--------|--------|------|
| `03_commands.sh` | 03. White box vs. black box | t≈282–1194s | 中-高 | OCR txt + 画面 |
| `03_output.md` | 同上 | t≈282–1194s | 中-高 | OCR txt + 画面（t=282/318/642/684/858/1176/1182 等） |
| `04_commands.sh` | 04. Testing challenges | t≈180–726s | 中-高 | 画面 tab 栏（t=180/318/630） |
| `04_output.md` | 同上 | t≈180–726s | 高 | 画面（t=180/318/372/630） |
| `05_learning_101.py` … `05_learning_110.py` | 05. Bringing it all together | t≈180–618s | 高（可见行）；低（未入镜行） | 原始帧逐字符 |
| `05_browser_bot_structure.md` | 05. Bringing it all together | t≈180–840s | 高（目录/菜单）；中（载荷文本） | 画面（t=180/618/624/804/840） |

## 各视频覆盖与「无代码」判定
- **01. Browser automation frameworks** —— 无代码内容：全片为框架介绍（Selenium / Puppeteer / Playwright / 隐身能力对比），没有任何终端命令或源码画面。
- **02. Persistent authentication** —— 无代码内容：全片为理论（cookie / Web Storage / JWT / 会话续期概念），无终端命令或源码画面。
- 03. White box vs. black box —— 有代码：10 个 `N_name.py` 脚本的运行演示（Gemini API 直连、本地 API 401、Playwright 登录、auth_state.json、CSRF 绕过、schema 拦截、refresh）。源码正文未展示，仅还原命令与输出。
- 04. Testing challenges —— 有代码：限流/重试/人类模拟脚本运行演示（`2_rate_limit.py` 等）。源码正文未展示。
- 05. Bringing it all together —— 有代码：**视频中唯一完整展示源码**的部分（VS Code 中 `learning/101.py`–`110.py`，另含 `browser-bot` 工程结构与 `main.py` 交互运行）。逐字符还原为 `05_learning_*.py`。

## 待核实清单
1. `05_browser_bot_structure.md`: 虚拟环境目录名画面为 `browsers-venv`，与任务背景所述 `browser-auto-venv` 不一致。
2. `03_commands.sh`: `1_api_mini.py`（t≈366s）疑为 `1_api_gemini.py` 的误读或另一脚本。
3. `03_commands.sh`: `9_payload_schema.py` 的文件名/编号来自 OCR digest，未获画面直接确认。
4. `03_output.md`: Gemini `thought-signature` 长串为 OCR 转写，字符可能有误。
5. `03_output.md`: `4_get_auth.py` 输出中 `Authentication state recorded` 行的前缀符号（+/×）在帧中不稳定。
6. `04_commands.sh`: 第 1 个脚本（Naive burst，无延迟连发 POST）文件名未入镜，tab 栏仅见 `1_...`。
7. `04_output.md`: 请求体 `"role": "user"`、`"content": "hello"`、`"content": "[burst]"` 为 OCR 推断性转写。
8. `05_learning_101.py`: 第 1-13 行（imports 等）未入镜。
9. `05_learning_102.py`: 第 117 行及以后（疑似 `asyncio.run(run_scraper(URLS))`）未入镜；另 docstring 原文写作 "a sync concurrency"（照录）。
10. `05_learning_103.py`: 第 76-84 行、第 97-100 行被遮挡/跳过，文件末尾未入镜。
11. `05_learning_104.py`: 第 33 行起未入镜。
12. `05_learning_105.py`: 第 54-62 行、第 72-73 行、第 106 行起未入镜。
13. `05_learning_106.py`: 第 33 行起未入镜；docstring 第 8 行 `105的` 疑为 `105's`。
14. `05_learning_107.py`: 第 33 行起未入镜。
15. `05_learning_108.py`: 第 33 行起未入镜；示例 chromium 命令行行尾被截断。
16. `05_learning_109.py`: 第 33 行起（main/asyncio.run）未入镜。
17. `05_learning_110.py`: 第 33 行起未入镜；docker/chromium 注释命令行尾被截断。
18. `05_browser_bot_structure.md`: `posts-single.json` 三条载荷仅见 `[Max 600 character response please.] ...` 前缀，全文未显示。
19. `05_browser_bot_structure.md`: `sites/localhost:3000/chat/{config.yaml,html,logs}` 的目录层级据单帧推定，个别文件名可能有误。
