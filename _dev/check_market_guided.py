#!/usr/bin/env python3
"""18 va 33-topshiriqlar — ommaviy bozor (#/market) ni to'liq tekshiradi.

Mahalliy backend (uvicorn + SQLite) ko'tariladi, unda haqiqiy do'kon, mahsulot,
to'langan buyurtma, 5 yulduzli sharh va narx pasayishi yaratiladi. Sahifa
`index.html#/market` dan ochiladi; brauzerdagi `savrix-api.onrender.com`
so'rovlari shu mahalliy serverga yo'naltiriladi (CORS muammosi yo'q).

Tekshiriladi: kategoriya -> AI savollari -> natijalar, «nechta sotilgan»,
5 yulduzli reyting, sharhlar (tasdiqlangan xarid), sharh yozish, shikoyat va
**faqat pasayganda** ko'rinadigan «Narx pasaydi» belgisi.
"""

from __future__ import annotations

import os
import pathlib
import sqlite3
import subprocess
import sys
import tempfile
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

import httpx  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / "preview"
OUT.mkdir(exist_ok=True)
BACKEND = (HERE.parent / "savrix-backend").resolve()
API_PORT = 8041
SITE_PORT = 8042
API_LOCAL = f"http://127.0.0.1:{API_PORT}"
API_LIVE = "https://savrix-api.onrender.com"
DB_PATH = pathlib.Path(tempfile.mkdtemp(prefix="mkt-check-")) / "market.db"

results: list[tuple[str, bool, str]] = []


def check(name, cond, extra=""):
    results.append((name, bool(cond), str(extra)))
    print(("OK  " if cond else "FAIL") + " " + name + ("" if cond else "  :: " + str(extra)[:220]), flush=True)


def wait_api(timeout=90):
    end = time.time() + timeout
    while time.time() < end:
        try:
            if httpx.get(f"{API_LOCAL}/health", timeout=3).status_code == 200:
                return True
        except httpx.HTTPError:
            pass
        time.sleep(1)
    return False


def seed():
    """Haqiqiy do'kon + mahsulot + to'langan buyurtma + sharh."""
    c = httpx.Client(base_url=API_LOCAL, timeout=40)
    reg = c.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Market Test",
            "password": "secret12345",
            "email": "market@example.com",
            "store_name": "Bozor Do'koni",
        },
    )
    reg.raise_for_status()
    data = reg.json()
    token, code = data["access_token"], data["active_store"]
    # tarifni to'g'ridan-to'g'ri yoqamiz (to'lov oqimisiz) — SQLite faylida
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "update stores set plan='start', subscription_ends_at=datetime('now','+30 day') where store_code=?",
            (code,),
        )
    h = {"Authorization": f"Bearer {token}", "X-Store-Code": code}
    me = c.get("/api/v1/auth/me", headers=h).json()
    slug = me["stores"][0].get("slug")
    if not slug:
        slug = c.get(f"/api/v1/stores/{code}", headers=h).json()["slug"]

    shoe = c.post(
        "/api/v1/products",
        json={"name": "Qora krossovka", "price": "300000", "stock_qty": 8, "category": "Oyoq kiyimlari",
              "description": "Yengil sport krossovkasi."},
        headers=h,
    ).json()
    phone = c.post(
        "/api/v1/products",
        json={"name": "Samsung A55", "price": "3000000", "stock_qty": 5, "category": "Telefonlar"},
        headers=h,
    ).json()

    order = c.post(
        f"/api/v1/public/stores/{slug}/orders",
        json={"items": [{"product_id": shoe["id"], "qty": 2}], "name": "Dilnoza A.",
              "phone": "+998901112233", "payment_method": "cash", "delivery_method": "pickup"},
    )
    order.raise_for_status()
    order_code = order.json()["order_code"]
    paid = c.patch(f"/api/v1/orders/{order_code}", json={"payment_status": "paid"}, headers=h)
    paid.raise_for_status()

    review = c.post(
        f"/api/v1/public/stores/{slug}/reviews",
        json={"product_id": shoe["id"], "order_code": order_code, "rating": 5,
              "text": "Juda yaxshi, tez yetkazdi.", "name": "Dilnoza A."},
    )
    review.raise_for_status()

    # ilovadan sharh yozish uchun alohida to'langan buyurtma
    order2 = c.post(
        f"/api/v1/public/stores/{slug}/orders",
        json={"items": [{"product_id": shoe["id"], "qty": 1}], "name": "Sardor B.",
              "phone": "+998905556677", "payment_method": "cash", "delivery_method": "pickup"},
    )
    order2.raise_for_status()
    order_code2 = order2.json()["order_code"]
    c.patch(f"/api/v1/orders/{order_code2}", json={"payment_status": "paid"}, headers=h).raise_for_status()

    # ikki rasmlik mahsulot — galereya nuqtalari uchun
    png_red = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
    png_blue = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
    gallery = c.post(
        "/api/v1/products",
        json={"name": "Ikki rasmlik krossovka", "price": "150000", "stock_qty": 4,
              "category": "Oyoq kiyimlari", "images": [png_red, png_blue]},
        headers=h,
    )
    gallery.raise_for_status()

    # narx pasayishi (krossovka) va narx ko'tarilishi (telefon)
    c.patch(f"/api/v1/products/{shoe['id']}", json={"price": "250000"}, headers=h).raise_for_status()
    c.patch(f"/api/v1/products/{phone['id']}", json={"price": "3500000"}, headers=h).raise_for_status()
    return {"token": token, "code": code, "slug": slug, "order_code": order_code,
            "order_code2": order_code2, "shoe": shoe, "phone": phone}


