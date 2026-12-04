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
            page.wait_for_timeout(1800)

            check("sahifa ochildi, kirish talab qilinmaydi", page.query_selector(".mkt-hero") is not None)
            cats = page.eval_on_selector_all(".mkt-cat b", "els => els.map(e => e.textContent)")
            check("1-qadam: kategoriyalar (Kiyim, Texnika, ...)", "Kiyim" in cats and "Texnika" in cats, cats)
            page.screenshot(path=str(OUT / "mkt-1-categories-1440.png"))

            page.click('[data-act="mkt_cat"][data-id="clothing"]')
            page.wait_for_timeout(500)
            qs = page.eval_on_selector_all(".mkt-q > b", "els => els.map(e => e.textContent)")
            check("2-qadam: kiyim uchun 5 savol", len(qs) == 5, qs)
            check("savollar: kim uchun / uslub / o'lcham / rang / budjet",
                  qs[0].startswith("Kim uchun") and qs[1].startswith("Qaysi uslub") and qs[3].startswith("Qaysi rang"), qs)
            page.screenshot(path=str(OUT / "mkt-2-questions-1440.png"))

            page.click('[data-act="mkt_answer"][data-q="for_whom"][data-v="men"]')
            page.wait_for_timeout(250)
            page.click('[data-act="mkt_answer"][data-q="style"][data-v="sport"]')
            page.wait_for_timeout(250)
            page.click('[data-act="mkt_answer"][data-q="size"][data-v="M"]')
            page.wait_for_timeout(250)
            check("tanlangan javob chip'i belgilanadi",
                  page.eval_on_selector_all('.mkt-chip.on[data-q="for_whom"]', "els => els.length") == 1)

            page.click('[data-act="mkt_show"]')
            page.wait_for_timeout(1800)
            cards = page.eval_on_selector_all(".mkt-prod b", "els => els.map(e => e.textContent)")
            check("3-qadam: kiyim bo'limida mahsulot topildi", "Qora krossovka" in cards, cards)
            body = "\n".join(page.eval_on_selector_all(".mkt-prod", "els => els.map(e => e.innerText)"))
            check("kartada «sotilgan» soni", "dona sotilgan" in body, body[:200])
            check("kartada 5 yulduzli reyting", page.query_selector(".mkt-stars i.on") is not None)
            shoe_card = page.query_selector('.mkt-prod:has-text("Qora krossovka")')
            shoe_txt = shoe_card.inner_text() if shoe_card is not None else ""
            check("kartada «Narx pasaydi» faqat pasayganda",
                  page.query_selector(".mkt-prod .mkt-drop") is not None and "Narx pasaydi" in body,
                  body[:160])
            check("eski -> yangi narx ko'rsatiladi",
                  "300,000 so'm" in body and "→" in body and "250,000 so'm" in body and "−17%" in body, body[:300])
            page.evaluate("() => { const c = document.querySelectorAll('.mkt-card'); c[c.length - 1].scrollIntoView({block: 'start'}); }")
            page.wait_for_timeout(400)
            page.screenshot(path=str(OUT / "mkt-3-results-1440.png"))

            # texnika: narx ko'tarilgan telefon — belgi bo'lmasligi kerak
            page.click('[data-act="mkt_reset"]')
            page.wait_for_timeout(400)
            page.click('[data-act="mkt_cat"][data-id="electronics"]')
            page.wait_for_timeout(400)
            page.click('[data-act="mkt_show"]')
            page.wait_for_timeout(1500)
            phone_card = page.query_selector('.mkt-prod:has-text("Samsung A55")')
            check("texnika: telefon topildi", phone_card is not None)
            if phone_card is not None:
                check("narx ko'tarilganda belgi yo'q", phone_card.query_selector(".mkt-drop") is None)
                check("narx ko'tarilganda faqat joriy narx",
                      "Narx pasaydi" not in phone_card.inner_text() and "3,500,000" in phone_card.inner_text(),
                      phone_card.inner_text()[:160])
            page.evaluate("() => { const c = document.querySelectorAll('.mkt-card'); c[c.length - 1].scrollIntoView({block: 'start'}); }")
            page.wait_for_timeout(400)
            page.screenshot(path=str(OUT / "mkt-4-electronics-1440.png"))

            # mahsulot oynasi: sharhlar + sharh yozish + shikoyat
            page.click('[data-act="mkt_reset"]')
            page.wait_for_timeout(300)
            page.fill("#mkt-q", "krossovka")
            page.click('[data-act="mkt_search"]')
            page.wait_for_timeout(1500)
            page.click('.mkt-prod:has-text("Qora krossovka") .mkt-open')
            page.wait_for_timeout(1400)
            modal = page.inner_text(".mkt-detail")
            check("mahsulot oynasi: sharh ko'rinadi", "Juda yaxshi" in modal, modal[:200])
            check("sharhda «Xarid tasdiqlangan» belgisi", "Xarid tasdiqlangan" in modal)
            check("sharh formasi bor", page.query_selector("#mkt-review-form") is not None)
            page.screenshot(path=str(OUT / "mkt-5-detail-1440.png"))

            # noto'g'ri buyurtma kodi — xato xabari
            page.fill("#mkt-rev-order", "SVX-00000")
            page.click('[data-act="mkt_review_send"]')
            page.wait_for_timeout(1200)
            check("begona buyurtma kodi bilan sharh rad etiladi",
                  "⚠️" in page.inner_text(".mkt-detail"), page.inner_text(".mkt-detail")[:200])

            # to'g'ri buyurtma kodi bilan sharh qabul qilinadi
            page.fill("#mkt-rev-order", data["order_code2"])
            page.fill("#mkt-rev-text", "Yana olaman, rahmat!")
            page.click('[data-act="mkt_review_send"]')
            page.wait_for_timeout(1500)
            check("haqiqiy xaridor sharh qoldira oladi", "Rahmat!" in page.inner_text(".mkt-detail"))

            page.click('[data-act="mkt_report"]')
            page.wait_for_timeout(900)
            check("shikoyat tugmasi ishlaydi", "Shikoyat yuborildi" in page.inner_text(".mkt-detail"), page.inner_text(".mkt-detail")[:160])
            page.screenshot(path=str(OUT / "mkt-6-review-1440.png"))
            page.evaluate("() => { closeModal(); }")

            # telefon (390) ko'rinishi — sahifa yangidan ochiladi
            page.set_viewport_size({"width": 390, "height": 844})
            page.goto(page_url, wait_until="load", timeout=60000)
            page.wait_for_timeout(1500)
            page.click('[data-act="mkt_cat"][data-id="clothing"]')
            page.wait_for_timeout(500)
            check("390: gorizontal siljish yo'q",
                  page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth") == 0)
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
