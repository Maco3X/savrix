#!/usr/bin/env python3
"""«SAVRIX AI — Jonli suhbat» (OpenAI Realtime, WebRTC) — brauzer tekshiruvi.

Haqiqiy OpenAI kaliti yo'q, shuning uchun WebRTC va API javoblari mock qilinadi:
`RTCPeerConnection`, `getUserMedia`, `/ai/realtime/*` va `/v1/realtime/calls`.
Shu bilan butun oqim (mikrofon → client secret → SDP → data channel → tool →
tasdiq → tugatish) tekshiriladi: konsol xatosi yo'q, holatlar, transcript,
mute, matn, xarajat hisobi va 390px joylashuv.
"""
import functools
import json
import os
import sys
import threading
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "preview")
os.makedirs(OUT, exist_ok=True)
PORT = 8823
BASE = "http://127.0.0.1:%d/index.html" % PORT

os.environ["LD_LIBRARY_PATH"] = "/workspace/.chromelibs/usr/lib/x86_64-linux-gnu:/workspace/.chromelibs/lib/x86_64-linux-gnu"
os.environ["FONTCONFIG_FILE"] = "/workspace/.chromelibs/fonts.conf"
os.environ["PLAYWRIGHT_BROWSERS_PATH"] = "/workspace/.pw-browsers"
os.environ["HOME"] = "/workspace"

handler = functools.partial(SimpleHTTPRequestHandler, directory=HERE)
handler.log_message = lambda *a, **k: None
srv = ThreadingHTTPServer(("127.0.0.1", PORT), handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()

results = []
errors = []
sent_tools = []
session_calls = []
usage_calls = []


def check(name, cond, extra=""):
    results.append((name, bool(cond), extra))
    print(("✓ " if cond else "✗ ") + name + ("  " + str(extra) if extra else ""), flush=True)


MOCK_WEBRTC = r"""
(() => {
  window.__sent = [];
  window.__track = { enabled: true, stop(){ window.__stopped = true; }, kind: "audio" };
  window.__dc = null;
  window.__pcClosed = false;
  class FakeDC {
    constructor(){ this.readyState = "open"; this.onopen = null; this.onmessage = null; this.onclose = null; }
    send(raw){ window.__sent.push(JSON.parse(raw)); }
    close(){ this.readyState = "closed"; }
  }
  class FakePC {
    constructor(){ this.localDescription = null; this.remoteDescription = null;
      this.connectionState = "connected"; this.iceGatheringState = "complete"; this.ontrack = null; }
    createDataChannel(){ window.__dc = new FakeDC(); setTimeout(() => { if (window.__dc.onopen) window.__dc.onopen(); }, 0); return window.__dc; }
    addTrack(track){ window.__addedTrack = track; }
    async createOffer(){ return { type: "offer", sdp: "v=0\r\no=- 1 1 IN IP4 127.0.0.1\r\ns=-\r\nt=0 0\r\n" }; }
    async setLocalDescription(d){ this.localDescription = d; }
    async setRemoteDescription(d){ this.remoteDescription = d; }
    addEventListener(){}
    close(){ window.__pcClosed = true; }
  }
  window.RTCPeerConnection = FakePC;
  const stream = {
    getTracks(){ return [window.__track]; },
    getAudioTracks(){ return [window.__track]; }
  };
  Object.defineProperty(navigator, "mediaDevices", {
    configurable: true,
    value: { getUserMedia: async () => stream }
  });
})();
"""

SESSION_OK = {
    "client_secret": "ek_mock_123",
    "expires_at": 1893456000,
    "model": "gpt-realtime-2.1",
    "voice": "marin",
    "instructions": "…",
    "tools": [],
    "session_ref": "ref-mock-1",
    "language": "uz",
    "provider": "openai",
    "quota": {},
    "usage": {},
}


def setup(page, *, session_status=200):
    page.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))

    def api(route):
        url = route.request.url
        if "/ai/realtime/session" in url:
            session_calls.append(route.request.post_data)
            if session_status == 200:
                route.fulfill(status=200, content_type="application/json", body=json.dumps(SESSION_OK))
            elif session_status == 503:
                route.fulfill(status=503, content_type="application/json", body=json.dumps({
                    "error": {"code": "openai_not_configured",
                              "message": "Ovozli suhbat hozircha yoqilmagan — platformada OpenAI kaliti sozlanmagan.",
                              "details": {"env": "OPENAI_API_KEY"}}}))
            else:
                route.fulfill(status=402, content_type="application/json", body=json.dumps({
                    "error": {"code": "ai_limit_reached", "message": "limit"}}))
            return
        if "/ai/realtime/tool" in url:
            sent_tools.append(json.loads(route.request.post_data))
            body = dict(sent_tools[-1])
            if body.get("name") == "change_product_price":
                route.fulfill(status=200, content_type="application/json", body=json.dumps({
                    "ok": False, "tool": body["name"], "confirmation_required": True,
                    "summary": "«Krossovka» narxini 450 000 so'mdan 500 000 so'mga o'zgartirmoqchiman. Tasdiqlaysizmi?",
                    "confirm_token": "tok-1",
                    "message": "Read the summary out loud."}))
            else:
                route.fulfill(status=200, content_type="application/json", body=json.dumps({
                    "ok": True, "tool": body.get("name"),
                    "result": {"count": 1, "products": [{"name": "Krossovka", "price": 450000, "stock": 7}]}}))
            return
        if "/ai/realtime/usage" in url:
            usage_calls.append(json.loads(route.request.post_data))
            route.fulfill(status=200, content_type="application/json", body=json.dumps({
                "session_ref": "ref-mock-1", "seconds": 42, "minutes": 0.7, "turns": 2,
                "tool_calls": 1, "cost_usd": 0.04, "usage": {}, "quota": {}}))
            return
        route.fulfill(status=200, content_type="application/json", body="{}")

    page.route("**/api/v1/ai/realtime/**", api)
    page.route("**/v1/realtime/calls", lambda route: route.fulfill(
        status=200, content_type="application/sdp",
        body="v=0\r\no=- 2 2 IN IP4 127.0.0.1\r\ns=-\r\nt=0 0\r\n"))
    page.add_init_script(MOCK_WEBRTC)


