#!/usr/bin/env python3
"""AI xotirasi — brauzer tekshiruvi (390px).

Server stublanadi, lekin oqim haqiqiy: suhbat → server xotirasi → sahifa yangilash →
suhbat qaytadi → Sozlamalar → AI → xotira kartasi → tozalash (faqat egasi).
Skrinshotlar `preview/` ga yoziladi.
"""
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
PORT = 8827
BASE = "http://127.0.0.1:%d/index.html" % PORT

os.environ["LD_LIBRARY_PATH"] = "/workspace/.chromelibs/usr/lib/x86_64-linux-gnu:/workspace/.chromelibs/lib/x86_64-linux-gnu"
os.environ["FONTCONFIG_FILE"] = "/workspace/.chromelibs/fonts.conf"
os.environ["PLAYWRIGHT_BROWSERS_PATH"] = "/workspace/.pw-browsers"
os.environ["HOME"] = "/workspace"

handler = functools.partial(SimpleHTTPRequestHandler, directory=HERE)
handler.log_message = lambda *a, **k: None
srv = ThreadingHTTPServer(("127.0.0.1", PORT), handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()

results, errors = [], []


def check(name, cond, extra=""):
    results.append((name, bool(cond), extra))
    print(("✓ " if cond else "✗ ") + name + ("  " + str(extra) if extra else ""), flush=True)


STATS = {"today": {"revenue": 450000, "paid_orders": 3, "orders": 3},
         "yesterday": {"revenue": 0, "paid_orders": 0, "orders": 0},
         "week": {"revenue": 900000, "paid_orders": 6, "orders": 6},
         "pending": {"orders": 0, "amount": 0}, "delta_percent": 100,
         "products": [], "top_products": [], "low_products": [], "slow_products": []}


def setup(page, store):
    page.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))

    def api(route):
        url = route.request.url
        if "/ai/memory/clear" in url:
            store.update({"summary": "", "facts": [], "turns": []})
            route.fulfill(status=200, content_type="application/json", body=json.dumps(mem_body(store, True)))
            return
        if "/ai/memory" in url:
            route.fulfill(status=200, content_type="application/json", body=json.dumps(mem_body(store, False)))
            return
        if "/ai/memory/note" in url:
            body = json.loads(route.request.post_data or "{}")
            for t in body.get("turns") or []:
                store["turns"].append({"role": "user" if t.get("role") == "user" else "assistant", "text": t.get("text", "")})
            store["summary"] = "Egasi krossovka narxini so'radi; javob 450 ming so'm."
            store["facts"] = ["Krossovka narxi 450 000 so'm"]
            route.fulfill(status=200, content_type="application/json", body=json.dumps(mem_body(store, True)))
            return
        if "/ai/chat" in url:
            body = json.loads(route.request.post_data or "{}")
            q = (body.get("turns") or [{}])[-1].get("text", "")
            store["turns"].append({"role": "user", "text": q})
            reply = "Bugun 450 ming so'm sotildi, 3 ta buyurtma." if "sotdik" in q.lower() else "Yodda tutdim."
            store["turns"].append({"role": "assistant", "text": reply})
            store["summary"] = "Do'kon krossovka sotadi; bugungi tushum 450 ming so'm."
            store["facts"] = ["Krossovka narxi 450 000 so'm", "Bugungi tushum 450 000 so'm"]
            route.fulfill(status=200, content_type="application/json", body=json.dumps({
                "reply": reply, "provider": "gemini", "model": "test",
                "quota": {"used": 2, "limit": 3000, "remaining": 2998}, "stats": STATS, "actions": []}))
            return
        if "/ai/tts" in url:
            route.fulfill(status=200, content_type="audio/mpeg", body="")
            return
        route.fulfill(status=200, content_type="application/json", body="{}")

    page.route("**/api/v1/ai/**", api)
    page.route("**/health", lambda route: route.fulfill(status=200, content_type="application/json", body='{"status":"ok"}'))
    page.add_init_script("window.__mem = 1;")


def mem_body(store, can_clear=True):
    has = bool(store["turns"])
    return {"exists": has, "summary": store["summary"], "facts": store["facts"],
            "turns": store["turns"][-12:], "turns_count": len(store["turns"]),
            "updated_at": "2026-12-02T02:00:00+00:00" if has else None, "can_clear": can_clear}


def enter_live(page):
    page.goto(BASE, wait_until="load")
    page.evaluate("() => localStorage.clear()")
    page.reload(wait_until="load")
    page.wait_for_timeout(500)
    page.click('[data-act="auth_demo"]')
    page.wait_for_timeout(900)
    page.evaluate("() => { SVX.live = true; SVX.token = 'mock'; SVX.storeCode = 'SVX-48210'; render(); }")
    page.wait_for_timeout(400)


def open_panel(page):
    page.click('.topbar [data-act="aia_open"]')
    page.wait_for_timeout(600)


