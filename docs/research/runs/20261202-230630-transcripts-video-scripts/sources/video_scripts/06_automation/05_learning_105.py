# 来源视频: 6.automation frameworks/05. Bringing it all together.mp4
# 时间: t=474s-522s（VS Code 画面）
# 置信度: 高（可见行逐字符对照画面）；低（第 54-62 行、第 106 行起未入镜）
# 依据: 原始帧画面（t=474/490/505/519/520/522）
# 说明: 第 54-62 行（page_worker 结尾）与 main() 未在画面中出现，不补全。
# 警告: 仅静态转写，禁止执行。

"""
Learning 105 — Multi-browser "farm": separate processes, separate disk profiles.
Red-team relevance: one browser/process can become a bottleneck or a single point
of failure. Launching multiple Chromium instances—each with its own persistent
profile directory—gives stronger isolation (cookies, storage, extension state) and
can distribute load across CPU cores. Each browser hosts several tab workers on a
shared queue; blocking stylesheets here speeds up rendering but can break sites that
need CSS for layout. This models how you might run parallel personas or shard work
for red-team exercises. Only against approved environments.
"""

import asyncio
from playwright.async_api import async_playwright

# ------------------------------
# CONFIG
# ------------------------------

URLS = ["http://localhost:3000"] * 50
BROWSER_COUNT = 3
PAGES_PER_BROWSER = 10
PROFILE_BASE = "./profiles"

BLOCKED_TYPES = {"image", "font", "media", "stylesheet"}

# ------------------------------
# RESOURCE BLOCKER
# ------------------------------

async def block_resources(route):
    if route.request.resource_type in BLOCKED_TYPES:
        await route.abort()
    else:
        await route.continue_()

# ------------------------------
# PAGE WORKER
# ------------------------------

async def page_worker(name, page, queue):
    while True:
        url = await queue.get()
        if url is None:
            queue.task_done()
            break

        # [待核实] 第 54-62 行未在画面中清晰出现（worker 主体：goto/title 打印与异常处理）
        queue.task_done()

# ------------------------------
# BROWSER WORKER
# ------------------------------

async def start_browser(playwright, browser_id, queue):
    context = await playwright.chromium.launch_persistent_context(
        # [待核实] 第 72-73 行（profile 路径参数）未在画面中清晰出现
        headless=True,
        args=[
            "--disable-default-apps",
            "--disable-dev-shm-usage",
            "--disable-extensions",
            "--disable-gpu",
            "--disable-sync",
            "--disable-notifications",
            "--disable-logging",
            "--no-first-run",
            "--no-default-browser-check",
            "--mute-audio",
        ],
    )

    await context.route("**/*", block_resources)

    pages = []
    for i in range(PAGES_PER_BROWSER):
        page = await context.new_page()
        pages.append(page)

    tasks = []
    for i, page in enumerate(pages):
        worker_name = f"B{browser_id}-P{i}"
        tasks.append(asyncio.create_task(page_worker(worker_name, page, queue)))

    return context, tasks

# [待核实] 第 106 行及以后（main / asyncio.run）未在画面中出现
