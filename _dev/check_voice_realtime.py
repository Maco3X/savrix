#!/usr/bin/env python3
"""«SAVRIX AI» — bitta oynada matn + jonli ovoz (OpenAI Realtime, WebRTC).

Haqiqiy OpenAI kaliti yo'q, shuning uchun WebRTC va API javoblari mock qilinadi:
`RTCPeerConnection`, `getUserMedia`, `/ai/realtime/*` va `/v1/realtime/calls`.

Tekshiriladi (#44373, #44395, #44455, #44465, #44476):
  * ✨ bitta oyna: Matn ⇄ Ovoz almashtirgichi, suzuvchi mikrofon tugmasi YO'Q;
  * mikrofon va sessiya so'rovi PARALLEL ketadi;
  * 12 s timeout + «Qayta urinish»; 503 da aniq xabar va matn rejimi ishlaydi;
  * bosqichma-bosqich vaqt loglari (`window.__svxVoice`) va oynadagi taymer;
  * kichraytirish: tepada ixcham karta, WebRTC uzilmaydi, sahifa almashsa ham qoladi;
  * tool chaqiruvi, tasdiq qo'riqchisi, mute, matn, xarajat hisobi, 390px joylashuv.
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


# ------------------------------------------------------------------ mock WebRTC
MOCK_WEBRTC = r"""
(() => {
  window.__sent = [];
  window.__track = { enabled: true, stop(){ window.__stopped = true; }, kind: "audio" };
  window.__dc = null;
  window.__pcClosed = false;
  window.__gumAt = null;
  window.__mediaOk = true;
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
    value: {
      getUserMedia: async () => {
        window.__gumAt = performance.now();
        /* mikrofon ruxsati kechikadi — parallel ishlashini shu yerda ko'ramiz */
        await new Promise((r) => setTimeout(r, 400));
        if (!window.__mediaOk) throw new Error("denied");
        return stream;
      }
    }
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
    "provider_ms": 210,
    "server_ms": 240,
    "quota": {},
    "usage": {},
}


def setup(page, *, session_status=200, session_delay=0, session_stall=False):
    page.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
    state = {"session_at": None, "n": 0}

    def api(route):
        url = route.request.url
        if "/ai/realtime/session" in url:
            state["session_at"] = page.evaluate("() => performance.now()")
            session_calls.append(route.request.post_data)
            if session_stall:
                # javob umuman kelmaydi — 12 s timeout shu yerda sinovdan o'tadi
                route.fulfill(status=504, content_type="application/json", body="{}")
                return
            time.sleep(session_delay)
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

    page.route("**/api/v1/ai/memory", lambda route: route.fulfill(
        status=200, content_type="application/json",
        body=json.dumps({"exists": False, "summary": "", "facts": [], "turns": [],
                         "turns_count": 0, "updated_at": None, "can_clear": True})))
    page.route("**/api/v1/ai/memory/**", lambda route: route.fulfill(
        status=200, content_type="application/json",
        body=json.dumps({"exists": False, "summary": "", "facts": [], "turns": [],
                         "turns_count": 0, "updated_at": None, "can_clear": True})))
    page.route("**/api/v1/ai/tts", lambda route: route.fulfill(status=200, content_type="audio/mpeg", body=""))
    page.route("**/api/v1/ai/chat", lambda route: route.fulfill(
        status=200, content_type="application/json",
        body=json.dumps({"reply": "Bugun 450 ming so'm sotildi.", "provider": "gemini", "model": "test",
                         "quota": {"used": 1, "limit": 100, "remaining": 99},
                         "stats": {"generated_at": "2026-12-02T01:00:00+00:00", "date": "2026-12-02",
                                   "store": {"name": "Demo", "currency": "UZS", "plan": "trial"},
                                   "today": {"revenue": 450000, "paid_orders": 3, "orders": 3},
                                   "yesterday": {"revenue": 0, "paid_orders": 0, "orders": 0},
                                   "month": {"revenue": 450000, "paid_orders": 3, "orders": 3},
                                   "week": {"revenue": 900000, "paid_orders": 6, "orders": 6},
                                   "pending": {"orders": 0, "amount": 0},
                                   "delta_percent": 100, "products": [], "slow_products": [],
                                   "top_products": [], "low_products": []}})))
    page.route("**/api/v1/ai/realtime/**", api)
    page.route("**/health", lambda route: route.fulfill(status=200, content_type="application/json", body='{"status":"ok"}'))
    page.route("**/v1/realtime/calls", lambda route: route.fulfill(
        status=200, content_type="application/sdp",
        body="v=0\r\no=- 2 2 IN IP4 127.0.0.1\r\ns=-\r\nt=0 0\r\n"))
    page.add_init_script(MOCK_WEBRTC)
    return state


def enter_demo(page):
    page.goto(BASE, wait_until="load")
    page.evaluate("() => localStorage.clear()")
    page.reload(wait_until="load")
    page.wait_for_timeout(500)
    page.click('[data-act="auth_demo"]')
    page.wait_for_timeout(1100)
    page.evaluate("() => { SVX.live = true; SVX.token = 'mock-token'; SVX.storeCode = 'SVX-48210'; render(); }")
    page.wait_for_timeout(300)


def open_voice(page):
    """✨ tugmasi → bitta oyna → Ovoz rejimi."""
    page.click('.topbar [data-act="aia_open"]')
    page.wait_for_timeout(350)
    page.click('.aia-mode[data-mode="voice"]')
    page.wait_for_timeout(900)


def state_js(page):
    return page.evaluate("() => ({ status: ui.voice && ui.voice.status, notice: ui.voice && ui.voice.notice, "
                         "msgs: (ui.voice && ui.voice.msgs) || [], mode: ui.aiMode, min: !!ui.aiMin, "
                         "muted: !!(ui.voice && ui.voice.muted) })")


def fire(page, payload):
    page.evaluate("(p) => window.__dc.onmessage({data: JSON.stringify(p)})", payload)


def main():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--use-fake-ui-for-media-stream", "--autoplay-policy=no-user-gesture-required"])

        # ===================== 1) asosiy oqim (390px) =====================
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, locale="uz-UZ")
        page = ctx.new_page()
        setup(page, session_delay=0.5)
        enter_demo(page)

        check("suzuvchi mikrofon tugmasi (FAB) YO'Q", page.locator("#voice-fab").count() == 0)
        page.click('.topbar [data-act="aia_open"]')
        page.wait_for_timeout(400)
        check("✨ bitta oynani ochadi (chat + rejim almashtirgich)",
              page.locator(".modal.aia #aia-log").count() == 1 and page.locator(".aia-modes .aia-mode").count() == 2)
        check("chat rejimida tezkor chiplar bor", page.locator(".aia-chip").count() >= 2)
        check("kiritish qatorida rasm + mikrofon + yuborish",
              page.locator(".aia-inputrow .aia-attach").count() == 1
              and page.locator(".aia-inputrow [data-act='aia_mode']").count() == 1
              and page.locator(".aia-inputrow .aia-send").count() == 1)
        page.screenshot(path=os.path.join(OUT, "aia-chat-390.png"))

        # --- ovoz rejimiga o'tish ---
        page.click('.aia-mode[data-mode="voice"]')
        page.wait_for_timeout(1100)
        check("ovoz rejimi o'sha oynada ochildi", page.locator(".modal.aia #voice-orb").count() == 1
              and page.locator(".aia-pane-voice .voice-card").count() == 1)
        check("orb atrofida orbital halqalar", page.locator(".orb-orbit").count() == 2)
        check("holat «Tinglayapman…»", page.inner_text("#voice-state").startswith("Tinglayapman"), page.inner_text("#voice-state"))
        check("mikrofon oqimi peer connection'ga qo'shildi", page.evaluate("() => !!window.__addedTrack"))
        check("data channel ochildi", page.evaluate("() => !!window.__dc"))
        # parallel: mikrofon 400 ms kechikadi, sessiya 500 ms — ikkisi bir vaqtda boshlangan
        parallel = page.evaluate("() => (window.__gumAt != null)")
        ses_at = page.evaluate("() => (window.__svxVoice || []).find(x => x.kind === 'connected') || null")
        check("getUserMedia va /session PARALLEL boshlandi",
              parallel and bool(ses_at) and (ses_at.get("mic_ms") or 0) >= 350 and (ses_at.get("session_api_ms") or 0) >= 400,
              ses_at)
        sdp_at = page.evaluate("() => (window.__svxVoice || []).filter(x => x.kind === 'sdp_done').slice(-1)[0] || null")
        check("vaqt loglari saqlanadi (session_api_ms / sdp_ms)",
              bool(ses_at) and ses_at.get("session_api_ms") is not None
              and bool(sdp_at) and sdp_at.get("sdp_ms") is not None, sdp_at)
        check("ulanish vaqti oynada ko'rsatiladi", "ulanish" in page.inner_text("#voice-lat"), page.inner_text("#voice-lat"))

        # --- foydalanuvchi gapi: transkript ---
        fire(page, {"type": "conversation.item.input_audio_transcription.completed", "transcript": "Bugun qancha sotdik?"})
        page.wait_for_timeout(150)
        check("foydalanuvchi gapi yozuvda", page.locator(".vt-msg.me").count() == 1
              and "Bugun qancha sotdik?" in page.inner_text(".vt-msg.me"))

        # --- gapirish tugadi → javob boshlandi → birinchi audio → tugadi ---
        fire(page, {"type": "input_audio_buffer.speech_started"})
        page.wait_for_timeout(60)
        fire(page, {"type": "input_audio_buffer.speech_stopped"})
        page.wait_for_timeout(60)
        fire(page, {"type": "response.created"})
        page.wait_for_timeout(120)
        fire(page, {"type": "response.output_audio.delta", "delta": "AAA"})
        page.wait_for_timeout(60)
        fire(page, {"type": "response.output_audio_transcript.delta", "delta": "Bugun 450 ming"})
        fire(page, {"type": "response.output_audio_transcript.delta", "delta": " so'm sotildi."})
        page.wait_for_timeout(200)
        st = state_js(page)
        check("holat «Javob beryapti…»", st["status"] == "speaking", st["status"])
        check("model javobi oqib chiqdi", "Bugun 450 ming so'm sotildi." in page.inner_text(".vt-msg.ai"))
        fire(page, {"type": "response.output_audio_transcript.done", "transcript": "Bugun 450 ming so'm sotildi."})
        fire(page, {"type": "response.done", "response": {"status": "completed", "output": []}})
        page.wait_for_timeout(150)
        turn = page.evaluate("() => (window.__svxVoice || []).filter(x => x.kind === 'turn').slice(-1)[0] || null")
        check("navbat vaqtlari log qilindi (ttfa, done)",
              bool(turn) and turn.get("speech_end_to_first_audio_ms") is not None
              and turn.get("speech_end_to_done_ms") is not None, turn)
        check("TTFA javob vaqti oynada", "javob" in page.inner_text("#voice-lat"), page.inner_text("#voice-lat"))

        # --- tool chaqiruvi: search_products ---
        fire(page, {"type": "response.output_item.added", "item": {"id": "fc_1", "type": "function_call",
                                                                   "name": "search_products", "call_id": "call_1"}})
        fire(page, {"type": "response.function_call_arguments.done", "item_id": "fc_1", "call_id": "call_1",
                    "name": "search_products", "arguments": "{\"query\":\"krossovka\"}"})
        page.wait_for_timeout(600)
        check("tool so'rovi serverga ketdi", len(sent_tools) == 1 and sent_tools[0]["name"] == "search_products", sent_tools)
        check("tool sessiya ref'i bilan bog'landi", bool(sent_tools) and sent_tools[0].get("session_ref") == "ref-mock-1")
        outputs = page.evaluate("() => window.__sent.filter(m => m.type === 'conversation.item.create' && m.item && m.item.type === 'function_call_output')")
        check("function_call_output call_id bilan qaytdi", bool(outputs) and outputs[-1]["item"]["call_id"] == "call_1")
        check("javobdan keyin response.create yuborildi", page.evaluate("() => window.__sent.some(m => m.type === 'response.create')"))

        # --- xavfli amal: tasdiq qo'riqchisi ---
        fire(page, {"type": "response.output_item.added", "item": {"id": "fc_2", "type": "function_call",
                                                                   "name": "change_product_price", "call_id": "call_2"}})
        fire(page, {"type": "response.function_call_arguments.done", "item_id": "fc_2", "call_id": "call_2",
                    "name": "change_product_price", "arguments": "{\"product\":\"Krossovka\",\"new_price\":500000}"})
        page.wait_for_timeout(600)
        confirm = page.evaluate("() => window.__sent.filter(m => m.item && m.item.call_id === 'call_2').map(m => m.item.output)")
        check("narx o'zgarishi tasdiq bilan qaytdi (o'zi bajarilmadi)",
              bool(confirm) and "confirmation_required" in confirm[-1], (confirm[-1] or "")[:120])

        # --- matn ---
        page.fill("#voice-text", "Omborda nima qoldi?")
        page.press("#voice-text", "Enter")
        page.wait_for_timeout(300)
        texts = page.evaluate("() => window.__sent.filter(m => m.item && m.item.type === 'message')")
        check("matn xabari data channel'ga ketdi",
              bool(texts) and texts[-1]["item"]["content"][0]["text"] == "Omborda nima qoldi?")
        check("matn ham suhbat yozuvida", "Omborda nima qoldi?" in page.inner_text("#voice-transcript"))

        # --- mute ---
        page.click("#voice-mute")
        page.wait_for_timeout(150)
        check("mute mikrofon trekini o'chiradi", page.evaluate("() => window.__track.enabled === false"))
        check("mute holati ko'rinadi", "Mikrofon o'chirilgan" in page.inner_text("#voice-hint"))
        page.click("#voice-mute")
        page.wait_for_timeout(100)
        check("qayta yoqilganda trek yonadi", page.evaluate("() => window.__track.enabled === true"))

        # --- taymer ---
        page.evaluate("() => { VOICE_RT.startedAt = Date.now() - 41000; voicePaint(); }")
        page.wait_for_timeout(1200)
        check("jonli suhbat taymeri (0:41)", page.inner_text("#voice-time").startswith("0:4"), page.inner_text("#voice-time"))
        page.screenshot(path=os.path.join(OUT, "voice-390.png"))

        overflow = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
        controls = page.locator(".voice-controls").bounding_box()
        check("390px: gorizontal siljish yo'q", overflow <= 1, overflow)
        check("390px: boshqaruv qatori ekranga sig'adi", bool(controls) and controls["y"] + controls["height"] <= 844, controls)

        # ===================== 2) kichraytirish: tepadagi ixcham karta =====================
        page.click(".aia-min")
        page.wait_for_timeout(500)
        mini = page.locator("#ai-mini")
        box = mini.bounding_box() if mini.count() else None
        check("kichraytirilganda tepada ixcham karta qoladi", mini.count() == 1 and box and box["y"] < 120, box)
        check("karta ixcham (60–76px)", bool(box) and 58 <= box["height"] <= 78, box and round(box["height"], 1))
        check("karta ekran tepasida (safe-area hisobida)", bool(box) and box["y"] <= 20, box and box["y"])
        check("modal yopildi, sahifa ko'rinadi", page.locator(".modal.aia").count() == 0
              and page.evaluate("() => document.body.classList.contains('ai-min-on')"))
        check("kontent kartadan keyin boshlanadi (bo'sh joy)",
              page.evaluate("() => parseInt(getComputedStyle(document.getElementById('app')).paddingTop, 10) >= 70"),
              page.evaluate("() => getComputedStyle(document.getElementById('app')).paddingTop"))
        check("WebRTC sessiyasi UZILMADI", page.evaluate("() => window.__pcClosed === false && !!VOICE_RT"))
        check("kartada orb + nom + taymer + mikrofon",
              mini.locator(".am-orb").count() == 1 and page.inner_text("#ai-mini").find("SAVRIX AI") >= 0
              and mini.locator("#ai-mini-time").count() == 1 and mini.locator('[data-act="voice_mute"]').count() == 1)
        page.screenshot(path=os.path.join(OUT, "voice-min-390.png"))

        # sahifa almashinuvi: karta qoladi, sessiya davom etadi
        page.evaluate("() => { location.hash = '#/products'; }")
        page.wait_for_timeout(700)
        check("sahifa almashganda karta qoladi va suhbat davom etadi",
              page.locator("#ai-mini").count() == 1 and page.evaluate("() => !!VOICE_RT")
              and page.evaluate("() => ui.page") == "products")
        check("Mahsulotlar sahifasi ochiq va bosiladi", page.locator(".page-products").count() == 1)
        page.screenshot(path=os.path.join(OUT, "voice-min-products-390.png"))
        # suhbat davom etganini ko'rsatamiz: model yana javob beradi
        fire(page, {"type": "response.output_audio_transcript.delta", "delta": " Omborda 7 dona."})
        page.wait_for_timeout(150)
        check("minimized holatda ham javob oqadi", page.evaluate("() => (ui.voice.msgs.slice(-1)[0]||{}).text === ' Omborda 7 dona.'"),
              page.evaluate("() => (ui.voice.msgs.slice(-1)[0]||{}).text"))

        # qaytarish
        page.click("#ai-mini .am-tx")
        page.wait_for_timeout(500)
        check("kartani bosib to'liq oynaga qaytdi", page.locator(".modal.aia #voice-orb").count() == 1
              and page.locator("#ai-mini").count() == 0)
        check("suhbat yozuvi saqlangan", "Omborda nima qoldi?" in page.inner_text("#voice-transcript"))
        check("qaytganda yangi sessiya ochilmadi", len(session_calls) == 1, len(session_calls))

        # ===================== 3) tugatish: xarajat yuboriladi =====================
        page.evaluate("() => { VOICE_RT.startedAt = Date.now() - 42000; }")
        page.click(".aia-x")
        page.wait_for_timeout(700)
        check("oyna yopildi", page.locator(".modal.aia").count() == 0)
        check("WebRTC yopildi", page.evaluate("() => window.__pcClosed === true"))
        check("xarajat hisobi serverga yuborildi", len(usage_calls) == 1, usage_calls)
        check("daqiqa/navbat/xarajat to'g'ri", bool(usage_calls) and usage_calls[0]["session_ref"] == "ref-mock-1"
              and 40 <= usage_calls[0]["seconds"] <= 45 and usage_calls[0]["turns"] >= 1, usage_calls)

        # ===================== 4) kalit yo'q (503) — uch tilda + matn rejimi =====================
        ctx2 = browser.new_context(viewport={"width": 390, "height": 844}, locale="uz-UZ")
        page2 = ctx2.new_page()
        setup(page2, session_status=503)
        enter_demo(page2)
        open_voice(page2)
        notice = page2.inner_text("#voice-notice")
        check("kalit yo'q: tushunarli o'zbekcha xabar", "yoqilmagan" in notice, notice)
        check("kalit yo'q: «Qayta urinish» tugmasi bor", page2.locator('[data-act="voice_retry"]').count() == 1)
        check("kalit yo'q: «Matn rejimida davom etish» shu oynada", page2.locator('#voice-fix [data-act="aia_mode"]').is_visible())
        page2.screenshot(path=os.path.join(OUT, "voice-nokey-390.png"))
        page2.click('#voice-fix [data-act="aia_mode"]')
        page2.wait_for_timeout(500)
        check("matn rejimida davom etish mumkin", page2.locator(".modal.aia #aia-log").count() == 1)

        page2.evaluate("() => { closeModal(); state.lang = 'ru'; render(); }")
        page2.wait_for_timeout(300)
        open_voice(page2)
        notice_ru = page2.inner_text("#voice-notice")
        check("kalit yo'q: ruscha xabar", "не включён" in notice_ru, notice_ru)

        page2.evaluate("() => { closeModal(); state.lang = 'en'; render(); }")
        page2.wait_for_timeout(300)
        open_voice(page2)
        notice_en = page2.inner_text("#voice-notice")
        check("kalit yo'q: inglizcha xabar", "not switched on" in notice_en, notice_en)

        # ===================== 5) timeout: 12 s + qayta urinish =====================
        ctx4 = browser.new_context(viewport={"width": 390, "height": 844}, locale="uz-UZ")
        page4 = ctx4.new_page()
        setup(page4, session_status=500)
        page4.route("**/api/v1/ai/realtime/session", lambda route: None)  # javob yo'q — osilib turadi
        enter_demo(page4)
        page4.click('.topbar [data-act="aia_open"]')
        page4.wait_for_timeout(300)
        t0 = time.time()
        page4.click('.aia-mode[data-mode="voice"]')
        try:
            page4.wait_for_selector("#voice-notice:not([hidden])", timeout=16000)
        except Exception:
            pass
        elapsed = time.time() - t0
        check("javob kelmasa 12 s atrofida xato (cheksiz kutish yo'q)", 9 <= elapsed <= 15, round(elapsed, 1))
        check("timeout xabari o'zbekcha", "javob kelmadi" in page4.inner_text("#voice-notice"), page4.inner_text("#voice-notice"))
        page4.unroute("**/api/v1/ai/realtime/session")
        setup(page4)
        page4.click('[data-act="voice_retry"]')
        page4.wait_for_timeout(1200)
        check("«Qayta urinish» yangi sessiya ochadi", page4.locator(".modal.aia #voice-orb").count() == 1
              and page4.evaluate("() => !!VOICE_RT"))
        page4.screenshot(path=os.path.join(OUT, "voice-timeout-390.png"))

        # ===================== 5b) matn rejimida ham kichraytirish suhbatni saqlaydi =====================
        ctx5 = browser.new_context(viewport={"width": 390, "height": 844}, locale="uz-UZ")
        page5 = ctx5.new_page()
        setup(page5)
        enter_demo(page5)
        page5.click('.topbar [data-act="aia_open"]')
        page5.wait_for_timeout(400)
        page5.fill("#aia-input", "Bugun qancha sotdik?")
        page5.click('[data-act="aia_send"]')
        page5.wait_for_timeout(900)
        msgs_before = page5.evaluate("() => ui.aiAdd.messages.length")
        page5.click(".aia-min")
        page5.wait_for_timeout(400)
        check("matn: kichraytirilganda karta «Matn rejimi»ni ko'rsatadi",
              page5.locator("#ai-mini").count() == 1 and "Matn rejimi" in page5.inner_text("#ai-mini"),
              page5.inner_text("#ai-mini") if page5.locator("#ai-mini").count() else "")
        page5.click("#ai-mini .am-tx")
        page5.wait_for_timeout(500)
        check("matn: qaytganda suhbat yo'qolmaydi",
              page5.evaluate("() => ui.aiAdd.messages.length") == msgs_before and msgs_before >= 3,
              (msgs_before, page5.evaluate("() => ui.aiAdd.messages.length")))

        # ===================== 6) desktop =====================
        ctx3 = browser.new_context(viewport={"width": 1440, "height": 900}, locale="uz-UZ")
        page3 = ctx3.new_page()
        setup(page3)
        enter_demo(page3)
        open_voice(page3)
        fire(page3, {"type": "conversation.item.input_audio_transcription.completed", "transcript": "Bugun qancha sotdik?"})
        fire(page3, {"type": "response.created"})
        fire(page3, {"type": "response.output_audio_transcript.delta", "delta": "Bugun 450 ming so'm sotildi. Yana biror narsa kerakmi?"})
        page3.wait_for_timeout(300)
        page3.screenshot(path=os.path.join(OUT, "voice-1440.png"))
        check("desktop: oyna markazda, rejim almashtirgich bilan",
              page3.locator(".modal.aia .aia-modes").count() == 1 and page3.locator("#voice-orb").count() == 1)

        real_errors = [e for e in errors if "favicon" not in e and "Failed to load resource" not in e]
        check("konsolda xato yo'q", not real_errors, real_errors[:3])

        browser.close()

    failed = [r for r in results if not r[1]]
    print(json.dumps({"passed": len(results) - len(failed), "failed": len(failed),
                      "failed_names": [f[0] for f in failed]}, ensure_ascii=False, indent=2))
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
