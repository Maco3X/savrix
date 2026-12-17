#!/usr/bin/env python3
"""«Jonli suhbat» — qo'lsiz uzluksiz tsikl tekshiruvi (stub API, 390x844 iPhone).

Bir bosishdan keyin: tinglash → VAD jimlikni sezadi → /ai/transcribe →
/ai/chat → /ai/tts ovozi → yana tinglash.  Ikkinchi bosish kerak emas.
"""
import json, os, threading, functools, time
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

for k, v in {
    "PLAYWRIGHT_BROWSERS_PATH": "/workspace/.pw-browsers", "HOME": "/workspace",
    "LD_LIBRARY_PATH": "/workspace/.chromelibs/usr/lib/x86_64-linux-gnu:/workspace/.chromelibs/lib/x86_64-linux-gnu",
    "FONTCONFIG_FILE": "/workspace/.chromelibs/fonts.conf",
}.items():
    os.environ[k] = v
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "preview")
os.makedirs(OUT, exist_ok=True)
PORT = 8844
BASE = "http://127.0.0.1:%d/index.html" % PORT
API = "https://savrix-api.onrender.com"
HDR = {"access-control-allow-origin": "*", "access-control-allow-headers": "*",
       "access-control-allow-methods": "*", "content-type": "application/json"}

h = functools.partial(SimpleHTTPRequestHandler, directory=HERE)
h.log_message = lambda *a, **k: None
srv = ThreadingHTTPServer(("127.0.0.1", PORT), h)
threading.Thread(target=srv.serve_forever, daemon=True).start()

results, errors, calls = [], [], []
CUR = {"post_data": "", "headers": {}}
STATE = {"chat_mode": "ok", "n_transcribe": 0, "n_chat": 0, "n_tts": 0}
STORE = {"store_code": "SVX-30164", "name": "MACO STORE", "slug": "maco-store", "plan": "trial",
         "currency": "UZS", "phone": None, "address": None, "is_active": True, "status": "active",
         "role": "owner", "created_at": "2026-11-30T10:00:00Z"}


def check(name, cond, extra=""):
    results.append((name, bool(cond)))
    print(("✓ " if cond else "✗ ") + name + (("  " + str(extra)[:200]) if extra else ""), flush=True)


def api_answer(path, method, body):
    if path.endswith("/ai/quota") or "/ai/quota" in path:
        return 200, {"plan": "trial", "period": "2026-12", "limit": 100, "used": 3, "remaining": 97,
                     "exhausted": False, "ai_enabled": True,
                     "period_start": "2026-12-01T00:00:00Z", "period_end": "2027-01-01T00:00:00Z"}
    if path.endswith("/ai/transcribe"):
        STATE["n_transcribe"] += 1
        return 200, {"text": "Bugun qancha sotildi?" if STATE["n_transcribe"] % 2 else "Yana nima qilay?",
                     "lang": "uz", "provider": "stub", "model": "stub"}
    if path.endswith("/ai/chat"):
        STATE["n_chat"] += 1
        if STATE["chat_mode"] == "limit":
            return 402, {"error": {"code": "ai_limit_reached",
                                   "message": "Bu oy uchun AI javoblar tugadi. Tarifni yangilang."}}
        return 200, {"reply": "Bugun to'rt buyurtma bo'ldi, jami bir yuz yigirma ming so'm.",
                     "provider": "stub", "model": "stub", "stats": None, "actions": []}
    if path.endswith("/ai/tts"):
        STATE["n_tts"] += 1
        return 200, {"__binary": True}
    if path.endswith("/stores/me") or path.endswith("/auth/me"):
        return 200, dict(STORE, plan_state={"status": "active", "days_left": 12})
    if "/products" in path or "/orders" in path or "/payments/receipts" in path or "/inventory/movements" in path:
        return 200, {"items": [], "total": 0, "limit": 200, "offset": 0}
    if path.endswith("/health"):
        return 200, {"status": "ok"}
    return 200, {"ok": True, "items": [], "total": 0, "days_left": 12, "plan": "trial"}


