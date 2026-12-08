#!/usr/bin/env python3
"""Jonli savrix.uz/market — bot statistikasi va foydalanuvchilar ro'yxati.

1) Qidiruvga 68610716 → «Bot statistikasi» oynasi;
2) «Botdan foydalanuvchilar» kartochkasi → ro'yxat (ism, @username, ID, vaqt);
3) «Hozir Mini App'da» kartochkasi → onlayn filtr;
4) orqaga → statistika; konsol xatolari va skrinshotlar.
"""
import json
import os
import pathlib
import sys

os.environ["LD_LIBRARY_PATH"] = "/workspace/.chromelibs/usr/lib/x86_64-linux-gnu:/workspace/.chromelibs/lib/x86_64-linux-gnu"
os.environ["FONTCONFIG_FILE"] = "/workspace/.chromelibs/fonts.conf"
os.environ["PLAYWRIGHT_BROWSERS_PATH"] = "/workspace/.pw-browsers"
os.environ["HOME"] = "/workspace"

from playwright.sync_api import sync_playwright  # noqa: E402

OUT = pathlib.Path("/workspace/downloads")
problems, errors, api = [], [], []

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
    ctx = browser.new_context(
        viewport={"width": 390, "height": 844}, device_scale_factor=3,
        is_mobile=True, has_touch=True, locale="uz-UZ",
    )
    page = ctx.new_page()
    page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
    page.on("console", lambda m: errors.append(m.type + ": " + m.text) if m.type == "error" else None)
    page.on("request", lambda r: api.append(r.method + " " + r.url) if "bot-stats" in r.url else None)

    page.goto("https://savrix.uz/market/", wait_until="load", timeout=120000)
    page.wait_for_timeout(3000)
    try:
        page.evaluate("() => { const el=document.getElementById('welcome-splash'); if(el){el.style.display='none';el.setAttribute('aria-hidden','true');} }")
    except Exception:
        pass
    page.click('button.tab[data-tab="search"]')
    page.wait_for_timeout(700)
    page.fill("#q-main", "68610716")
    page.wait_for_timeout(4000)

    if not page.evaluate("() => !!document.querySelector('#sh-botstats.on')"):
        problems.append("statistika oynasi ochilmadi")
    page.screenshot(path=str(OUT / "savrix-market-bot-stats.png"))

    filters = page.evaluate("() => [...document.querySelectorAll('#bst-body [data-act=\\'bst-users\\']')].map(b=>b.getAttribute('data-filter'))")
    print("kartochkalar:", filters)
    if filters != ["all", "today", "online"]:
        problems.append("kartochkalar bosiladigan emas: " + str(filters))

    page.click('#bst-body button[data-filter="all"]')
    page.wait_for_timeout(3500)
    if not page.evaluate("() => !!document.querySelector('#sh-botusers.on')"):
        problems.append("ro'yxat oynasi ochilmadi")
    rows = page.evaluate(
        """() => [...document.querySelectorAll('#bu-body .bu-row')].map(r => ({
             name: (r.querySelector('.bu-n')||{}).textContent,
             user: (r.querySelector('.bu-u')||{}).textContent,
             href: (r.querySelector('.bu-u')||{}).getAttribute ? (r.querySelector('.bu-u')||{}).getAttribute('href') : null,
             meta: (r.querySelector('.bu-m')||{}).textContent
           }))"""
    )
    print("satrlar:", len(rows))
    print(json.dumps(rows[:3], ensure_ascii=False, indent=2))
    if not rows:
        problems.append("ro'yxat bo'sh")
    if not any((r.get("href") or "").startswith("https://t.me/") for r in rows):
        problems.append("t.me havolasi yo'q")
    page.screenshot(path=str(OUT / "savrix-market-bot-users.png"))

    # onlayn filtr
    page.click('#sh-botusers .sh-head [data-act="bu-back"]')
    page.wait_for_timeout(2500)
    if not page.evaluate("() => !!document.querySelector('#sh-botstats.on')"):
        problems.append("orqaga statistika qaytarmadi")
    page.click('#bst-body button[data-filter="online"]')
    page.wait_for_timeout(3000)
    print("onlayn sarlavha:", page.evaluate("() => document.getElementById('bu-title').textContent"))
    page.screenshot(path=str(OUT / "savrix-market-bot-users-online.png"))

    # ID nusxalash (clipboard ruxsati bilan)
    try:
        ctx.grant_permissions(["clipboard-read", "clipboard-write"], origin="https://savrix.uz")
    except Exception:
        pass
    chip = page.query_selector('#bu-body .bu-id')
    if chip:
        chip.click()
        page.wait_for_timeout(900)
        print("nusxalash toast:", page.evaluate("() => { const t=document.getElementById('toast'); return t ? t.textContent : null; }"))

    browser.close()

print("API:", api[:5])
print("XATOLAR:", errors if errors else "yo'q")
print("MUAMMOLAR:", problems if problems else "yo'q")
sys.exit(1 if problems or errors else 0)
