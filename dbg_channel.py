import os, pathlib
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "/workspace/.pw-browsers")
os.environ.setdefault("HOME", "/workspace")
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.chromelibs/usr/lib/x86_64-linux-gnu:/workspace/.chromelibs/lib/x86_64-linux-gnu")
os.environ.setdefault("FONTCONFIG_FILE", "/workspace/.chromelibs/fonts.conf")
from playwright.sync_api import sync_playwright
SITE="https://savrix.uz"
with sync_playwright() as pw:
    br=pw.chromium.launch(args=["--no-sandbox"])
    p=br.new_page(viewport={"width":1440,"height":900}, locale="uz-UZ")
    p.goto(SITE+"/index.html", wait_until="load", timeout=90000); p.wait_for_timeout(1500)
    if p.query_selector("#auth-email") is None: p.click('[data-act="auth_login"]')
    p.wait_for_selector("#auth-email"); p.fill("#auth-email","maco@abcshop.uz"); p.fill("#auth-pass","demo12345")
    p.click('[data-act="auth_signin"]'); p.wait_for_timeout(4000)
    print("live:", p.evaluate("() => ({live: SVX.live, code: SVX.storeCode, plan: state.business.plan, feats: state.planFeatures, role: (typeof roleId==='function'?roleId():null)})"))
    p.evaluate("() => { ui.page='channel'; render(); }"); p.wait_for_timeout(2000)
    print("page:", p.evaluate("() => ui.page"))
    print("txt:", p.inner_text("#page")[:600].replace("\n"," | "))
    print("offline:", p.evaluate("() => typeof ecoOfflineHTML==='function' ? ecoOfflineHTML().slice(0,80) : 'n/a'"))
    print("ecoLIVE:", p.evaluate("() => ecoLive()"))
    p.screenshot(path="/workspace/downloads/dbg-channel.png")
    br.close()
