#!/usr/bin/env python3
"""Jonli savrix.uz — kassa skanerining skrinshotlari (kamera oqimidan).

Chromium'ning soxta veb-kamerasi uchun `preview/cam.y4m` fayli shu skriptda
yaşaladi: ichida haqiqiy EAN-13 rasm bor, shuning uchun skaner kodni video
kadridan o'qiydi (rasm yuklash emas — haqiqiy kamera yo'li). Demo hisob
(`maco@abcshop.uz`) ishlatiladi, jonli do'kon ma'lumotiga tegilinmaydi.

Natija: downloads/savrix-pos-scanner.png, downloads/savrix-pos-receipt.png,
downloads/savrix-pos-scanner-mobile.png
"""
import importlib.util
import os
import pathlib
import subprocess

for key, val in {
    "PLAYWRIGHT_BROWSERS_PATH": "/workspace/.pw-browsers",
    "HOME": "/workspace",
    "LD_LIBRARY_PATH": "/workspace/.chromelibs/usr/lib/x86_64-linux-gnu:/workspace/.chromelibs/lib/x86_64-linux-gnu",
    "FONTCONFIG_FILE": "/workspace/.chromelibs/fonts.conf",
}.items():
    os.environ.setdefault(key, val)

from playwright.sync_api import sync_playwright
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
OUT = pathlib.Path("/workspace/downloads")
OUT.mkdir(exist_ok=True)
PREVIEW = HERE / "preview"
PREVIEW.mkdir(exist_ok=True)
SITE = "https://savrix.uz"
CAM = PREVIEW / "cam.y4m"


def load_check():
    spec = importlib.util.spec_from_file_location("chk", HERE / "check_pos_scanner.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def build_camera_file(code: str) -> str:
    """1280×720 kadr: oq fonda EAN-13, 6 sekundlik y4m (Chromium veb-kamera)."""
    if CAM.exists():
        return str(CAM)
    check = load_check()
    bar = Image.open(check.ean13_png(PREVIEW / "ean13-camera.png", code))
    frame = Image.new("RGB", (1280, 720), (238, 240, 243))
    bar = bar.resize((int(bar.width * 1.5), int(bar.height * 1.5)))
    frame.paste(bar, ((1280 - bar.width) // 2, (720 - bar.height) // 2))
    src = PREVIEW / "camera-frame.png"
    frame.save(src)
    subprocess.run(
        ["ffmpeg", "-y", "-loop", "1", "-i", str(src), "-t", "6", "-r", "12",
         "-pix_fmt", "yuv420p", str(CAM)],
        check=True, capture_output=True,
    )
    return str(CAM)


def main():
    check = load_check()
    barcode = check.BARCODE
    cam = build_camera_file(barcode)
    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=[
            "--no-sandbox",
            f"--use-file-for-fake-video-capture={cam}",
            "--use-fake-ui-for-media-stream",
            "--use-fake-device-for-media-stream",
            "--autoplay-policy=no-user-gesture-required",
        ])
        ctx = browser.new_context(viewport={"width": 1440, "height": 900}, locale="uz-UZ", permissions=["camera"])
        page = ctx.new_page()
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)

        page.goto(SITE + "/index.html#/pos", wait_until="load", timeout=90000)
        page.wait_for_timeout(1200)
        if page.query_selector("#auth-email") is None:
            page.click('[data-act="auth_login"]')
        page.wait_for_selector("#auth-email", timeout=30000)
        page.fill("#auth-email", "maco@abcshop.uz")
        page.fill("#auth-pass", "demo12345")
        page.click('[data-act="auth_signin"]')
        page.wait_for_timeout(2000)

        # demo katalogidagi mahsulotga haqiqiy shtrix-kod (faqat brauzer xotirasida)
        page.click('[data-act="nav"][data-page="products"]')
        page.wait_for_timeout(1500)
        page.click('[data-act="prod_open"]')
        page.wait_for_timeout(900)
        page.click('.modal [data-act="prod_edit"]')
        page.wait_for_timeout(900)
        page.fill("#pf-barcode", barcode)
        page.click('[data-act="pf_save"]')
        page.wait_for_timeout(1500)
        if page.query_selector(".modal-back"):
            page.keyboard.press("Escape")
            page.wait_for_timeout(500)

        page.goto(SITE + "/index.html#/pos", wait_until="load", timeout=90000)
        page.wait_for_timeout(1800)
        page.click('[data-act="pos_add"]')
        page.wait_for_timeout(700)
        page.click('[data-act="pos_scan"]')
        page.wait_for_timeout(1000)
        print("kamera:", page.evaluate("() => { const v = document.getElementById('pos-scan-video'); return v ? v.videoWidth : 0; }"))
        page.wait_for_selector("#pos-scan-last .psl-chip", timeout=20000)
        page.wait_for_timeout(1200)
        page.screenshot(path=str(OUT / "savrix-pos-scanner.png"))
        print("savat:", page.evaluate("() => ui.posCart.map(l => l.qty)"))
        print("chip:", page.inner_text("#pos-scan-last").replace("\n", " | "))

        page.click('[data-act="pos_scan_done"]')
        page.wait_for_timeout(800)
        page.evaluate("() => posCheckout()")
        page.wait_for_timeout(1500)
        page.screenshot(path=str(OUT / "savrix-pos-receipt.png"))
        print("chek:", page.evaluate("() => !!document.querySelector('.pos-rcpt-modal .pr-paper')"))

        page.keyboard.press("Escape")
        page.wait_for_timeout(400)
        page.set_viewport_size({"width": 390, "height": 844})
        page.evaluate("() => { ui.posLast = null; ui.posCart = []; render(); }")
        page.wait_for_timeout(800)
        page.click('[data-act="pos_add"]')
        page.wait_for_timeout(600)
        page.click('[data-act="pos_scan"]')
        page.wait_for_timeout(1000)
        page.wait_for_selector("#pos-scan-last .psl-chip", timeout=20000)
        page.wait_for_timeout(900)
        page.screenshot(path=str(OUT / "savrix-pos-scanner-mobile.png"))
        print("konsol xatosi:", len(errors), errors[:3])
        browser.close()


if __name__ == "__main__":
    main()
