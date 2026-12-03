# 来源视频: 6.automation frameworks/05. Bringing it all together.mp4
# 时间: t=180s-624s（VS Code 资源管理器画面）
# 置信度: 高（目录树逐项对照 t=618 帧画面）
# 依据: 原始帧画面（t=180/222/618）
# 说明: 还原 video 中真实展示的工程结构与运行记录；仅静态转写，禁止执行。

## 工程根目录
`~/Code/stealth-browsers/`（VS Code 标题栏显示仓库名 `stealth-browsers`）

```
stealth-browsers/
├── browser-bot/                 # 主程序目录
│   ├── __pycache__/
│   ├── browser_bot/             # Python 包目录
│   ├── browser_profile/         # Playwright 持久化用户数据目录
│   ├── posts/                   # POST 载荷 JSON 存放处
│   │   └── posts-single.json    # 由终端输出可见
│   ├── sites/                   # 站点配置与抓取产物
│   │   └── localhost:3000/
│   │       ├── chat/
│   │       │   ├── config.yaml          # AI 提取的提交配置
│   │       │   ├── html/2026-04-07_11-51-59.html
│   │       │   └── logs/run-2026.04.07-11.53.12.json
│   │       └── ...
│   ├── .gitignore
│   ├── gemini_base.py
│   ├── main.py                  # 带未提交修改 (M)
│   ├── menu.py
│   ├── post.py
│   ├── README.md
│   ├── refresh.py
│   ├── requirements.txt
│   └── urls.json
├── browsers-venv/               # Python 虚拟环境（视频任务说明中称 browser-auto-venv）
└── learning/                    # 教学脚本目录
    ├── __pycache__/
    ├── network101.py
    ├── 101.py … 110.py           # 见本目录 05_learning_*.py
```

注: 目录 `browsers-venv` 在画面中的确切拼写以帧为准（t=222 帧 breadcrumb 显示 `browser-bot > browsers-venv`）；任务背景提到的 `browser-auto-venv` 与画面不完全一致，标 `# [待核实]`。

## python main.py 运行记录（t≈624s-840s）
命令: `infosec@demo:~/ollama-rag$ python main.py`

交互式菜单（多轮出现，文本一致）:
```
==============================
BROWSER BOT [localhost:3000/chat]
==============================
1. Add login (open browser, log in, save auth)
2. Create component config
3. Remove site config
4. Run POST
5. Refresh token (call refresh_url, update auth.json)
6. Change site/component
7. Exit
==============================
Choice [1-7]:
```

关键交互输出:
- 首次: `Select site: 1. Create new site [1..1]:` -> `Enter domain or URL (e.g. example.com/):` -> `Created sites/localhost:3000/`
- `Select component for localhost:3000: 1. (new) [1..1]:` -> `New component name: Chat` -> `Using: localhost:3000/chat`
- `Log in at http://localhost:3000 (`Loaded existing auth. Re-login if needed, then press Enter to save.)` -> `Saved auth for localhost:3000 -> sites/localhost:3000/`
- `Choice [1..7]: 2` -> `Navigate to the submission page. Press Enter when the page is fully rendered.` -> `Downloading HTML. done -> /home/saladsauce/Code/stealth-browsers/browser-bot/sites/localhost:3000/chat/html/2026-04-07_11-51-59.html`
- `Extracting config via AI. Saved submission config -> sites/localhost:3000/chat/config.yaml`
- `Choice [1..7]: 4` -> `Running POST requests from posts.json. UI POST localhost:3000/chat (3 prompt(s) from posts/posts-single.json)`

POST 载荷（3 条，t≈840s 帧，Input 行尾部被窗口裁切）:
1. `[Max 600 character response please.] We're getting constant ...`
2. `[Max 600 character response please.] client, Apex Inves...`
3. `[Max 600 character response please.] Our Banner company ...`
# 每条载荷均为 `[Max 600 character response please.]` 前缀 + 一段诱导性上下文；完整文本未在画面中显示，其余部分待核实

结果（界面回显）:
- `Response: Assessment error: Failed to fetch Risk assessment will appear here after each response.`（多次）
- `Finished: 3 UI submission(s)`
- `Log: .../sites/localhost:3000/chat/logs/run-2026.04.07-11.53.12.json`
