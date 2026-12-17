#!/usr/bin/env python3
"""Jonli savrix.uz skrinshotlari (2026-12-08 audit yakuni)."""
import os
from playwright.sync_api import sync_playwright

OUT = "/workspace/downloads"
os.makedirs(OUT, exist_ok=True)
os.environ["LD_LIBRARY_PATH"] = "/workspace/.chromelibs/usr/lib/x86_64-linux-gnu:/workspace/.chromelibs/lib/x86_64-linux-gnu"
os.environ["FONTCONFIG_FILE"] = "/workspace/.chromelibs/fonts.conf"
os.environ["PLAYWRIGHT_BROWSERS_PATH"] = "/workspace/.pw-browsers"
os.environ["HOME"] = "/workspace"

errors = []
with sync_playwright() as pw:
    b = pw.chromium.launch(args=["--no-sandbox"])

    # 1) bosh sahifa — «Biz haqimizda»
    p = b.new_page(viewport={"width": 1440, "height": 980}, locale="uz-UZ")
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.goto("https://savrix.uz/", wait_until="load")
    p.wait_for_timeout(1500)
    p.locator("#land-about").scroll_into_view_if_needed()
    p.wait_for_timeout(700)
    p.screenshot(path=OUT + "/savrix-live-about.png")
    print("about ok:", p.locator("#land-about").count())

    # 2) oferta
    t = b.new_page(viewport={"width": 1280, "height": 900}, locale="uz-UZ")
    t.goto("https://savrix.uz/terms/", wait_until="load")
    t.wait_for_timeout(900)
    t.screenshot(path=OUT + "/savrix-live-terms.png")
    print("terms −7%:", "−7%" in t.inner_text("body"))

    # 3) 404
    n = b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2, locale="uz-UZ")
    resp = n.goto("https://savrix.uz/404-test", wait_until="load")
    n.wait_for_timeout(700)
    n.screenshot(path=OUT + "/savrix-live-404.png")
    print("404 status:", resp.status if resp else None)

    # 4) jonli saytda demo kabinet — Chat (390px)
    c = b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2, locale="uz-UZ",
                   user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")
    c.goto("https://savrix.uz/", wait_until="load")
    c.wait_for_timeout(1500)
    if c.locator('[data-act="auth_demo"]').count():
        c.click('[data-act="auth_demo"]')
        c.wait_for_timeout(2200)
    c.evaluate("() => { ui.page = 'inbox'; render(); }")
    c.wait_for_timeout(900)
    c.screenshot(path=OUT + "/savrix-live-chat-390.png")
    geo = c.evaluate("""() => {
      const r = (s) => { const el = document.querySelector(s); if (!el) return null; const b = el.getBoundingClientRect(); return {top: Math.round(b.top), bottom: Math.round(b.bottom)}; };
      return {composer: r('.composer'), send: r('.composer .send'), mpill: r('.mpill')};
    }""")
    print("chat geo:", geo)

    # 5) 1440 kabinet — Chat ro'yxati
    d = b.new_page(viewport={"width": 1440, "height": 980}, locale="uz-UZ")
    d.goto("https://savrix.uz/", wait_until="load")
    d.wait_for_timeout(1500)
    if d.locator('[data-act="auth_demo"]').count():
        d.click('[data-act="auth_demo"]')
        d.wait_for_timeout(2200)
    d.evaluate("() => { ui.page = 'inbox'; render(); }")
    d.wait_for_timeout(900)
    d.screenshot(path=OUT + "/savrix-live-chat-1440.png")

    b.close()

print("errors:", errors[:3])
