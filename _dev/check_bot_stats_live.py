#!/usr/bin/env python3
"""Jonli https://savrix.uz/market/ — «Bot statistikasi» oynasi (68610716).

Telefon (390×844, 3x) ko'rinishida: Qidiruvga kod yoziladi, oyna ochiladi,
katta ko'rsatkichlar skrinshotga olinadi, konsol xatolari yig'iladi.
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
OUT.mkdir(exist_ok=True)
problems = []
errors = []
warnings = []
api = []


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
    ctx = browser.new_context(
        viewport={"width": 390, "height": 844},
        device_scale_factor=3,
        is_mobile=True,
        has_touch=True,
        locale="uz-UZ",
    )
    page = ctx.new_page()
    page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
    page.on("console", lambda m: errors.append(m.type + ": " + m.text) if m.type == "error"
            else (warnings.append(m.type + ": " + m.text) if m.type == "warning" else None))
    page.on("request", lambda r: api.append(r.method + " " + r.url) if "savrix-api" in r.url else None)
    page.on("response", lambda r: api.append(f"  -> {r.status} {r.url}") if "bot-stats" in r.url or "/market/ping" in r.url else None)

    page.goto("https://savrix.uz/market/", wait_until="load", timeout=120000)
    page.wait_for_timeout(3000)
    try:
        page.evaluate("() => { const el = document.getElementById('welcome-splash'); if (el){ el.style.display='none'; el.setAttribute('aria-hidden','true'); } }")
    except Exception:
        pass
    page.wait_for_timeout(2000)
    page.screenshot(path=str(OUT / "savrix-market-live-home.png"))

    page.click('button.tab[data-tab="search"]')
    page.wait_for_timeout(700)
    page.fill("#q-main", "68610716")
    page.wait_for_timeout(4000)

    if not page.evaluate("() => !!document.querySelector('#sh-botstats.on')"):
        problems.append("jonli saytda oyna ochilmadi")

    data = page.evaluate(
        """() => {
          const g = (k) => { const el = document.querySelector('#bst-body [data-bst="'+k+'"]'); return el ? el.textContent.trim() : null; };
          return { total: g('total'), today: g('today'), week: g('week'), online: g('online'),
                   live: g('live'), stores: g('stores'), products: g('products'), orders: g('orders'),
                   time: g('time'), title: (document.getElementById('bst-title')||{}).textContent,
                   searchVal: document.getElementById('q-main').value };
        }"""
    )
    print("JONLI OYNA:", json.dumps(data, ensure_ascii=False, indent=2))
    page.screenshot(path=str(OUT / "savrix-market-bot-stats.png"))

    # Yangilash → vaqt yangilanadi
    before = data.get("time")
    page.click('#bst-body [data-act="bst-refresh"]')
    page.wait_for_timeout(3000)
    after = page.evaluate("() => (document.querySelector('#bst-body [data-bst=\"time\"]')||{}).textContent")
    print("Yangilash:", before, "→", after)

    # Yopish
    page.click('#bst-body [data-act="bst-close"]')
    page.wait_for_timeout(800)
    if page.evaluate("() => !!document.querySelector('#sh-botstats.on')"):
        problems.append("Yopish ishlamadi")

    # Enter bilan qayta ochish
    page.click('button.tab[data-tab="search"]')
    page.wait_for_timeout(600)
    page.fill("#q-main", "68610716")
    page.keyboard.press("Enter")
    page.wait_for_timeout(3000)
    if not page.evaluate("() => !!document.querySelector('#sh-botstats.on')"):
        problems.append("Enter bilan ochilmadi")
    page.screenshot(path=str(OUT / "savrix-market-bot-stats-enter.png"))

    # Oyna yopilgandan keyin oddiy qidiruv ishlayaptimi
    page.click('#bst-body [data-act="bst-close"]')
    page.wait_for_timeout(600)
    page.fill("#q-main", "krossovka")
    page.wait_for_timeout(2500)
    normal = page.evaluate("() => !!document.querySelector('#sresults') && document.querySelector('#sresults').style.display !== 'none'")
    print("Oddiy qidiruv qaytdi:", normal)

    for key in ("total", "today", "week", "online", "stores", "products", "orders"):
        if data.get(key) in (None, ""):
            problems.append(key + " bo'sh")
    browser.close()

print("API:", "\n".join(api))
print("XATOLAR:", errors if errors else "yo'q")
print("Ogohlantirishlar:", len(warnings))
print("MUAMMOLAR:", problems if problems else "yo'q")
sys.exit(1 if problems or errors else 0)
