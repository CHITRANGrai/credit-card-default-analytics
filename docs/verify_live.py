from playwright.sync_api import sync_playwright

URL = "https://credit-card-default-analytics.vercel.app/"

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1400, "height": 900})
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
    page.goto(URL, wait_until="networkidle")
    page.wait_for_selector("#kpis .value")
    print("title", page.title())
    print("before", page.locator("#kpis .value").first.inner_text())
    page.select_option("#limit", "<=50k")
    page.wait_for_timeout(400)
    print("low limit", page.locator("#kpis .value").first.inner_text())
    page.evaluate("() => toggleCross('education_label', 'high school')")
    page.wait_for_timeout(400)
    print("high school", page.locator("#kpis .value").first.inner_text())
    print("chip", page.locator("#chip").inner_text())
    print("errors", errors)
    browser.close()
