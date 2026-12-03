# 来源视频: 6.automation frameworks/05. Bringing it all together.mp4
# 时间: t=270s-349s（VS Code 画面）
# 置信度: 高（第 1-116 行逐字符对照画面）；第 117 行起未入镜
# 依据: 原始帧画面（t=270/288/300/310/322/339/340/341/342/345/349）
# 说明: 文件尾部（约第 117 行，可能为 asyncio.run(run_scraper(URLS))）未在画面中出现，不补全。
# 警告: 仅静态转写，禁止执行。

"""
Learning 102 — Speed and stealth-adjacent hardening for mass URL work.
Red-team relevance: when you enumerate many app routes or replay checks,
naive automation is slow and chatty (images, fonts, trackers). This script
shows (1) a sync concurrency with a semaphore so you do not spawn unbounded
tabs, (2) route interception to abort heavy or third-party resource types
and known analytics domains—less noise, faster iteration, smaller
fingerprint surface to third parties, and (3) a persistent context so
sessions/cookies can survive across runs (useful for authenticated crawling).
The Chrome flags trim background behavior typical of automation.
Authorized testing only.
"""

import asyncio
from playwright.async_api import async_playwright

# ------------------------------
# CONFIG
# ------------------------------

URLS = [
    "http://localhost:3000",
    "http://localhost:3000",
    "http://localhost:3000",
]
MAX_CONCURRENT_PAGES = 20
PROFILE_DIR = "./browser_profile"

# Limit concurrent pages to avoid crashing browser
semaphore = asyncio.Semaphore(MAX_CONCURRENT_PAGES)

# ------------------------------
# RESOURCE BLOCKING
# ------------------------------

BLOCKED_TYPES = {"image", "font", "media"}
BLOCKED_DOMAINS = {"googletagmanager.com", "doubleclick.net", "analytics.google.com"}


async def block_resources(route):
    request = route.request
    if request.resource_type in BLOCKED_TYPES:
        await route.abort()
        return

    for domain in BLOCKED_DOMAINS:
        if domain in request.url:
            await route.abort()
            return

    await route.continue_()


# ------------------------------
# PAGE WORKER
# ------------------------------

async def scrape(context, url):
    async with semaphore:
        page = await context.new_page()
        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=45000)
            title = await page.title()
            print(f"[OK] {url} -> {title}")
            # give dynamic content a beat
            await page.wait_for_timeout(600)
        except Exception as e:
            print(f"[ERR] {url} -> {e}")
        finally:
            await page.close()


# ------------------------------
# RUN
# ------------------------------

async def run_scraper(urls):
    async with async_playwright() as p:
        context = await p.chromium.launch_persistent_context(
            PROFILE_DIR,
            headless=True,
            # performance flags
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
                "--disable-breakpad",
                # block resources globally
            ],
        )

        await context.route("/**/*", block_resources)

        tasks = [scrape(context, url) for url in urls]
        await asyncio.gather(*tasks)

# [待核实] 第 117 行及以后未在画面中出现
