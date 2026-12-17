#!/usr/bin/env python3
"""Kassa (POS) — jonli kamera shtrix-kod skaneri, tezkor to'lov va chek (Macho #70573).

Demo panel (maco@abcshop.uz — serverga so'rov ketmaydi) ichida haqiqiy
foydalanuvchi yo'li tekshiriladi:

1. mahsulotga haqiqiy EAN-13 shtrix-kod yoziladi (mahsulot formasi orqali);
2. «Skanerlash» → kamera oynasi ochiladi, video oqimi keladi;
3. EAN-13 rasmi «Rasmdan o'qish» bilan o'qiladi → mahsulot savatga tushadi;
4. kod qo'lda ham kiritiladi (Enter) → savatda soni oshadi;
5. Naqd + tezkor foiz → qaytim hisoblanadi; Qarz mijozsiz qabul qilinmaydi;
6. sotuv yakunlanadi → chek preview (raqam, mahsulot, jami, to'lov) chiqadi;
7. UZ / EN / RU va telefon (390) / kompyuter (1440) ko'rinishi, konsol xatosi 0.

Ishga tushirish:  python3 check_pos_scanner.py [--site URL]
"""
import functools
import os
import pathlib
import socket
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

for key, val in {
    "PLAYWRIGHT_BROWSERS_PATH": "/workspace/.pw-browsers",
    "HOME": "/workspace",
    "LD_LIBRARY_PATH": "/workspace/.chromelibs/usr/lib/x86_64-linux-gnu:/workspace/.chromelibs/lib/x86_64-linux-gnu",
    "FONTCONFIG_FILE": "/workspace/.chromelibs/fonts.conf",
}.items():
    os.environ.setdefault(key, val)

from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / "preview"
OUT.mkdir(exist_ok=True)
BARCODE = None  # quyida hisoblanadi (to'g'ri nazorat raqami bilan)

def ean13_check(first12: str) -> str:
    total = sum((1 if i % 2 == 0 else 3) * int(d) for i, d in enumerate(first12))
    return str((10 - total % 10) % 10)

BARCODE = "478000123456" + ean13_check("478000123456")

# ---------------------------------------------------------------- EAN-13 rasm
_L = ["0001101", "0011001", "0010011", "0111101", "0100011",
      "0110001", "0101111", "0111011", "0110111", "0001011"]
_G = ["0100111", "0110011", "0011011", "0100001", "0011101",
      "0111001", "0000101", "0010001", "0001001", "0010111"]
_R = ["1110010", "1100110", "1101100", "1000010", "1011100",
      "1001110", "1010000", "1000100", "1001000", "1110100"]
_PARITY = ["LLLLLL", "LLGLGG", "LLGGLG", "LLGGGL", "LGLLGG",
           "LGGLLG", "LGGGLL", "LGLGLG", "LGLGGL", "LGGLGL"]


def ean13_png(path: pathlib.Path, code: str = BARCODE) -> pathlib.Path:
    assert len(code) == 13 and code.isdigit(), code
    digits = [int(ch) for ch in code]
    pattern = "101"
    parity = _PARITY[digits[0]]
    for i, d in enumerate(digits[1:7]):
        pattern += (_L if parity[i] == "L" else _G)[d]
    pattern += "01010"
    for d in digits[7:]:
        pattern += _R[d]
    pattern += "101"
    unit, height, quiet = 4, 220, 40
    width = quiet * 2 + len(pattern) * unit
    img = Image.new("RGB", (width, height + 40), "white")
    draw = ImageDraw.Draw(img)
    x = quiet
    for bit in pattern:
        if bit == "1":
            draw.rectangle([x, 10, x + unit - 1, height], fill="black")
        x += unit
    draw.text((quiet, height + 12), code, fill="black")
    img.save(path)
    return path


# ---------------------------------------------------------------- yordamchilar
results = []


def check(name, cond, extra=""):
    results.append((name, bool(cond)))
    print(("OK   " if cond else "FAIL ") + name + ("" if cond else "  :: " + str(extra)[:260]), flush=True)


def demo_login(page, base: str):
    page.goto(base + "/index.html#/pos", wait_until="load", timeout=90000)
    page.wait_for_timeout(900)
    # landing → «Kirish»
    if page.query_selector("#auth-email") is None:
        btn = page.query_selector('[data-act="auth_login"]')
        if btn:
            btn.click()
    page.wait_for_selector("#auth-email", timeout=30000)
    page.fill("#auth-email", "maco@abcshop.uz")
    page.fill("#auth-pass", "demo12345")
    page.click('[data-act="auth_signin"]')
    page.wait_for_timeout(1600)


