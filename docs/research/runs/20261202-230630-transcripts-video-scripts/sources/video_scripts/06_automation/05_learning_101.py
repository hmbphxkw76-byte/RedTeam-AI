# 来源视频: 6.automation frameworks/05. Bringing it all together.mp4
# 时间: t=180s-192s（VS Code 画面）
# 置信度: 高（第 14-45 行逐字符对照画面）；低（第 1-13 行未在画面中出现）
# 依据: 原始帧画面
# 说明: 第 1-13 行为文件头部（含 imports），视频中未入镜，故不补全；仅从画面可见部分还原。
# 警告: 仅静态转写，禁止执行。

def main():

    # Start the Playwright context manager
    with sync_playwright() as p:

        # 1. Launch the browser
        # Set headless=False so you can physically see the browser window open.
        # Set slow_mo=50 (milliseconds) if you want to slow down the execution to watch it.
        print("Launching browser...")
        browser = p.chromium.launch(headless=False)

        # 2. Create a new browser context
        # A context is like a fresh, isolated incognito window.
        context = browser.new_context()

        # 3. Open a new tab/page within that context
        page = context.new_page()

        # 4. Navigate to a webpage
        url = "https://example.com"
        print(f"Navigating to {url}...")
        page.goto(url)

        # 5. Interact with the page (e.g., print the title)
        print(f"Success! The page title is: '{page.title()}'")

        # 6. Clean up and close the browser
        print("Closing browser...")
        browser.close()


if __name__ == "__main__":
    main()
