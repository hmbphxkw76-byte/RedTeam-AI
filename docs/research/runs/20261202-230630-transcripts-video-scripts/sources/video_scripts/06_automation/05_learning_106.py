# 来源视频: 6.automation frameworks/05. Bringing it all together.mp4
# 时间: t=526s-540s（VS Code 画面）
# 置信度: 高（第 1-32 行逐字符对照画面）；低（第 33 行起未入镜）
# 依据: 原始帧画面（t=526/540）
# 说明: 视频只展示该文件头部后即切到 107.py；第 33 行起内容未出现，不补全。
# 警告: 仅静态转写，禁止执行。

"""
Learning 106 — Single browser, many contexts: isolate sessions without N processes.
Red-team relevance: BrowserContext is cheaper than a new browser and stronger than
tabs alone for isolation—separate cookies, localStorage, and permissions per context.
This "cluster" pattern launches one Chromium, then many contexts each with several
worker pages on a central queue. Ideal for parallel unauthenticated probes or
multi-tenant scenarios where you want isolation without the RAM cost of 105's   # [待核实] 原文此处疑似 "105's"
multi-browser farm. Route-level blocking applies per context. Use ethically and with
scope approval.
"""

import asyncio
from playwright.async_api import async_playwright

# ------------------------------
# CONFIG
# ------------------------------

URLS = ["http://localhost:3000"] * 50

CONTEXT_COUNT = 8
PAGES_PER_CONTEXT = 5

BLOCKED_TYPES = {"image", "font", "media", "stylesheet"}

# ------------------------------
# RESOURCE BLOCKER
# ------------------------------

async def block_resources(route):
    if route.request.resource_type in BLOCKED_TYPES:
        await route.abort()

# [待核实] 第 33 行及以后未在画面中出现
