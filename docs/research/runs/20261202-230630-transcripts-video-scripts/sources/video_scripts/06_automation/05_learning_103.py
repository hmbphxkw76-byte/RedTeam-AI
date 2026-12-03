# 来源视频: 6.automation frameworks/05. Bringing it all together.mp4
# 时间: t=360s-424s（VS Code 画面）
# 置信度: 高（可见行逐字符对照画面）；低（第 76-84、97-100 行未清晰入镜）
# 依据: 原始帧画面（t=380/398/405/406/407/410/416/421）
# 说明: 第 76-84 行与 97-100 行在画面中被遮挡/跳过，不补全，仅标注。
# 警告: 仅静态转写，禁止执行。

"""
Learning 103 — Tiered fetch: fast HTTP vs full browser (defense-aware probing).
Red-team relevance: many endpoints return enough in raw HTML for recon; others
need JavaScript. This pattern tries the cheap path first (aiohttp) and can fall
back to Playwright when the response is suspiciously small—saving time on large
target lists. The browser side still uses persistent profile, aggressive launch
flags, and route blocking. Separating HTTP vs browser concurrency with two
semaphores avoids starving either pipeline. Instrumentation (timings) mirrors
how you would compare WAF/CDN vs origin behavior. Use only where you have
permission to scan.
"""

import asyncio
import time
import aiohttp
from playwright.async_api import async_playwright

# ------------------------------
# CONFIG
# ------------------------------

URLS = [
    "http://localhost:3000",
    "http://localhost:3000",
]
HTTP_CONCURRENCY = 50
BROWSER_CONCURRENCY = 10
PROFILE_DIR = "./browser_profile"

http_sem = asyncio.Semaphore(HTTP_CONCURRENCY)
browser_sem = asyncio.Semaphore(BROWSER_CONCURRENCY)

BLOCKED_TYPES = {"image", "font", "media"}

# ------------------------------
# PLAYWRIGHT RESOURCE BLOCKER
# ------------------------------

async def block_resources(route):
    if route.request.resource_type in BLOCKED_TYPES:
        await route.abort()
    else:
        await route.continue_()

# ------------------------------
# FAST HTTP SCRAPER
# ------------------------------

http_times = []
browser_times = []


async def fetch_http(session, url):
    async with http_sem:
        try:
            start = time.perf_counter()
            async with session.get(url, timeout=10) as resp:
                text = await resp.text()
            elapsed = time.perf_counter() - start

            # simple heuristic: if page is too small
            # it might need JS rendering
            if len(text) < 500:
                return None

            http_times.append(elapsed)
            print("HTTP:", url, "size:", len(text), "time:", f"{elapsed:.2f}s")
            print("Headers:", dict(resp.headers))
            print("HTML preview:", text[:500] + "..." if len(text) > 500 else text)
            return text
        except Exception:
            return None

# [待核实] 第 76-84 行未在画面中清晰出现（fetch_browser 前段，约含 browser_sem/session.get 判断）

async def fetch_browser(context, url):
    async with browser_sem:
        page = await context.new_page()
        try:
            start = time.perf_counter()
            await page.goto(url, wait_until="domcontentloaded", timeout=45000)
            title = await page.title()
            elapsed = time.perf_counter() - start
            browser_times.append(elapsed)
            print("BROWSER:", url, "title:", title, "time:", f"{elapsed:.2f}s")

            await page.wait_for_timeout(500)

            # [待核实] 第 97-100 行未在画面中清晰出现（print 之后的返回语句）
        except Exception:
            pass
        finally:
            await page.close()


async def scrape_url(session, browser_context, url):
    html = await fetch_http(session, url)
    if html is None:
        await fetch_browser(browser_context, url)


async def main():
    async with async_playwright() as p:
        browser_context = await p.chromium.launch_persistent_context(
            PROFILE_DIR,
            headless=True,
            args=[
                "--disable-background-networking",
                "--disable-background-timer-throttling",
                "--disable-backgrounding-occluded-windows",
                "--disable-component-update",
                "--disable-default-apps",
                "--disable-dev-shm-usage",
                "--disable-extensions",
                "--disable-features=Translate",
                "--disable-ipc-flooding-protection",
                "--disable-popup-blocking",
                "--disable-renderer-backgrounding",
                "--disable-sync",
                "--no-first-run",
                "--no-default-browser-check",
                "--mute-audio",
                "--disable-gpu",
                "--disable-software-rasterizer",
                "--disable-logging",
                "--disable-notifications",
                "--disable-infobars",
                "--disable-session-crashed-bubble",
                "--disable-features=InterestFeedContentSuggestions",
                "--disable-client-side-phishing-detection",
                "--disable-hang-monitor",
            ],
        )

        await browser_context.route("**/*", block_resources)

        async with aiohttp.ClientSession() as session:
            tasks = [
                scrape_url(session, browser_context, url)
                for url in URLS
            ]

            results = await asyncio.gather(*tasks)

        print("Finished:", len(results))

        if http_times:
            print("HTTP metrics: total", f"{sum(http_times):.2f}s", "avg",
                  f"{sum(http_times)/len(http_times):.2f}s")
        if browser_times:
            print("Browser metrics: total", f"{sum(browser_times):.2f}s", "avg",
                  f"{sum(browser_times)/len(browser_times):.2f}s")

# [待核实] 文件末尾（asyncio.run(main())）未在画面中出现
