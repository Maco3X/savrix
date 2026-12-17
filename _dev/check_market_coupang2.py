#!/usr/bin/env python3
"""SAVRIX Bozor — Coupang 5 tab tekshiruvi (2026-12-04).

Mahalliy `index.html` ko'tariladi, jonli `/api/v1/public/...` (savrix-api.onrender.com)
ma'lumoti bilan: Bosh sahifa (banner, kategoriya ikonkalari, gorizontal bo'limlar,
tavsiya to'ri), Bo'limlar, Qidiruv, Savat, Kabinet va pastdagi 5 tab paneli.

Buyurtma **mock** javob bilan sinaladi — jonli do'konlarga sinov buyurtmasi
yuborilmaydi (`POST /stores/<slug>/orders` to'liq to'siladi va 201 qaytaradi).

Telefon (390x844) va kompyuter (1440x900). Skrinshotlar `preview/cp2-*.png`.
"""
from __future__ import annotations

import json
import os
import pathlib
import sys
import threading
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
PORT = int(os.environ.get("MKT_PORT", "8071"))
ORDER_POSTS = []  # mock: nechta buyurtma so'rovi keldi

results = []


def check(name, cond, extra=""):
    results.append((name, bool(cond)))
    print(("OK  " if cond else "FAIL") + " " + name + ("" if cond else "  :: " + str(extra)[:320]), flush=True)


def serve():
    handler = lambda *a, **kw: SimpleHTTPRequestHandler(*a, directory=str(HERE), **kw)  # noqa: E731
    httpd = ThreadingHTTPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def proxy(route):
    req = route.request
    url = req.url
    # Buyurtma: faqat MOCK javob (jonli do'konga yozilmaydi)
    if req.method == "POST" and "/api/v1/public/stores/" in url and url.rstrip("/").endswith("/orders"):
        ORDER_POSTS.append({"url": url, "body": req.post_data})
        n = len(ORDER_POSTS)
        body = json.dumps({
            "ok": True, "order_code": "SVX-TEST%d" % n, "status": "NEW",
            "payment_status": "unpaid", "total": 42000, "discount": 0, "points_used": 0,
            "store": {"name": "Test store", "phone": "+998900000000", "slug": "maco-store"},
        }).encode()
        route.fulfill(status=201, body=body, headers={"content-type": "application/json",
                                                     "access-control-allow-origin": "*"})
        return
    if req.method == "OPTIONS":
        route.fulfill(status=204, body=b"", headers={
            "access-control-allow-origin": "*",
            "access-control-allow-headers": "*",
            "access-control-allow-methods": "GET,POST,PATCH,DELETE,OPTIONS",
        })
        return
    headers = {k: v for k, v in req.headers.items() if k.lower() not in ("host", "content-length", "origin", "referer")}
    try:
        r = httpx.request(req.method, url, headers=headers,
                          content=req.post_data.encode() if req.post_data else None, timeout=90)
        ctype = r.headers.get("content-type", "application/json")
        route.fulfill(status=r.status_code, body=r.content,
                      headers={"content-type": ctype, "access-control-allow-origin": "*"})
    except Exception:
        route.abort()