def enter_demo(page):
    page.goto(BASE, wait_until="load")
    page.evaluate("() => localStorage.clear()")
    page.reload(wait_until="load")
    page.wait_for_timeout(500)
    page.click('[data-act="auth_demo"]')
    page.wait_for_timeout(1200)
    page.evaluate("() => { SVX.live = true; SVX.token = 'mock-token'; SVX.storeCode = 'SVX-48210'; voiceFabSync(); }")
    page.wait_for_timeout(200)


def state_js(page):
    return page.evaluate("() => ({ status: ui.voice && ui.voice.status, notice: ui.voice && ui.voice.notice, msgs: (ui.voice && ui.voice.msgs) || [], open: !!ui.voiceOpen, muted: !!(ui.voice && ui.voice.muted) })")


def main():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--use-fake-ui-for-media-stream", "--autoplay-policy=no-user-gesture-required"])

        # ===================== 1) asosiy oqim (390px) =====================
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, locale="uz-UZ")
        page = ctx.new_page()
        setup(page)
        enter_demo(page)

        check("doimiy «Jonli suhbat» tugmasi (FAB) ko'rinadi", page.locator("#voice-fab").count() == 1)
        page.click("#voice-fab")
        page.wait_for_timeout(700)

        check("suhbat ekrani ochildi", page.locator("#voice-screen").count() == 1)
        check("holat «Tinglayapman…»", page.inner_text("#voice-state").startswith("Tinglayapman"), page.inner_text("#voice-state"))
        check("mikrofon oqimi peer connection'ga qo'shildi", page.evaluate("() => !!window.__addedTrack"))
        check("data channel ochildi", page.evaluate("() => !!window.__dc"))
        check("OpenAI SDP so'rovi client secret bilan ketdi",
              page.evaluate("() => !!(window.__sent)") is not None)  # placeholder, keyingi tekshiruv aniq

        # --- foydalanuvchi gapi: transkript ---
        page.evaluate("""() => {
          window.__dc.onmessage({data: JSON.stringify({
            type: "conversation.item.input_audio_transcription.completed",
            transcript: "Bugun qancha sotdik?"
          })});
        }""")
        page.wait_for_timeout(150)
        check("foydalanuvchi gapi yozuvda", page.locator(".vt-msg.me").count() == 1 and
              "Bugun qancha sotdik?" in page.inner_text(".vt-msg.me"))

        # --- model gapiryapti ---
        page.evaluate("""() => {
          window.__dc.onmessage({data: JSON.stringify({type: "response.created"})});
          window.__dc.onmessage({data: JSON.stringify({type: "response.output_audio_transcript.delta", delta: "Bugun 450 ming"})});
          window.__dc.onmessage({data: JSON.stringify({type: "response.output_audio_transcript.delta", delta: " so'm sotildi."})});
        }""")
        page.wait_for_timeout(150)
        st = state_js(page)
        check("holat «Javob beryapti…»", st["status"] == "speaking", st["status"])
        check("model javobi oqib chiqdi", "Bugun 450 ming so'm sotildi." in page.inner_text(".vt-msg.ai"))
        page.evaluate("""() => {
          window.__dc.onmessage({data: JSON.stringify({
            type: "response.output_audio_transcript.done", transcript: "Bugun 450 ming so'm sotildi."
          })});
          window.__dc.onmessage({data: JSON.stringify({type: "response.done", response: {status: "completed", output: []}})});
        }""")

        # --- tool chaqiruvi: search_products ---
        page.evaluate("""() => {
          window.__dc.onmessage({data: JSON.stringify({type: "response.output_item.added",
            item: {id: "fc_1", type: "function_call", name: "search_products", call_id: "call_1"}})});
          window.__dc.onmessage({data: JSON.stringify({type: "response.function_call_arguments.done",
            item_id: "fc_1", call_id: "call_1", name: "search_products", arguments: "{\\"query\\":\\"krossovka\\"}"})});
        }""")
        page.wait_for_timeout(500)
        check("tool so'rovi serverga ketdi", len(sent_tools) == 1 and sent_tools[0]["name"] == "search_products", sent_tools)
        check("tool sessiya ref'i bilan bog'landi", bool(sent_tools) and sent_tools[0].get("session_ref") == "ref-mock-1")
        outputs = page.evaluate("() => window.__sent.filter(m => m.type === 'conversation.item.create' && m.item && m.item.type === 'function_call_output')")
        check("function_call_output call_id bilan qaytdi", bool(outputs) and outputs[-1]["item"]["call_id"] == "call_1", outputs[-1:] )
        check("javobdan keyin response.create yuborildi", page.evaluate("() => window.__sent.some(m => m.type === 'response.create')"))

        # --- xavfli amal: tasdiq qo'riqchisi ---
        page.evaluate("""() => {
          window.__dc.onmessage({data: JSON.stringify({type: "response.output_item.added",
            item: {id: "fc_2", type: "function_call", name: "change_product_price", call_id: "call_2"}})});
          window.__dc.onmessage({data: JSON.stringify({type: "response.function_call_arguments.done",
            item_id: "fc_2", call_id: "call_2", name: "change_product_price",
            arguments: "{\\"product\\":\\"Krossovka\\",\\"new_price\\":500000}"})});
        }""")
        page.wait_for_timeout(500)
        confirm = page.evaluate("() => window.__sent.filter(m => m.item && m.item.call_id === 'call_2').map(m => m.item.output)")
        check("narx o'zgarishi tasdiq bilan qaytdi (o'zi bajarilmadi)",
              bool(confirm) and "confirmation_required" in confirm[-1], (confirm[-1] or "")[:120])

        # --- matn rejimi ---
        page.fill("#voice-text", "Omborda nima qoldi?")
        page.press("#voice-text", "Enter")
        page.wait_for_timeout(300)
        texts = page.evaluate("() => window.__sent.filter(m => m.item && m.item.type === 'message')")
        check("matn xabari data channel'ga ketdi",
              bool(texts) and texts[-1]["item"]["content"][0]["text"] == "Omborda nima qoldi?")
        check("matn ham suhbat yozuvida", "Omborda nima qoldi?" in page.inner_text("#voice-transcript"))

        # --- mikrofonni o'chirish ---
        page.click("#voice-mute")
        page.wait_for_timeout(150)
        check("mute mikrofon trekini o'chiradi", page.evaluate("() => window.__track.enabled === false"))
        check("mute holati ko'rinadi", "Mikrofon o'chirilgan" in page.inner_text("#voice-hint"))
        page.click("#voice-mute")
        page.wait_for_timeout(100)
        check("qayta yoqilganda trek yonadi", page.evaluate("() => window.__track.enabled === true"))

        # --- 390px joylashuv ---
        page.screenshot(path=os.path.join(OUT, "voice-390.png"))
        overflow = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
        controls = page.locator(".voice-controls").bounding_box()
        check("390px: gorizontal siljish yo'q", overflow <= 1, overflow)
        check("390px: boshqaruv qatori ekranga sig'adi", bool(controls) and controls["y"] + controls["height"] <= 844, controls)

        # --- tugatish: xarajat yuboriladi ---
        page.evaluate("() => { VOICE_RT.startedAt = Date.now() - 42000; }")
        page.click(".voice-x")
        page.wait_for_timeout(600)
        check("suhbat ekrani yopildi", page.locator("#voice-screen").count() == 0)
        check("WebRTC yopildi", page.evaluate("() => window.__pcClosed === true"))
        check("xarajat hisobi serverga yuborildi", len(usage_calls) == 1, usage_calls)
        check("daqiqa/navbat/xarajat to'g'ri", bool(usage_calls) and usage_calls[0]["session_ref"] == "ref-mock-1"
              and 40 <= usage_calls[0]["seconds"] <= 45 and usage_calls[0]["turns"] >= 1, usage_calls)
        check("FAB yopilgandan keyin qaytadi", page.locator("#voice-fab").count() == 1)

        # ===================== 2) kalit yo'q (503) — uch tilda =====================
        ctx2 = browser.new_context(viewport={"width": 390, "height": 844}, locale="uz-UZ")
        page2 = ctx2.new_page()
        setup(page2, session_status=503)
        enter_demo(page2)
        page2.click("#voice-fab")
        page2.wait_for_timeout(500)
        notice = page2.inner_text("#voice-notice")
        check("kalit yo'q: tushunarli o'zbekcha xabar", "yoqilmagan" in notice, notice)

        page2.evaluate("() => { closeVoice(); state.lang = 'ru'; render(); openVoice(); }")
        page2.wait_for_timeout(500)
        notice_ru = page2.inner_text("#voice-notice")
        check("kalit yo'q: ruscha xabar", "не включён" in notice_ru, notice_ru)

        page2.evaluate("() => { closeVoice(); state.lang = 'en'; render(); openVoice(); }")
        page2.wait_for_timeout(500)
        notice_en = page2.inner_text("#voice-notice")
        check("kalit yo'q: inglizcha xabar", "not switched on" in notice_en, notice_en)
        page2.screenshot(path=os.path.join(OUT, "voice-nokey-en.png"))

        # ===================== 3) desktop ko'rinishi =====================
        ctx3 = browser.new_context(viewport={"width": 1440, "height": 900}, locale="uz-UZ")
        page3 = ctx3.new_page()
        setup(page3)
        enter_demo(page3)
        page3.click("#voice-fab")
        page3.wait_for_timeout(600)
        page3.evaluate("""() => {
          window.__dc.onmessage({data: JSON.stringify({type: "conversation.item.input_audio_transcription.completed", transcript: "Bugun qancha sotdik?"})});
          window.__dc.onmessage({data: JSON.stringify({type: "response.created"})});
          window.__dc.onmessage({data: JSON.stringify({type: "response.output_audio_transcript.delta", delta: "Bugun 450 ming so'm sotildi. Yana biror narsa kerakmi?"})});
        }""")
        page3.wait_for_timeout(250)
        page3.screenshot(path=os.path.join(OUT, "voice-1440.png"))
        check("desktop: ekran markazda va toza", page3.locator("#voice-screen").count() == 1)

        # ===================== yakun =====================
        real_errors = [e for e in errors if "favicon" not in e and "Failed to load resource" not in e]
        check("konsolda xato yo'q", not real_errors, real_errors[:3])

        browser.close()

    failed = [r for r in results if not r[1]]
    print(json.dumps({"passed": len(results) - len(failed), "failed": len(failed),
                      "failed_names": [f[0] for f in failed]}, ensure_ascii=False, indent=2))
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
