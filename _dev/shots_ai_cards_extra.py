#!/usr/bin/env python3
import os
os.environ["LD_LIBRARY_PATH"] = "/workspace/.chromelibs/usr/lib/x86_64-linux-gnu:/workspace/.chromelibs/lib/x86_64-linux-gnu"
os.environ["FONTCONFIG_FILE"] = "/workspace/.chromelibs/fonts.conf"
os.environ["PLAYWRIGHT_BROWSERS_PATH"] = "/workspace/.pw-browsers"
os.environ["HOME"] = "/workspace"
from playwright.sync_api import sync_playwright

URL = "file://" + os.path.join(os.path.dirname(os.path.abspath(__file__)), "index.html")
with sync_playwright() as pw:
    b = pw.chromium.launch(args=["--no-sandbox"])
    p = b.new_page(viewport={"width": 1440, "height": 1100}, locale="uz-UZ")
    p.goto(URL, wait_until="load")
    p.wait_for_timeout(1200)
    if p.locator('[data-act="auth_demo"]').count():
        p.click('[data-act="auth_demo"]')
        p.wait_for_timeout(1800)
    p.evaluate("() => { ui.page='ai'; ui.aiTab='settings'; ui.aiEditCards={agent:true, limits:true}; render(true); }")
    p.wait_for_timeout(900)
    p.evaluate("() => { const c = document.querySelector('.dash-split'); window.scrollTo(0, c.getBoundingClientRect().top + window.scrollY - 60); }")
    p.wait_for_timeout(400)
    p.screenshot(path="/workspace/downloads/savrix-ai-edit-agent-limits.png")
    p.evaluate("() => { const c = document.querySelector('.limit-card'); window.scrollTo(0, c.getBoundingClientRect().top + window.scrollY - 60); }")
    p.wait_for_timeout(400)
    p.screenshot(path="/workspace/downloads/savrix-ai-edit-limits.png")
    b.close()
