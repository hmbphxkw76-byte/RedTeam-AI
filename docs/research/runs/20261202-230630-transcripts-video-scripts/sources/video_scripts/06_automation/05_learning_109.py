# 来源视频: 6.automation frameworks/05. Bringing it all together.mp4
# 时间: t=570s（VS Code 画面）
# 置信度: 高（第 1-32 行逐字符对照画面）；低（第 33 行起未入镜）
# 依据: 原始帧画面（t=570）
# 说明: main() 及文件尾部未在画面中出现，不补全。
# 警告: 仅静态转写，禁止执行。

"""
Learning 109 — Parallel ephemeral contexts: fingerprint diversity at scale.

Red-team relevance: some defenses key on stable browser fingerprints or session
stickiness. Spawning many short-lived BrowserContexts—each with its own viewport and
custom User-Agent string—lets you simulate distinct clients against the same target
without maintaining long-lived profiles. This is useful for testing rate limits,
WAF rules, or A/B behavior across "sessions." It is the opposite of persistent-login
crawling: maximum isolation per task, higher churn. Pair with throttling so you do
not overwhelm the target; use only with permission.
"""

import asyncio
from playwright.async_api import async_playwright

CONTEXT_COUNT = 20
URL = "http://localhost:3000"


async def run_context(browser, i):
    context = await browser.new_context(
        viewport={"width": 1280, "height": 720},
        user_agent=f"MyAppTestSession/{i}",
    )

    page = await context.new_page()

    await page.goto(URL, wait_until="domcontentloaded")

    print(f"context {i} title:", await page.title())

    await context.close()

# [待核实] 第 33 行及以后（main / asyncio.run）未在画面中出现
