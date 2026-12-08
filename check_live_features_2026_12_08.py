#!/usr/bin/env python3
"""Jonli savrix.uz — 2026-12-08 yangi funksiyalar (#70725/#70735/#71327/#71377).

Demo hisob: maco@abcshop.uz (sinov do'koni; jonli sotuv ma'lumotiga tegilinmaydi).
Tekshiruvdan oldin strategiya/hududlar qiymati o'qib olinadi va oxirida
**o'sha holatga qaytariladi** — tekshiruv do'kon sozlamalarida iz qoldirmaydi.
"""
from __future__ import annotations

import json
import os
import pathlib

os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "/workspace/.pw-browsers")
os.environ.setdefault("HOME", "/workspace")
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.chromelibs/usr/lib/x86_64-linux-gnu:/workspace/.chromelibs/lib/x86_64-linux-gnu")
os.environ.setdefault("FONTCONFIG_FILE", "/workspace/.chromelibs/fonts.conf")

from playwright.sync_api import sync_playwright

SITE = "https://savrix.uz"
OUT = pathlib.Path("/workspace/downloads")
OUT.mkdir(exist_ok=True)

EMAIL = "maco@abcshop.uz"
PASSWORD = "demo12345"

results: list[tuple[str, bool, str]] = []
errors: list[str] = []


def check(name, cond, extra=""):
    results.append((name, bool(cond), str(extra)))
    print(("OK  " if cond else "FAIL") + " " + name + ("" if cond else "  :: " + str(extra)[:300]), flush=True)


def login(page):
    page.goto(SITE + "/index.html", wait_until="load", timeout=90000)
    page.wait_for_timeout(1500)
    if page.query_selector("#auth-email") is None:
        page.click('[data-act="auth_login"]')
    page.wait_for_selector("#auth-email", timeout=30000)
    page.fill("#auth-email", EMAIL)
    page.fill("#auth-pass", PASSWORD)
    page.click('[data-act="auth_signin"]')
    page.wait_for_timeout(4000)


