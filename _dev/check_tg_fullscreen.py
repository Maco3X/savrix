#!/usr/bin/env python3
"""Telegram Mini App to'liq ekran tekshiruvi (IMG_3009 -> IMG_3010).

Haqiqiy Telegram o'rniga `assets/telegram-web-app.js` o'rniga Bot API 8.0
mijozini taqlid qiluvchi skript beriladi (initData, isFullscreen,
safeAreaInset/contentSafeAreaInset, event'lar). Tekshiriladi:

  · skript `async` yuklanmaydi (api.js undan oldin ishga tushmaydi),
  · `ready()` / `expand()` / `requestFullscreen()` chaqiriladi,
  · sarlavha ranglari SAVRIX palitrasiga o'rnatiladi,
  · `--svx-tg-top` va `html.tg-full` qo'llanadi — `.cm-top` Telegram'ning
    suzuvchi «✕ Yopish / ⋯» tugmalari ostida qolmaydi,
  · oddiy brauzerda (Telegram yo'q) hech qanday tg-* sozlama qo'llanmaydi.
"""
from __future__ import annotations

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

HERE = pathlib.Path(__file__).resolve().parent
PORT = int(os.environ.get("TG_PORT", "8081"))
res = []

FAKE_TG = r"""
(function () {
  window.__tg = { calls: [], events: {} };
  var safe = { top: 34, bottom: 20, left: 0, right: 0 };
  var content = { top: 34, bottom: 20, left: 0, right: 0 };
  function ev(type, fn) { (window.__tg.events[type] = window.__tg.events[type] || []).push(fn); }
  var WebApp = {
    initData: "query_id=AAF-test&user=%7B%22id%22%3A9002881790%7D&auth_date=1&hash=abc",
    initDataUnsafe: { user: { id: 9002881790, first_name: "Macho" } },
    platform: "ios", version: "8.0", colorScheme: "dark", themeParams: {},
    isExpanded: false, isFullscreen: false, viewportHeight: 844,
    safeAreaInset: safe, contentSafeAreaInset: content,
    ready: function () { window.__tg.calls.push("ready"); },
    expand: function () { this.isExpanded = true; window.__tg.calls.push("expand"); },
    requestFullscreen: function () {
      window.__tg.calls.push("requestFullscreen");
      this.isFullscreen = true;
      (window.__tg.events.fullscreenChanged || []).forEach(function (f) { f(); });
      return Promise.resolve();
    },
    exitFullscreen: function () { this.isFullscreen = false; },
    disableVerticalSwipes: function () { window.__tg.calls.push("disableVerticalSwipes"); },
    setHeaderColor: function (c) { window.__tg.calls.push("header:" + c); },
    setBackgroundColor: function (c) { window.__tg.calls.push("bg:" + c); },
    setBottomBarColor: function (c) { window.__tg.calls.push("bottom:" + c); },
    isVersionAtLeast: function (v) { return String(v) <= "8.0"; },
    onEvent: ev, offEvent: function () {},
    sendData: function () {}, close: function () {}
  };
  window.Telegram = { WebApp: WebApp };
})();
"""


def check(name, cond, extra=""):
    res.append((name, bool(cond)))
    print(("OK  " if cond else "FAIL") + " " + name + ("" if cond else "  :: " + str(extra)[:300]), flush=True)


def serve():
    handler = lambda *a, **kw: SimpleHTTPRequestHandler(*a, directory=str(HERE), **kw)  # noqa: E731
    httpd = ThreadingHTTPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def proxy(route):
    """Jonli API'ga uzatamiz (CORS bilan) — mahalliy sahifa uchun."""
    import httpx
    req = route.request
    if req.method == "OPTIONS":
        route.fulfill(status=204, body=b"", headers={
            "access-control-allow-origin": "*", "access-control-allow-headers": "*",
            "access-control-allow-methods": "GET,POST,OPTIONS"})
        return
    headers = {k: v for k, v in req.headers.items() if k.lower() not in ("host", "content-length", "origin", "referer")}
    try:
        r = httpx.request(req.method, req.url, headers=headers,
                          content=req.post_data.encode() if req.post_data else None, timeout=60)
        route.fulfill(status=r.status_code, body=r.content,
                      headers={"content-type": r.headers.get("content-type", "application/json"),
                               "access-control-allow-origin": "*"})
    except Exception:
        route.abort()


