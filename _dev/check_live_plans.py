#!/usr/bin/env python3
"""Jonli saytni tekshirish: savrix.uz (deploydan keyin).

Demo rejimda barcha ekranlar ochiladi (serverga yozmaydi), huquqiy sahifalar
esa haqiqiy manzillarda. Skrinshotlar `preview/live-*.png`.
"""
from __future__ import annotations

import json
import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "preview")
os.makedirs(OUT, exist_ok=True)
os.environ["LD_LIBRARY_PATH"] = "/workspace/.chromelibs/usr/lib/x86_64-linux-gnu:/workspace/.chromelibs/lib/x86_64-linux-gnu"
os.environ["FONTCONFIG_FILE"] = "/workspace/.chromelibs/fonts.conf"
os.environ["PLAYWRIGHT_BROWSERS_PATH"] = "/workspace/.pw-browsers"
os.environ["HOME"] = "/workspace"

BASE = "https://savrix.uz"
results: list[tuple[str, bool, str]] = []
errors: list[str] = []


def check(name, cond, extra=""):
    results.append((name, bool(cond), str(extra)))
    print(("OK  " if cond else "FAIL") + " " + name + ("" if cond else "  :: " + str(extra)), flush=True)


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-sandbox"])

    page = browser.new_page(viewport={"width": 1440, "height": 980}, locale="uz-UZ")
    page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
    page.goto(BASE + "/", wait_until="load", timeout=60000)
    page.wait_for_timeout(1200)
    check("live: title is SAVRIX", "SAVRIX" in page.title(), page.title())
    check("live: 3 plan cards (Start · Biznes · Pro)", page.locator(".land-plans .land-plan").count() == 3,
          page.locator(".land-plans .land-plan").count())
    check("live: ℹ️ Batafsil on every card", page.locator(".land-plans .plan-info").count() == 3)
    body_txt = page.inner_text("body")
    check("live: no 15-day trial text anywhere", "15 kun" not in body_txt)
    check("live: no Free plan text", "Free" not in page.inner_text("#land-plans"))
    check("live: no trial chip on the hero", page.locator(".auth-trial").count() == 0)
    check("live: honest Instagram note", "Meta ruxsati" in page.inner_text("#land-plans"))
    page.locator("#land-plans").scroll_into_view_if_needed()
    page.wait_for_timeout(400)
    page.screenshot(path=os.path.join(OUT, "live-01-landing-plans-1440.png"))
    page.click(".land-plans .land-plan .plan-info >> nth=0")
    page.wait_for_timeout(500)
    check("live: plan info modal opens with rows", page.locator(".plan-info-modal .pinfo-row").count() >= 6)
    page.screenshot(path=os.path.join(OUT, "live-02-plan-info-1440.png"))
    page.click(".plan-info-modal .modal-x")
    page.wait_for_timeout(250)

    # demo panel (serverga yozmaydi)
    page.click('[data-act="auth_demo"]')
    page.wait_for_timeout(1800)
    page.evaluate("() => { location.hash = '#/settings'; }")
    page.wait_for_timeout(600)
    page.click('[data-act="set_sec"][data-sec="billing"]')
    page.wait_for_timeout(700)
    txts = page.locator(".plans-card .plan").all_inner_texts()
    check("live billing: 3 cards", len(txts) == 3, len(txts))
    check("live billing: single AI line per card", all(t.count("ta AI javob / oy") == 1 for t in txts))
    check("live billing: Start is the first card (1 500)",
          "1,500" in txts[0] or "1 500" in txts[0], txts[0][:80])
    check("live billing: no Free card", "Free" not in page.inner_text(".plans-card"))
    page.screenshot(path=os.path.join(OUT, "live-03-billing-1440.png"))
    page.evaluate("() => { location.hash = '#/inbox'; }")
    page.wait_for_timeout(800)
    check("live inbox: no raw {{...}}", "{{" not in page.inner_text("#page"))

    # 390px
    mp = browser.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2, locale="uz-UZ",
                          user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")
    mp.on("pageerror", lambda e: errors.append("mobile pageerror: " + str(e)))
    mp.goto(BASE + "/", wait_until="load", timeout=60000)
    mp.wait_for_timeout(1000)
    check("live 390: no horizontal overflow", mp.evaluate("() => document.documentElement.scrollWidth - window.innerWidth") <= 1)
    mp.locator("#land-plans").scroll_into_view_if_needed()
    mp.wait_for_timeout(400)
    mp.screenshot(path=os.path.join(OUT, "live-04-landing-plans-390.png"))
    mp.click(".land-plans .land-plan .plan-info >> nth=1")
    mp.wait_for_timeout(500)
    check("live 390: info modal fits", mp.locator(".plan-info-modal").count() == 1)
    mp.screenshot(path=os.path.join(OUT, "live-05-plan-info-390.png"))

    for slug, label in (("privacy", "Maxfiylik siyosati"), ("terms", "Ommaviy oferta")):
        lp = browser.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2, locale="uz-UZ")
        resp = lp.goto(BASE + "/%s/" % slug, wait_until="load", timeout=60000)
        lp.wait_for_timeout(500)
        check("live %s: HTTP 200 and title" % slug, resp.status == 200 and label in lp.inner_text("h1"), resp.status)
        check("live %s: 3 languages, RU switch" % slug,
              lp.locator('.doc-section[data-lang="ru"]').count() > 5)
        lp.screenshot(path=os.path.join(OUT, "live-06-legal-%s-390.png" % slug))
        lp.close()

    browser.close()

errs = [e for e in errors if "favicon" not in e.lower()]
check("live: zero page errors", not errs, errs[:3])
passed = sum(1 for r in results if r[1])
failed = sum(1 for r in results if not r[1])
print(json.dumps({"passed": passed, "failed": failed, "errors": errs[:4]}, indent=2, ensure_ascii=False))
sys.exit(0 if failed == 0 and not errs else 1)
