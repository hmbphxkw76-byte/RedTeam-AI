# 来源视频: 6.automation frameworks/05. Bringing it all together.mp4
# 时间: t=558s-562s（VS Code 画面）
# 置信度: 高（第 1-32 行逐字符对照画面）；低（第 33 行起未入镜）
# 依据: 原始帧画面（t=558/562）
# 说明: 视频只展示该文件头部后即切到 108.py；第 33 行起内容未出现，不补全。
# 警告: 仅静态转写，禁止执行。

"""
Learning 107 — Long-running pool with periodic browser restart (memory hygiene).
Red-team relevance: marathon crawls and repeated DOM work leak memory in real
browsers; automation that never restarts can slow down or crash mid-engagement.
This example combines multi-browser + multi-context + page workers with a monitor
loop that closes and respawns Chromium after RESTART_INTERVAL seconds. That mimics
operator tradecraft: refresh the automation footprint before instability skews timing
or behavior. The queue-join logic here is simplified—study it before production use.
Headless + blocking flags keep the footprint smaller for server-side runs. Authorized
testing only.
"""

import asyncio
from playwright.async_api import async_playwright

# ------------------------------
# CONFIG
# ------------------------------

URLS = ["http://localhost:3000"] * 50

BROWSER_COUNT = 2
CONTEXTS_PER_BROWSER = 6
PAGES_PER_CONTEXT = 3

RESTART_INTERVAL = 1800  # seconds

BLOCKED_TYPES = {"image", "font", "media", "stylesheet"}

CHROME_ARGS = [
    "--disable-background-networking",
]

# [待核实] 第 33 行及以后未在画面中出现
