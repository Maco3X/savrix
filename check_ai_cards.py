#!/usr/bin/env python3
"""AI → Agent sozlamalari: har karta o'z «✎»si bilan (Macho #73073).

Lokal `index.html` (file://) ustida tekshiradi:
  * sahifada umumiy «O'zgartirish/Saqlash» qatori yo'q;
  * har tahrirlanadigan kartada bitta «✎» bor, «AI javoblar limiti» va
    «AI xotirasi»da yo'q;
  * bitta kartani ochganda faqat o'sha karta maydonlari ochiladi va
    «Saqlash / Bekor qilish» o'sha kartaning ichida chiqadi;
  * ikki karta birga ochiq tura oladi, birini saqlash ikkinchisining
    tugallanmagan matnini yo'qotmaydi va saqlamaydi;
  * saqlangandan keyin qiymat qayta yuklashda ham qoladi;
  * 390px da tugmalar 44px dan kichik emas, gorizontal siljish yo'q.
"""
import os, json, sys

os.environ["LD_LIBRARY_PATH"] = "/workspace/.chromelibs/usr/lib/x86_64-linux-gnu:/workspace/.chromelibs/lib/x86_64-linux-gnu"
os.environ["FONTCONFIG_FILE"] = "/workspace/.chromelibs/fonts.conf"
os.environ["PLAYWRIGHT_BROWSERS_PATH"] = "/workspace/.pw-browsers"
os.environ["HOME"] = "/workspace"

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.abspath(__file__))
URL = "file://" + os.path.join(ROOT, "index.html")
OUT = "/workspace/downloads"
os.makedirs(OUT, exist_ok=True)

errors = []
fails = []


def check(name, cond, extra=""):
    print(("  OK  " if cond else "  FAIL") + "  " + name + ((" — " + str(extra)) if extra else ""))
    if not cond:
        fails.append(name)


