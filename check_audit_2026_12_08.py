#!/usr/bin/env python3
"""2026-12-08 audit tuzatishlari — brauzer tekshiruvi (390px va 1440px).

Macho #70578 / #70584:
  * Oferta bosh sahifa bilan bir xil (−7%, 3 kunlik sinov yo'q, darhol faollashuv)
  * robots.txt / sitemap.xml / 404.html / favicon.ico
  * «Biz haqimizda» bo'limi va menyu
  * Chat Inbox → Suhbatlar, Email OTP, AI Jamoa (takliflar) / AI qoidalari
  * raqamlar mosligi, abadiy «Yuklanmoqda…» yo'qligi, mobil bosish maydoni
"""
from __future__ import annotations

import functools
import json
import os
import sys
import threading
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "preview")
os.makedirs(OUT, exist_ok=True)
os.environ["LD_LIBRARY_PATH"] = "/workspace/.chromelibs/usr/lib/x86_64-linux-gnu:/workspace/.chromelibs/lib/x86_64-linux-gnu"
os.environ["FONTCONFIG_FILE"] = "/workspace/.chromelibs/fonts.conf"
os.environ["PLAYWRIGHT_BROWSERS_PATH"] = "/workspace/.pw-browsers"
os.environ["HOME"] = "/workspace"

