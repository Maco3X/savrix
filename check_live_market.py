#!/usr/bin/env python3
"""Jonli savrix.uz `#/market` — Coupang 5 tab (2026-12-04).

Kirishsiz ochiladi: Bosh sahifa (banner, kategoriya ikonkalari, gorizontal
bo'limlar, tavsiya to'ri), Bo'limlar, Qidiruv, Savat, Kabinet, pastdagi 5 tab
va mahsulot sahifasi (Savatga + Sotib olish). Telefon (390) + kompyuter (1440).

Buyurtma YUBORILMAYDI — jonli do'konlarga sinov buyurtmasi taqiqlangan;
faqat ko'rinish va o'qish tekshiriladi.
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
    p.wait_for_timeout(1400)

    # Bosh sahifa
    check("sahifa ochildi (kirishsiz)", p.query_selector(".cm-home") is not None)
    check("sarlavha — SAVRIX", "SAVRIX" in p.inner_text(".cm-brand"))
    check("banner karuseli", len(p.query_selector_all(".cm-bn")) >= 2, len(p.query_selector_all(".cm-bn")))
    check("kategoriya ikonkalari", len(p.query_selector_all(".cm-cattile")) >= 5,
          len(p.query_selector_all(".cm-cattile")))
    check("gorizontal bo'limlar", len(p.query_selector_all(".cm-rail")) >= 1,
          len(p.query_selector_all(".cm-rail")))
    navs = p.eval_on_selector_all(".cm-nav-btn .cm-nav-lb", "els => els.map(e => e.textContent.trim())")
    check("pastda 5 tab", navs == ["Bosh sahifa", "Bo'limlar", "Qidiruv", "Savat", "Kabinet"], navs)
    n = p.eval_on_selector_all(".cm-rec-sec .cm-card", "els => els.length")
    check("mahsulotlar jonli API'dan", n > 0, n)
    check("telefonda 2 ustun",
          p.evaluate("() => getComputedStyle(document.querySelector('.cm-rec-sec .cm-grid')).gridTemplateColumns.split(' ').length") == 2)
    check("gorizontal siljish yo'q",
          p.evaluate("() => document.documentElement.scrollWidth - window.innerWidth") <= 1)
    p.screenshot(path=str(OUT / "live-cm-1-home-390.png"))

    # Bo'limlar
    p.click('.cm-nav-btn[data-id="browse"]')
    p.wait_for_selector(".cm-brstage", timeout=30000)
    p.wait_for_timeout(1500)
    check("Bo'limlar ekrani", len(p.query_selector_all(".cm-brl-item")) >= 3,
          len(p.query_selector_all(".cm-brl-item")))
    check("kenja bo'limlar", len(p.query_selector_all(".cm-subtile")) >= 2,
          len(p.query_selector_all(".cm-subtile")))
    p.screenshot(path=str(OUT / "live-cm-2-browse-390.png"))

    # Qidiruv
    p.click('.cm-nav-btn[data-id="search"]')
    p.wait_for_selector("#cm-q", timeout=30000)
    p.fill("#cm-q", "iPhone")
    p.keyboard.press("Enter")
    p.wait_for_timeout(2500)
    check("qidiruv natijasi", len(p.query_selector_all(".cm-card")) > 0,
          len(p.query_selector_all(".cm-card")))
    check("saralash chiplari", len(p.query_selector_all("#cm-chips .cm-chip")) == 5,
          len(p.query_selector_all("#cm-chips .cm-chip")))
    p.screenshot(path=str(OUT / "live-cm-3-search-390.png"))

    # Savat va Kabinet (bo'sh holat — buyurtma yuborilmaydi)
    p.click('.cm-nav-btn[data-id="cart"]')
    p.wait_for_selector(".cm-cartpage", timeout=30000)
    p.wait_for_timeout(600)
    check("Savat ekrani", p.query_selector("#cm-cart-body") is not None)
    p.screenshot(path=str(OUT / "live-cm-4-cart-390.png"))
    p.click('.cm-nav-btn[data-id="me"]')
    p.wait_for_selector(".cm-mepage", timeout=30000)
    p.wait_for_timeout(600)
    check("Kabinet ekrani", p.query_selector(".cm-storecard") is not None)
    check("«Do'kon ochish» tugmasi", "Do'kon ochish" in p.inner_text(".cm-storecard"),
          p.inner_text(".cm-storecard")[:120])
    p.screenshot(path=str(OUT / "live-cm-5-me-390.png"))

    # Mahsulot sahifasi
    p.click('.cm-nav-btn[data-id="home"]')
    p.wait_for_selector(".cm-rec-sec .cm-card", timeout=30000)
    p.wait_for_timeout(500)
    p.click(".cm-rec-sec .cm-card .cm-name")
    p.wait_for_selector(".cm-dtitle", timeout=60000)
    p.wait_for_timeout(900)
    check("mahsulot sahifasi ochiladi", p.query_selector(".cm-dtitle") is not None)
    check("«Savatga» tugmasi", p.query_selector(".cm-cartbtn") is not None)
    check("«Sotib olish» paneli", p.query_selector(".cm-buybar .cm-buy") is not None)
    check("yetkazish kartasi", p.query_selector(".cm-delivcard") is not None)
    check("sharhlar bo'limi", p.query_selector("#cm-reviews") is not None)
    bar = p.evaluate("() => { const r = document.querySelector('.cm-buybar').getBoundingClientRect(); return Math.round(window.innerHeight - r.bottom); }")
    check("panel ekran pastida", abs(bar) <= 2, bar)
    p.screenshot(path=str(OUT / "live-cm-6-detail-390.png"))
    check("konsol xatosi yo'q (telefon)", not errors, errors[:3])
    ctx.close()

    d = b.new_context(viewport={"width": 1440, "height": 900}, locale="uz-UZ")
    dp = d.new_page()
    derr = []
    dp.on("pageerror", lambda e: derr.append(str(e)))
    dp.on("console", lambda m: derr.append(m.text) if m.type == "error" else None)
    dp.goto(SITE, wait_until="load", timeout=90000)
    dp.wait_for_selector(".cm-rec-sec .cm-card", timeout=90000)
    dp.wait_for_timeout(1200)
    check("kompyuterda 4 ustun",
          dp.evaluate("() => getComputedStyle(document.querySelector('.cm-rec-sec .cm-grid')).gridTemplateColumns.split(' ').length") == 4)
    check("kompyuterda gorizontal siljish yo'q",
          dp.evaluate("() => document.documentElement.scrollWidth - window.innerWidth") <= 1)
    dp.screenshot(path=str(OUT / "live-cm-7-home-1440.png"))
    dp.click(".cm-rec-sec .cm-card .cm-name")
    dp.wait_for_selector(".cm-dtitle", timeout=60000)
    dp.wait_for_timeout(900)
    dp.screenshot(path=str(OUT / "live-cm-8-detail-1440.png"))
    check("kompyuterda xato yo'q", not derr, derr[:3])
    d.close()
    b.close()

bad = [n for n, ok in res if not ok]
print(f"\n{len(res)-len(bad)}/{len(res)} checks passed")
sys.exit(1 if bad else 0)