with sync_playwright() as pw:
    b = pw.chromium.launch(args=["--no-sandbox"])
    ctx = b.new_context(viewport={"width": 1440, "height": 1000}, locale="uz-UZ")
    p = ctx.new_page()
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.on("console", lambda m: errors.append("console:" + m.text) if m.type == "error" else None)
    p.goto(URL, wait_until="load")
    p.wait_for_timeout(1200)
    if p.locator('[data-act="auth_demo"]').count():
        p.click('[data-act="auth_demo"]')
        p.wait_for_timeout(2000)
    p.evaluate("() => { ui.page = 'ai'; ui.aiTab = 'settings'; ui.aiEditCards = {}; render(true); }")
    p.wait_for_timeout(900)

    print("\n== 1) tahrirsiz holat ==")
    check("pageerror yo'q", not errors, errors[:3])
    n_global = p.evaluate("""() => document.querySelectorAll('[data-act="ai_edit"],[data-act="ai_save"]').length""")
    check("sahifada umumiy ai_edit/ai_save tugmasi yo'q", n_global == 0, n_global)
    ed = p.evaluate("""() => Array.from(document.querySelectorAll('.ai-card-edit')).map(x => x.getAttribute('data-card'))""")
    check("«✎» kartalar: prompt, sales, agent, limits", ed == ["prompt", "sales", "agent", "limits"], ed)
    quota_edit = p.evaluate("""() => !!document.querySelector('.ai-quota-card .ai-card-edit')""")
    check("«AI javoblar limiti» kartasida «✎» yo'q", quota_edit is False)
    mem_edit = p.evaluate("""() => !!document.querySelector('.ai-mem-card .ai-card-edit')""")
    check("«AI xotirasi»da «✎» yo'q", mem_edit is False)
    locked = p.evaluate("""() => ({
        store: document.getElementById('ai-store').readOnly,
        prompt: document.getElementById('ai-prompt').readOnly,
        sales: document.getElementById('ai-sales-prompt').readOnly,
        bars: document.querySelectorAll('.ai-card-bar').length
    })""")
    check("maydonlar qulf (readonly) va saqlash qatori yo'q", locked["store"] and locked["prompt"] and locked["sales"] and locked["bars"] == 0, locked)
    p.screenshot(path=OUT + "/savrix-ai-edit-1.png", full_page=False)
    p.screenshot(path=OUT + "/savrix-ai-edit-1-full.png", full_page=True)
    # statsionar «o'qish» uchun: matnni belgilash mumkinmi
    sel = p.evaluate("""() => { const ta = document.getElementById('ai-prompt'); ta.focus();
        ta.setSelectionRange(0, 10); return ta.selectionEnd - ta.selectionStart; }""")
    check("qulflangan matnni belgilash mumkin (readonly)", sel == 10, sel)

    print("\n== 2) bitta karta tahrirda ==")
    p.click('.ai-card-edit[data-card="prompt"]')
    p.wait_for_timeout(700)
    st = p.evaluate("""() => ({
        prompt: !document.getElementById('ai-prompt').readOnly,
        store: document.getElementById('ai-store').readOnly,
        bars: document.querySelectorAll('.ai-card-bar').length,
        barSaves: (() => { const b = document.querySelector('.ai-prompt-card .ai-card-bar [data-act="ai_save"]'); return b ? b.getAttribute('data-card') : null; })(),
        editOn: !!document.querySelector('.ai-prompt-card .ai-card-edit.on')
    })""")
    check("faqat «Tizim ko'rsatmasi» ochildi", st["prompt"] and st["store"] and st["bars"] == 1 and st["editOn"], st)
    check("«Saqlash» shu kartaga bog'langan", st["barSaves"] == "prompt", st["barSaves"])
    p.screenshot(path=OUT + "/savrix-ai-edit-2.png", full_page=False)

    print("\n== 3) ikki karta ochiq: birini saqlash ikkinchisini buzmaydi ==")
    # ikkinchi kartani ham ochamiz
    p.click('.ai-card-edit[data-card="sales"]')
    p.wait_for_timeout(700)
    p.fill("#ai-prompt", "SISTEM TEST — o'zbekcha iliq ohang")
    p.fill("#ai-sales-prompt", "SOTUV TEST — qoralama")
    p.wait_for_timeout(200)
    open_now = p.evaluate("() => Object.keys(ui.aiEditCards).filter(k => ui.aiEditCards[k])")
    check("ikki karta birga ochiq", sorted(open_now) == ["prompt", "sales"], open_now)
    # faqat prompt kartasini saqlaymiz
    p.click('.ai-prompt-card [data-act="ai_save"]')
    p.wait_for_timeout(1200)
    after = p.evaluate("""() => ({
        custom: state.aiSettings.promptCustom,
        sales: state.aiSettings.salesPrompt,
        salesDom: document.getElementById('ai-sales-prompt').value,
        promptDom: document.getElementById('ai-prompt').value,
        promptLocked: document.getElementById('ai-prompt').readOnly,
        salesLocked: document.getElementById('ai-sales-prompt').readOnly,
        open: Object.keys(ui.aiEditCards).filter(k => ui.aiEditCards[k]),
        savedChip: !!document.querySelector('.ai-prompt-card [data-saved-card="prompt"]'),
        bars: document.querySelectorAll('.ai-card-bar').length
    })""")
    check("prompt saqlandi", (after["custom"] or "").startswith("SISTEM TEST"), after["custom"])
    check("sales QORALAMA holatda saqlanmadi", (after["sales"] or "") != "SOTUV TEST — qoralama", repr(after["sales"]))
    check("sales kartasi ochiq va matni joyida", after["open"] == ["sales"] and after["salesDom"] == "SOTUV TEST — qoralama", after)
    check("prompt kartasi qulflandi", after["promptLocked"] is True)
    check("saved-strip global emas — faqat prompt kartasida «Saqlandi»", after["savedChip"] is True and after["bars"] == 1)
    p.screenshot(path=OUT + "/savrix-ai-edit-3.png", full_page=False)

    print("\n== 4) sales kartasini saqlash + qayta yuklash ==")
    p.click('.ai-sales-card [data-act="ai_save"]')
    p.wait_for_timeout(1200)
    saved = p.evaluate("""() => ({ sales: state.aiSettings.salesPrompt, open: Object.keys(ui.aiEditCards).filter(k => ui.aiEditCards[k]) })""")
    check("sales saqlandi va karta yopildi", saved["sales"] == "SOTUV TEST — qoralama" and saved["open"] == [], saved)
    p.reload(wait_until="load")
    p.wait_for_timeout(1500)
    if p.locator('[data-act="auth_demo"]').count():
        p.click('[data-act="auth_demo"]')
        p.wait_for_timeout(1600)
    p.evaluate("() => { ui.page = 'ai'; ui.aiTab = 'settings'; render(true); }")
    p.wait_for_timeout(900)
    reloaded = p.evaluate("""() => ({
        prompt: document.getElementById('ai-prompt').value,
        sales: document.getElementById('ai-sales-prompt').value,
        locked: document.getElementById('ai-sales-prompt').readOnly
    })""")
    check("qayta yuklashdan keyin prompt qoldi", reloaded["prompt"].startswith("SISTEM TEST"), reloaded["prompt"][:40])
    check("qayta yuklashdan keyin sales qoldi", reloaded["sales"] == "SOTUV TEST — qoralama", reloaded["sales"])
    check("qayta yuklashdan keyin karta yana qulf", reloaded["locked"] is True)

    print("\n== 5) «Bekor qilish» faqat o'z kartasini tashlaydi ==")
    p.click('.ai-card-edit[data-card="prompt"]')
    p.wait_for_timeout(500)
    p.fill("#ai-prompt", "BEKOR QILINADIGAN MATN")
    p.wait_for_timeout(150)
    p.click('.ai-prompt-card [data-act="ai_cancel"]')
    p.wait_for_timeout(900)
    cancel = p.evaluate("""() => ({ prompt: document.getElementById('ai-prompt').value,
        custom: state.aiSettings.promptCustom, locked: document.getElementById('ai-prompt').readOnly })""")
    check("«Bekor qilish» matnni qaytardi va qulfladi",
          cancel["prompt"].startswith("SISTEM TEST") and cancel["locked"] is True, cancel)

    print("\n== 6) agent toggle darhol qo'llanadi ==")
    before_tg = p.evaluate("() => state.aiSettings.notifyTelegram")
    p.click("#ai-notify-tg")
    p.wait_for_timeout(900)
    after_tg = p.evaluate("""() => ({ v: state.aiSettings.notifyTelegram,
        saved: !!document.querySelector('.dash-split .ai-card-saved') })""")
    check("«✎»siz toggle darhol saqlandi", after_tg["v"] != before_tg, after_tg)
    p.click("#ai-notify-tg")
    p.wait_for_timeout(700)

    print("\n== 7) 390px mobil ==")
    m = ctx.new_page()
    m.set_viewport_size({"width": 390, "height": 844})
    m.on("pageerror", lambda e: errors.append("mobile:" + str(e)))
    m.goto(URL, wait_until="load")
    m.wait_for_timeout(1200)
    if m.locator('[data-act="auth_demo"]').count():
        m.click('[data-act="auth_demo"]')
        m.wait_for_timeout(1800)
    m.evaluate("() => { ui.page = 'ai'; ui.aiTab = 'settings'; ui.aiEditCards = {}; render(true); }")
    m.wait_for_timeout(800)
    m.click('.ai-card-edit[data-card="agent"]')
    m.wait_for_timeout(700)
    mob = m.evaluate("""() => {
      const box = (s) => { const el = document.querySelector(s); if (!el) return null;
        const r = el.getBoundingClientRect(); return {w: Math.round(r.width), h: Math.round(r.height), right: Math.round(r.right)}; };
      const edits = Array.from(document.querySelectorAll('.ai-card-edit')).map(e => Math.round(e.getBoundingClientRect().height));
      const btns = Array.from(document.querySelectorAll('.ai-card-bar .btn')).map(e => Math.round(e.getBoundingClientRect().height));
      return { edits, btns, overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
               save: box('.ai-card-bar [data-act="ai_save"]') };
    }""")
    check("«✎» 390px da ≥44px", all(h >= 44 for h in mob["edits"]), mob["edits"])
    check("saqlash/bekor 390px da ≥44px", mob["btns"] and all(h >= 44 for h in mob["btns"]), mob["btns"])
    check("390px gorizontal siljish yo'q", mob["overflow"] <= 0, mob["overflow"])
    m.screenshot(path=OUT + "/savrix-ai-edit-mobile.png", full_page=False)

    print("\n== 8) ru va en matnlari ==")
    for lang in ("ru", "en"):
        p.evaluate("(l) => { state.lang = l; ui.page = 'ai'; ui.aiTab = 'settings'; ui.aiEditCards = {prompt: true}; render(true); }", lang)
        p.wait_for_timeout(600)
        txt = p.inner_text(".ai-prompt-card .ai-card-bar")
        ok = ("{{" not in txt) and ("ai.save_hint" not in txt) and len(txt.strip()) > 0
        check(lang + ": karta qatori tarjimasi bor", ok, txt.replace("\n", " | ")[:120])
    p.evaluate("() => { state.lang = 'uz'; render(true); }")

    print("\n== 9) «Agent sozlamalari» va «Spam va limit» kartalari ==")
    p.evaluate("() => { ui.page='ai'; ui.aiTab='settings'; ui.aiEditCards={}; ui.aiSavedCards={}; render(true); }")
    p.wait_for_timeout(700)
    p.click('.ai-card-edit[data-card="agent"]')
    p.wait_for_timeout(600)
    st2 = p.evaluate("""() => ({ store: !document.getElementById('ai-store').readOnly,
        lim: document.getElementById('ai-cust-limit').readOnly }) """)
    check("agent kartasi ochildi, limits qulf qoldi", st2["store"] is True and st2["lim"] is True, st2)
    p.fill("#ai-store", "MACO Wear TEST")
    p.wait_for_timeout(150)
    p.click('.dash-split .card [data-act="ai_save"]')
    p.wait_for_timeout(1100)
    ag = p.evaluate("""() => ({ name: state.aiSettings.storeName, locked: document.getElementById('ai-store').readOnly,
        chip: !!document.querySelector('.dash-split .ai-card-saved') }) """)
    check("agent kartasi saqlandi va qulflandi", ag["name"] == "MACO Wear TEST" and ag["locked"] is True, ag)
    check("agent kartasida «✓ Saqlandi»", ag["chip"] is True)

    p.click('.ai-card-edit[data-card="limits"]')
    p.wait_for_timeout(600)
    p.fill("#ai-cust-limit", "25")
    p.fill("#ai-op-phone", "+998 90 111 22 33")
    p.wait_for_timeout(150)
    p.click('.limit-card [data-act="ai_save"]')
    p.wait_for_timeout(1100)
    lms = p.evaluate("""() => ({ lim: state.aiSettings.limits.perCustomerDaily, phone: state.aiSettings.operatorPhone,
        locked: document.getElementById('ai-cust-limit').readOnly, name: state.aiSettings.storeName }) """)
    check("limits kartasi saqlandi", lms["lim"] == 25 and lms["phone"] == "+998 90 111 22 33" and lms["locked"] is True, lms)
    check("limits saqlash agent kartasini o'zgartirmadi", lms["name"] == "MACO Wear TEST", lms["name"])

    p.reload(wait_until="load")
    p.wait_for_timeout(1500)
    if p.locator('[data-act="auth_demo"]').count():
        p.click('[data-act="auth_demo"]')
        p.wait_for_timeout(1600)
    p.evaluate("() => { ui.page = 'ai'; ui.aiTab = 'settings'; render(true); }")
    p.wait_for_timeout(900)
    rl = p.evaluate("""() => ({ name: document.getElementById('ai-store').value,
        lim: document.getElementById('ai-cust-limit').value, phone: document.getElementById('ai-op-phone').value }) """)
    check("qayta yuklashdan keyin agent+limits qiymatlari qoldi",
          rl["name"] == "MACO Wear TEST" and rl["lim"] == "25" and rl["phone"] == "+998 90 111 22 33", rl)

    print("\n== errors ==")
    print(errors[:6] if errors else "yo'q")
    b.close()

print("\nNATIJA:", "HAMMASI OK" if not fails else ("XATO: " + ", ".join(fails)))
sys.exit(0 if not fails else 1)
