#!/usr/bin/env python3
"""Jonli savrix.uz `#/market` — Coupang uslubidagi ommaviy bozor (18/33-topshiriq).

Kirishsiz ochiladi: yuqori qatlam, bo'lim tablari, qidiruv, filtr chiplari,
2 ustunli to'r; mahsulot sahifasida galereya, do'kon, narx, yetkazish kartasi,
tavsiya, sharhlar va pastdagi doimiy «Sotib olish» paneli. Telefon + kompyuter.
"""
import os, pathlib, sys
for k, v in {"PLAYWRIGHT_BROWSERS_PATH": "/workspace/.pw-browsers", "HOME": "/workspace",
             "LD_LIBRARY_PATH": "/workspace/.chromelibs/usr/lib/x86_64-linux-gnu:/workspace/.chromelibs/lib/x86_64-linux-gnu",
             "FONTCONFIG_FILE": "/workspace/.chromelibs/fonts.conf"}.items():
    os.environ.setdefault(k, v)
from playwright.sync_api import sync_playwright

OUT = pathlib.Path(__file__).resolve().parent / "preview"; OUT.mkdir(exist_ok=True)
SITE = os.environ.get("MKT_SITE", "https://savrix.uz/#/market")
res = []


def check(name, cond, extra=""):
    res.append((name, bool(cond)))
    print(("OK  " if cond else "FAIL") + " " + name + ("" if cond else "  :: " + str(extra)[:220]), flush=True)


errors = []
with sync_playwright() as pw:
    b = pw.chromium.launch(args=["--no-sandbox"])
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, locale="uz-UZ",
                        is_mobile=True, has_touch=True)
    p = ctx.new_page()
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    p.goto(SITE, wait_until="load", timeout=90000)
    p.wait_for_selector(".cm-card", timeout=90000)
    p.wait_for_timeout(1200)

    check("sahifa ochildi (kirishsiz)", p.query_selector(".cm-top") is not None)
    check("sarlavha", "SAVRIX" in p.inner_text(".cm-top .cm-title"))
    check("qidiruv maydoni", p.query_selector("#cm-q") is not None)
    tabs = p.eval_on_selector_all(".cm-tab", "els => els.map(e => e.textContent.trim())")
    check("bo'lim tablari jonli API'dan", len(tabs) >= 1, tabs)
    chips = p.eval_on_selector_all(".cm-chip", "els => els.map(e => e.textContent.trim())")
    check("filtr chiplari", len(chips) >= 3, chips)
    n = p.eval_on_selector_all(".cm-card", "els => els.length")
    check("mahsulotlar darhol ko'rinadi", n > 0, n)
    check("telefonda 2 ustun",
          p.evaluate("() => getComputedStyle(document.querySelector('.cm-grid')).gridTemplateColumns.split(' ').length") == 2)
    p.screenshot(path=str(OUT / "live-cm-1-list-390.png"))

    p.click(".cm-card")
    p.wait_for_selector(".cm-dtitle", timeout=60000)
    p.wait_for_timeout(900)
    check("mahsulot sahifasi ochiladi", p.query_selector(".cm-dtitle") is not None)
    check("yetkazish kartasi", p.query_selector(".cm-delivcard") is not None)
    check("pastdagi panel", p.query_selector(".cm-buybar .cm-buy") is not None)
    check("sharhlar bo'limi", p.query_selector("#cm-reviews") is not None)
    bar = p.evaluate("() => { const r = document.querySelector('.cm-buybar').getBoundingClientRect(); return Math.round(window.innerHeight - r.bottom); }")
    check("panel ekran pastida", abs(bar) <= 2, bar)
    p.screenshot(path=str(OUT / "live-cm-2-detail-390.png"))

    p.click('[data-act="mkt_back"]')
    p.wait_for_timeout(800)
    p.click('[data-act="mkt_deals"]')
    p.wait_for_timeout(900)
    deals_txt = p.inner_text("#cm-grid")
    check("«Chegirmalar» chipi ishlaydi", bool(deals_txt), deals_txt[:80])
    p.screenshot(path=str(OUT / "live-cm-3-deals-390.png"))
    check("konsol xatosi yo'q (telefon)", not errors, errors[:3])
    ctx.close()

    d = b.new_context(viewport={"width": 1440, "height": 900}, locale="uz-UZ")
    dp = d.new_page()
    derr = []
    dp.on("pageerror", lambda e: derr.append(str(e)))
    dp.on("console", lambda m: derr.append(m.text) if m.type == "error" else None)
    dp.goto(SITE, wait_until="load", timeout=90000)
    dp.wait_for_selector(".cm-card", timeout=90000)
    dp.wait_for_timeout(1200)
    check("kompyuterda 4 ustun",
          dp.evaluate("() => getComputedStyle(document.querySelector('.cm-grid')).gridTemplateColumns.split(' ').length") == 4)
    dp.screenshot(path=str(OUT / "live-cm-4-list-1440.png"))
    dp.click(".cm-card")
    dp.wait_for_selector(".cm-dtitle", timeout=60000)
    dp.wait_for_timeout(900)
    dp.screenshot(path=str(OUT / "live-cm-5-detail-1440.png"))
    check("kompyuterda xato yo'q", not derr, derr[:3])
    d.close()
    b.close()

bad = [n for n, ok in res if not ok]
print(f"\n{len(res)-len(bad)}/{len(res)} checks passed")
sys.exit(1 if bad else 0)
