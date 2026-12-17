#!/usr/bin/env python3
"""Chat (Suhbatlar) 2026-12-08 (#71052): jonli hisobda demo suhbat yo'q,
390px da xabar yozish qatori pastki menyu ustida turadi."""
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

PORT = 8853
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


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-sandbox"])
    p = browser.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2, locale="uz-UZ",
                         user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")
    p.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
    p.goto(BASE + "/index.html", wait_until="load")
    p.wait_for_timeout(800)
    p.click('[data-act="auth_demo"]')
    p.wait_for_timeout(1500)
    p.evaluate("() => { ui.page = 'inbox'; render(); }")
    p.wait_for_timeout(700)

    # ---- demo rejim: demo suhbatlar va demo tugmasi qonuniy ko'rinadi
    demo_txt = p.inner_text("#page")
    check("demo: demo suhbatlar ko'rinadi", "Madina Q." in demo_txt and "Aziza R." in demo_txt, demo_txt[:120])
    check("demo: «Reels (Demo)» tugmasi bor", p.locator('[data-act="reels_demo"]').count() > 0)

    # ---- jonli hisob: serverdan kelgan 2 ta suhbat, demo yo'q
    live = p.evaluate("""() => {
      SVX.live = true; SVX.token = 'x'; SVX.storeCode = 'SVX-TEST';
      const now = Date.now();
      state.chats = [
        {id:'tg_1', apiId:1, source:'telegram', channel:'telegram', customer:'Mijoz A', phone:'', preview:'Salom, narxi qancha?', unread:2, mode:'ai', updatedAt:now},
        {id:'tgb-2', apiId:'2', source:'telegram_business', channel:'telegram_business', customer:'Mijoz B', phone:'', preview:'Buyurtma berdim', unread:0, mode:'ai', updatedAt:now-1000}
      ];
      state.conversations = svxChatConversations(state.chats);
      ui.activeConv = '';
      ui.page = 'inbox'; render();
      return {n: state.conversations.length, names: state.conversations.map(c=>c.name), text: document.getElementById('page').innerText};
    }""")
    txt = live["text"]
    check("jonli: faqat serverdagi 2 ta suhbat", live["n"] == 2 and "Mijoz A" in txt and "Mijoz B" in txt, live)
    check("jonli: Aziza R. / Madina Q. demo suhbatlari YO'Q",
          "Aziza R." not in txt and "Madina Q." not in txt and "AI demo" not in txt, txt[:200])
    check("jonli: «Reels skrinshot yuborish (Demo)» tugmasi yo'q",
          p.locator('[data-act="reels_demo"]').count() == 0 and "Demo" not in p.inner_text(".composer") if p.locator(".composer").count() else True)
    check("jonli: «Limit sinovi» tugmasi ham yo'q", p.locator('[data-act="limit_demo"]').count() == 0)

    # ---- xavfsiz zona (iPhone home 34px): input pastki kapsula ostida qolmasin
    p.evaluate("() => { document.documentElement.style.setProperty('--safe-b', '34px'); render(); }")
    p.wait_for_timeout(500)
    geo = p.evaluate("""() => {
      const r = (sel) => { const el = document.querySelector(sel); if (!el) return null; const b = el.getBoundingClientRect(); return {top: Math.round(b.top), bottom: Math.round(b.bottom)}; };
      return {composer: r('.composer'), send: r('.composer .send'), mpill: r('.mpill'), vh: window.innerHeight,
              scrollW: document.documentElement.scrollWidth};
    }""")
    gap = (geo["mpill"]["top"] - geo["send"]["bottom"]) if geo.get("mpill") and geo.get("send") else -999
    check("390 + 34px safe-area: yozish tugmasi pastki menyudan tepada (≥8px)",
          gap >= 8, {"gap": gap, **geo})
    check("390: gorizontal scroll yo'q", geo["scrollW"] <= 391, geo["scrollW"])
    p.screenshot(path=os.path.join(OUT, "85-inbox-live-390.png"))

    # ---- bo'sh jonli hisob: toza bo'sh holat matni
    empty = p.evaluate("""() => {
      state.chats = []; state.conversations = [];
      render();
      return document.getElementById('page').innerText;
    }""")
    check("jonli bo'sh: «Hozircha suhbat yo'q — Telegram bot yoki Telegram Business ulanganda…»",
          "Hozircha suhbat yo'q" in empty and "Telegram Business" in empty, empty[:200])
    p.screenshot(path=os.path.join(OUT, "86-inbox-empty-390.png"))

    # ---- demo holatga qaytish: demo chat buzilmagan
    p.evaluate("() => { document.documentElement.style.removeProperty('--safe-b'); SVX.live = false; SVX.token = null; localStorage.clear(); }")
    p.reload(wait_until="load")
    p.wait_for_timeout(700)
    p.click('[data-act="auth_demo"]')
    p.wait_for_timeout(1300)
    p.evaluate("() => { ui.page = 'inbox'; render(); }")
    p.wait_for_timeout(600)
    txt2 = p.inner_text("#page")
    check("demo qayta: suhbatlar ro'yxati ishlaydi", "Madina Q." in txt2 or "Aziza R." in txt2, txt2[:120])

    browser.close()

srv.shutdown()
check("zero page errors", not errors, errors[:4])
passed = sum(1 for r in results if r[1])
failed = sum(1 for r in results if not r[1])
print(json.dumps({"passed": passed, "failed": failed, "errors": errors[:5]}, indent=2, ensure_ascii=False))
sys.exit(0 if failed == 0 and not errors else 1)
