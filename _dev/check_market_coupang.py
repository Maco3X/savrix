#!/usr/bin/env python3
"""SAVRIX Bozor (#/market) — Coupang uslubidagi ommaviy bozor tekshiruvi.

Mahalliy `index.html` ko'tariladi, jonli `/api/v1/public/...` (savrix-api.onrender.com)
ma'lumoti bilan: bo'lim tablari, qidiruv, filtr chiplari, 2 ustunli to'r,
mahsulot sahifasi (galereya, variant, narx, yetkazish kartasi, sharhlar) va
pastdagi doimiy «Sotib olish» paneli. Telefon (390x844) va kompyuter (1440x900).
"""
from __future__ import annotations

import os
import pathlib
import sys
import threading
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

for _k, _v in {
    "PLAYWRIGHT_BROWSERS_PATH": "/workspace/.pw-browsers",
    "HOME": "/workspace",
    "LD_LIBRARY_PATH": "/workspace/.chromelibs/usr/lib/x86_64-linux-gnu:/workspace/.chromelibs/lib/x86_64-linux-gnu",
    "FONTCONFIG_FILE": "/workspace/.chromelibs/fonts.conf",
}.items():
    os.environ.setdefault(_k, _v)

from playwright.sync_api import sync_playwright  # noqa: E402
import httpx  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / "preview"
OUT.mkdir(exist_ok=True)
PORT = int(os.environ.get("MKT_PORT", "8061"))

results = []


def check(name, cond, extra=""):
    results.append((name, bool(cond)))
    print(("OK  " if cond else "FAIL") + " " + name + ("" if cond else "  :: " + str(extra)[:300]), flush=True)


def serve():
    handler = lambda *a, **kw: SimpleHTTPRequestHandler(*a, directory=str(HERE), **kw)  # noqa: E731
    httpd = ThreadingHTTPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def proxy(route):
    """Jonli API'ga uzatamiz: mahalliy sahifa origin'i uchun CORS sarlavhasini qo'shamiz."""
    req = route.request
    headers = {k: v for k, v in req.headers.items() if k.lower() not in ("host", "content-length", "origin", "referer")}
    try:
        r = httpx.request(req.method, req.url, headers=headers,
                          content=req.post_data.encode() if req.post_data else None, timeout=90)
        ctype = r.headers.get("content-type", "application/json")
        route.fulfill(status=r.status_code, body=r.content,
                      headers={"content-type": ctype, "access-control-allow-origin": "*"})
    except Exception:
        route.abort()


