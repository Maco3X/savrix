import functools, os, threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "/workspace/.pw-browsers")
os.environ.setdefault("HOME", "/workspace")
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.chromelibs/usr/lib/x86_64-linux-gnu:/workspace/.chromelibs/lib/x86_64-linux-gnu")
os.environ.setdefault("FONTCONFIG_FILE", "/workspace/.chromelibs/fonts.conf")
from playwright.sync_api import sync_playwright

HERE = "/workspace/work/savrix-repo"
PORT = 8881
h = functools.partial(SimpleHTTPRequestHandler, directory=HERE)
h.log_message = lambda *a, **k: None
threading.Thread(target=ThreadingHTTPServer(("127.0.0.1", PORT), h).serve_forever, daemon=True).start()
B = f"http://127.0.0.1:{PORT}"

with sync_playwright() as pw:
    br = pw.chromium.launch(args=["--no-sandbox"])
    ctx = br.new_context(viewport={"width": 390, "height": 844}, locale="uz-UZ")
    p = ctx.new_page()
    p.goto(B + "/index.html", wait_until="load")
    p.wait_for_timeout(800)
    p.click('[data-act="auth_demo"]')
    p.wait_for_timeout(1200)
    p.evaluate("() => { state.voiceReady = false; SVX.live = true; SVX.token='demo'; SVX.storeCode='SVX-D'; ui.page='inbox'; render(); }")
    p.wait_for_timeout(500)
    p.click('[data-act="voice_open"]')
    p.wait_for_timeout(1500)
    mode = p.evaluate("() => ({br: !!VOICE_BR, mode: VOICE_BR_MODE, st: voiceState().status, notice: voiceState().notice, hint: (document.getElementById('voice-hint')||{}).textContent})")
    print("after open:", mode)
    p.fill("#voice-text", "Salom, bugun qancha sotuv bo'ldi?")
    p.click('.voice-send')
    p.wait_for_timeout(1200)
    after = p.evaluate("() => ({st: voiceState().status, msgs: voiceState().msgs.map(m=>m.role+': '+m.text).slice(-3), notice: voiceState().notice})")
    print("after send:", after)
    p.screenshot(path="/workspace/work/savrix-repo/preview/83-voice-browser-390.png")
    br.close()