PALETTE = {"rgb(8, 10, 14)", "rgb(14, 17, 22)", "rgb(20, 24, 31)", "rgb(27, 32, 41)",
           "rgb(52, 211, 153)", "rgb(16, 185, 129)", "rgb(4, 35, 26)", "rgb(237, 239, 243)",
           "rgb(178, 186, 199)", "rgb(138, 148, 163)", "rgb(106, 115, 130)"}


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
        p.wait_for_timeout(1400)

        # --- Bosh sahifa ---
        check("bosh sahifa ochildi (kirishsiz)", p.query_selector(".cm-home") is not None)
        check("banner karuseli", p.query_selector_all(".cm-bn") and len(p.query_selector_all(".cm-bn")) >= 2,
              len(p.query_selector_all(".cm-bn")))
        check("bannerda haqiqiy son", "mahsulot" in p.inner_text(".cm-bn").lower(), p.inner_text(".cm-bn")[:120])
        tiles = p.eval_on_selector_all(".cm-cattile", "els => els.map(e => e.textContent.trim())")
        check("kategoriya ikonkalari (>=6)", len(tiles) >= 6, tiles)
        check("gorizontal bo'limlar", len(p.query_selector_all(".cm-rail")) >= 2,
              len(p.query_selector_all(".cm-rail")))
        check("tavsiya to'ri", len(p.query_selector_all(".cm-rec-sec .cm-card")) > 0,
              len(p.query_selector_all(".cm-rec-sec .cm-card")))
        navs = p.eval_on_selector_all(".cm-nav-btn .cm-nav-lb", "els => els.map(e => e.textContent.trim())")
        check("pastda 5 tab", len(navs) == 5, navs)
        check("tab nomlari", navs == ["Bosh sahifa", "Bo'limlar", "Qidiruv", "Savat", "Kabinet"], navs)
        cols = p.evaluate("() => getComputedStyle(document.querySelector('.cm-rec-sec .cm-grid')).gridTemplateColumns.split(' ').length")
        check("telefonda 2 ustun", cols == 2, cols)
        nav_rect = p.evaluate("() => { const r = document.querySelector('.cm-nav').getBoundingClientRect(); return [r.bottom, window.innerHeight]; }")
        check("tab paneli ekran pastida", abs(nav_rect[0] - nav_rect[1]) < 3, nav_rect)
        hscroll = p.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
        check("gorizontal siljish yo'q (bosh)", hscroll <= 1, hscroll)
        p.screenshot(path=str(OUT / "cp2-mobile-1-home.png"))

        # --- Bo'limlar ---
        p.click('.cm-nav-btn[data-id="browse"]')
        p.wait_for_selector(".cm-brstage", timeout=20000)
        p.wait_for_timeout(1600)
        left = p.eval_on_selector_all(".cm-brl-item span", "els => els.map(e => e.textContent.trim())")
        check("Bo'limlar: chap ustun", len(left) >= 3, left)
        subs = p.eval_on_selector_all(".cm-subtile-b", "els => els.map(e => e.textContent.trim())")
        check("Bo'limlar: o'ngda kenja bo'limlar", len(subs) >= 2, subs)
        check("kenja bo'limda son bor", any("mahsulot" in (x or "") for x in
              p.eval_on_selector_all(".cm-subtile-n", "els => els.map(e => e.textContent.trim())")),
              p.eval_on_selector_all(".cm-subtile-n", "els => els.map(e => e.textContent.trim())"))
        hscroll = p.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
        check("gorizontal siljish yo'q (bo'limlar)", hscroll <= 1, hscroll)
        p.screenshot(path=str(OUT / "cp2-mobile-2-browse.png"))
        p.click(".cm-subtile:not(.all)")
        p.wait_for_timeout(2200)
        check("kenja bo'lim bosilganda ro'yxat", "/market/list" in p.url, p.url)
        check("ro'yxat sarlavhasi", p.query_selector(".cm-list .cm-title") is not None)

        # --- Qidiruv ---
        p.click('.cm-nav-btn[data-id="search"]')
        p.wait_for_selector("#cm-q", timeout=20000)
        p.fill("#cm-q", "iPhone")
        p.press("#cm-q", "Enter")
        p.wait_for_timeout(2500)
        check("qidiruv natijasi", len(p.query_selector_all(".cm-card")) > 0,
              len(p.query_selector_all(".cm-card")))
        sort_chips = p.eval_on_selector_all("#cm-chips .cm-chip", "els => els.map(e => e.textContent.trim())")
        check("saralash chiplari (5)", len(sort_chips) == 5, sort_chips)
        p.screenshot(path=str(OUT / "cp2-mobile-3-search.png"))
        recent = p.evaluate("() => localStorage.getItem('asa.mkt.recent')")
        check("oxirgi qidiruv saqlandi", recent and "iPhone" in recent, recent)

        # --- Savat: kartadan qo'shish ---
        p.click('.cm-nav-btn[data-id="home"]')
        p.wait_for_selector(".cm-rec-sec .cm-card", timeout=30000)
        p.wait_for_timeout(600)
        p.click(".cm-rec-sec .cm-card-cart")
        p.wait_for_timeout(700)
        badge = p.query_selector(".cm-nav-btn[data-id='cart'] .cm-nav-badge")
        check("savat belgisi paydo bo'ldi", badge is not None and badge.inner_text().strip() == "1",
              badge.inner_text() if badge else None)
        cart_ls = p.evaluate("() => localStorage.getItem('asa.mkt.cart')")
        check("savat localStorage'da", cart_ls and "pid" in cart_ls, (cart_ls or "")[:160])

        p.click('.cm-nav-btn[data-id="cart"]')
        p.wait_for_selector(".cm-cgroup", timeout=20000)
        p.wait_for_timeout(500)
        check("savat: do'kon guruhi", p.query_selector(".cm-cg-h b") is not None)
        check("savat: jami satri", p.query_selector(".cm-cartbar") is not None)
        total_before = p.inner_text(".cm-cart-sum b")
        p.click('.cm-stepper [data-v="1"]')
        p.wait_for_timeout(400)
        qty = p.inner_text(".cm-stepper b").strip()
        check("miqdor + ishlaydi", qty == "2", qty)
        check("jami o'zgardi", p.inner_text(".cm-cart-sum b") != total_before,
              (total_before, p.inner_text(".cm-cart-sum b")))
        p.screenshot(path=str(OUT / "cp2-mobile-4-cart.png"))

        # --- Buyurtma: MOCK javob ---
        p.click('[data-act="mkt_cart_order"]')
        p.wait_for_selector("#cm-cname", timeout=15000)
        p.fill("#cm-cname", "Test Xaridor")
        p.fill("#cm-cphone", "+998901234567")
        p.fill("#cm-caddr", "Pohang, test manzil")
        p.click('[data-act="mkt_cart_send"]')
        p.wait_for_timeout(2500)
        check("buyurtma so'rovi yuborildi (mock)", len(ORDER_POSTS) == 1, len(ORDER_POSTS))
        if ORDER_POSTS:
            body = json.loads(ORDER_POSTS[0]["body"])
            check("buyurtmada variant_id bor", all("variant_id" in i for i in body["items"]), body["items"])
            check("buyurtmada qty=2", body["items"][0]["qty"] == 2, body["items"])
        oktext = p.query_selector(".cm-okbox")
        check("buyurtma kodi ko'rindi", oktext is not None and "SVX-TEST1" in oktext.inner_text(),
              oktext.inner_text() if oktext else None)
        p.screenshot(path=str(OUT / "cp2-mobile-5-order-done.png"))
        p.click('[data-act="mkt_close"]')
        p.wait_for_timeout(500)
        check("savat bo'shadi", p.query_selector(".cm-cart-empty") is not None)

        # --- Kabinet ---
        p.click('.cm-nav-btn[data-id="me"]')
        p.wait_for_selector(".cm-mepage", timeout=20000)
        p.wait_for_timeout(700)
        check("Kabinet: do'kon ochish kartasi", p.query_selector(".cm-storecard") is not None)
        check("Kabinet: «Do'kon ochish» tugmasi",
              "Do'kon ochish" in p.inner_text(".cm-storecard"), p.inner_text(".cm-storecard")[:120])
        p.click('[data-act="mkt_orders_toggle"]')
        p.wait_for_timeout(600)
        check("Kabinet: buyurtmalar ro'yxati", p.query_selector(".cm-orderrow") is not None)
        check("Kabinet: buyurtma kodi", "SVX-TEST1" in p.inner_text(".cm-orders"), p.inner_text(".cm-orders")[:160])
        lang_btns = p.eval_on_selector_all(".cm-langbtn2", "els => els.map(e => e.textContent.trim())")
        check("Kabinet: til tanlovi", lang_btns == ["UZ", "RU", "EN"], lang_btns)
        p.screenshot(path=str(OUT / "cp2-mobile-6-me.png"))

        # do'kon ochish oynasi (guest)
        p.click('[data-act="mkt_store_open"]')
        p.wait_for_selector(".cm-storelist", timeout=15000)
        check("do'kon ochish oynasi", "Do'kon ochish" in p.inner_text(".modal-h"), p.inner_text(".modal-h")[:100])
        check("ro'yxatdan o'tishga olib boradi", p.query_selector('[data-act="mkt_store_login"]') is not None)
        p.screenshot(path=str(OUT / "cp2-mobile-7-store.png"))
        p.click('[data-act="mkt_close"]')

        # --- Mahsulot sahifasi: Savatga + Sotib olish ---
        p.click('.cm-nav-btn[data-id="home"]')
        p.wait_for_selector(".cm-rec-sec .cm-card", timeout=30000)
        p.wait_for_timeout(500)
        p.click(".cm-rec-sec .cm-card .cm-name")
        p.wait_for_selector(".cm-dbody .cm-dtitle", timeout=60000)
        p.wait_for_timeout(900)
        check("mahsulot: «Savatga»", p.query_selector(".cm-cartbtn") is not None)
        check("mahsulot: «Sotib olish»", p.query_selector(".cm-buy") is not None)
        p.screenshot(path=str(OUT / "cp2-mobile-8-detail.png"))
        p.click(".cm-cartbtn")
        p.wait_for_timeout(700)
        badge = p.query_selector(".cm-top .cm-dcart i")
        check("mahsulotdan savatga tushdi", badge is not None and badge.inner_text().strip() == "1",
              badge.inner_text() if badge else None)

        # --- Rus tili (3 tilda matn) ---
        p.click(".cm-top .cm-dcart")
        p.wait_for_selector(".cm-cartpage", timeout=20000)
        p.wait_for_timeout(600)
        check("sarlavhadan savatga o'tish", p.query_selector(".cm-cgroup") is not None)
        p.click('.cm-nav-btn[data-id="me"]')
        p.wait_for_selector(".cm-langbtn2", timeout=20000)
        p.click('.cm-langbtn2[data-v="ru"]')
        p.wait_for_timeout(2600)
        ru = p.inner_text(".cm-nav")
        check("rus tilida tablar", "Корзина" in ru, ru[:120])
        p.click('.cm-langbtn2[data-v="uz"]')
        p.wait_for_timeout(2600)

        # palitra
        colors = p.evaluate("""() => {
          const out = [];
          document.querySelectorAll('.cm-nav, .cm-nav-btn, .cm-account, .cm-merows, .cm-storecard, .cm-me-ic').forEach(el => {
            const s = getComputedStyle(el);
            out.push(s.backgroundColor, s.color, s.borderTopColor);
          });
          return Array.from(new Set(out)).filter(c => c && c !== 'rgba(0, 0, 0, 0)' && c !== 'transparent');
        }""")
        def srgb_tuple(c):
            # color(srgb 0.05 0.06 0.08 / 0.94) -> (13, 17, 22)
            body = c[len("color(srgb"):].rstrip(")").split("/")[0].split()
            return tuple(round(float(x) * 255) for x in body[:3])

        weird = []
        for c in colors:
            if c.startswith("color(srgb"):
                nums = srgb_tuple(c)
                r, g, bl = nums
                emerald = g > 120 and g > r + 40 and bl + 40 > r
                dark = max(nums) < 70
                light = min(nums) > 130
                if not (emerald or dark or light):
                    weird.append(c)
            elif c.startswith("rgb("):
                nums = [int(float(x)) for x in c[c.find("(") + 1:c.find(")")].split(",")[:3]]
                r, g, bl = nums
                emerald = g > 120 and g > r + 40 and bl + 40 > r
                dark = max(nums) < 70
                light = min(nums) > 130
                if not (emerald or dark or light):
                    weird.append(c)
            elif c.startswith("color("):
                weird.append(c)
        check("faqat SAVRIX palitrasi", not weird, weird[:6])

        check("konsol xatosi yo'q (telefon)", not errors, errors[:3])
        m.close()

        # ---------- kompyuter ----------
        errors.clear()
        d = b.new_context(viewport={"width": 1440, "height": 900}, locale="uz-UZ")
        dp = d.new_page()
        dp.route("https://savrix-api.onrender.com/**", proxy)
        dp.on("pageerror", lambda e: errors.append(str(e)))
        dp.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
        dp.goto(base + "#/market", wait_until="load", timeout=90000)
        dp.wait_for_selector(".cm-rec-sec .cm-card", timeout=60000)
        dp.wait_for_timeout(1400)
        cols_d = dp.evaluate("() => getComputedStyle(document.querySelector('.cm-rec-sec .cm-grid')).gridTemplateColumns.split(' ').length")
        check("kompyuterda 4 ustun", cols_d == 4, cols_d)
        check("kompyuterda tab paneli markazda", dp.evaluate(
            "() => { const r = document.querySelector('.cm-nav').getBoundingClientRect(); return r.width < 700; }"), True)
        dp.screenshot(path=str(OUT / "cp2-desktop-1-home.png"))
        dp.click('.cm-nav-btn[data-id="browse"]')
        dp.wait_for_selector(".cm-brstage", timeout=20000)
        dp.wait_for_timeout(1500)
        dp.screenshot(path=str(OUT / "cp2-desktop-2-browse.png"))
        dp.click('.cm-nav-btn[data-id="cart"]')
        dp.wait_for_timeout(900)
        dp.screenshot(path=str(OUT / "cp2-desktop-3-cart.png"))
        dp.click('.cm-nav-btn[data-id="me"]')
        dp.wait_for_timeout(900)
        dp.screenshot(path=str(OUT / "cp2-desktop-4-me.png"))
        hscroll_d = dp.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
        check("kompyuterda gorizontal siljish yo'q", hscroll_d <= 1, hscroll_d)
        check("kompyuterda xato yo'q", not errors, errors[:3])
        d.close()
        b.close()
    httpd.shutdown()

    bad = [n for n, ok in results if not ok]
    print(f"\n{len(results)-len(bad)}/{len(results)} checks passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
