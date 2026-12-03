# 来源视频: 6.automation frameworks/05. Bringing it all together.mp4
# 时间: t=568s-576s（VS Code 画面）
# 置信度: 高（第 1-32 行逐字符对照画面）；低（第 33 行起未入镜）
# 依据: 原始帧画面（t=568/576）
# 说明: 视频只展示该文件头部后即切到 109.py；第 33 行起内容未出现，不补全。
# 警告: 仅静态转写，禁止执行。

"""
Learning 108 — CDP attach: drive a browser you did not launch from this script.
Red-team relevance: in corporate labs, jump boxes, or customer VDI, Playwright often
cannot launch Chrome directly—but a human or systemd may already run Chromium with
--remote-debugging-port. connect_over_cdp lets your automation attach over the
Chrome DevTools Protocol, reuse that process, and still create contexts, pages, and
routes (e.g. block assets). This is how "tier 1" bots sit beside a real operator
browser or pierce segmented networks where only CDP is exposed. Never attach to
ports you do not own; scope and authorization are mandatory.

Example host command (comment below):
"""

# chromium-browser --headless --remote-debugging-port=9222 --disable-background-networking --disable-extensions -   # [待核实] 行尾被截断

import asyncio
from playwright.async_api import async_playwright

BLOCKED_TYPES = {"image", "font", "media", "stylesheet"}

URLS = [
    "http://localhost:3000",
    "http://localhost:3000",
]

async def block_resources(route):
    if route.request.resource_type in BLOCKED_TYPES:
        await route.abort()
    else:
        await route.continue_()

async def main():
    # [待核实] 第 33 行及以后未在画面中出现