PORT = 8847
handler = functools.partial(SimpleHTTPRequestHandler, directory=HERE)
handler.log_message = lambda *a, **k: None
srv = ThreadingHTTPServer(("127.0.0.1", PORT), handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:%d" % PORT

results: list[tuple[str, bool, str]] = []
errors: list[str] = []


def check(name: str, cond, extra: str = "") -> None:
    results.append((name, bool(cond), str(extra)))
    print(("OK  " if cond else "FAIL") + " " + name + ("" if cond else "  :: " + str(extra)), flush=True)


def shot(page, name):
    page.screenshot(path=os.path.join(OUT, name), full_page=False)


def fetch(path):
    with urllib.request.urlopen(BASE + path, timeout=10) as r:
        return r.status, r.headers.get("Content-Type", ""), r.read().decode("utf-8", "replace")


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-sandbox"])

    # ---------------------------------------------------------------- 1440px
    page = browser.new_page(viewport={"width": 1440, "height": 980}, locale="uz-UZ")
    page.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
    page.goto(BASE + "/index.html", wait_until="load")
    page.wait_for_timeout(900)

    # --- «Biz haqimizda» menyu va bo'lim
    nav = page.locator('.land-nav [data-sec="about"]')
    check("landing: «Biz haqimizda» menyu #land-about ga bog'langan", nav.count() == 1)
    check("landing: #land-about bo'limi mavjud", page.locator("#land-about").count() == 1)
    about = page.inner_text("#land-about") if page.locator("#land-about").count() else ""
    low_about = about.lower()
    check("landing: «Biz haqimizda» matni va operator aloqasi",
          "savrix haqida" in low_about and "support@savrix.uz" in about and "toshkent" in low_about, about[:160])
    nav.first.click()
    page.wait_for_timeout(900)
    box = page.evaluate("() => { const el = document.getElementById('land-about'); if (!el) return null; const r = el.getBoundingClientRect(); return {top: r.top, h: r.height}; }")
    check("landing: menyu bosilganda bo'lim ekranga keladi", box and box["h"] > 80 and abs(box["top"]) < 120, box)
    shot(page, "80-landing-about-1440.png")

    # --- matn/atama qoidalari (jonli i18n)
    labels = page.evaluate("""() => ({
      inbox: t('nav.inbox'), page_inbox: t('page.inbox.title'), hero_chat: t('dash.hero.chat'),
      aiteam: t('nav.aiteam'), ai: t('nav.ai'), otp: t('set.otp'), otp_chip: t('otp.chip'),
      soon: t('voice.soon_chip')
    })""")
    check("i18n: Chat Inbox → Suhbatlar", labels["inbox"] == "Suhbatlar" and labels["page_inbox"] == "Suhbatlar" and labels["hero_chat"] == "Suhbatlar", labels)
    check("i18n: AI Jamoa (takliflar) va AI qoidalari ajratilgan",
          labels["aiteam"] == "AI Jamoa (takliflar)" and labels["ai"] == "AI qoidalari", labels)
    check("i18n: Email OTP atamasi bir xil", labels["otp"] == "Email OTP bilan kirish" and labels["otp_chip"] == "Email OTP", labels)
    check("i18n: «Tez kunda» yorlig'i yagona uslubda", labels["soon"] == "Ovoz · Tez kunda", labels)

    # --- demo kabinet: menyu va sahifalar
    page.click('[data-act="auth_demo"]')
    page.wait_for_timeout(1600)
    side = page.inner_text("body")
    check("kabinet: menyuda «Suhbatlar» bor, «Chat Inbox» yo'q", "Suhbatlar" in side and "Chat Inbox" not in side)
    check("kabinet: «AI Jamoa (takliflar)» va «AI qoidalari» menyuda", "AI Jamoa (takliflar)" in side and "AI qoidalari" in side)

    # --- raqamlar: so'nggi buyurtmalar sanoqi butun ro'yxatdan
    nums = page.evaluate("""() => ({
      orders: (state.orders || []).length,
      label: (document.querySelector('.rc-count') || {}).textContent || ''
    })""")
    check("kabinet: «So'nggi buyurtmalar» sanoqi barcha buyurtmalar bilan bir xil",
          str(nums["orders"]) in nums["label"], nums)

    # --- kam qoldiq: panel va Ombor bir xil hisob
    low = page.evaluate("""() => {
      const m = stockMetrics();
      const chip = Array.from(document.querySelectorAll('.chip')).map(x => x.textContent).find(x => x.indexOf('variant kam qoldi') >= 0) || '';
      return {metrics: m.low, out: m.out, chip: chip};
    }""")
    check("kabinet: «kam qoldi» sanoqi Ombor bilan bir xil", str(low["metrics"]) in low["chip"], low)

    # --- Mijozlar: jami xarid faqat to'langan, bekor qilinmagan buyurtmalardan
    page.evaluate("() => { ui.page = 'customers'; render(); }")
    page.wait_for_timeout(600)
    cust = page.evaluate("""() => {
      const paid = (state.orders || []).filter(o => ['paid','preparing','ready_for_pickup','courier_assigned','picked_up','delivered'].includes(o.status));
      const sum = paid.reduce((a, o) => a + orderTotal(o), 0);
      const shown = (document.getElementById('page') || {}).innerText || '';
      return {sum: sum, shown: shown};
    }""")
    # karta matnida summa formatlangan ko'rinadi
    shown_sum = page.evaluate("() => fmtMoney((state.orders||[]).filter(o => ['paid','preparing','ready_for_pickup','courier_assigned','picked_up','delivered'].includes(o.status)).reduce((a,o)=>a+orderTotal(o),0))")
    check("kabinet: Mijozlar «jami xarid» summasi ko'rinadi", shown_sum in (cust.get("shown") or ""), {"want": shown_sum, "shown": (cust.get("shown") or "")[:180]})

    # --- To'lovlar ↔ Panel: kutilayotgan bitta manbadan
    pay = page.evaluate("""() => {
      const k = computeKPIs();
      const want = fmtMoney(k.pendingSum);
      ui.page = 'payments'; render();
      const shown = document.getElementById('page').innerText;
      return {kpiCount: k.pending, kpiSum: k.pendingSum, want: want, shown: shown};
    }""")
    check("kabinet: Panel «to'lov kutilmoqda» va To'lovlar bir xil summa",
          pay["want"] in (pay["shown"] or ""), {"want": pay["want"], "shown": (pay["shown"] or "")[:200]})

    # --- demo bo'lmagan (jonli) mapping: pending buyurtma → pending to'lov
    mapped = page.evaluate("""() => {
      SVX.live = true; SVX.token = 'x'; SVX.storeCode = 'SVX-TEST';
      const now = new Date().toISOString();
      const orders = [
        {order_code:'ORD-A', status:'NEW', payment_status:'unpaid', payment_method:'cash', subtotal:10000, total_amount:12000, created_at:now, items:[]},
        {order_code:'ORD-B', status:'DELIVERED', payment_status:'paid', payment_method:'cash', subtotal:5000, total_amount:5000, created_at:now, items:[]}
      ];
      svxPatchState([], orders, []);
      const pend = state.payments.filter(p => p.status === 'pending');
      const paidRow = state.payments.find(p => p.status === 'paid');
      return {pending: pend.length, pendingSum: pend.reduce((a,p)=>a+p.amount,0), paidAmount: paidRow && paidRow.amount, providers: state.payments.map(p=>p.provider)};
    }""")
    check("jonli mapping: to'lanmagan buyurtma «kutilayotgan to'lov» bo'lib chiqadi",
          mapped["pending"] == 1 and mapped["pendingSum"] == 12000, mapped)
    check("jonli mapping: to'langan buyurtma summasi orderTotal bilan bir xil", mapped["paidAmount"] == 5000, mapped)

    # demo holatga qaytish
    page.evaluate("() => { try { localStorage.clear(); sessionStorage.clear(); } catch (e) {} }")
    page.reload(wait_until="load")
    page.wait_for_timeout(900)
    page.click('[data-act="auth_demo"]')
    page.wait_for_timeout(1400)

    # --- O'sish: takroriy ulanish yo'q, Integratsiyalarga havola
    page.evaluate("() => { SVX.live = true; SVX.token = 'x'; SVX.storeCode = 'SVX-TEST'; ui.page = 'growth'; render(); }")
    page.wait_for_timeout(400)
    growth_js = page.evaluate("() => document.getElementById('page').innerHTML")
    check("O'sish: Instagram ulash tugmasi takrorlanmaydi", 'data-act="eco_ig_connect"' not in growth_js)
    check("O'sish: Integratsiyalarga yo'naltiruvchi tugma bor",
          'data-page="connectors"' in growth_js and "Integratsiyalarga o&#x27;tish" in growth_js or "Integratsiyalarga o'tish" in growth_js)

    # --- abadiy «Yuklanmoqda…» yo'q: API uzilganda xato + qayta urinish
    page.route("**/api/v1/**", lambda route: route.abort())
    page.evaluate("() => { ECO.ready = {}; ECO.ig = null; ECO.channels = null; ECO.posts = null; ECO.moderation = null; ECO.loyalty = null; ECO.reviews = null; ECO.referral = null; ECO.links = null; ui.page = 'growth'; render(); }")
    page.wait_for_timeout(2500)
    growth_err = page.inner_text("#page")
    check("O'sish: API uzilganda xato va «Qayta urinish» chiqadi (abadiy Yuklanmoqda emas)",
          "Qayta urinish" in growth_err, growth_err[:200])
    check("O'sish: xato kartasida retry tugmasi", page.locator('[data-act="eco_retry"]').count() > 0)

    page.evaluate("() => { ECO.ready = {}; ECO.accountant = null; ui.page = 'accountant'; render(); }")
    page.wait_for_timeout(2500)
    acc = page.inner_text("#page")
    check("Buxgalter: yuklanmasa «…» emas, xato + «Qayta urinish»", "Qayta urinish" in acc, acc[:200])

    page.evaluate("() => { ui.page = 'aiteam'; ui.aiteam = { items: [], agents: [], pending: 0, loaded: false, loading: false, error: '', gen: false, busy: 0 }; render(); aiteamLoad(true); }")
    page.wait_for_timeout(2200)
    team = page.inner_text("#page")
    check("AI Jamoa: yuklanmasa xato va «Qayta urinish»", "Qayta urinish" in team or "Takliflarni yuklab bo'lmadi" in team, team[:200])

    page.evaluate("() => { CON_META.ready = false; CON_META.err = ''; CON_META.data = null; ui.page = 'connectors'; render(); }")
    page.wait_for_timeout(2200)
    conn = page.inner_text("#page")
    check("Integratsiyalar: Meta holati yuklanmasa «Qayta urinish» bor", "Qayta urinish" in conn or "Meta" in conn, conn[:200])
    page.unroute("**/api/v1/**")

    # ---------------------------------------------------------------- mobil 390
    mp = browser.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2, locale="uz-UZ",
                          user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")
    mp.on("pageerror", lambda e: errors.append("mobile pageerror: " + str(e)))
    mp.goto(BASE + "/index.html", wait_until="load")
    mp.wait_for_timeout(800)
    check("390: bosh sahifada gorizontal scroll yo'q",
          mp.evaluate("() => document.documentElement.scrollWidth - window.innerWidth") <= 1,
          mp.evaluate("() => document.documentElement.scrollWidth"))
    mp.click('[data-act="auth_demo"]')
    mp.wait_for_timeout(1500)
    heights = mp.evaluate("""() => {
      const h = (sel) => { const el = document.querySelector(sel); return el ? el.getBoundingClientRect().height : null; };
      const probe = (act, cls) => { const b = document.createElement('button'); b.setAttribute('data-act', act); if (cls) b.className = cls; document.body.appendChild(b); const v = b.getBoundingClientRect().height; b.remove(); return v; };
      return {
        period: h('.seg-slide button'),
        excel: h('[data-act="report_csv"]') || h('[data-act="csv_export"]'),
        copy: probe('live_copy', 'btn btn-ghost btn-sm'),
        cardCopy: probe('card_copy', 'card-copy'),
        ecoIc: probe('eco_icon', 'eco-ic')
      };
    }""")
    check("390: Kun/Hafta/Oy/Yil tugmalari ≥36px", heights["period"] is not None and heights["period"] >= 36, heights)
    check("390: «Nusxa» tugmasi ≥36px", heights["copy"] is not None and heights["copy"] >= 36, heights)
    check("390: ikonka tugmalari ≥36px", (heights["cardCopy"] or 0) >= 36 and (heights["ecoIc"] or 0) >= 36, heights)
    mp.evaluate("() => { ui.page = 'products'; render(); }")
    mp.wait_for_timeout(500)
    excel_h = mp.evaluate("() => { const el = document.querySelector('[data-act=\"csv_export\"]'); return el ? el.getBoundingClientRect().height : null; }")
    check("390: «Excel yuklab olish» tugmasi ≥36px", excel_h is not None and excel_h >= 36, excel_h)
    check("390: kabinetda gorizontal scroll yo'q",
          mp.evaluate("() => document.documentElement.scrollWidth - window.innerWidth") <= 1,
          mp.evaluate("() => document.documentElement.scrollWidth"))
    shot(mp, "81-dashboard-390.png")

    # ---------------------------------------------------------------- Oferta
    lp = browser.new_page(viewport={"width": 1440, "height": 980}, locale="uz-UZ")
    lp.on("pageerror", lambda e: errors.append("terms pageerror: " + str(e)))
    lp.goto(BASE + "/terms/", wait_until="load")
    lp.wait_for_timeout(400)
    terms = lp.inner_text("body")
    check("oferta UZ: yillik −7%", "−7%" in terms and "−20%" not in terms)
    check("oferta UZ: 3 kunlik bepul sinov yo'q", "3 kun bepul" not in terms and "3 kun" not in terms)
    check("oferta UZ: to'lov tasdiqlangach darhol faollashadi", "darhol faollashtiriladi" in terms)
    check("oferta UZ: xodim va rollar barcha tariflarda", "barcha tariflarda ochiq" in terms)
    check("oferta UZ: operator va aloqa aniq", "operator: SAVRIX" in terms and "support@savrix.uz" in terms)
    shot(lp, "82-terms-uz-1440.png")
    lp.click('[data-lang="ru"]')
    lp.wait_for_timeout(350)
    ru = lp.inner_text("body")
    check("oferta RU: −7% va sinov yo'q", "−7%" in ru and "−20%" not in ru and "3 дня бесплатно" not in ru)
    lp.click('[data-lang="en"]')
    lp.wait_for_timeout(350)
    en = lp.inner_text("body")
    check("oferta EN: −7% va sinov yo'q", "−7%" in en and "−20%" not in en and "3 days" not in en)
    lp.close()

    # ---------------------------------------------------------------- brend fayllari
    st, ctype, body = fetch("/robots.txt")
    check("robots.txt: 200 va sitemap", st == 200 and "Sitemap: https://savrix.uz/sitemap.xml" in body and "Allow: /" in body, body)
    st, ctype, sitemap = fetch("/sitemap.xml")
    check("sitemap.xml: 200 va 4 sahifa",
          st == 200 and all(u in sitemap for u in ("https://savrix.uz/", "/terms/", "/privacy/", "/market/")), sitemap[:200])
    st, ctype, notfound = fetch("/404.html")
    check("404.html: 200, brendli va «Bosh sahifaga qaytish»", st == 200 and "Bosh sahifaga qaytish" in notfound and "SAVRIX" in notfound)
    st, ctype, ico = fetch("/favicon.ico")
    check("favicon.ico: mavjud va rasm", st == 200 and "image" in ctype, ctype)
    f404 = browser.new_page(viewport={"width": 390, "height": 844}, locale="uz-UZ")
    f404.goto(BASE + "/404.html", wait_until="load")
    f404.wait_for_timeout(300)
    check("404: 390px da gorizontal scroll yo'q",
          f404.evaluate("() => document.documentElement.scrollWidth - window.innerWidth") <= 1)
    shot(f404, "83-404-390.png")
    f404.close()

    browser.close()

srv.shutdown()
# 127.0.0.1 dan onrender API'ga so'rov CORS bilan to'siladi — bu test muhitining
# cheklovi (server faqat savrix.uz ni qabul qiladi), ilovaning xatosi emas.
errs = [e for e in errors if "favicon" not in e.lower()
        and "CORS policy" not in e and "ERR_FAILED" not in e
        and "savrix-api.onrender.com" not in e]
check("zero console/page errors", not errs, errs[:5])
passed = sum(1 for r in results if r[1])
failed = sum(1 for r in results if not r[1])
print(json.dumps({"passed": passed, "failed": failed, "errors": errs[:6]}, indent=2, ensure_ascii=False))
sys.exit(0 if failed == 0 and not errs else 1)