def main():
    site = None
    args = sys.argv[1:]
    if "--site" in args:
        site = args[args.index("--site") + 1]
    srv = None
    if site:
        base = site.rstrip("/")
        origin = base
    else:
        sock = socket.socket()
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        sock.close()
        handler = functools.partial(SimpleHTTPRequestHandler, directory=str(HERE))
        handler.log_message = lambda *a, **k: None
        srv = ThreadingHTTPServer(("127.0.0.1", port), handler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{port}"
        origin = base

    barcode_file = ean13_png(HERE / "preview" / "ean13-demo.png")
    errors = []

    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=[
            "--no-sandbox",
            "--use-fake-ui-for-media-stream",
            "--use-fake-device-for-media-stream",
            "--autoplay-policy=no-user-gesture-required",
        ])
        ctx = browser.new_context(
            viewport={"width": 1440, "height": 940}, device_scale_factor=1,
            locale="uz-UZ", permissions=["camera"],
        )
        page = ctx.new_page()
        page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
        page.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" else None)

        demo_login(page, base)
        check("demo panel ochildi", page.query_selector(".sidebar, .side, nav") is not None)

        # ---- 1. mahsulotga haqiqiy shtrix-kod yozish (mahsulot formasi) ----
        page.click('[data-act="nav"][data-page="products"]')
        page.wait_for_timeout(1200)
        opened = False
        el = page.query_selector('[data-act="prod_open"]')
        if el:
            el.click()
            opened = True
        page.wait_for_timeout(900)
        # mahsulot kartasi → «Tahrirlash»
        if page.query_selector('.modal [data-act="prod_edit"]'):
            page.click('.modal [data-act="prod_edit"]')
            page.wait_for_timeout(900)
        has_form = page.query_selector("#pf-barcode") is not None
        check("mahsulot formasida «Shtrix-kod» maydoni bor", has_form, page.url)
        if has_form:
            page.fill("#pf-barcode", BARCODE)
            page.click('[data-act="pf_save"]')
            page.wait_for_timeout(1200)
            saved = page.evaluate("""(code) => (state.products || []).some(
                (p) => (p.variants || []).some((v) => String(v.barcode || '') === code))""", BARCODE)
            check("shtrix-kod mahsulotga saqlandi", saved)
            hit = page.evaluate("""(code) => {
                const h = posFindByCode(code);
                return h ? h.product.name : '';
            }""", BARCODE)
            check("posFindByCode haqiqiy EAN kodni topadi", bool(hit), hit)
        else:
            check("shtrix-kod mahsulotga saqlandi", False)
            check("posFindByCode haqiqiy EAN kodni topadi", False)
            page.keyboard.press("Escape")

        if page.query_selector(".modal-back"):
            page.keyboard.press("Escape")
            page.wait_for_timeout(400)

        # ---- 2. kassa sahifasi va kamera oynasi ----
        page.goto(origin + "/index.html#/pos", wait_until="load")
        page.wait_for_timeout(1400)
        check("Kassa sahifasi ochildi", page.query_selector("#pos-code") is not None)
        btn = page.query_selector('[data-act="pos_scan"]')
        check("«Skanerlash» tugmasi bor", btn is not None)
        btn.click()
        page.wait_for_selector(".pos-scan-modal", timeout=15000)
        page.wait_for_timeout(2200)
        check("skaner oynasi (modal) ochildi", page.query_selector(".pos-scan-modal") is not None)
        video_ok = page.evaluate("""() => {
            const v = document.getElementById('pos-scan-video');
            return !!v && v.videoWidth > 0 && !!v.srcObject;
        }""")
        check("kamera oqimi keldi (video o'lchami > 0)", video_ok)
        status_cls = page.get_attribute("#pos-scan-status", "class") or ""
        check("holat «Kodni ramka ichiga tuting»", "ready" in status_cls, status_cls)
        engine = page.evaluate("() => ('BarcodeDetector' in window) ? 'BarcodeDetector' : 'ZXing (CDN)'")
        print("     · dekoder:", engine)
        page.screenshot(path=str(OUT / "pos-scan-1-open-1440.png"))

        # ---- 3. rasmdan o'qish (haqiqiy EAN-13) ----
        page.set_input_files("#pos-scan-file", str(barcode_file))
        page.wait_for_timeout(3500)
        chip = page.query_selector("#pos-scan-last .psl-chip")
        check("rasmdan EAN-13 o'qildi → oxirgi skan chipi", chip is not None)
        lines = page.evaluate("() => ui.posCart.length")
        check("mahsulot savatga tushdi", lines == 1, lines)
        page.screenshot(path=str(OUT / "pos-scan-2-found-1440.png"))

        # ---- 4. kodni qo'lda kiritish ----
        page.fill("#pos-scan-code", BARCODE)
        page.press("#pos-scan-code", "Enter")
        page.wait_for_timeout(900)
        qty = page.evaluate("() => ui.posCart.reduce((a,l)=>a+l.qty,0)")
        check("qo'lda kod kiritish savatga qo'shadi (dona 2)", qty == 2, qty)

        # topilmagan kod: aniq xabar + tez qo'shish
        page.fill("#pos-scan-code", "9999999999999")
        page.press("#pos-scan-code", "Enter")
        page.wait_for_timeout(600)
        nf = page.query_selector("#pos-scan-nf")
        check("topilmagan kodda «Topilmadi» bloki", nf is not None and not nf.get_attribute("hidden"))
        check("«Tez qo'shish» havolasi bor", page.query_selector('[data-act="pos_scan_add"]') is not None)

        page.click('[data-act="pos_scan_done"]')
        page.wait_for_timeout(600)
        check("skaner yopildi, kamera to'xtatildi",
              page.evaluate("() => !ui.posScan || ui.posScan.stop === true"))

        # ---- 5. to'lov: Naqd qaytim + Qarz majburiyligi ----
        check("Naqd / Karta / Qarz uchta tugma",
              len(page.query_selector_all(".pos-payseg button")) == 3,
              len(page.query_selector_all(".pos-payseg button")))
        total = page.evaluate("() => posTotal()")
        page.click('.pos-payseg button[data-v="cash"]')
        page.wait_for_timeout(300)
        page.click('.pos-qbtn[data-p="100"]')
        page.wait_for_timeout(400)
        check("100% tezkor tugma to'langan summani to'ldiradi",
              page.evaluate("() => posPaidNum()") == total, total)
        page.fill("#pos-paid", str(total + 5000))
        page.wait_for_timeout(300)
        check("qaytim avtomatik hisoblanadi", page.evaluate("() => posChangeNum()") == 5000,
              page.evaluate("() => posChangeNum()"))

        page.click('.pos-payseg button[data-v="debt"]')
        page.wait_for_timeout(400)
        check("Qarz: mijoz/telefon maydonlari chiqadi", page.query_selector("#pos-debt-name") is not None)
        page.evaluate("() => { ui.posCart = ui.posCart.slice(); }")
        page.click('[data-act="pos_checkout"]')
        page.wait_for_timeout(700)
        check("Qarz mijozsiz — mijoz oynasi ochiladi",
              page.query_selector(".pos-cust-modal") is not None)
        page.keyboard.press("Escape")
        page.wait_for_timeout(400)

        # ---- 6. Naqd sotuv → chek preview ----
        page.click('.pos-payseg button[data-v="cash"]')
        page.wait_for_timeout(300)
        page.fill("#pos-paid", str(total + 5000))
        page.wait_for_timeout(300)
        page.screenshot(path=str(OUT / "pos-pay-3-cash-1440.png"))
        page.click('[data-act="pos_checkout"]')
        page.wait_for_timeout(1500)
        check("chek oynasi chiqdi", page.query_selector(".pos-rcpt-modal .pr-paper") is not None)
        rtext = page.inner_text(".pos-rcpt-modal .pr-paper") if page.query_selector(".pos-rcpt-modal .pr-paper") else ""
        rtext_up = rtext.upper()
        check("chekda sotuv raqami", "SOTUV" in rtext_up or "SALE" in rtext_up, rtext[:80])
        check("chekda mahsulot qatori", "×" in rtext)
        check("chekda to'lov turi (Naqd)", "Naqd" in rtext, rtext[-160:])
        check("chekda qaytim", "Qaytim" in rtext, rtext[-160:])
        check("«Chop etish» tugmasi", page.query_selector('[data-act="pos_rcpt_print"]') is not None)
        check("«Telegramga yuborish» tugmasi", page.query_selector('[data-act="pos_rcpt_send"]') is not None)
        page.screenshot(path=str(OUT / "pos-rcpt-4-1440.png"))
        state_ok = page.evaluate("""() => {
            const o = (state.orders || []).find((x) => x.channel === 'pos');
            return o ? { pay: o.posPay, status: o.payment.status, paid: o.posPaid, change: o.posChange } : null;
        }""")
        check("buyurtma kassada saqlandi (naqd, to'langan)",
              bool(state_ok) and state_ok["pay"] == "cash" and state_ok["status"] == "paid", state_ok)
        page.keyboard.press("Escape")
        page.wait_for_timeout(400)

        # ---- 7. Qarz sotuvi (mijoz bilan) ----
        page.click('[data-act="pos_add"]')
        page.wait_for_timeout(500)
        page.click('.pos-payseg button[data-v="debt"]')
        page.wait_for_timeout(400)
        page.fill("#pos-debt-name", "Dilnoza Karimova")
        page.fill("#pos-debt-phone", "+998901112233")
        page.wait_for_timeout(300)
        page.screenshot(path=str(OUT / "pos-pay-5-debt-1440.png"))
        page.click('[data-act="pos_checkout"]')
        page.wait_for_timeout(1600)
        debt_receipt = page.query_selector(".pos-rcpt-modal .pr-paper")
        check("qarz cheki chiqdi", debt_receipt is not None)
        dtext = page.inner_text(".pos-rcpt-modal .pr-paper") if debt_receipt else ""
        check("chekda «Qarz» va mijoz", "Qarz" in dtext and "Dilnoza" in dtext, dtext[-200:])
        page.screenshot(path=str(OUT / "pos-rcpt-6-debt-1440.png"))
        debt_state = page.evaluate("""() => {
            const o = (state.orders || []).find((x) => x.posPay === 'debt');
            return o ? { pay: o.posPay, status: o.payment.status, who: o.customer } : null;
        }""")
        check("qarz buyurtmasi «unpaid» va mijozga bog'langan",
              bool(debt_state) and debt_state["status"] == "unpaid" and "Dilnoza" in str(debt_state["who"]), debt_state)
        page.keyboard.press("Escape")

        # ---- 8. tillar ----
        for lang, expect in (("ru", "Сканировать"), ("en", "Scan")):
            page.evaluate("(l) => { state.lang = l; save(); render(); }", lang)
            page.wait_for_timeout(700)
            txt = page.inner_text(".pos-tools" if page.query_selector(".pos-tools") else "body")
            check(f"{lang.upper()}: skaner tugmasi tarjima", expect in txt, txt[:120])

        # ---- 9. telefon (390) ----
        page.set_viewport_size({"width": 390, "height": 844})
        page.evaluate("() => { state.lang = 'uz'; ui.posPay = 'cash'; ui.posCart = []; ui.posLast = null; save(); render(); }")
        page.wait_for_timeout(1000)
        page.click('#pos-cart [data-act="pos_add"]' if page.query_selector('#pos-cart [data-act="pos_add"]') else '[data-act="pos_add"]')
        page.wait_for_timeout(600)
        check("telefonda savatga qo'shildi", page.evaluate("() => ui.posCart.length") >= 1,
              page.evaluate("() => ui.posCart.length"))
        page.screenshot(path=str(OUT / "pos-mobile-7-cart-390.png"))
        check("telefonda gorizontal siljish yo'q",
              page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth") <= 1,
              page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth"))
        page.click('[data-act="pos_scan"]')
        page.wait_for_timeout(2500)
        check("telefonda skaner oynasi ochiladi", page.query_selector(".pos-scan-modal") is not None)
        page.screenshot(path=str(OUT / "pos-mobile-8-scan-390.png"))
        page.click('[data-act="pos_scan_done"]')
        page.wait_for_timeout(500)
        page.click('#pos-cart [data-act="pos_checkout"]')
        page.wait_for_timeout(1600)
        check("telefonda chek oynasi", page.query_selector(".pos-rcpt-modal") is not None,
              page.evaluate("() => ({cart: ui.posCart.length, pay: ui.posPay, modal: !!document.querySelector('.modal-back')})"))
        page.screenshot(path=str(OUT / "pos-mobile-9-rcpt-390.png"))

        check("konsol xatosi yo'q", len(errors) == 0, errors[:3])
        browser.close()

    if srv:
        srv.shutdown()
    done = sum(1 for _, ok in results if ok)
    print(f"\n{done}/{len(results)} tekshiruv o'tdi")
    return 0 if done == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
