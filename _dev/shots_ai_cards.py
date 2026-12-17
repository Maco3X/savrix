#!/usr/bin/env python3
"""Yakuniy skrinshotlar: AI → Agent sozlamalari, har kartada o'z «✎»si (Macho #73073)."""
import os
os.environ["LD_LIBRARY_PATH"] = "/workspace/.chromelibs/usr/lib/x86_64-linux-gnu:/workspace/.chromelibs/lib/x86_64-linux-gnu"
os.environ["FONTCONFIG_FILE"] = "/workspace/.chromelibs/fonts.conf"
os.environ["PLAYWRIGHT_BROWSERS_PATH"] = "/workspace/.pw-browsers"
os.environ["HOME"] = "/workspace"
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.abspath(__file__))
URL = "file://" + os.path.join(ROOT, "index.html")
OUT = "/workspace/downloads"

with sync_playwright() as pw:
    b = pw.chromium.launch(args=["--no-sandbox"])
    ctx = b.new_context(viewport={"width": 1440, "height": 1000}, locale="uz-UZ")
    p = ctx.new_page()
    p.goto(URL, wait_until="load")
    p.wait_for_timeout(1200)
    if p.locator('[data-act="auth_demo"]').count():
        p.click('[data-act="auth_demo"]')
        p.wait_for_timeout(2000)
    p.evaluate("() => { ui.page = 'ai'; ui.aiTab = 'settings'; ui.aiEditCards = {}; ui.aiSavedCards = {}; render(true); }")
    p.wait_for_timeout(900)

    # 1) tahrirsiz holat: hech qanday umumiy «O'zgartirish» yo'q, har kartada «✎»
    p.evaluate("() => window.scrollTo(0, 0)")
    p.wait_for_timeout(300)
    p.screenshot(path=OUT + "/savrix-ai-edit-1.png")

    # 2) bitta karta tahrirda — «Saqlash / Bekor qilish» o'sha kartaning ichida
    p.click('.ai-card-edit[data-card="prompt"]')
    p.wait_for_timeout(700)
    p.locator(".ai-prompt-card").scroll_into_view_if_needed()
    p.wait_for_timeout(400)
    p.screenshot(path=OUT + "/savrix-ai-edit-2.png")
    p.click('.ai-prompt-card [data-act="ai_cancel"]')
    p.wait_for_timeout(700)

    # 3) saqlangandan keyingi holat — karta qulflandi, sarlavhasida «✓ Saqlandi»
    p.click('.ai-card-edit[data-card="sales"]')
    p.wait_for_timeout(600)
    p.fill("#ai-sales-prompt",
           "1. Mijoz salomlashsa — do'kon nomi bilan iliq javob ber.\n"
           "2. Har javobda bitta savol: nima kerakligini aniqlashtir.\n"
           "3. Narxni faqat katalogdan ayt; chegirma faqat ruxsat etilgan chegarada.\n"
           "4. O'lcham yoki qoldiq so'ralsa — ombordagi aniq javobni ber.")
    p.wait_for_timeout(200)
    p.click('.ai-sales-card [data-act="ai_save"]')
    p.wait_for_timeout(900)
    p.locator(".ai-sales-card").scroll_into_view_if_needed()
    p.wait_for_timeout(400)
    p.screenshot(path=OUT + "/savrix-ai-edit-3.png")
    print("saved chip:", p.evaluate("() => !!document.querySelector('.ai-sales-card [data-saved-card]')"))
    print("prompt locked:", p.evaluate("() => document.getElementById('ai-sales-prompt').readOnly"))

    # 4) mobil 390 — agent kartasi sarlavhasi
    m = ctx.new_page()
    m.set_viewport_size({"width": 390, "height": 844})
    m.goto(URL, wait_until="load")
    m.wait_for_timeout(1200)
    if m.locator('[data-act="auth_demo"]').count():
        m.click('[data-act="auth_demo"]')
        m.wait_for_timeout(1800)
    m.evaluate("() => { ui.page = 'ai'; ui.aiTab = 'settings'; ui.aiEditCards = {agent: true}; render(true); }")
    m.wait_for_timeout(800)
    m.evaluate("() => { const c = document.querySelector('.dash-split .card'); window.scrollTo(0, c.getBoundingClientRect().top + window.scrollY - 70); }")
    m.wait_for_timeout(500)
    m.screenshot(path=OUT + "/savrix-ai-edit-mobile.png")
    print("mobile header:", m.evaluate("""() => {
      const h = document.querySelector('.dash-split .card .card-h');
      const e = h.querySelector('.ai-card-edit').getBoundingClientRect();
      const c = h.getBoundingClientRect();
      return {editRight: Math.round(c.right - e.right), editH: Math.round(e.height)};
    }"""))
    b.close()
