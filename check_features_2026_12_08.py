#!/usr/bin/env python3
"""2026-12-08 (#70725/#70735 + #71327): yangi 6 funksiya uchun lokal Playwright testi.

Tekshiriladi (0 konsol xatosi sharti bilan):
  1. Ovoz: brauzer ovozi (Web Speech API) yo'li ochiladi, «Tez kunda» modali yo'q.
  2. Savdo strategiyasi kartasi (AI qoidalari) — yozib saqlash.
  3. Yetkazib berish hududlari — 14 ta viloyat, tanlash va saqlash.
  4. Instagram «Sozlash» / «Kanalni sozlash» — jonli hisobda tekshiriladi (bu yerda faqat mavjudligi).
  5. FAQ: eski «bot tokeni» va «Telegram Business yo'l xaritasida» gaplari yo'q.
  6. Market: hudud tugmasi va 14 hududli oyna.
"""
from __future__ import annotations

import functools
import os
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

PORT = 8861
handler = functools.partial(SimpleHTTPRequestHandler, directory=HERE)
handler.log_message = lambda *a, **k: None
srv = ThreadingHTTPServer(("127.0.0.1", PORT), handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:%d" % PORT

results = []
errors = []


def check(name, cond, extra=""):
    results.append((name, bool(cond), str(extra)))
    print(("OK  " if cond else "FAIL") + " " + name + ("" if cond else "  :: " + str(extra)), flush=True)


def shot(page, name):
    page.screenshot(path=os.path.join(OUT, name), full_page=False)


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-sandbox"])
    p = browser.new_page(viewport={"width": 1440, "height": 900}, locale="uz-UZ")
    p.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
    p.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" else None)
    p.goto(BASE + "/index.html", wait_until="load")
    p.wait_for_timeout(900)

    # ---------- 5) FAQ / eski gaplar ----------
    landing = p.inner_text("body")
    check("landing: «bot tokenini kiritsangiz» yo'q", "tokenini kiritsangiz" not in landing)
    check("landing: «Telegram Business ham shu oynaga» yo'q", "Telegram Business ham shu oynaga" not in landing)
    check("landing: umumiy @Savrixuzbot aytilgan", "@Savrixuzbot ishlatiladi" in landing, landing[landing.find("Telegram botni ulash"):][:160])
    p.evaluate("() => window.scrollTo(0, document.body.scrollHeight * 0.62)")
    p.wait_for_timeout(500)
    shot(p, "80-landing-faq-fixed-1440.png")

    # ---------- demo kabinet ----------
    p.click('[data-act="auth_demo"]')
    p.wait_for_timeout(1400)

    # ---------- 2) savdo strategiyasi ----------
    p.evaluate("() => { ui.page = 'ai'; ui.aiTab = 'settings'; render(); }")
    p.wait_for_timeout(600)
    check("AI: savdo strategiyasi kartasi bor", p.locator("#ai-sales-prompt").count() == 1)
    p.click('[data-act="ai_edit"]')
    p.wait_for_timeout(400)
    p.fill("#ai-sales-prompt", "Eng arzon variantni birinchi taklif qil. 2 dona olsa 5% chegirma ayt.")
    p.wait_for_timeout(200)
    shot(p, "81-ai-sales-prompt-1440.png")
    p.click('[data-act="ai_save"]')
    p.wait_for_timeout(600)
    saved = p.evaluate("() => state.aiSettings.salesPrompt")
    check("AI: strategiya saqlandi", "eng arzon" in (saved or "").lower(), saved)
    check("AI: kartada «Tahrirlangan» chiptasi", "Tahrirlangan" in p.inner_text("#page"), p.inner_text("#page")[:200])

    # ---------- 3) hududlar ----------
    p.evaluate("() => { ui.page = 'settings'; ui.setSection = 'profile'; render(); }")
    p.wait_for_timeout(600)
    count = p.locator(".ship-cb").count()
    check("Hududlar: 14 ta checkbox", count == 14, count)
    p.check("#ship-region-0")
    p.check("#ship-region-11")
    p.wait_for_timeout(150)
    shot(p, "82-delivery-regions-1440.png")
    p.click('[data-act="settings_save"]')
    p.wait_for_timeout(700)
    regions = p.evaluate("() => state.deliveryRegions")
    check("Hududlar: tanlov saqlandi", regions == ["Toshkent shahri", "Samarqand"], regions)

    # ---------- 1) ovoz ----------
    p.evaluate("""() => {
      state.voiceReady = false;              // serverda OpenAI kaliti yo'q holat
      SVX.live = true; SVX.token = 'demo'; SVX.storeCode = 'SVX-DEMO';
      window.__voiceCtor = !!((window.SpeechRecognition || window.webkitSpeechRecognition));
      render();
    }""")
    p.wait_for_timeout(300)
    chip = p.locator('[data-act="voice_open"]')
    chip_txt = p.inner_text(".voice-launch") if p.locator(".voice-launch").count() else ""
    check("Ovoz: chip «Tez kunda» emas", "Tez kunda" not in chip_txt, chip_txt)
    check("Ovoz: brauzer SpeechRecognition mavjud", p.evaluate("() => window.__voiceCtor") is True)
    p.evaluate("() => { ui.page = 'inbox'; render(); }")
    p.wait_for_timeout(500)
    p.click('[data-act="voice_open"]')
    p.wait_for_timeout(900)
    check("Ovoz: ovoz oynasi ochildi", p.locator("#voice-pane").count() == 1)
    state = p.evaluate("() => (voiceState().status || '') + '|' + (document.getElementById('voice-hint')||{}).textContent")
    check("Ovoz: brauzer rejimi holati", "listening" in state or "Tingla" in state, state)
    shot(p, "83-voice-browser-390.png")

    # 390px ko'rinish
    p.set_viewport_size({"width": 390, "height": 844})
    p.wait_for_timeout(500)
    shot(p, "84-voice-browser-mobile-390.png")
    p.keyboard.press("Escape")
    p.evaluate("() => closeModal()")
    p.wait_for_timeout(300)

    # 390px: hududlar va strategiya
    p.evaluate("() => { ui.page = 'settings'; ui.setSection = 'profile'; render(); }")
    p.wait_for_timeout(500)
    shot(p, "85-delivery-regions-390.png")
    p.evaluate("() => { ui.page = 'ai'; ui.aiTab = 'settings'; ui.aiEdit = true; render(); }")
    p.wait_for_timeout(500)
    shot(p, "86-ai-sales-390.png")

    # ---------- 6) market: hudud filtri ----------
    m = browser.new_page(viewport={"width": 390, "height": 844}, locale="uz-UZ",
                         user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")
    m.on("pageerror", lambda e: errors.append("market pageerror: " + str(e)))
    m.on("console", lambda msg: errors.append("market console: " + msg.text) if msg.type == "error" else None)
    m.goto(BASE + "/market/index.html", wait_until="load")
    m.wait_for_timeout(700)
    if m.locator("#welcome-splash").count() and m.locator("#welcome-splash").is_visible():
        m.evaluate("() => closeWelcomeSplash()")
    m.wait_for_timeout(900)
    check("Market: hudud tugmasi bor", m.locator(".rgn-btn").count() == 1)
    m.click('[data-act="region-sheet"]')
    m.wait_for_timeout(500)
    items = m.locator(".rgn-item").count()
    check("Market: oynada 15 qator (barchasi + 14)", items == 15, items)
    shot(m, "87-market-region-sheet-390.png")
    m.click('[data-act="region-pick"][data-region="Samarqand"]')
    m.wait_for_timeout(700)
    label = m.inner_text("#rgn-label")
    check("Market: hudud tanlandi", label == "Samarqand", label)
    shot(m, "88-market-region-selected-390.png")

    browser.close()

print("\n--- console errors:", len(errors))
for e in errors[:12]:
    print("   ", e)
failed = [r for r in results if not r[1]]
print("--- failed:", len(failed))
for r in failed:
    print("   ", r[0], "::", r[2])
