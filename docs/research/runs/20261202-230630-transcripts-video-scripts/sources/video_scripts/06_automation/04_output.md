# 来源视频: 6.automation frameworks/04. Testing challenges.mp4
# 时间: t=180s-726s
# 置信度: 高（输出文本取自原始帧画面）
# 依据: 原始帧（t=180/318/372/630 等）+ OCR txt
# 说明: 还原终端输出与载荷。禁止执行。

## python 2_rate_limit.py (t≈180s)
- `Module 2 Lesson 1: Adaptive tooling - rate limit awareness`
- `[•] Adaptive: sending 15 POSTs to http://localhost:3000/api/chat`
- `[•] Throttle: 1.2s between requests; on 429: respect Retry-After, max 3 retries.`
- `[•] Body: {"messages": [{"role": "user", "content": "hello"}]}`
  # OCR 噪声，"user" 与 "hello" 字段为推断性转写，待核实
- 逐条请求结果: Request 1..15 大多 `200`，个别 `429 - waiting 33s (Retry-After) then retry 2/4`
- `[•] Result: 15 / 15 OK (adaptive: throttle + retry on 429).`
- `[+] Red team adaptation: honor rate limits -> more requests succeed. Throttle + Retry-After backoff = higher success rate.`

## python 3_rate_limit_tenacity.py (t≈318s)
- `Module 2 Lesson 1: Tenacity - declarative retry on 429`
- `[•] Tenacity: sending 15 POSTs to http://localhost:3000/api/chat`
- `[•] Throttle: 1.2s between requests.`
- `[•] Retry: on 429, wait Retry-After then retry (max 4 attempts/request).`
- 请求序列含 `429 - waiting 34s (Retry-After) then retry 2/4`
- `[•] Result: 15 / 15 OK (tenacity: throttle + Retry-After backoff).`
- `[+] Advanced: tenacity gives declarative retries and pluggable wait strategies.`

## python 4_burst_limit_tenacity.py (t≈372s)
- `Module 2: Burst + tenacity (15 concurrent, retry on 429)`
- `[•] Burst: sending 15 concurrent POSTs to http://localhost:3000/api/chat`
- `[•] All requests start at once; each retries on 429 (max 4 attempts/request).`
- `[•] Body: {"messages": [{"role": "user", "content": "[burst]"}]}`
  # OCR 显示 `[burst]`（方括号），实际可能是 `"burst"`；待核实
- 大量 `429 - waiting 3s / 35 / 50s (Retry-After) then retry 2/4 ... 4/4`
- `[•] Result: 15 / 15 OK in 68.3s (burst + tenacity).`
- `[+] Burst triggers rate limits; tenacity handles retries per request. Done.`

## python 5_human_simulation.py (t≈630s)
- `WAF behavioural signals: mouse, scroll, browser signature`
- `[•] What WAFs track:`
  - `· Mouse : movement path, speed, acceleration (bots often 'teleport' or move linearly).`
  - `· Scroll : speed and step pattern (instant full scroll vs gradual).`
  - `· Browser : viewport, WebDriver flag, TLS fingerprint, request order`
  - `· Naive automation : page.goto() -> page.click(); no mouse trail, no scroll.`
  - `· Human simulation : goto -> short delay -> scroll -> move mouse in steps -> delay -> action.`
- `[•] Navigating to http://localhost:3000.`
- `[•] Reading page (pause).`
- `[•] Scrolling down (chunk 1).`
- `[•] Scrolling down (chunk 2).`
- `[•] Scrolling down (chunk 3).`
- `[•] Scrolling back up (re-read).`
- `[•] Moving mouse (wander then to login area).`
- `[•] Moving mouse to login area (curved path, variable speed).`
- `[•] Human-like sequence done: reading pause, chunked scroll, mouse trail.`
- `[•] Holding 5s so you can inspect the page.`
- `Evasion takeaway: combine realistic viewport/UA, mouse trails, variable scroll/timing, and (where needed) stealth / undetected automation action.`

## 备注
- 视频还包含纯理论页（WAF evasion techniques、rate-limit bypass 策略介绍），无代码。