def main() -> int:
    env = dict(os.environ)
    env.update({
        "APP_ENV": "development",
        "DATABASE_URL": f"sqlite:///{DB_PATH}",
        "AUTO_CREATE_TABLES": "true",
        "JWT_SECRET": "market-check-secret-0123456789abcdef",
        "TELEGRAM_BOT_TOKEN": "",
        "EMAIL_FROM": "",
    })
    backend = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(API_PORT), "--log-level", "warning"],
        cwd=str(BACKEND), env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    handler = lambda *a, **k: SimpleHTTPRequestHandler(*a, directory=str(HERE), **k)  # pragma: no cover
    handler = __import__("functools").partial(SimpleHTTPRequestHandler, directory=str(HERE))
    handler.log_message = lambda *a, **k: None
    site = ThreadingHTTPServer(("127.0.0.1", SITE_PORT), handler)
    threading.Thread(target=site.serve_forever, daemon=True).start()

    try:
        if not wait_api():
            print("backend ko'tarilmadi")
            return 2
        data = seed()
        print("seed:", data["slug"], data["order_code"], flush=True)

        def proxy(route):
            req = route.request
            target = req.url.replace(API_LIVE, API_LOCAL)
            resp = route.fetch(url=target)
            headers = dict(resp.headers)
            headers["access-control-allow-origin"] = "*"
            route.fulfill(response=resp, headers=headers)

        page_url = f"http://127.0.0.1:{SITE_PORT}/index.html#/market"
        with sync_playwright() as pw:
            browser = pw.chromium.launch(args=["--no-sandbox"])
            page = browser.new_page(viewport={"width": 1440, "height": 1000}, locale="uz-UZ")
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.route(f"{API_LIVE}/**", proxy)
            page.goto(page_url, wait_until="load", timeout=60000)
            page.wait_for_selector(".cm-card", timeout=40000)
            page.wait_for_timeout(1200)

            def cards_text():
                return "\n".join(page.eval_on_selector_all(".cm-card", "els => els.map(e => e.innerText)"))

            check("sahifa ochildi, kirish talab qilinmaydi", page.query_selector(".cm-top") is not None)
            check("eski bosqichma-bosqich ustasi olib tashlangan",
                  page.query_selector(".mkt-q") is None and page.query_selector(".mkt-cat") is None and page.query_selector(".mkt-hero") is None)
            check("mahsulotlar darhol ko'rinadi (to'r birinchi ekranda)",
                  page.eval_on_selector_all(".cm-card", "els => els.length") >= 2)
            check("telefonda 2 ustun / katta ekranda 4 ustun (1440)",
                  page.evaluate("() => getComputedStyle(document.querySelector('.cm-grid')).gridTemplateColumns.split(' ').length") == 4)
            # 5 tab: Bo'limlar ekrani — chapda asosiy, o'ngda kenja bo'limlar
            page.click('.cm-nav-btn[data-id="browse"]')
            page.wait_for_selector(".cm-brstage", timeout=20000)
            page.wait_for_timeout(1600)
            left = page.eval_on_selector_all(".cm-brl-item span", "els => els.map(e => e.textContent.trim())")
            check("Bo'limlar: Kiyim va Texnika",
                  any(x.startswith("Kiyim") for x in left) and any(x.startswith("Texnika") for x in left), left)
            page.click('.cm-brl-item[data-id="clothing"]')
            page.wait_for_timeout(1500)
            subs = page.eval_on_selector_all(".cm-subtile-b", "els => els.map(e => e.textContent.trim())")
            check("kenja bo'limlar ko'rinadi", any("Oyoq" in x for x in subs), subs)
            check("bo'sh bo'lim ham «0 mahsulot» bilan ko'rinadi",
                  any("mahsulot" in x for x in
                      page.eval_on_selector_all(".cm-subtile-n", "els => els.map(e => e.textContent.trim())")))
            page.screenshot(path=str(OUT / "mkt-1-browse-1440.png"))

            page.click(".cm-subtile.all")
            page.wait_for_timeout(2000)
            body = cards_text()
            check("kiyim bo'limida krossovka", "Qora krossovka" in body, body[:200])
            check("kartada sotilgan soni", "sotilgan" in body, body[:200])
            check("kartada reyting yulduzi", page.query_selector(".cm-card .cm-stars i.on") is not None)
            shoe = page.query_selector('.cm-card:has-text("Qora krossovka")')
            stxt = shoe.inner_text() if shoe is not None else ""
            check("chegirma foizi faqat pasayganda", "−17%" in stxt, stxt[:200])
            check("eski narx ustidan chizilgan, yangi narx qalin",
                  "300,000 so'm" in stxt and "250,000 so'm" in stxt, stxt[:200])
            check("mavjudlik belgisi aniq son emas",
                  ("Omborda mavjud" in stxt or "Oz qoldi" in stxt) and "8 dona" not in stxt, stxt[:200])
            page.screenshot(path=str(OUT / "mkt-2-clothing-1440.png"))

            # Texnika bo'limi
            page.click('.cm-nav-btn[data-id="browse"]')
            page.wait_for_selector(".cm-brstage", timeout=20000)
            page.wait_for_timeout(1000)
            page.click('.cm-brl-item[data-id="electronics"]')
            page.wait_for_timeout(1200)
            page.click(".cm-subtile.all")
            page.wait_for_timeout(2000)
            phone = page.query_selector('.cm-card:has-text("Samsung A55")')
            check("texnika bo'limida telefon", phone is not None)
            if phone is not None:
                ptxt = phone.inner_text()
                check("narx ko'tarilganda chegirma belgisi yo'q",
                      phone.query_selector(".cm-pct") is None and phone.query_selector(".cm-old") is None, ptxt[:200])
                check("narx ko'tarilganda faqat joriy narx",
                      "3,500,000" in ptxt and "3,000,000" not in ptxt, ptxt[:200])
            page.screenshot(path=str(OUT / "mkt-3-electronics-1440.png"))

            page.click('[data-act="mkt_deals"]')
            page.wait_for_timeout(1600)
            deals = cards_text()
            check("«Chegirmalar» chipi faqat chegirmali mahsulotni qoldiradi",
                  "Samsung A55" not in deals, deals[:200])
            page.click('[data-act="mkt_deals"]')
            page.wait_for_timeout(1200)

            # Qidiruv tabi: maydon va natijalar
            page.click('.cm-nav-btn[data-id="search"]')
            page.wait_for_selector("#cm-q", timeout=20000)
            page.fill("#cm-q", "krossovka")
            page.keyboard.press("Enter")
            page.wait_for_timeout(2000)
            check("qidiruv topadi", "Qora krossovka" in cards_text(), cards_text()[:200])
            check("oxirgi qidiruv saqlandi",
                  "krossovka" in (page.evaluate("() => localStorage.getItem('asa.mkt.recent')") or ""))

            page.click('.cm-card:has-text("Qora krossovka")')
            page.wait_for_selector(".cm-dbody .cm-dtitle", timeout=40000)
            page.wait_for_timeout(900)
            dtext = page.inner_text(".cm-dbody")
            check("mahsulot sahifasi: sharh ko'rinadi", "Juda yaxshi" in dtext, dtext[:200])
            check("sharhda «Xarid tasdiqlangan» belgisi", "Xarid tasdiqlangan" in dtext)
            check("sharh formasi bor", page.query_selector(".cm-form") is not None)
            check("do'kon havolasi", page.query_selector(".cm-storelink") is not None)
            check("yetkazish kartasi", page.query_selector(".cm-delivcard") is not None)
            check("pastdagi doimiy «Sotib olish» paneli", page.query_selector(".cm-buybar .cm-buy") is not None)
            check("mahsulot manzili almashadi", "/market/p/" in page.url, page.url)
            page.screenshot(path=str(OUT / "mkt-4-detail-1440.png"))

            page.fill("#cm-rev-order", "SVX-00000")
            page.click('[data-act="mkt_review_send"]')
            page.wait_for_timeout(1300)
            check("begona buyurtma kodi bilan sharh rad etiladi",
                  "⚠️" in page.inner_text("#cm-reviews"), page.inner_text("#cm-reviews")[:200])

            page.fill("#cm-rev-order", data["order_code2"])
            page.fill("#cm-rev-text", "Yana olaman, rahmat!")
            page.click('[data-act="mkt_review_send"]')
            page.wait_for_timeout(1800)
            check("haqiqiy xaridor sharh qoldira oladi", "Rahmat!" in page.inner_text("#cm-reviews"))
            page.screenshot(path=str(OUT / "mkt-5-review-1440.png"))

            page.click('[data-act="mkt_report"]')
            page.wait_for_timeout(1000)
            check("shikoyat tugmasi ishlaydi", "Shikoyat yuborildi" in page.inner_text("#cm-reviews"),
                  page.inner_text("#cm-reviews")[:200])

            # galereya: ikki rasmlik mahsulotda nuqtalar va siljish
            page.click('[data-act="mkt_back"]')
            page.wait_for_timeout(700)
            page.fill("#cm-q", "Ikki rasmlik")
            page.keyboard.press("Enter")
            page.wait_for_timeout(1800)
            if page.query_selector('.cm-card:has-text("Ikki rasmlik")') is not None:
                page.click('.cm-card:has-text("Ikki rasmlik")')
                page.wait_for_selector(".cm-dtitle", timeout=30000)
                page.wait_for_timeout(900)
                check("galereya: 2 nuqta", len(page.query_selector_all(".cm-gdot")) == 2,
                      len(page.query_selector_all(".cm-gdot")))
                page.evaluate("() => window.scrollTo(0, 0)")
                page.wait_for_timeout(300)
                page.screenshot(path=str(OUT / "mkt-6a-gallery-before.png"))
                page.click('.cm-gdot[data-v="1"]')
                page.wait_for_timeout(700)
                left = page.evaluate("() => document.querySelector('#cm-gtrack').scrollLeft")
                check("nuqta bosilganda rasm siljiydi", left > 10, left)
                page.screenshot(path=str(OUT / "mkt-6-gallery-1440.png"))
                page.click('[data-act="mkt_back"]')
                page.wait_for_timeout(700)
            else:
                check("galereya: ikki rasmlik mahsulot topildi", False, "karta yo'q")

            # buyurtma oynasi: tekshiruv xatosi va haqiqiy buyurtma (mahalliy backend)
            page.fill("#cm-q", "Qora krossovka")
            page.keyboard.press("Enter")
            page.wait_for_timeout(1600)
            page.click('.cm-card:has-text("Qora krossovka")')
            page.wait_for_selector(".cm-buybar .cm-buy", timeout=30000)
            page.wait_for_timeout(700)
            page.click(".cm-buybar .cm-buy")
            page.wait_for_timeout(700)
            check("«Sotib olish» buyurtma oynasini ochadi", page.query_selector(".cm-sheet") is not None)
            if page.query_selector(".cm-sheet") is not None:
                sheet = page.inner_text(".cm-sheet")
                check("oynada to'lov/yetkazish izohi", "do'kon" in sheet.lower(), sheet[:200])
                page.click('[data-act="mkt_order_send"]')
                page.wait_for_timeout(700)
                check("ism/telefon bo'sh bo'lsa buyurtma yuborilmaydi",
                      "Ismingizni kiriting" in page.inner_text(".cm-sheet"), page.inner_text(".cm-sheet")[:160])
                page.fill("#cm-oname", "Bozor Mijoz")
                page.fill("#cm-ophone", "+998901234567")
                page.fill("#cm-oaddr", "Pohang, Jukdo-dong 1")
                page.screenshot(path=str(OUT / "mkt-6-order-1440.png"))
                page.click('[data-act="mkt_order_send"]')
                page.wait_for_timeout(2500)
                done = page.inner_text(".cm-sheet") if page.query_selector(".cm-sheet") else ""
                check("buyurtma serverga tushadi (kod qaytadi)", "Kodi:" in done, done[:200])
                if "Kodi:" in done:
                    code = done.split("Kodi:")[1].split(".")[0].strip()
                    probe = httpx.get(f"{API_LOCAL}/api/v1/public/meta", timeout=20)
                    check("server javob beradi", probe.status_code == 200, probe.status_code)
                    check("buyurtma kodi haqiqiy ko'rinishda", "-" in code and len(code) >= 6, code)
                page.click('[data-act="mkt_close"]')
                page.wait_for_timeout(300)

            # telefon (390) ko'rinishi — sahifa yangidan ochiladi
            page.set_viewport_size({"width": 390, "height": 844})
            page.goto(page_url, wait_until="load", timeout=60000)
            page.wait_for_selector(".cm-card", timeout=40000)
            page.wait_for_timeout(1200)
            check("390: gorizontal siljish yo'q",
                  page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth") == 0)
            check("390: 2 ustun",
                  page.evaluate("() => getComputedStyle(document.querySelector('.cm-grid')).gridTemplateColumns.split(' ').length") == 2)
            page.screenshot(path=str(OUT / "mkt-7-mobile-390.png"))

            check("konsol xatosi yo'q", not errors, errors[:3])
            browser.close()
    finally:
        backend.terminate()
        try:
            backend.wait(timeout=10)
        except Exception:
            backend.kill()
        site.shutdown()

    failed = [name for name, ok, _e in results if not ok]
    print(f"\n{len(results) - len(failed)}/{len(results)} checks passed")
    if failed:
        print("failed:", failed)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
