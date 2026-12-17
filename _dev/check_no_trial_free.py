#!/usr/bin/env python3
"""Yerda (file://) ochib tekshirish: 15 kunlik sinov va Free tarifi yo'qmi.

Qamrov:
* bosh sahifa xatosiz ochiladi (pageerror yo'q);
* landing tariflarida 3 ta karta (Start/Biznes/Pro), Free va «15 kun» yozuvi yo'q;
* ro'yxatdan o'tish kartasida sinov nishoni yo'q;
* demo panel: Tarif va balans sahifasida 3 ta karta, Free kartasi yo'q.
"""
from __future__ import annotations

import os
import pathlib
import sys

for _k, _v in {
    "PLAYWRIGHT_BROWSERS_PATH": "/workspace/.pw-browsers",
    "HOME": "/workspace",
    "LD_LIBRARY_PATH": "/workspace/.chromelibs/usr/lib/x86_64-linux-gnu:/workspace/.chromelibs/lib/x86_64-linux-gnu",
    "FONTCONFIG_FILE": "/workspace/.chromelibs/fonts.conf",
}.items():
    os.environ.setdefault(_k, _v)

from playwright.sync_api import sync_playwright  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / "preview"
OUT.mkdir(exist_ok=True)
INDEX = HERE / "index.html"

results: list[tuple[str, bool, str]] = []


def check(name, cond, extra=""):
    results.append((name, bool(cond), str(extra)))
    print(("OK  " if cond else "FAIL") + " " + name + ("" if cond else "  :: " + str(extra)), flush=True)


errors: list[str] = []

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-sandbox"])
    page = browser.new_page(viewport={"width": 1440, "height": 980}, locale="uz-UZ")
    page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
    page.on("console", lambda m: errors.append("console." + m.type + ": " + m.text) if m.type == "error" else None)
    page.goto(INDEX.as_uri(), wait_until="load", timeout=60000)
    page.wait_for_timeout(900)

    body = page.inner_text("body")
    check("landing: no '15 kun' text", "15 kun" not in body, body[:200])
    check("landing: 3 plan cards", page.eval_on_selector_all(".land-plan", "els => els.length") == 3,
          page.eval_on_selector_all(".land-plan", "els => els.map(e => e.className)"))
    check("landing: no .land-plan-free", page.eval_on_selector_all(".land-plan-free", "els => els.length") == 0)
    check("landing: no trial chip", page.eval_on_selector_all(".auth-trial", "els => els.length") == 0)
    check("landing: no '150' replies claim", "150 javob" not in body and "150 ta AI" not in body)
    check("landing: plans are Start/Biznes/Pro",
          [x.strip() for x in page.eval_on_selector_all(".land-plan .lp-name b", "els => els.map(e => e.textContent)")] ==
          ["Start", "Biznes", "Pro"],
          page.eval_on_selector_all(".land-plan .lp-name b", "els => els.map(e => e.textContent)"))
    check("landing: Free is not offered", "Free" not in page.inner_text("#land-plans"))
    check("landing: no 'bepul sinov' claim", "bepul sinov" not in page.inner_text("#land-plans"))

    # ro'yxatdan o'tish kartasi
    page.click('[data-act="auth_start"]')
    page.wait_for_timeout(400)
    niche = page.query_selector(".auth-niche")
    check("signup step opens", niche is not None)
    page.screenshot(path=str(OUT / "smoke-trial-signup.png"))
    if niche:
        check("signup: no trial chip", page.eval_on_selector_all(".auth-trial", "els => els.length") == 0)

    # demo hisob: panel va tarif sahifasi
    page.goto(INDEX.as_uri(), wait_until="load")
    page.wait_for_timeout(600)
    page.click('[data-act="auth_demo"]')
    page.wait_for_timeout(1200)
    check("demo panel opens", page.query_selector(".sidebar") is not None)
    page.goto(INDEX.as_uri() + "#/settings", wait_until="load")
    page.wait_for_timeout(1200)
    page.eval_on_selector_all("[data-act='set_sec'][data-sec='billing']", "els => els[0] && els[0].click()")
    page.wait_for_timeout(700)
    cards = page.eval_on_selector_all(".plan", "els => els.map(e => e.className)")
    check("billing: 3 plan cards", len(cards) == 3, cards)
    check("billing: no free card", all("plan-free" not in c for c in cards), cards)
    billing_text = page.inner_text("body")
    check("billing: no '15 kun'", "15 kun" not in billing_text)
    check("billing: no 'Free' card title", "Free" not in page.inner_text(".plans-card"), "")
    page.screenshot(path=str(OUT / "smoke-trial-billing.png"), full_page=True)

    browser.close()

check("no page/console errors", not errors, errors[:4])

failed = [r for r in results if not r[1]]
print()
print(f"{len(results) - len(failed)}/{len(results)} checks passed")
if failed:
    for name, _ok, extra in failed:
        print("FAILED:", name, extra)
    sys.exit(1)
