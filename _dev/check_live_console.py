import os
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "/workspace/.pw-browsers")
os.environ.setdefault("HOME", "/workspace")
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.chromelibs/usr/lib/x86_64-linux-gnu:/workspace/.chromelibs/lib/x86_64-linux-gnu")
os.environ.setdefault("FONTCONFIG_FILE", "/workspace/.chromelibs/fonts.conf")
from playwright.sync_api import sync_playwright

SITE = "https://savrix.uz"
for w, h, tag in ((1440, 900, "1440"), (390, 844, "390")):
    errs = []
    with sync_playwright() as pw:
        br = pw.chromium.launch(args=["--no-sandbox"])
        p = br.new_page(viewport={"width": w, "height": h}, locale="uz-UZ")
        p.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
        p.on("console", lambda m: errs.append("console: " + m.text) if m.type == "error" else None)
        p.goto(SITE + "/index.html", wait_until="load", timeout=90000)
        p.wait_for_timeout(4000)
        p.evaluate("() => window.scrollTo(0, document.body.scrollHeight/2)")
        p.wait_for_timeout(1500)
        p.goto(SITE + "/market/index.html", wait_until="load", timeout=90000)
        p.wait_for_timeout(3000)
        if p.locator("#welcome-splash").count() and p.locator("#welcome-splash").is_visible():
            p.evaluate("() => closeWelcomeSplash()")
        p.wait_for_timeout(1500)
        p.goto(SITE + "/terms/index.html", wait_until="load")
        p.wait_for_timeout(600)
        br.close()
    print(tag, "console errors:", len(errs))
    for e in errs[:6]:
        print("   ", e[:200])