def main():
    html = (HERE / "index.html").read_text(encoding="utf-8")
    check("telegram-web-app.js `async` siz yuklanadi",
          '<script src="assets/telegram-web-app.js"></script>' in html)

    httpd = serve()
    base = f"http://127.0.0.1:{PORT}/index.html"
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=["--no-sandbox"])
        errors = []

        # ---------- Telegram (to'liq ekran) ----------
        ctx = b.new_context(viewport={"width": 390, "height": 844}, locale="uz-UZ",
                            is_mobile=True, has_touch=True)
        p = ctx.new_page()
        p.on("pageerror", lambda e: errors.append(str(e)))
        # taqlid initData bilan app `webapp-login` so'raydi -> 401 (imzo serverda
        # tekshiriladi). Bu kutilgan javob, JS xatosi emas — shuning uchun
        # faqat tarmoq satri emas, sahifa xatolari hisoblanadi.
        p.on("console", lambda m: errors.append(m.text)
             if m.type == "error" and "Failed to load resource" not in m.text else None)
        p.route("https://savrix-api.onrender.com/**", proxy)
        p.route("**/assets/telegram-web-app.js", lambda route: route.fulfill(
            status=200, body=FAKE_TG, headers={"content-type": "application/javascript"}))
        p.goto(base + "#/market", wait_until="load", timeout=90000)
        p.wait_for_selector(".cm-card", timeout=60000)
        p.wait_for_timeout(900)

        calls = p.evaluate("() => window.__tg.calls")
        check("tg.ready() chaqirildi", "ready" in calls, calls)
        check("tg.expand() chaqirildi", "expand" in calls, calls)
        check("tg.requestFullscreen() chaqirildi", "requestFullscreen" in calls, calls)
        check("vertikal surish o'chirildi", "disableVerticalSwipes" in calls, calls)
        check("sarlavha rangi #080A0E", "header:#080A0E" in calls, calls)
        check("fon rangi #080A0E", "bg:#080A0E" in calls, calls)
        top = p.evaluate("() => getComputedStyle(document.documentElement).getPropertyValue('--svx-tg-top').trim()")
        check("--svx-tg-top = 34px", top == "34px", top)
        full = p.evaluate("() => document.documentElement.classList.contains('tg-full')")
        check("html.tg-full qo'shildi", full is True, full)
        pad = p.evaluate("() => getComputedStyle(document.querySelector('.cm-top')).paddingTop")
        check("market sarlavhasi tugmalar ostida (34px)", pad == "34px", pad)
        h = p.evaluate("() => Math.round(document.querySelector('.cm-top').getBoundingClientRect().height)")
        check("sarlavha balandligi 54+34", h >= 88, h)
        tabs = p.evaluate("() => getComputedStyle(document.querySelector('.cm-tabs') || document.body).top")
        p.screenshot(path=str(HERE / "preview" / "tg-fullscreen-market.png"))

        # topbar (panel) ham suriladi — login qilgan egasi uchun
        p.evaluate("() => { location.hash = '#/settings'; }")
        p.wait_for_timeout(1200)
        pad2 = p.evaluate("""() => {
          const el = document.querySelector('.topbar');
          return el ? getComputedStyle(el).paddingTop : 'none';
        }""")
        check("panel topbar ham tugmalar ostida", pad2 in ("34px", "none"), pad2)
        check("Telegram rejimida konsol xatosi yo'q", not errors, errors[:3])
        ctx.close()

        # ---------- oddiy brauzer: tg sozlamalari qo'llanmaydi ----------
        errors2 = []
        ctx2 = b.new_context(viewport={"width": 390, "height": 844}, locale="uz-UZ")
        p2 = ctx2.new_page()
        p2.on("pageerror", lambda e: errors2.append(str(e)))
        p2.on("console", lambda m: errors2.append(m.text) if m.type == "error" else None)
        p2.route("https://savrix-api.onrender.com/**", proxy)
        p2.goto(base + "#/market", wait_until="load", timeout=90000)
        p2.wait_for_selector(".cm-card", timeout=60000)
        p2.wait_for_timeout(900)
        cls = p2.evaluate("() => document.documentElement.className")
        check("brauzerda tg-full yo'q", "tg-full" not in cls, cls)
        top2 = p2.evaluate("() => getComputedStyle(document.documentElement).getPropertyValue('--svx-tg-top').trim()")
        check("brauzerda --svx-tg-top bo'sh", top2 in ("", "0px"), top2)
        pad3 = p2.evaluate("() => getComputedStyle(document.querySelector('.cm-top')).paddingTop")
        check("brauzerda sarlavha odatdagi joyda", pad3 == "0px", pad3)
        check("brauzerda konsol xatosi yo'q", not errors2, errors2[:3])

        # Telegram manzilga launch parametrlarini qo'shadi:
        # `#/market&tgWebAppData=...&tgWebAppVersion=8.0` — marshrut buzilmasin
        p3 = ctx2.new_page()
        p3.route("https://savrix-api.onrender.com/**", proxy)
        p3.goto(base + "#/market&tgWebAppData=query_id%3D1&tgWebAppVersion=8.0&tgWebAppPlatform=ios",
                wait_until="load", timeout=90000)
        p3.wait_for_selector(".cm-card", timeout=60000)
        p3.wait_for_timeout(700)
        check("tg parametrli manzilda bozor ochiladi", p3.query_selector(".cm-home") is not None)
        p3.close()
        ctx2.close()
        b.close()
    httpd.shutdown()

    bad = [n for n, ok in res if not ok]
    print(f"\n{len(res)-len(bad)}/{len(res)} checks passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
