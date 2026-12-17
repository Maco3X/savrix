#!/usr/bin/env python3
"""Jonli savrix.uz — AI sozlamalarida har karta o'z «✎»si bilan (Macho #73073)."""
import os, time
os.environ["LD_LIBRARY_PATH"] = "/workspace/.chromelibs/usr/lib/x86_64-linux-gnu:/workspace/.chromelibs/lib/x86_64-linux-gnu"
os.environ["FONTCONFIG_FILE"] = "/workspace/.chromelibs/fonts.conf"
os.environ["PLAYWRIGHT_BROWSERS_PATH"] = "/workspace/.pw-browsers"
os.environ["HOME"] = "/workspace"
from playwright.sync_api import sync_playwright

OUT = "/workspace/downloads"
errors = []
with sync_playwright() as pw:
    b = pw.chromium.launch(args=["--no-sandbox"])
    p = b.new_page(viewport={"width": 1440, "height": 1000}, locale="uz-UZ")
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.goto("https://savrix.uz/?v=" + str(int(time.time())), wait_until="load")
    p.wait_for_timeout(2000)
    if p.locator('[data-act="auth_demo"]').count():
        p.click('[data-act="auth_demo"]')
        p.wait_for_timeout(2500)
    p.evaluate("() => { ui.page='ai'; ui.aiTab='settings'; ui.aiEditCards={}; render(true); }")
    p.wait_for_timeout(1200)
    info = p.evaluate("""() => ({
      cards: Array.from(document.querySelectorAll('.ai-card-edit')).map(x => x.getAttribute('data-card')),
      globals: document.querySelectorAll('[data-act="ai_edit"]').length,
      locked: document.getElementById('ai-store') ? document.getElementById('ai-store').readOnly : null,
      bars: document.querySelectorAll('.ai-card-bar').length
    })""")
    print("jonli holat:", info, "errors:", errors[:2])
    p.screenshot(path=OUT + "/savrix-ai-edit-live.png")
    p.click('.ai-card-edit[data-card="prompt"]')
    p.wait_for_timeout(800)
    print("tahrirda:", p.evaluate("""() => ({
      bars: document.querySelectorAll('.ai-card-bar').length,
      unlocked: !document.getElementById('ai-prompt').readOnly,
      storeLocked: document.getElementById('ai-store').readOnly })"""))
    p.screenshot(path=OUT + "/savrix-ai-edit-live-2.png")
    b.close()
