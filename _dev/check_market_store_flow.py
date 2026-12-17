#!/usr/bin/env python3
"""Kabinet -> «Do'kon ochish / Do'konimni boshqarish» oqimi (jonli API, yozuvsiz).

Kirgan do'kon egasi sessiyasi (localStorage token) bilan:
  · Kabinet'da «Do'konimni boshqarish» kartasi va do'konlar ro'yxati,
  · «Do'konlarni boshqarish» -> YouTube Studio uslubidagi do'kon oynasi,
  · oynadagi «+ Yangi do'kon» -> nom/manzil formasi (real `POST /stores` ga ulangan),
  · mehmon uchun «Do'kon ochish» -> kirish/ro'yxatdan o'tish oynasi.

Hech narsa yaratilmaydi va yuborilmaydi: faqat oynalar ochiladi, tugma
bosilmaydi (jonli hisobda soxta do'kon ochilmasin).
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
PORT = int(os.environ.get("SF_PORT", "8091"))
res = []
writes = []


def check(name, cond, extra=""):
    res.append((name, bool(cond)))
    print(("OK  " if cond else "FAIL") + " " + name + ("" if cond else "  :: " + str(extra)[:300]), flush=True)


def serve():
    handler = lambda *a, **kw: SimpleHTTPRequestHandler(*a, directory=str(HERE), **kw)  # noqa: E731
    httpd = ThreadingHTTPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def proxy(route):
    req = route.request
    if req.method in ("POST", "PUT", "PATCH", "DELETE"):
        writes.append((req.method, req.url))  # yozuv bo'lmasligi kerak
    if req.method == "OPTIONS":
        route.fulfill(status=204, body=b"", headers={
            "access-control-allow-origin": "*", "access-control-allow-headers": "*",
            "access-control-allow-methods": "GET,POST,PATCH,DELETE,OPTIONS"})
        return
    headers = {k: v for k, v in req.headers.items() if k.lower() not in ("host", "content-length", "origin", "referer")}
    try:
        r = httpx.request(req.method, req.url, headers=headers,
                          content=req.post_data.encode() if req.post_data else None, timeout=90)
        route.fulfill(status=r.status_code, body=r.content,
                      headers={"content-type": r.headers.get("content-type", "application/json"),
                               "access-control-allow-origin": "*"})
    except Exception:
        route.abort()


def main():
    acc = json.loads((HERE / "switch_test_account.json").read_text(encoding="utf-8"))
    token = acc["token"]
    store = acc["stores"][0]
    httpd = serve()
    base = f"http://127.0.0.1:{PORT}/index.html"
    errors = []
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=["--no-sandbox"])
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, locale="uz-UZ",
                            is_mobile=True, has_touch=True)
        p = ctx.new_page()
        p.on("pageerror", lambda e: errors.append(str(e)))
        # tarifga yopiq GET (`/analytics/overview` -> 402 plan_feature_locked) — bu
        # hisobning tarifi, JS xatosi emas; faqat sahifa xatolari hisoblanadi
        p.on("console", lambda m: errors.append(m.text)
             if m.type == "error" and "Failed to load resource" not in m.text else None)
        p.route("https://savrix-api.onrender.com/**", proxy)
        # kirgan egasi sessiyasi
        p.add_init_script(
            "localStorage.setItem('asa.svx.token', %s);"
            "localStorage.setItem('asa.svx.store', %s);"
            "localStorage.setItem('asa.svx.live', '1');"
            "localStorage.setItem('asa.auth', '1');"
            % (json.dumps(token), json.dumps(store))
        )
        # egasi uchun mijozlar ko'rinishi: `?public=1`
        p.goto(base + "#/market/me?public=1", wait_until="load", timeout=90000)
        p.wait_for_selector(".cm-mepage", timeout=60000)
        p.wait_for_timeout(2500)

        authed = p.evaluate("() => !!(typeof SVX !== 'undefined' && SVX.live && SVX.token)")
        check("sessiya tiklandi (jonli hisob)", authed is True, authed)
        card = p.inner_text(".cm-storecard") if p.query_selector(".cm-storecard") else ""
        check("Kabinet: «Do'konimni boshqarish»", "Do'konimni boshqarish" in card, card[:160])
        check("do'konlar ro'yxati ko'rinadi", p.query_selector(".cm-storeline") is not None)
        check("«Yangi do'kon qo'shish» tugmasi", "Yangi do'kon qo'shish" in card, card[:200])
        p.screenshot(path=str(OUT / "sf-1-me-owner.png"))

        # do'kon oynasi (almashtirish + yangi do'kon)
        p.click('[data-act="mkt_store_manage"]')
        p.wait_for_timeout(1200)
        sheet = p.query_selector(".store-sheet")
        check("do'konlarni boshqarish oynasi", sheet is not None)
        if sheet is not None:
            txt = sheet.inner_text()
            check("oynada do'kon kodi", "SVX-" in txt, txt[:200])
            check("oynada «Yangi do'kon» qatori", "Yangi do'kon" in txt, txt[:200])
            p.screenshot(path=str(OUT / "sf-2-store-sheet.png"))
            p.click('[data-act="store_new_open"]')
            p.wait_for_timeout(900)
            form = p.query_selector(".store-new")
            check("«Yangi do'kon» formasi", form is not None)
            check("nom maydoni (st-name)", p.query_selector("#st-name") is not None)
            check("«Do'kon yaratish» tugmasi", p.query_selector('[data-act="store_new_submit"]') is not None)
            p.screenshot(path=str(OUT / "sf-3-store-new-form.png"))
            # yuborilmaydi — faqat yopiladi (Esc; fon ham yopadi)
            p.keyboard.press("Escape")
            p.wait_for_timeout(500)
            if p.query_selector(".modal-back"):
                p.click(".modal-back", position={"x": 5, "y": 5})
                p.wait_for_timeout(400)
        else:
            p.click('[data-act="modal_close"]') if p.query_selector('[data-act="modal_close"]') else None

        # Sozlamalar -> Do'konlar bo'limi ham shu yerdan ochiladi
        p.click('.cm-nav-btn[data-id="me"]')
        p.wait_for_timeout(800)

        check("hech qanday yozuv so'rovi yuborilmadi", not writes, writes[:3])
        check("konsol xatosi yo'q", not errors, errors[:3])
        p.screenshot(path=str(OUT / "sf-4-me-final.png"))
        ctx.close()
        b.close()
    httpd.shutdown()

    bad = [n for n, ok in res if not ok]
    print(f"\n{len(res)-len(bad)}/{len(res)} checks passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