def stub(ctx):
    def handler_fn(route):
        req = route.request
        path = req.url.split(API, 1)[-1]
        body = {}
        if req.post_data:
            try:
                body = json.loads(req.post_data)
            except Exception:
                body = {}
        calls.append({"method": req.method, "path": path, "body": body})
        CUR["post_data"] = req.post_data or ""
        CUR["headers"] = dict(req.headers)
        if req.method == "OPTIONS":
            return route.fulfill(status=204, headers=HDR, body="")
        status, payload = api_answer(path.split("?")[0], req.method, body)
        if isinstance(payload, dict) and payload.get("__binary"):
            return route.fulfill(status=200, headers={"access-control-allow-origin": "*",
                                                      "content-type": "audio/mpeg"}, body=b"ID3mp3stub")
        return route.fulfill(status=status, headers=HDR, body=json.dumps(payload))
    ctx.route(API + "/**", handler_fn)


INIT = """
window.__recorders = []; window.__micCalls = []; window.__micDenied = false;
window.__level = 0; window.__nodes = 0;
navigator.mediaDevices = navigator.mediaDevices || {};
navigator.mediaDevices.getUserMedia = function (constraints) {
  window.__micCalls.push(constraints || {});
  if (window.__micDenied) {
    const e = new Error('denied'); e.name = 'NotAllowedError';
    return Promise.reject(e);
  }
  const track = { kind: 'audio', readyState: 'live', stop: function () { window.__trackStopped = (window.__trackStopped||0)+1; } };
  const stream = { getTracks: function () { return [track]; }, getAudioTracks: function () { return [track]; } };
  return Promise.resolve(stream);
};
window.MediaRecorder = class {
  static isTypeSupported(t) { return /^audio\\/(webm|mp4)/.test(t); }
  constructor(stream, opts) { this.stream = stream; this.state = 'inactive';
    this.mimeType = (opts && opts.mimeType) || 'audio/webm'; window.__recorders.push(this); }
  start() { this.state = 'recording'; }
  stop() {
    if (this.state === 'inactive') return;
    this.state = 'inactive';
    const self = this;
    setTimeout(function () {
      if (self.ondataavailable) self.ondataavailable({ data: new Blob([new Uint8Array([1,2,3,4,5])], { type: self.mimeType }) });
      if (self.onstop) self.onstop();
    }, 5);
  }
};
window.AudioContext = class {
  constructor() { this.state = 'running'; this.sampleRate = 48000; this.destination = {}; }
  resume() { this.state = 'running'; return Promise.resolve(); }
  close() { this.state = 'closed'; return Promise.resolve(); }
  createBuffer(ch, len) { return { length: len }; }
  createBufferSource() {
    window.__nodes++;
    const node = { buffer: null, connect: function () {},
      start: function () { setTimeout(function () { if (node.onended) node.onended(); }, 40); } };
    return node;
  }
  createMediaStreamSource() { return { connect: function () {} }; }
  createAnalyser() {
    return { fftSize: 1024, smoothingTimeConstant: 0.5,
      getFloatTimeDomainData: function (arr) {
        const a = window.__level || 0;
        for (let i = 0; i < arr.length; i++) arr[i] = (Math.random() * 2 - 1) * a;
      } };
  }
  decodeAudioData(ab, ok) { const buf = { duration: 0.2 }; if (ok) setTimeout(function(){ ok(buf); }, 4); return Promise.resolve(buf); }
};
Object.defineProperty(window.HTMLMediaElement.prototype, 'src', {
  set: function (v) { this.__src = v; }, get: function () { return this.__src || ''; } });
window.HTMLMediaElement.prototype.play = function(){ window.__plays=(window.__plays||0)+1; return Promise.resolve(); };
window.HTMLMediaElement.prototype.pause = function(){};
window.HTMLMediaElement.prototype.load = function(){};
window.speechSynthesis = { getVoices: function () { return [{ name: 'Samantha', lang: 'en-US' }]; },
  speak: function () {}, cancel: function () {}, speaking: false };
window.__plays = 0;
"""


