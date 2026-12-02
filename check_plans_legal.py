#!/usr/bin/env python3
"""Tarif matritsasi, ℹ️ «Batafsil», huquqiy sahifalar va inbox shablonini tekshirish.

Macho #45596 / #45691 / #45708 / #45730 / #45744 bo'yicha qilingan
o'zgarishlarni 390px va 1440px da haqiqiy brauzerda ko'radi va skrinshot oladi:
`preview/` ichiga.
"""
from __future__ import annotations

import functools
import json
import os
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "preview")
os.makedirs(OUT, exist_ok=True)
os.environ["LD_LIBRARY_PATH"] = "/workspace/.chromelibs/usr/lib/x86_64-linux-gnu:/workspace/.chromelibs/lib/x86_64-linux-gnu"
os.environ["FONTCONFIG_FILE"] = "/workspace/.chromelibs/fonts.conf"
os.environ["PLAYWRIGHT_BROWSERS_PATH"] = "/workspace/.pw-browsers"
os.environ["HOME"] = "/workspace"

PORT = 8833
handler = functools.partial(SimpleHTTPRequestHandler, directory=HERE)
handler.log_message = lambda *a, **k: None
srv = ThreadingHTTPServer(("127.0.0.1", PORT), handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:%d" % PORT

results: list[tuple[str, bool, str]] = []
errors: list[str] = []


def check(name: str, cond, extra: str = "") -> None:
    results.append((name, bool(cond), str(extra)))
    print(("OK  " if cond else "FAIL") + " " + name + ("" if cond else "  :: " + str(extra)), flush=True)


def shot(page, name):
    page.screenshot(path=os.path.join(OUT, name), full_page=False)


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-sandbox"])

    # ---------------------------------------------------------------- 1440px
    page = browser.new_page(viewport={"width": 1440, "height": 980}, locale="uz-UZ")
    page.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
    page.goto(BASE + "/index.html", wait_until="load")
    page.wait_for_timeout(900)

    check("landing: four plan cards (Free · Start · Biznes · Pro)",
          page.locator(".land-plans .land-plan").count() == 4,
          page.locator(".land-plans .land-plan").count())
    names = page.locator(".land-plans .land-plan .lp-name b").all_inner_texts()
    check("landing: Free is the first card", names[:1] == ["Free"], names)
    check("landing: each card has the ℹ️ Batafsil button",
          page.locator(".land-plans .plan-info").count() == 4)
    check("landing: AI replies line appears once per card",
          page.locator(".land-plans .land-plan").count() == 4
          and sum(1 for t in page.locator(".land-plans .land-plan").all_inner_texts() if "AI javob / oy" in t) == 4)
    landing_txt = page.inner_text(".land-plans")
    check("landing: Free card carries 150 AI replies", "150 ta AI javob / oy" in landing_txt)
    check("landing: no leftover 7-day trial claim on the cards",
          "7 kun" not in landing_txt and "7 kun bepul" not in page.inner_text("body"))
    plans_sec = page.inner_text("#land-plans")
    check("landing: Instagram honesty note under the plans",
          "Meta ruxsati" in plans_sec or "Tez kunda" in plans_sec, plans_sec[-120:])
    check("landing: footer links to privacy, terms and support",
          page.locator('.land-foot a[href="/privacy/"]').count() == 1
          and page.locator('.land-foot a[href="/terms/"]').count() == 1
          and page.locator('.land-foot a[href="mailto:support@savrix.uz"]').count() == 1)
    page.locator("#land-plans").scroll_into_view_if_needed()
    page.wait_for_timeout(300)
    shot(page, "60-landing-plans-4cards-1440.png")

    # ℹ️ Free modal
    page.click(".land-plans .land-plan .plan-info >> nth=0")
    page.wait_for_timeout(420)
    modal_txt = page.inner_text(".plan-info-modal")
    check("modal: Free opens with the plain-language title", "Free tarifi — sodda tilda" in modal_txt, modal_txt[:60])
    check("modal: shows stores, products, channels, AI and staff lines",
          page.locator(".plan-info-modal .pinfo-row").count() >= 6, page.locator(".plan-info-modal .pinfo-row").count())
    check("modal: Free says one store / 20 products", "Bitta do'konni boshqarasiz" in modal_txt and "20 tagacha mahsulot" in modal_txt)
    check("modal: Free says voice is closed here", "Ovozli suhbat bu tarifda yopiq" in modal_txt)
    check("modal: no raw 'Kanallar:' list or old voice-agent wording left",
          "Kanallar:" not in modal_txt and "Ovozli AI agent ham bor" not in modal_txt, modal_txt[:120])
    check("modal: Free channel line names the Telegram bot", "@Savrixuzbot" in modal_txt)
    shot(page, "61-plan-info-free-1440.png")
    page.click(".plan-info-modal .modal-x")
    page.wait_for_timeout(250)

    # ℹ️ Start modal — 2 stores, honest Instagram note
    page.click(".land-plans .land-plan .plan-info >> nth=1")
    page.wait_for_timeout(420)
    start_txt = page.inner_text(".plan-info-modal")
    check("modal: Start says up to 2 stores / 200 products",
          "2 tagacha filial" in start_txt and "200 tagacha mahsulot" in start_txt, start_txt[:120])
    check("modal: Start keeps the Instagram approval note", "Meta ruxsatidan keyin" in start_txt)
    page.click(".plan-info-modal .modal-x")
    page.wait_for_timeout(250)

    # ℹ️ Pro modal
    page.click(".land-plans .land-plan .plan-info >> nth=3")
    page.wait_for_timeout(420)
    pro_txt = page.inner_text(".plan-info-modal")
    check("modal: Pro shows up to 5 stores and unlimited products",
          "5 tagacha filial" in pro_txt and "cheksiz" in pro_txt.lower())
    check("modal: Pro lists IG ads 4x and the online store (coming soon)",
          "Target" in pro_txt and "4 martagacha" in pro_txt and "internet-do'kon" in pro_txt.lower()
          and "Tez kunda" in pro_txt)
    shot(page, "62-plan-info-pro-1440.png")
    page.click(".plan-info-modal .modal-x")
    page.wait_for_timeout(200)

    # demo panel: billing cards
    page.click('[data-act="auth_demo"]')
    page.wait_for_timeout(1500)
    page.evaluate("() => { ui.page = 'settings'; ui.setSection = 'billing'; render(); }")
    page.wait_for_timeout(700)
    cards = page.locator(".plans-card .plan")
    check("billing: four plan cards", cards.count() == 4, cards.count())
    texts = cards.all_inner_texts()
    check("billing: one AI line per card, no duplicate 'Oyiga ... AI javob' row",
          all(t.count("ta AI javob / oy") == 1 for t in texts) and not any("Oyiga" in t for t in texts),
          [t.count("ta AI javob / oy") for t in texts])
    check("billing: start shows 2 stores · 200 products", "2 do'kon · 200 mahsulot" in texts[1])
    check("billing: biznes shows 3 stores · 700 products", "3 do'kon · 700 mahsulot" in texts[2])
    check("billing: pro shows 5 stores · unlimited products", "5 do'kon · cheksiz mahsulot" in texts[3])
    check("billing: staff and roles on every plan card",
          all("xodim va rollar" in t.lower() for t in texts), [("xodim va rollar" in t.lower()) for t in texts])
    check("billing: ℹ️ button on every card", page.locator(".plans-card .plan .plan-info").count() == 4)
    shot(page, "63-billing-plans-1440.png")
    page.click(".plans-card .plan .plan-info >> nth=2")
    page.wait_for_timeout(400)
    check("billing: ℹ️ Biznes modal opens with voice included",
          page.locator(".plan-info-modal").count() == 1
          and "Ovozli AI yordamchi" in page.inner_text(".plan-info-modal"))
    shot(page, "64-billing-plan-info-biznes-1440.png")
    page.click(".plan-info-modal .modal-x")
    page.wait_for_timeout(200)

    # Chat Inbox: no raw {{...}} template anywhere
    page.evaluate("() => { location.hash = '#/inbox'; }")
    page.wait_for_timeout(800)
    inbox_txt = page.inner_text("#page")
    check("inbox: no raw {{...}} template", "{{" not in inbox_txt, inbox_txt[:120])
    # Reels suhbatini ochib, AI javobi haqiqiy qiymatlar bilan chiqishini ko'ramiz
    items = page.locator(".conv-item")
    opened = False
    for i in range(items.count()):
        items.nth(i).click()
        page.wait_for_timeout(400)
        txt = page.inner_text("#page")
        if "Oversize Hudi" in txt:
            opened = True
            check("inbox: Reels AI reply renders real name, SKU, sizes and price",
                  "APP-HD-OVR" in txt and ("350 000" in txt or "350,000" in txt) and "{{" not in txt, txt[:220])
            break
    check("inbox: a Reels conversation was found", opened)
    check("inbox: no raw placeholder anywhere in the list",
          "{{" not in page.inner_text(".conv-main" if page.locator(".conv-main").count() else "body"))
    shot(page, "65-inbox-template-1440.png")

    # Voice states (live holatga o'xshab) — chip va modal
    page.evaluate("""() => {
      SVX.live = true; SVX.token = SVX.token || 'x'; SVX.storeCode = SVX.storeCode || 'SVX-00000';
      state.planFeatures = { plan: 'start', voice: false, staff: true };
      state.voiceReady = false;
      render();
    }""")
    page.wait_for_timeout(500)
    chip = page.locator(".voice-launch").first.inner_text()
    check("voice: Start plan shows a closed voice chip instead of a live promise",
          "Biznes" in chip or "Tez kunda" in chip, chip)
    page.click(".voice-launch >> nth=0")
    page.wait_for_timeout(400)
    check("voice: the chip explains why (plan or server key)",
          page.locator(".modal").count() == 1
          and ("Biznes" in page.inner_text(".modal") or "OpenAI" in page.inner_text(".modal")))
    shot(page, "66-voice-closed-1440.png")
    page.click(".modal .modal-x")
    page.wait_for_timeout(200)
    page.evaluate("() => { SVX.live = false; SVX.token = null; state.planFeatures = null; state.voiceReady = null; render(); }")
    page.wait_for_timeout(300)

    # Tarif chegarasi modali (qizil toast o'rniga)
    page.evaluate("""() => { openModal(planLimitModal({ code: 'product_limit_reached',
        message: "Free tarifida omborda 20 tagacha mahsulot. Ko'proq mahsulot uchun tarifni ko'taring.",
        details: { limit: 20, used: 20, plan: 'free', upgrade_to: 'start' } })); }""")
    page.wait_for_timeout(350)
    lim = page.inner_text(".modal")
    check("limit modal: shows the server message and the plans CTA",
          "20 tagacha mahsulot" in lim and "Tariflarni ko'rish" in lim)
    shot(page, "67-product-limit-modal-1440.png")
    page.click(".modal .modal-x")
    page.wait_for_timeout(200)

    # Jamoa sahifasi — qaysi do'kon xodimlari ekani ko'rinadi
    page.evaluate("() => { ui.page = 'settings'; ui.setSection = 'team'; render(); }")
    page.wait_for_timeout(600)
    team_txt = page.inner_text("#page")
    check("team page: shows the store name and staff section",
          "Jamoa" in team_txt and page.locator(".set-sec-h").count() == 1)
    shot(page, "68-team-settings-1440.png")

    # ------------------------------------------------------------- huquqiy sahifalar
    for slug, label in (("privacy", "Maxfiylik siyosati"), ("terms", "Ommaviy oferta")):
        lp = browser.new_page(viewport={"width": 1440, "height": 980}, locale="uz-UZ")
        lp.on("console", lambda m: errors.append("legal console: " + m.text) if m.type == "error" else None)
        lp.on("pageerror", lambda e: errors.append("legal pageerror: " + str(e)))
        lp.goto(BASE + "/%s/" % slug, wait_until="load")
        lp.wait_for_timeout(500)
        check("%s: opens at /%s/ with the title" % (slug, slug), label in lp.inner_text("h1"))
        check("%s: three languages present" % slug,
              lp.locator('.doc-section[data-lang="uz"]').count() > 5
              and lp.locator('.doc-section[data-lang="ru"]').count() > 5
              and lp.locator('.doc-section[data-lang="en"]').count() > 5)
        check("%s: UZ content visible, RU hidden" % slug,
              lp.locator('.doc-section[data-lang="uz"]').first.is_visible()
              and not lp.locator('.doc-section[data-lang="ru"]').first.is_visible())
        lp.click('[data-lang="ru"]')
        lp.wait_for_timeout(350)
        check("%s: RU switch works" % slug, lp.locator('.doc-section[data-lang="ru"]').first.is_visible())
        check("%s: deletion steps and support email present" % slug,
              "support@savrix.uz" in lp.inner_text("body") and ("o'chirish" in lp.inner_text("body").lower() or "удал" in lp.inner_text("body").lower()))
        lp.click('[data-lang="uz"]')
        lp.wait_for_timeout(250)
        shot(lp, "69-legal-%s-1440.png" % slug)
        lp.close()

    # ---------------------------------------------------------------- 390px
    mp = browser.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                          locale="uz-UZ", user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")
    mp.on("pageerror", lambda e: errors.append("mobile pageerror: " + str(e)))
    mp.goto(BASE + "/index.html", wait_until="load")
    mp.wait_for_timeout(900)
    check("390: no horizontal overflow on the landing", mp.evaluate("() => document.documentElement.scrollWidth - window.innerWidth") <= 1,
          mp.evaluate("() => document.documentElement.scrollWidth"))
    check("390: four plan cards stacked with ℹ️ buttons",
          mp.locator(".land-plans .land-plan").count() == 4 and mp.locator(".land-plans .plan-info").count() == 4)
    mp.locator("#land-plans").scroll_into_view_if_needed()
    mp.wait_for_timeout(300)
    shot(mp, "70-landing-plans-390.png")
    mp.click(".land-plans .land-plan .plan-info >> nth=2")
    mp.wait_for_timeout(420)
    check("390: plan info modal fits the screen", mp.locator(".plan-info-modal").count() == 1
          and mp.evaluate("() => { const m = document.querySelector('.plan-info-modal'); const r = m.getBoundingClientRect(); return r.width <= window.innerWidth + 1; }"))
    shot(mp, "71-plan-info-390.png")
    mp.click(".plan-info-modal .modal-x")
    mp.wait_for_timeout(250)
    mp.click('[data-act="auth_demo"]')
    mp.wait_for_timeout(1500)
    mp.evaluate("() => { ui.setSection = 'billing'; ui.page = 'settings'; render(); }")
    mp.wait_for_timeout(600)
    check("390: billing cards fit, no overflow",
          mp.evaluate("() => document.documentElement.scrollWidth - window.innerWidth") <= 1)
    check("390: ℹ️ button visible and tappable on the card",
          mp.locator(".plans-card .plan .plan-info").first.is_visible())
    shot(mp, "72-billing-390.png")
    mlp = browser.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2, locale="uz-UZ")
    mlp.goto(BASE + "/privacy/", wait_until="load")
    mlp.wait_for_timeout(400)
    check("390: legal page has no horizontal overflow",
          mlp.evaluate("() => document.documentElement.scrollWidth - window.innerWidth") <= 1)
    shot(mlp, "73-legal-privacy-390.png")
    mlp.close()

    browser.close()

srv.shutdown()
errs = [e for e in errors if "favicon" not in e.lower()]
check("zero console/page errors", not errs, errs[:4])
passed = sum(1 for r in results if r[1])
failed = sum(1 for r in results if not r[1])
print(json.dumps({"passed": passed, "failed": failed, "errors": errs[:6]}, indent=2, ensure_ascii=False))
sys.exit(0 if failed == 0 and not errs else 1)
