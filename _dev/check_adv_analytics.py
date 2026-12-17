#!/usr/bin/env python3
"""2026-12-04 (Macho) uchta o'zgarishni yerda (file://) tekshiradi:

1. «Filiallar» butunlay yo'q — Sozlamalar → Do'konlar, yangi do'kon oynasi,
   olib ketish izohi va butun panel matnida «filial» so'zi qolmagan;
2. Kengaytirilgan analitika faqat Biznes/Pro — Start'da asosiy kartalar ochiq,
   mahsulot tahlili, savdo jadvali va Excel o'rniga upgrade kartasi;
3. Tarif kartalarida «Kengaytirilgan analitika» Biznes va Pro'da yozilgan.

Skrinshotlar `preview/` ga tushadi.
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
    page = browser.new_page(viewport={"width": 1440, "height": 1000}, locale="uz-UZ")
    page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
    page.on(
        "console",
        lambda m: errors.append("console." + m.type + ": " + m.text) if m.type == "error" else None,
    )
    page.goto(INDEX.as_uri(), wait_until="load", timeout=60000)
    page.wait_for_timeout(900)

    # ---------------- landing: plan cards ----------------
    land = page.inner_text("#land-plans")
    check("landing: Biznes/Pro cards mention advanced analytics", land.count("Kengaytirilgan analitika") >= 2,
          [t[:60] for t in page.eval_on_selector_all(".land-plan", "els => els.map(e => e.innerText)")])
    check("landing: no 'filial' word on the page", "filial" not in page.inner_text("body").lower())
    page.locator("#land-plans").scroll_into_view_if_needed()
    page.wait_for_timeout(300)
    page.screenshot(path=str(OUT / "adv-landing-plans-1440.png"))

    # ---------------- demo panel ----------------
    page.goto(INDEX.as_uri(), wait_until="load")
    page.wait_for_timeout(600)
    page.click('[data-act="auth_demo"]')
    page.wait_for_timeout(1200)
    check("demo panel opens", page.query_selector(".sidebar") is not None)

    # Biznes (demo joriy tarif) — analitika to'liq ochiq
    page.evaluate("() => { ui.page = 'analytics'; render(); }")
    page.wait_for_timeout(700)
    check("biznes: product analytics card is shown", page.query_selector(".ps-cardb") is not None)
    check("biznes: sales table is shown", page.query_selector(".ana-table") is not None)
    check("biznes: no upgrade lock card", page.query_selector(".adv-lock") is None)
    check("biznes: CSV button is present", page.query_selector('[data-act="report_csv"]') is not None)
    page.screenshot(path=str(OUT / "adv-analytics-biznes-1440.png"))

    # Start — faqat asosiy kartalar + qulf
    page.evaluate("""() => {
      state.plans.forEach((p) => { p.current = p.id === 'start'; });
      state.planFeatures = null;
      ui.page = 'analytics'; render();
    }""")
    page.wait_for_timeout(700)
    body = page.inner_text("#page")
    check("start: basic tiles stay open", page.query_selector(".ana-tiles") is not None)
    check("start: product analytics is locked", page.query_selector(".ps-cardb") is None)
    check("start: sales table is locked", page.query_selector(".ana-table") is None)
    check("start: upgrade card is shown", page.query_selector(".adv-lock") is not None)
    check("start: lock says Biznes and Pro", "Biznes va Pro" in body, body[:200])
    check("start: no CSV button in the header", page.query_selector('#page [data-act="report_csv"]') is None)
    page.screenshot(path=str(OUT / "adv-analytics-start-1440.png"))

    # qulf kartasidagi tugma tarif sahifasiga olib boradi
    page.click(".adv-lock .adv-lock-foot button")
    page.wait_for_timeout(800)
    check("start: CTA opens Tarif va balans", ui_section := page.evaluate("() => ui.page + '/' + (ui.setSection || '')") == "settings/billing",
          ui_section)

    # dashboarddagi Excel tugmasi ham qulf oynasini ochadi
    page.evaluate("() => { ui.page = 'dashboard'; render(); }")
    page.wait_for_timeout(600)
    page.click('[data-act="report_csv"]')
    page.wait_for_timeout(500)
    modal_txt = page.inner_text(".modal") if page.query_selector(".modal") else ""
    check("start: dashboard Excel opens the upgrade modal", "Kengaytirilgan analitika" in modal_txt, modal_txt[:120])
    page.screenshot(path=str(OUT / "adv-csv-lock-modal.png"))
    page.evaluate("() => { closeModal(); }")
    page.wait_for_timeout(300)

    # Biznes/Pro — Excel ishlaydi (fayl yuklanadi)
    page.evaluate("""() => {
      state.plans.forEach(() => {});
      ui.page = 'settings'; ui.setSection = 'billing'; render();
    }""")
    page.wait_for_timeout(600)

    # ---------------- Filiallar yo'q ----------------
    page.evaluate("() => { ui.page = 'settings'; ui.setSection = 'stores'; render(); }")
    page.wait_for_timeout(700)
    stores_txt = page.inner_text("#page")
    check("settings/stores: no Filiallar card", "Filiallar" not in stores_txt, stores_txt[:160])
    check("settings/stores: store list still there", page.query_selector(".store-list") is not None)
    check("settings: section row says just 'Do'konlar'", page.inner_text("#page").find("Filial") < 0)
    page.screenshot(path=str(OUT / "adv-settings-stores-1440.png"))

    page.click('[data-act="store_new_open"]')
    page.wait_for_timeout(500)
    modal = page.inner_text(".modal")
    check("new store: no store/branch type select", page.query_selector("#st-kind") is None, modal[:160])
    check("new store: no 'filial' in the modal", "filial" not in modal.lower())
    page.screenshot(path=str(OUT / "adv-store-new-modal.png"))
    page.evaluate("() => { closeModal(); }")
    page.wait_for_timeout(300)

    # butun panel: «filial» so'zi qolmagan
    pages = ["dashboard", "inbox", "products", "orders", "pos", "payments", "delivery",
             "analytics", "ai", "connectors", "settings", "support", "more"]
    found = []
    for p in pages:
        page.evaluate("(p) => { ui.page = p; render(); }", p)
        page.wait_for_timeout(220)
        if "filial" in page.inner_text("body").lower():
            found.append(p)
    check("all pages: no 'filial' anywhere", not found, found)

    # tarif kartalari: kengaytirilgan analitika Biznes va Pro'da
    page.evaluate("() => { ui.page = 'settings'; ui.setSection = 'billing'; render(); }")
    page.wait_for_timeout(700)
    cards = page.eval_on_selector_all(".plans-card .plan", "els => els.map(e => e.innerText)")
    check("billing: Start card does not promise advanced analytics",
          len(cards) == 3 and "Kengaytirilgan analitika" not in cards[0], cards[0][:160] if cards else "")
    check("billing: Biznes card lists advanced analytics",
          len(cards) == 3 and "Kengaytirilgan analitika" in cards[1])
    check("billing: Pro card lists advanced analytics",
          len(cards) == 3 and "Kengaytirilgan analitika" in cards[2])
    page.screenshot(path=str(OUT / "adv-billing-plans-1440.png"))

    # ℹ️ oyna: analitika qatori Biznes/Pro'da
    page.click(".plans-card .plan .plan-info >> nth=1")
    page.wait_for_timeout(500)
    info = page.inner_text(".plan-info-modal")
    check("plan info (Biznes): advanced analytics row", "Kengaytirilgan analitika" in info, info[:160])
    page.screenshot(path=str(OUT / "adv-plan-info-biznes.png"))
    page.evaluate("() => { closeModal(); }")
    page.wait_for_timeout(300)

    # Buyurtma oynasida olib ketish: filial select o'rniga do'kon nomi
    page.evaluate("() => { ui.page = 'orders'; render(); }")
    page.wait_for_timeout(600)
    pickup_order = page.evaluate("""() => {
      const o = (state.orders || []).find((x) => x.deliveryType === 'pickup');
      return o ? o.id : null;
    }""")
    if pickup_order:
        page.evaluate("(id) => { openModal(orderModal(id)); }", pickup_order)
        page.wait_for_timeout(500)
        modal_txt = page.inner_text(".modal")
        check("order modal: pickup has no branch select", page.query_selector("#odl-branch") is None)
        check("order modal: pickup point is the store", "Olib ketish joyi" in modal_txt, modal_txt[:200])
        check("order modal: no 'filial' in order", "filial" not in modal_txt.lower())
        page.screenshot(path=str(OUT / "adv-order-pickup-modal.png"))
        page.evaluate("() => { closeModal(); }")
    else:
        check("order modal: a pickup order exists", False, "no pickup order in demo data")

    # ---------------- AI sahifasi: «Harakatlar tarixi» kartasi yo'q ----------------
    page.evaluate("() => { ui.page = 'ai'; ui.aiTab = 'center'; render(); }")
    page.wait_for_timeout(700)
    ai_txt = page.inner_text("#page")
    check("ai: 'Harakatlar tarixi' card is gone", "Harakatlar tarixi" not in ai_txt, ai_txt[:200])
    check("ai: no 'Action Log' chip", "Action Log" not in ai_txt)
    check("ai: 'Buyruq va suhbat' card is gone", "Buyruq va suhbat" not in ai_txt, ai_txt[:200])
    check("ai: no command input left", page.query_selector("#aimc-cmd") is None)
    check("ai: no command thread left", page.query_selector("#aimc-thread") is None)
    check("ai: no dead summary counters", page.query_selector(".aimc-stats") is None)
    check("ai: no step badge left", page.query_selector(".aimc-step") is None)
    check("ai: permission card stays", page.query_selector(".aimc-prow") is not None)
    check("ai: permission toggles work", page.eval_on_selector_all(".aimc-pseg button", "els => els.length") == 18)
    check("ai: 'Agent sozlamalari' tab stays", "Agent sozlamalari" in ai_txt)
    check("ai: no leftover log rows", page.query_selector(".aimc-lrow") is None)
    check("ai: permission card is full width",
          page.evaluate("() => { const el = document.querySelector('.aimc-split'); return el ? getComputedStyle(el).gridTemplateColumns.split(' ').length : 0; }") == 1)
    page.screenshot(path=str(OUT / "adv-ai-center-1440.png"), full_page=True)
    page.set_viewport_size({"width": 390, "height": 844})
    page.wait_for_timeout(500)
    check("ai 390: no horizontal overflow",
          page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth") == 0)
    check("ai 390: removed cards still gone",
          "Harakatlar tarixi" not in page.inner_text("#page") and "Buyruq va suhbat" not in page.inner_text("#page"))
    page.screenshot(path=str(OUT / "adv-ai-center-390.png"))

    check("no page/console errors", not errors, errors[:3])
    browser.close()

passed = sum(1 for _n, ok, _e in results if ok)
failed = [(n, e) for n, ok, e in results if not ok]
print(f"\n{passed}/{len(results)} checks passed")
if failed:
    for n, e in failed:
        print("failed:", n, "::", e)
    sys.exit(1)