def speak_segment(page, level=0.25, ms=900, tail=1250):
    """Ovoz balandligini boshqaradi: gap + jimlik (VAD o'zi to'xtatadi)."""
    page.evaluate("() => { window.__level = 0; }")
    page.wait_for_timeout(520)              # kalibrlash
    page.evaluate("(l) => { window.__level = l; }", level)
    page.wait_for_timeout(ms)               # gap
    page.evaluate("() => { window.__level = 0; }")
    page.wait_for_timeout(tail)             # jimlik → auto-stop


def main():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, locale="uz-UZ")
        ctx.add_init_script(INIT)
        stub(ctx)
        page = ctx.new_page()
        page.on("console", lambda m: errors.append("console:" + m.text)
                if m.type == "error" and "402" not in m.text else None)
        page.on("pageerror", lambda e: errors.append("pageerror:" + str(e)))

        page.goto(BASE, wait_until="load")
        page.evaluate("""() => { localStorage.clear();
          localStorage.setItem('asa.svx.token', 'test-access');
          localStorage.setItem('asa.svx.store', 'SVX-30164');
          localStorage.setItem('asa.svx.live', '1');
          localStorage.setItem('asa.auth', '1'); }""")
        page.reload(wait_until="load")
        page.wait_for_timeout(1500)
        page.evaluate("() => { location.hash = '#/inbox'; }")
        page.wait_for_timeout(900)

        bar = page.locator('.page-inbox [data-act="voice_open"]')
        check("voice button is on the Chat page", bar.count() == 1)
        bar.first.click()
        page.wait_for_timeout(700)
        check("orb opens", page.locator("#voice-orb").count() == 1)
        check("mic asked once at start", page.evaluate("() => window.__micCalls.length") == 1,
              page.evaluate("() => window.__micCalls.length"))
        check("state is listening", "Tinglayapman" in page.inner_text("#voice-state"),
              page.inner_text("#voice-state"))
        page.screenshot(path=os.path.join(OUT, "voice-live-390-listening.png"))

        # --- 1-navbat: gap → jimlik → avtomatik yuborish ---
        speak_segment(page)
        page.wait_for_timeout(600)
        check("turn 1: transcribe called", STATE["n_transcribe"] == 1, STATE)
        check("turn 1: chat called without a second tap", STATE["n_chat"] == 1, STATE)
        check("turn 1: tts played", STATE["n_tts"] == 1, STATE)
        page.screenshot(path=os.path.join(OUT, "voice-live-390-speak.png"))
        page.wait_for_timeout(700)
        check("turn 1: mic re-armed automatically (listening)", "Tinglayapman" in page.inner_text("#voice-state"),
              page.inner_text("#voice-state"))

        # --- 2-navbat: yana gap, yana javob ---
        speak_segment(page)
        page.wait_for_timeout(900)
        check("turn 2: second chat back to back", STATE["n_chat"] == 2, STATE)
        check("turn 2: second tts", STATE["n_tts"] == 2, STATE)
        check("mic still asked only once", page.evaluate("() => window.__micCalls.length") == 1,
              page.evaluate("() => window.__micCalls.length"))
        check("no «ruxsat berilmadi» notice", "ruxsat berilmadi" not in page.inner_text("body"))

        # --- 402: limit → aniq xabar, jimlik yo'q ---
        STATE["chat_mode"] = "limit"
        page.wait_for_timeout(700)
        speak_segment(page)
        page.wait_for_timeout(1400)
        notice = page.inner_text("#voice-notice") if page.locator("#voice-notice").is_visible() else ""
        check("402 shows a clear message", "javoblar tugadi" in notice.lower(), notice)
        page.screenshot(path=os.path.join(OUT, "voice-live-390-limit.png"))
        STATE["chat_mode"] = "ok"

        # --- orb: yana bir bosish — tugatadi ---
        page.click("#voice-orb", force=True)
        page.wait_for_timeout(400)
        check("second tap ends the call", page.locator(".voice-screen").count() == 0)
        check("zero console errors", not errors, errors[:3])

        browser.close()

    ok = sum(1 for _, r in results if r)
    print("\n%d/%d passed" % (ok, len(results)))
    return 0 if ok == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