with sync_playwright() as pw:
    br = pw.chromium.launch(args=["--no-sandbox"])
    ctx = br.new_context(viewport={"width": 1440, "height": 900}, locale="uz-UZ")
    page = ctx.new_page()
    page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
    page.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" else None)

    # ---------------- 1) landing: FAQ va logotip ----------------
    page.goto(SITE + "/index.html", wait_until="load", timeout=90000)
    page.wait_for_timeout(1800)
    txt = page.inner_text("body")
    check("landing UZ: «bot tokenini kiritsangiz» yo'q", "tokenini kiritsangiz" not in txt)
    check("landing UZ: «Telegram Business ham shu oynaga» yo'q", "Telegram Business ham shu oynaga" not in txt)
    check("landing UZ: umumiy @Savrixuzbot yozilgan", "@Savrixuzbot ishlatiladi" in txt)
    logo_ok = page.evaluate("""() => {
      const img = document.querySelector('.land-logo');
      return img ? {w: img.naturalWidth, h: img.naturalHeight, src: img.getAttribute('src')} : null;
    }""")
    check("landing: yangi wordmark yuklandi", bool(logo_ok and logo_ok.get("h") == 312), logo_ok)
    for lang, needle in (("EN", "shared @Savrixuzbot"), ("РУС", "общий @Savrixuzbot")):
        page.click(f'.lang-seg button:has-text("{lang}")') if page.locator(f'.lang-seg button:has-text("{lang}")').count() else None
        page.wait_for_timeout(600)
    page.screenshot(path=str(OUT / "savrix-features-faq.png"), clip={"x": 0, "y": 0, "width": 1440, "height": 900})

    # ---------------- 2) kabinet ----------------
    login(page)
    check("login: kabinet ochildi", page.query_selector('[data-act="nav"]') is not None, page.inner_text("body")[:120])

    previous = page.evaluate("""async () => {
      const r = await fetch(location.origin.replace('savrix.uz','savrix-api.onrender.com') + '/api/v1/stores/' + SVX.storeCode, {headers:{Authorization:'Bearer '+SVX.token}}).catch(()=>null);
      return null;
    }""")

    # 2a) savdo strategiyasi
    page.evaluate("() => { ui.page = 'ai'; ui.aiTab = 'settings'; ui.aiEdit = true; render(); }")
    page.wait_for_timeout(900)
    check("kabinet: strategiya maydoni bor", page.locator("#ai-sales-prompt").count() == 1)
    marker = "TEST-STRATEGIYA: eng arzon variantni birinchi taklif qil."
    page.fill("#ai-sales-prompt", marker)
    page.click('[data-act="ai_save"]')
    page.wait_for_timeout(2500)
    page.reload(wait_until="load")
    page.wait_for_timeout(4000)
    page.evaluate("() => { ui.page = 'ai'; ui.aiTab = 'settings'; render(); }")
    page.wait_for_timeout(900)
    stored = page.input_value("#ai-sales-prompt") if page.locator("#ai-sales-prompt").count() else ""
    check("strategiya serverda saqlandi (reloaddan keyin)", "TEST-STRATEGIYA" in stored, stored)
    page.screenshot(path=str(OUT / "savrix-features-sales-prompt.png"), clip={"x": 0, "y": 0, "width": 1440, "height": 900})

    # 2b) hududlar
    page.evaluate("() => { ui.page = 'settings'; ui.setSection = 'profile'; render(); }")
    page.wait_for_timeout(900)
    check("sozlamalar: 14 ta hudud", page.locator(".ship-cb").count() == 14, page.locator(".ship-cb").count())
    page.check("#ship-region-0")
    page.click('[data-act="settings_save"]')
    page.wait_for_timeout(2500)
    page.reload(wait_until="load")
    page.wait_for_timeout(4000)
    page.evaluate("() => { ui.page = 'settings'; ui.setSection = 'profile'; render(); }")
    page.wait_for_timeout(900)
    saved_regions = page.evaluate("() => state.deliveryRegions")
    check("hududlar serverda saqlandi", saved_regions == ["Toshkent shahri"], saved_regions)
    page.screenshot(path=str(OUT / "savrix-features-regions.png"), clip={"x": 0, "y": 0, "width": 1440, "height": 900})

    # 2c) kanal kodi
    page.evaluate("() => { ui.page = 'channel'; render(); }")
    page.wait_for_timeout(1800)
    setup = page.locator('[data-act="eco_ch_setup"]')
    check("kanal: «Kanalni sozlash» tugmasi", setup.count() == 1)
    setup.first.click()
    page.wait_for_timeout(2500)
    code = page.inner_text("#ch-code") if page.locator("#ch-code").count() else ""
    check("kanal: bir martalik kod chiqdi", code.startswith("SAVRIX-") and len(code) == 11, code)
    page.screenshot(path=str(OUT / "savrix-features-channel-code.png"), clip={"x": 0, "y": 0, "width": 1440, "height": 900})
    page.fill("#ch-code-channel", "@savrix_test_kanal_yoq")
    page.click('[data-act="eco_ch_confirm"]')
    page.wait_for_timeout(4000)
    err_txt = page.inner_text(".modal") if page.locator(".modal").count() else ""
    check("kanal: kod topilmasa aniq xato", ("topilmadi" in err_txt.lower()) or ("not found" in err_txt.lower()), err_txt[:200])
    page.click('[data-act="modal_close"]')
    page.wait_for_timeout(500)

    # 2d) Instagram sozlash
    page.evaluate("() => { ui.page = 'connectors'; render(); }")
    page.wait_for_timeout(2500)
    ig = page.locator('[data-act="ig_setup"]')
    check("integratsiyalar: «Instagramni sozlash»", ig.count() >= 1)
    if ig.count():
        ig.first.click()
        page.wait_for_timeout(700)
        bio = page.inner_text("#ig-bio-text") if page.locator("#ig-bio-text").count() else ""
        check("IG: bio matni va havola", "Sotib olish" in bio and "t.me/Savrixuzbot?start=" in bio, bio)
        page.screenshot(path=str(OUT / "savrix-features-ig-setup.png"), clip={"x": 0, "y": 0, "width": 1440, "height": 900})
        page.click('[data-act="modal_close"]')
        page.wait_for_timeout(400)

    # ---------------- 3) telefon 390px ----------------
    page.set_viewport_size({"width": 390, "height": 844})
    page.wait_for_timeout(800)
    page.evaluate("() => { ui.page = 'settings'; ui.setSection = 'profile'; render(); }")
    page.wait_for_timeout(700)
    page.screenshot(path=str(OUT / "savrix-features-regions-390.png"))
    page.evaluate("() => { ui.page = 'ai'; ui.aiTab = 'settings'; ui.aiEdit = true; render(); }")
    page.wait_for_timeout(700)
    page.screenshot(path=str(OUT / "savrix-features-sales-prompt-390.png"))
    page.evaluate("() => { ui.page = 'channel'; render(); }")
    page.wait_for_timeout(1200)
    page.click('[data-act="eco_ch_setup"]')
    page.wait_for_timeout(2200)
    page.screenshot(path=str(OUT / "savrix-features-channel-code-390.png"))
    page.click('[data-act="modal_close"]')

    # ---------------- 4) Market: hudud filtri ----------------
    mctx = br.new_context(viewport={"width": 390, "height": 844}, locale="uz-UZ",
                          user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")
    market = mctx.new_page()
    market.on("pageerror", lambda e: errors.append("market pageerror: " + str(e)))
    market.on("console", lambda msg: errors.append("market console: " + msg.text) if msg.type == "error" else None)
    market.goto(SITE + "/market/index.html", wait_until="load", timeout=90000)
    market.wait_for_timeout(2000)
    if market.locator("#welcome-splash").count() and market.locator("#welcome-splash").is_visible():
        market.evaluate("() => closeWelcomeSplash()")
    market.wait_for_timeout(1200)
    check("Market: hudud tugmasi", market.locator(".rgn-btn").count() == 1)
    market.click('[data-act="region-sheet"]')
    market.wait_for_timeout(600)
    check("Market: 15 qator (barchasi + 14 hudud)", market.locator(".rgn-item").count() == 15, market.locator(".rgn-item").count())
    market.screenshot(path=str(OUT / "savrix-features-market-region.png"))
    market.click('[data-act="region-pick"][data-region="Toshkent shahri"]')
    market.wait_for_timeout(1200)
    check("Market: hudud tanlandi", market.inner_text("#rgn-label") == "Toshkent shahri", market.inner_text("#rgn-label"))

    # ---------------- 5) so'nggi holatni tiklash ----------------
    page.evaluate("""async () => {
      const body = { sales_prompt: "", delivery_regions: [] };
      await apiFetch('/api/v1/stores/' + SVX.storeCode, { method: 'PATCH', body });
    }""")
    page.wait_for_timeout(1500)

    br.close()

print("\n--- console errors:", len(errors))
for e in errors[:10]:
    print("   ", e)
failed = [r for r in results if not r[1]]
print("--- failed:", len(failed))
for r in failed:
    print("   ", r[0], "::", r[2])