def main():
    store = {"summary": "", "facts": [], "turns": []}
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, locale="uz-UZ")
        p = ctx.new_page()
        setup(p, store)
        enter_live(p)

        # 1) bo'sh xotira — panel oddiy salomlashuv bilan
        open_panel(p)
        check("bo'sh xotira: suhbat salomlashuvdan boshlanadi",
              p.evaluate("() => ui.aiAdd.messages.length") == 1 and not p.locator(".aia-mem-note").count())

        # 2) fakt aytamiz
        p.fill("#aia-input", "bugun qancha sotdik?")
        p.click('[data-act="aia_send"]')
        p.wait_for_timeout(1200)
        print("DEBUG after step2 store:", [t["text"][:40] for t in store["turns"]], flush=True)
        check("javob keldi va server uni yodda tutdi",
              len(store["turns"]) == 2 and "450" in (store["summary"] or ""), store["summary"])

        # 3) sahifa yangilash → ✨ → suhbat xotiradan qaytadi
        p.reload(wait_until="load")
        p.wait_for_timeout(1600)
        # haqiqiy ilovada sessiya localStorage'dan tiklanadi — shu holatni takrorlaymiz
        p.evaluate("() => { SVX.live = true; SVX.token = 'mock'; SVX.storeCode = 'SVX-48210'; render(); }")
        p.wait_for_timeout(400)
        print("DEBUG after reload store:", [t["text"][:40] for t in store["turns"]], flush=True)
        open_panel(p)
        p.wait_for_timeout(700)
        print("DEBUG store turns:", store["turns"], flush=True)
        print("DEBUG ui.aiAdd.remembered:", p.evaluate("() => ui.aiAdd.remembered"), flush=True)
        msgs = p.evaluate("() => ui.aiAdd.messages.map(m => m.role + ':' + m.text)")
        check("yangilangandan keyin suhbat qaytdi", len(msgs) >= 2 and "sotdik" in msgs[0].lower(), msgs)
        check("«oldingi suhbatdan tiklandi» izohi ko'rinadi", p.locator(".aia-mem-note").count() == 1,
              p.inner_text(".aia-mem-note") if p.locator(".aia-mem-note").count() else "")
        p.screenshot(path=os.path.join(OUT, "ai-memory-restored-390.png"))

        # 4) yangi savol — AI oldingi faktni biladi (server ko'rsatmasida)
        p.fill("#aia-input", "eslab qoldingmi?")
        p.click('[data-act="aia_send"]')
        p.wait_for_timeout(900)
        check("keyingi savol ham ishlaydi", len(store["turns"]) >= 4, len(store["turns"]))
        p.evaluate("() => closeModal()")
        p.wait_for_timeout(300)

        # 5) Sozlamalar → AI → xotira kartasi
        p.evaluate("() => { location.hash = '#/ai'; }")
        p.wait_for_timeout(900)
        p.click('[data-act="ai_tab"][data-tab="settings"]')
        p.wait_for_timeout(700)
        card = p.locator("#ai-mem-card")
        check("sozlamalarda xotira kartasi bor", card.count() == 1)
        check("karta xulosa va faktlarni ko'rsatadi",
              "450" in card.inner_text() and "krossovka" in card.inner_text().lower(), card.inner_text()[:140])
        check("tozalash tugmasi egasida bor", card.locator('[data-act="ai_mem_ask"]').count() == 1)
        card.scroll_into_view_if_needed()
        p.wait_for_timeout(400)
        p.screenshot(path=os.path.join(OUT, "ai-memory-settings-390.png"))

        # 6) tozalash — tasdiq bilan
        card.locator('[data-act="ai_mem_ask"]').click()
        p.wait_for_timeout(300)
        check("tasdiq qadami chiqadi", p.locator('[data-act="ai_mem_clear"]').count() == 1)
        p.screenshot(path=os.path.join(OUT, "ai-memory-confirm-390.png"))
        p.click('[data-act="ai_mem_clear"]')
        p.wait_for_timeout(900)
        check("xotira tozalandi (serverga so'rov ketdi)", store["turns"] == [] and store["summary"] == "")
        check("karta bo'sh holatga qaytdi", "Hozircha xotira bo'sh" in p.inner_text("#ai-mem-card"))
        p.screenshot(path=os.path.join(OUT, "ai-memory-cleared-390.png"))

        # 7) tozalangandan keyin panel salomlashuv bilan qaytadi
        open_panel(p)
        p.wait_for_timeout(600)
        check("tozalangandan keyin suhbat bo'sh", p.evaluate("() => ui.aiAdd.messages.length") == 1)

        real = [e for e in errors if "favicon" not in e and "Failed to load resource" not in e]
        check("konsolda xato yo'q", not real, real[:3])
        b.close()

    failed = [r for r in results if not r[1]]
    print(json.dumps({"passed": len(results) - len(failed), "failed": len(failed),
                      "failed_names": [f[0] for f in failed]}, ensure_ascii=False, indent=2))
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