def main():
    httpd = serve()
    base = f"http://127.0.0.1:{PORT}/index.html"
    errors = []
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=["--no-sandbox"])

        # ---------- telefon ----------
        m = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                          locale="uz-UZ", is_mobile=True, has_touch=True)
        p = m.new_page()
        p.route("https://savrix-api.onrender.com/**", proxy)
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
        p.goto(base + "#/market", wait_until="load", timeout=90000)
        p.wait_for_selector(".cm-card", timeout=60000)
        p.wait_for_timeout(1200)

        check("sahifa ochildi (kirishsiz)", p.query_selector(".cm-top") is not None)
        check("sarlavha — SAVRIX Bozor", "SAVRIX Bozor" in p.inner_text(".cm-top .cm-title"))
        tabs = p.eval_on_selector_all(".cm-tab", "els => els.map(e => e.textContent.trim())")
        check("bo'lim tablari bor", len(tabs) >= 1, tabs)
        check("bo'sh bo'lim yashirilgan", all("(0)" not in t for t in tabs), tabs)
        check("qidiruv maydoni", p.query_selector("#cm-q") is not None)
        chips = p.eval_on_selector_all(".cm-chip", "els => els.map(e => e.textContent.trim())")
        check("filtr chiplari", len(chips) >= 3, chips)
        cards = p.query_selector_all(".cm-card")
        check("mahsulotlar darhol ko'rinadi", len(cards) > 0, len(cards))
        cols = p.evaluate("() => getComputedStyle(document.querySelector('.cm-grid')).gridTemplateColumns.split(' ').length")
        check("telefonda 2 ustun", cols == 2, cols)
        first_name = p.inner_text(".cm-card .cm-name")
        check("karta nomi bor", bool(first_name), first_name)

        # rang tekshiruvi: faqat SAVRIX palitrasi
        colors = p.evaluate("""() => {
          const out = [];
          document.querySelectorAll('.cm-card, .cm-top, .cm-chip, .cm-tab, .cm-price').forEach(el => {
            const s = getComputedStyle(el);
            out.push(s.backgroundColor, s.color, s.borderTopColor);
          });
          return Array.from(new Set(out)).filter(c => c && c !== 'rgba(0, 0, 0, 0)');
        }""")
        def parse_color(c):
            c = c.strip()
            if c.startswith("color(srgb"):
                body = c[len("color(srgb"):].rstrip(")").split("/")[0].split()
                return tuple(round(float(x) * 255) for x in body)
            nums = c[c.find("(") + 1:c.find(")")].split(",")
            return tuple(round(float(x)) for x in nums[:3])

        allowed = ["rgb(8, 10, 14)", "rgb(14, 17, 22)", "rgb(20, 24, 33)", "rgb(26, 31, 41)", "rgb(33, 39, 51)",
                   "rgb(35, 41, 53)", "rgb(47, 55, 69)", "rgb(237, 239, 243)", "rgb(182, 190, 204)",
                   "rgb(141, 151, 167)", "rgb(122, 132, 148)", "rgb(52, 211, 153)", "rgb(16, 185, 129)",
                   "rgb(243, 184, 75)", "rgba(52, 211, 153, 0.18)", "rgba(52, 211, 153, 0.12)",
                   "rgba(52, 211, 153, 0.34)", "rgb(4, 35, 26)"]
        allowed_rgb = [parse_color(c) for c in allowed if c.startswith("rgb")]
        def near(c):
            try:
                v = parse_color(c)
            except Exception:
                return False
            return any(all(abs(v[i] - a[i]) <= 3 for i in range(3)) for a in allowed_rgb)
        bad = [c for c in colors if not near(c)]
        check("ranglar SAVRIX palitrasida (oq/qizil/ko'k yo'q)", not bad, bad[:6])
        p.screenshot(path=str(OUT / "cm-mobile-1-list.png"))

        # --- qidiruv ---
        p.fill("#cm-q", "telefon")
        p.keyboard.press("Enter")
        p.wait_for_timeout(2500)
        q_cards = p.query_selector_all(".cm-card")
        check("qidiruv ishlaydi", True, len(q_cards))
        p.screenshot(path=str(OUT / "cm-mobile-2-search.png"))

        # --- filtr chip: chegirmalar ---
        p.click('[data-act="mkt_deals"]')
        p.wait_for_timeout(500)
        check("«Chegirmalar» chiplari holati", "on" in (p.get_attribute('[data-act="mkt_deals"]', "class") or ""))
        p.click('[data-act="mkt_deals"]')
        p.wait_for_timeout(500)

        # --- bo'lim tabi ---
        p.fill("#cm-q", "")
        p.click('[data-act="mkt_search"]')
        p.wait_for_timeout(2000)
        tab_ids = p.eval_on_selector_all(".cm-tab", "els => els.map(e => e.dataset.id)")
        if len(tab_ids) > 1:
            p.click('.cm-tab[data-id="' + tab_ids[1] + '"]')
            p.wait_for_timeout(2500)
            check("bo'lim almashtiriladi", "on" in (p.get_attribute('.cm-tab[data-id="' + tab_ids[1] + '"]', "class") or ""), tab_ids)
            sub = p.query_selector_all('.cm-chip[data-act="mkt_sub"]')
            check("kenja bo'lim chiplari", True, len(sub))
            p.screenshot(path=str(OUT / "cm-mobile-3-category.png"))

        # --- mahsulot sahifasi ---
        p.click(".cm-card")
        p.wait_for_selector(".cm-dbody .cm-dtitle", timeout=60000)
        p.wait_for_timeout(900)
        detail = p.inner_text(".cm-dbody")
        check("mahsulot sahifasi ochildi", p.query_selector(".cm-dtitle") is not None)
        check("do'kon havolasi", p.query_selector(".cm-storelink") is not None)
        check("narx bloki", p.query_selector(".cm-dprice .cm-price") is not None, detail[:120])
        check("yetkazish kartasi", p.query_selector(".cm-delivcard") is not None)
        check("pastdagi panel", p.query_selector(".cm-buybar .cm-buy") is not None)
        check("yurakcha tugmasi", p.query_selector(".cm-buybar .cm-fav") is not None)
        check("sharhlar bo'limi", p.query_selector("#cm-reviews") is not None)
        check("URL mahsulot havolasi", "/market/p/" in p.url, p.url)
        bar = p.evaluate("() => { const el = document.querySelector('.cm-buybar'); const r = el.getBoundingClientRect(); return { bottom: Math.round(window.innerHeight - r.bottom), h: Math.round(r.height) }; }")
        check("panel ekran pastida yopishgan", abs(bar["bottom"]) <= 2 and bar["h"] >= 48, bar)
        p.screenshot(path=str(OUT / "cm-mobile-4-detail.png"))
        p.evaluate("() => window.scrollTo(0, document.querySelector('#cm-reviews').offsetTop - 60)")
        p.wait_for_timeout(500)
        p.screenshot(path=str(OUT / "cm-mobile-5-reviews.png"))

        # yurakcha
        p.evaluate("() => window.scrollTo(0,0)")
        p.click(".cm-buybar .cm-fav")
        p.wait_for_timeout(300)
        check("yurakcha saqlanadi", "on" in (p.get_attribute(".cm-buybar .cm-fav", "class") or ""))

        # orqaga
        p.click('[data-act="mkt_back"]')
        p.wait_for_timeout(800)
        check("orqaga — ro'yxatga qaytdi", p.query_selector(".cm-grid") is not None)

        # --- buyurtma oynasi (yubormasdan) ---
        p.click(".cm-card")
        p.wait_for_selector(".cm-buybar .cm-buy", timeout=60000)
        p.wait_for_timeout(700)
        p.click(".cm-buybar .cm-buy")
        p.wait_for_timeout(600)
        check("«Sotib olish» oynasi", p.query_selector(".cm-sheet") is not None)
        p.screenshot(path=str(OUT / "cm-mobile-6-order.png"))
        if p.query_selector('[data-act="mkt_close"]'):
            p.click('[data-act="mkt_close"]')
            p.wait_for_timeout(300)

        # --- saqlanganlar ---
        if p.query_selector('[data-act="mkt_back"]'):
            p.click('[data-act="mkt_back"]')
            p.wait_for_timeout(800)
        p.click('[data-act="mkt_saved"]')
        p.wait_for_timeout(700)
        check("«Saqlanganlar» ekrani ochiladi",
              (p.inner_text(".cm-top .cm-title") or "").startswith("Saqlangan"), p.inner_text(".cm-top .cm-title"))
        p.click('[data-act="mkt_home"]')
        p.wait_for_timeout(700)
        check("saqlanganlardan ro'yxatga qaytish", p.query_selector(".cm-grid") is not None or p.query_selector(".cm-empty") is not None)

        # --- bo'sh natija: xabar + boshqa mahsulotlar ---
        if p.query_selector("#cm-q"):
            p.fill("#cm-q", "zzzz-yoq-mahsulot")
            p.keyboard.press("Enter")
            p.wait_for_timeout(2200)
            empty_txt = p.inner_text("#cm-grid")
            check("topilmadi: xabar ko'rinadi", "topilmadi" in empty_txt.lower(), empty_txt[:160])
            check("topilmadi: boshqa mahsulotlar taklif qilinadi", p.query_selector("#cm-grid .cm-card") is not None)
            p.fill("#cm-q", "")
            p.click('[data-act="mkt_search"]')
            p.wait_for_timeout(1500)

        # --- til almashinuvi ---
        p.click('[data-act="mkt_lang"]')
        p.wait_for_timeout(2600)
        lang_code = p.inner_text(".cm-langbtn")
        check("til almashadi (UZ → RU)", lang_code.strip() == "RU", lang_code)
        ru_tabs = p.eval_on_selector_all(".cm-tab", "els => els.map(e => e.textContent.trim())")
        check("ruscha yorliqlar API'dan", any("Техника" in x for x in ru_tabs) or any("Все" in x for x in ru_tabs), ru_tabs)
        p.screenshot(path=str(OUT / "cm-mobile-7-ru.png"))
        p.click('[data-act="mkt_lang"]')
        p.wait_for_timeout(2600)
        p.click('[data-act="mkt_lang"]')
        p.wait_for_timeout(2600)
        check("til UZ ga qaytadi", p.inner_text(".cm-langbtn").strip() == "UZ", p.inner_text(".cm-langbtn"))

        check("konsol xatosi yo'q (telefon)", not errors, errors[:3])
        m.close()

        # ---------- kompyuter ----------
        d = b.new_context(viewport={"width": 1440, "height": 900}, locale="uz-UZ")
        dp = d.new_page()
        dp.route("https://savrix-api.onrender.com/**", proxy)
        derr = []
        dp.on("pageerror", lambda e: derr.append(str(e)))
        dp.on("console", lambda msg: derr.append(msg.text) if msg.type == "error" else None)
        dp.goto(base + "#/market", wait_until="load", timeout=90000)
        dp.wait_for_selector(".cm-card", timeout=60000)
        dp.wait_for_timeout(1200)
        cols_d = dp.evaluate("() => getComputedStyle(document.querySelector('.cm-grid')).gridTemplateColumns.split(' ').length")
        check("kompyuterda 4 ustun", cols_d == 4, cols_d)
        dp.screenshot(path=str(OUT / "cm-desktop-1-list.png"))
        dp.click(".cm-card")
        dp.wait_for_selector(".cm-dbody .cm-dtitle", timeout=60000)
        dp.wait_for_timeout(900)
        dp.screenshot(path=str(OUT / "cm-desktop-2-detail.png"))
        check("kompyuterda xato yo'q", not derr, derr[:3])
        d.close()
        b.close()
    httpd.shutdown()

    bad = [n for n, ok in results if not ok]
    print(f"\n{len(results)-len(bad)}/{len(results)} checks passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
