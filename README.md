# SAVRIX — veb-prototip

Instagram/Telegram chatlarini bitta oynada birlashtiruvchi, AI savdo agenti ombor va buyurtmalar bilan
haqiqiy bog'langan SaaS veb-ilovaning interaktiv demo prototipi. Texnik loyiha hujjati v1.0 asosida
qurilgan: dashboard, chat inbox, mahsulotlar, ombor, buyurtmalar, to'lovlar, yetkazib berish,
AI sozlamalari, integratsiyalar, sozlamalar va yordam sahifasi.

**Bitta fayl:** `index.html` — hech qanday server, backend yoki tashqi kutubxona kerak emas.
Faylni brauzerda ochishning o'zi yetarli. Ma'lumotlar `localStorage`da saqlanadi.

**Ikki rejim:** bosh sahifadagi **«Demo ko'rish»** — lokal demo (o'zgarishsiz). **Kirish / Hisob yaratish**
esa `https://savrix-api.onrender.com` dagi haqiqiy backendga ulanadi: ro'yxatdan o'tganda haqiqiy do'kon
(`SVX-00001`, ...) noldan yaratiladi, mahsulot/ombor/buyurtmalar serverda saqlanadi, JWT bilan kiradi.
Panelda do'kon kodi va `https://t.me/Savrixuzbot?start=SVX-xxxxx` havolasi ko'rinadi.

---

## 1. Fayllar

| Fayl | Vazifasi |
|---|---|
| `index.html` | Butun ilova (HTML + CSS + JS bitta faylda, ~1.2 MB) — tarqatiladigan asosiy fayl |
| `build.py` | `src/` bo'laklarini `index.html`ga yig'adi (`python3 build.py`) |
| `src/` | Manba bo'laklari: `style.css`, `glass.css` (shisha dizayn, Kanban, kirish/OTP, anti-fraud, kassa/analitika), `i18n.js`, `data.js`, `app-core.js`, `app-pages.js`, `app-pos.js` (kassa, ballar, hisobot, CSV, kam qoldiq), `app-events.js`, `auth-fx.js` (to'lqinlar, o'sish grafigi, OTP), `shell.html` |
| `tools/batch14.py` | Kassa/analitika uslublarini pipeline ichida saqlaydi (`tools/pipeline.sh` oxirida) |
| `verify.py` | Playwright bilan avtomatik tekshiruv (**1010 ta** tekshiruv + skrinshotlar; `--only-new` yangi bloklarni (47–55: maqsad/o'chirish/kapsula, kuryer, 2 bosqichli buyurtma, harakat ritmi), `--suite=v3|products|auth|ai|new` bitta suite, `--main-only` asosiy suite'ni yuradi) |
| `check_settings_back.py` | «Saqlash» → Sozlamalar ro'yxatiga qaytish va Panel Kanallar kartalari geometriyasini (390/360/520/820/1440) tekshiruvchi tez skript |
| `preview/*.png` | Tayyor skrinshotlar (quyida ro'yxati) |

Manbani o'zgartirsangiz: `python3 build.py` → `index.html` qayta yig'iladi.

---

## 2. Ishga tushirish

**Lokal (eng oddiy):**
```bash
cd ai-savdo-web
python3 -m http.server 8000
# brauzer: http://localhost:8000/index.html
```
Yoki `index.html` faylini to'g'ridan-to'g'ri ikki marta bosib ochish ham mumkin.

**GitHub Pages:**
```bash
cd ai-savdo-web
git init && git add . && git commit -m "SAVRIX prototype"
git branch -M main
git remote add origin https://github.com/Maco3X/ai-savdo-agent.git
git push -u origin main
```
Keyin GitHub'da: **Settings → Pages → Source: Deploy from a branch → main / (root) → Save**.
Manzil: `https://maco3x.github.io/ai-savdo-agent/`

**raw.githack (repo public bo'lsa, darhol):**
```
https://raw.githack.com/Maco3X/ai-savdo-agent/main/index.html
```

---

## 3. Asosiy sahifalar (13 ta + kirish ekrani)

0. **Kirish / Ro'yxatdan o'tish** — animatsiyali SVG logotip, email + parol, **Google bilan kirish** va
   bir bosishda **«Demo do'konga kirish»**; sessiya `localStorage`da saqlanadi. Chiqish — yuqori o'ng
   avatardan ochiladigan **Profil** oynasida.
1. **Boshqaruv paneli — Bento Grid** — salomlashuv sarlavhasi («Xayrli tong, Macho») va davr pillasi,
   so'ng 3 ustunli bento: **Umumiy tushum** hero kartasi (katta summa, kechagiga nisbatan %, 30 kunlik
   chiziluvchi sparkline, `Chat Inbox` va `+ AI bilan tezkor qo'shish` pillalari, Telegram / Instagram /
   Veb-sayt mini-kartalari) · **2×2 KPI** (mobilda ham 2 ustun: «Bugungi tushum» — iliq apelsin gradient
   karta, qolgan uchtasi toza karta) · **«Tushum va buyurtmalar»** stacked bar grafigi (`Kun / Hafta / Oy / Yil`
   — sirg'anuvchi pill, AI / Operator / Kutilmoqda legendasi, ustunni bosganda/hover qilganda shisha tooltip:
   sana, aniq summa va uch bo'lak). Pastki qatorda: «Oylik sotuv maqsadi» va
   «Ombor bandligi» progress barlari + kam qolgan variantlar, to'lov kartalari (Payme / Click / Uzum) va
   qidiruv/filtrlari bor «So'nggi buyurtmalar» ro'yxati; ostida **AI Sotuv Maslahatchisi** (real
   qoldiq/buyurtma/chat savollaridan 3 ta amaliy g'oya + «Yangi g'oya olish»).
   **Animatsiya:** kirishda kartalar ketma-ket paydo bo'ladi, raqamlar 0 dan sanaladi, grafik ustunlari
   pastdan o'sadi, progress barlar to'ladi, sparkline chapdan o'ngga chiziladi, pill indikator sirg'anadi,
   hover'da kartalar yumshoq ko'tariladi (Panel almashganda; filtr/qidiruvda takrorlanmaydi).
   **Bosiladigan drill-down'lar:** hero balans, 4 ta KPI karta, Telegram / Instagram / Veb-sayt mini-kartalari,
   Payme / Click / Uzum kartalari, «So'nggi buyurtmalar» (standart holatda yig'ilgan akkordeon) va
   «Ombor bandligi» — har biri o'z ro'yxatini ochadi; istalgan mijoz qatori profili (ism, @username, telefon,
   **manzil**, buyurtmalari va har birining yetkazish usuli) va «Chatga o'tish» tugmasi bilan Chat Inbox'dagi
   suhbatga olib boradi.
   **Hero sparkline interaktiv:** hover/bosish/surishda vertikal nuqtali crosshair, yonib turuvchi nuqta va
   `19-noy, 2026: 99 900 000 so'm` tooltip'i. **«Oylik sotuv maqsadi»** — iPhone Storage uslubidagi kanal
   bo'laklari (Instagram `#EC4899`, Telegram `#229ED9`, Veb-sayt `#8B5CF6`), to'lmagan qismida qolgan summa va
   nuqtali legenda. Maqsad summasi **Sozlamalar → Biznes profili**dan o'zgartiriladi (`state.business.monthlyGoal`,
   standart 200 mln): foiz va qoldiq shundan hisoblanadi, maqsad oshsa `100%+` chip va «✓ Maqsad bajarildi ·
   N mln ortiqcha» chiqadi. (#32743)
2. **Chat Inbox** — Instagram Direct + Telegram Bot + **Telegram Shaxsiy / Business** bitta oynada;
   suhbatlar ro'yxati, filtr pillalari (`Hammasi / Instagram / Telegram / Telegram Business / Operatorda`),
   jonli thread, `AI ↔ Operator` almashtirgichi, **Operatorga uzatish** tugmasi va **AI sinov suhbati**.
   Muammo bo'lganda operatorga bildirishnoma (Push / Telegram / SMS) boradi va operator raqami mijozga
   chatda yuboriladi.
   **🚦 Limit tugashini sinash (Demo):** bitta mijoz kunlik limitni (15/15) tugatadi — AI to'xtaydi, mijozga
   «Uzr, suhbatimiz limiti tugadi. Operator bilan bog'laning: +998 90 123 45 67 | @maco_operator» ketadi,
   suhbat **«Operatorga o'tdi»** holatiga o'tadi, egasiga bildirishnoma kartasi va toast chiqadi (UZ/EN/RU).
   **📸 Reels'dan tovar topish:** mijoz Instagram Reels'dan skrinshot yoki ulashilgan Reels tashlaydi —
   Vision AI (skrinshot) yoki Meta Reels API (muqova + caption) orqali kiyim turi, rangi va fasonini
   o'qiydi, ombordagi mahsulot bilan solishtiradi va chat ichida mahsulot mini-kartasini beradi
   (`Ombor bilan moslik: 96%` / ulashilgan Reels uchun `100%`) — razmer, qoldiq va narx bilan.
   Kartadagi «Rasmiylashtirish» zakaz yaratadi (ombor rezervi bilan). Chat oynasidagi
   **«📸 Reels skrinshot yuborish (Demo)»** tugmasi shu oqimni jonli ko'rsatadi.
   **2 bosqichli buyurtma holati:** «Rasmiylashtirish» bosilganda mijozga `Buyurtma #1054 jarayonda ⏳`
   ketadi (eski «yaratildi ✅» o'rniga) va ombordagi aniq dona soni yashiriladi — `Omborda mavjud`, 1–3 dona
   qolganda esa `Oz qoldi`. To'lov tasdiqlanganda (buyurtma oynasidagi **«To'lovni tasdiqlash (Demo)»**,
   To'lovlar'dagi webhook simulyatsiyasi yoki holat «To'langan»ga o'tganda) mijozga `Buyurtmangiz yaratildi ✅`,
   `Buyurtma kodi: #1739` (#1740, #1741 …) va «muammo yoki tushunmovchilik bo'lsa shu buyurtma kodini yuboring»
   eslatmasi boradi — xabar o'sha suhbat ichida qoladi va UZ / EN / RU da qayta tarjima bo'ladi.
3. **Mahsulotlar va Ombor** — birlashgan bo'lim (#36818: avval «Mahsulotlar» va «Ombor» alohida edi;
   `#/inventory` eski manzili ham shu sahifani ochadi): tepada ombor ko'rsatkichlari —
   `Mavjud = Ombordagi − Band` formulasi va **4 ta KPI karta** (Faol mahsulot kodlari, Ombordagi dona,
   Band qilingan, Sotuvga tayyor) — desktopda 4 ustun, telefonda Panel'dagi kabi **2×2 Bento**; istalgan
   karta bosilsa «Ombor bandligi» oynasi filtr bilan ochiladi; `AI Ombor Hisoboti` kartasi qaysi
   mahsulotning qaysi rangi/o'lchamidan nechta qolganini ko'rsatadi. Amallar qatori: `+ Mahsulot qo'shish`,
   `AI Intake`, `CSV eksport`, **Ro'yxat ☰ / Karta ⊞**, qidiruv, holat (`Barchasi / Kam qolgan / Tugagan`) va
   kategoriya filtri. Har bir qatorda/kartada: asosiy rasm (galereya soni bilan), nomi, mahsulot kodi,
   kategoriya, narx/tannarx, variantlar bo'yicha `Omborda / Band / Mavjud` va tezkor kirim `+5 / +10`,
   qoldiqni tahrirlash, **Statistika · Tahrirlash · O'chirish**; mahsulot ustiga bosilsa Coupang uslubidagi
   tafsilot/galereya oynasi; pastda kirim-chiqim jurnali (`inventory_movements`).
4. **Ombor** — endi alohida bo'lim emas: qoldiq, rezerv va jurnal 3-bo'lim («Mahsulotlar va Ombor») ichida.
5. **Buyurtmalar** — **Ro'yxat / Karta** ko'rinishi (kartada raqam, kanal, mijoz, mahsulot, summa,
   to'lov va holat); har qatorda yetkazish belgisi (`🚕 Taksi` / `🚚 Kuryer` / `🏪 O'zi olib ketadi`) va
   qisqa izoh (mashina + davlat raqami + manzil yoki filial + vaqt); to'liq status zanjiri:
   `Qoralama → To'lov kutilmoqda → To'langan → Tayyorlanmoqda →
   Olib ketishga tayyor → Kuryer biriktirildi → Kuryer oldi → Yetkazildi` va `Bekor / Qaytarildi`.
   **Buyurtma tafsiloti** oynasida «Yetkazib berish» kartasi: turini `Taksi / Kuryer / O'zi olib ketadi`
   ga almashtirish, mijoz manzilini, haydovchi/xizmat/telefon/mashina/raqamni yoki filial va tayyor
   vaqtini tahrirlash — hammasi saqlanadi.
   **🤖 AI kuryer tavsiyasi (buyurtma oynasida):** ro'yxatning o'ziga kuryer kartalari qo'shilmaydi; modal
   ochilganda «Yetkazib berish» ichida `✨ AI tavsiyasi` kartasi mijoz tumani, masofa va reyting bo'yicha eng
   mos kuryerni beradi (`Dilshod Rahimov · 1.8 km · Oq Chevrolet Cobalt · ★4.8`) va **«Tayyor · Kuryer
   chaqirish»** tugmasi turadi. Do'kon ish vaqtida (Sozlamalar → Bildirishnomalar, `09:00–20:00`) bo'lsa AI
   o'sha kuryerga signal yuboradi, buyurtma «Olib ketishga tayyor»ga o'tadi, yetkazish maydonlari kuryer
   ma'lumoti bilan to'ladi — **mijozga xabar faqat kuryer «Pochtani oldim» deganda** ketadi. Ish vaqtidan
   tashqarida (yoki «Tungi rejim / Ish vaqtidan tashqari (Demo)» yoniq bo'lsa) kuryer chaqirilmaydi va karta
   **«Do'kon yopiq · Ertalab yig'ish uchun telefonga bildirishnoma yuborildi»** holatini ko'rsatadi.
   `O'zi olib ketadi` buyurtmalarida bu karta umuman chiqmaydi.
6. **To'lovlar** — Payme, Click, Uzum Bank kartalari, tranzaksiyalar, webhook tasdiq belgilari va
   "Webhook simulyatsiyasi" tugmasi (to'lovni server tasdig'i orqali yakunlaydi).
7. **Yetkazib berish** — kuryerlar (telefon, masofa, avtomobil rangi/brendi/raqami; kartaning o'ng tomonida yetkazgan buyurtmalari va **zumrad-yashil «Yetkazilgan»** yorlig'i — tungi fonda `#34D399`) va jo'natma kartalari:
   marshrut (ombor → tuman) + masofa (`3.2 km`), manzil (qabul qilingunga qadar xiralashtirilgan), narx.
   Ochiq jo'natmada **«Yaqin kuryerlarga signal yuborish»** — «Signal yuborildi · 3 ta kuryerga» badge'i va toast.
   **«Qabul qilish»** faqat manzilni ochadi (mijozga xabar ketmaydi), so'ng **«Pochtani oldim / Yo'lga chiqdim»**
   bosilganda buyurtma `picked_up` bo'ladi va **mijozga avtomatik xabar** ketadi: «Buyurtmangiz yo'lga chiqdi!
   Kuryer: Dilshod Rahimov (+998 90 555 12 34). Mashina: Oq Chevrolet Cobalt · 01 A 777 AA» (mototsiklda
   «· Mototsikl»), UZ/EN/RU — jo'natma kartasida va buyurtma tafsilotida «Mijozga yuborilgan xabar» bloki bilan.
   `O'zi olib ketadi` buyurtmalari kuryer ishiga chiqmaydi — ular do'kon filialida kutadi.
8. **AI markazi (AI sozlamalari)** — sahifa ikki tab: **«Boshqaruv markazi»** (standart) va
   **«Agent sozlamalari»** (avvalgi sozlamalar o'zgarishsiz shu tab ichida).
   **🤖 AI Boshqaruv Markazi — 3 bo'lim:**
   **(1) Buyruq va suhbat (Command Center):** do'kon egasi tabiiy tilda yozadi («Bugungi savdo qancha?»,
   «Kam qolgan tovarlar», «Oxirgi buyurtmalar», «iPhone 15 128GB ga +5 ta qo'sh», «…ga 10% chegirma»,
   «AirPods Pro 2 ni o'chir») yoki 6 ta tezkor chipdan birini bosadi; buyruq haqiqiy demo `STATE`
   (`products`, `orders`, `moves`, `customers`) ustida ishlaydi, javob kartasi raqamlar bilan chiqadi
   (oborot, buyurtmalar, qoldiq, narx, mijoz) va suhbat oynasi eng yangi buyruqda turadi (Enter bilan yuborish).
   **(2) Ruxsatlar (ALLOW / ASK / NEVER):** 6 amal turi — *tovar qoldig'i va savdo hisoboti*, *mijozga javob
   va narx*, *omborga kirim (+5/+10)*, *chegirma va narx o'zgartirish*, *buyurtmani tasdiqlash / kuryer*,
   *to'lov qaytarish / tovarni o'chirish* — har birida 3 holatli tugma; tanlov `localStorage`da saqlanadi va
   buyruq oynasida **darhol** kuchga kiradi (`ALLOW` — bajariladi, `ASK` — «Tasdiqlash / Bekor qilish»
   so'raladi, `NEVER` — bloklanadi va sababi ko'rsatiladi).
   **(3) Harakatlar tarixi (Action Log):** vaqt, buyruq, tur va holat nishoni
   (`Bajarildi · Tasdiqlandi · Tasdiq kutilyapti · Bloklandi · Bekor qilindi`), tasdiq kutayotgan qatorda
   ✓/✕ tugmalari; tarix ham `localStorage`da, 3 tilda qayta tarjima bo'ladi.
   **Agent sozlamalari tabi:** birinchi ikkita karta — **«Model va API kalit»** va **«Tizim ko'rsatmasi»**;
   keyin do'kon nomi, muloqot uslubi, tillar, ish vaqti, maksimal chegirma,
   **operator aloqa raqami**, **muammo bo'lganda bildirishnoma** (Push / Telegram / SMS),
   operatorga uzatish qoidalari va **tool vakolatlari** (faqat ruxsat berilgan funksiyalar).
   **«Model va API kalit»:** provayder tanlovi (Google Gemini yoki Groq — ikkalasi ham bepul tarif),
   model ro'yxati (`gemini-3.5-flash-lite` / `gemini-3.8-flash` / `gemini-3.6-flash`;
   `openai/gpt-oss-120b` / `openai/gpt-oss-20b`), API kalit maydoni (`type=password`, kalit hech qayerda
   ochiq matnda ko'rinmaydi va kodda saqlanmaydi — egasi o'zi kiritadi) va **«Tekshirish»** tugmasi
   (modelga bitta `generateContent` so'rovi yuboriladi). Kalit yo'q bo'lsa karta va AI sahifasi sarlavhasida
   **«API kaliti kiritilmagan»** holati ko'rinadi (jim xato yo'q) va agent demo javoblar bilan ishlaydi;
   kalit kiritilgach Inbox'dagi mijozga javob haqiqiy modeldan, tizim ko'rsatmasi bo'yicha keladi (xato
   bo'lsa suhbatda sabab yoziladi). Kalit va tanlov `localStorage`da, shu qurilmada qoladi.
   **«Tizim ko'rsatmasi»:** agentning to'liq prompti (`docs/ai-agent-prompt.md`) matn maydonida —
   do'kon nomi va katalog (nom, narx, qoldiq) avtomatik to'ldiriladi; matnni egasi tahrirlaydi yoki
   **«Standartga qaytarish»** bilan standart holatga qaytaradi. App tili UZ bo'lsa o'zbekcha, EN/RU da
   inglizcha/ruscha varianti ko'rinadi; egasi saqlagan tahrir til almashganda ham o'zgarishsiz qoladi.
   **«Spam va limit himoyasi»** bloki: bitta mijozga kunlik AI javob limiti (default **15**), «Mavzudan chetga
   chiqmaslik (faqat tovar va buyurtma)», «Limit tugaganda operatorga uzatish» va operator telefon + `@username`
   maydonlari, yonida mijoz ko'radigan xabarning jonli ko'rinishi.
9. **Integratsiyalar** — qidiruv, filtr pillalari, `+ Maxsus qo'shish` (API kalit/endpoint) va
   Gemini, Groq, ChatGPT, Claude, Instagram, **Telegram Bot**, **Telegram Shaxsiy / Business**, Payme,
   Click, Uzum Bank, POS/ERP kartalari.
10. **Sozlamalar** — Claude uslubidagi guruhlangan ro'yxat: do'kon/akkaunt kartasi, «Tarif va balans» kartasi va
    **Hisob** (Biznes profili, Do'konlar va filiallar, Tarif va balans, Bildirishnomalar) hamda **Jamoa va tizim**
    (Jamoa va rollar, Ko'rinish va til, Xavfsizlik) guruhlari; har bir qator `ui.setSection` orqali ichki sahifani
    ochadi (`← Sozlamalar` bilan qaytish).
    **Tariflar va Balans (2026-12-02, haqiqiy cheklovlar):** **Free — 0 so'm:** 150 AI javob/oy, 1 do'kon,
    20 mahsulot, faqat Telegram, matnli AI; **Start — 49 900:** 1 500 javob, 2 do'kon, 200 mahsulot,
    Telegram + Instagram, matnli AI; **Biznes — 149 900:** 7 000 javob, 3 do'kon, 700 mahsulot,
    TG/IG/TG Business, matn + ovozli AI; **Pro — 299 900:** 20 000 javob, 5 do'kon, cheksiz mahsulot,
    barcha kanallar + vebsayt va IG Target 4 marta/oy (ikkisi «Tez kunda»). Xodim va rollar **barcha
    tariflarda** ochiq. Har bir kartada joriy reja belgisi, ✨ AI javob qatori va **ℹ️ «Batafsil»** oynasi
    (3 tilda sodda tushuntirish: do'konlar soni, ombor hajmi, kanallar, AI va xodimlar qatori har bir tarifga
    alohida, ravon jumlalarda yozilgan — «2 tagacha filial yoki do'konni bitta hisobdan boshqarasiz»); tepada **Oylik / Yillik (−20%)** pillalari va qo'shimcha AI javob paketlari.
    Cheklovlar serverda: `savrix-api/app/services/plan_features.py` (402 `plan_feature_locked` /
    `product_limit_reached`, `upgrade_to` bilan).
    **Ko'rinish va til:** Kunduzgi / Tungi / **Tizim (avto)** — `System` qurilma mavzusiga (`prefers-color-scheme`)
    moslashadi; Night Shift olib tashlangan.
    **Bildirishnomalar:** Push / Telegram / SMS qatorlaridan keyin **Ish vaqti** (Ochilish / Yopilish,
    standart `09:00–20:00`), «Hozir: do'kon ochiq / yopiq» qatori va **«Tungi rejim / Ish vaqtidan tashqari
    (Demo)»** almashtirgichi — kuryer chaqirish shu sozlamaga bo'ysunadi.
    **Ko'p do'kon:** MACO Wear · Toshkent (Chilonzor), MACO Tech · Samarqand, MACO Wear · Urganch (Xorazm filiali)
    va MACO Home — sidebar'dagi do'kon tanlagich yoki «Do'konlar va filiallar» orqali almashadi; har birida alohida
    KPI, oylik maqsad, tushum grafigi, kanal ulushlari va do'kon manzili. «+ Yangi do'kon / filial qo'shish»
    modalida Nomi, Turi, Viloyat/Shahar va Manzil; har bir qatorda ixcham **🗑 O'chirish** tugmasi bor —
    qisqa tasdiq oynasi (UZ/EN/RU) chiqadi, joriy do'kon o'chirilsa birinchi qolgan do'konga avtomatik o'tiladi
    va toast ko'rsatiladi; oxirgi bitta do'kon qolganda o'chirish tugmasi umuman chiqmaydi (kamida 1 ta qoladi). (#32779)
    **Biznes profili → «Oylik sotuv maqsadi (so'm)»:** raqamli maydon (`200 000 000` ko'rinishida guruhlanadi),
    «Saqlash» bilan yoziladi va **Panel'dagi «Oylik sotuv maqsadi» kartasi** shu summadan hisoblanadi — (%) va
    qolgan summa dinamik, maqsad oshib ketganda karta `100%+` va yashil «✓ Maqsad bajarildi · N mln ortiqcha»
    ko'rsatadi. Qiymat `state.business.monthlyGoal` (standart 200 mln) sifatida `localStorage`da saqlanadi va faol
    do'konning `goal` iga ham yoziladi; o'z maqsadi bor do'kon/filial o'z summasini saqlab qoladi. (#32743)
11. **Yordam (Support)** — TIZIM guruhining oxirgi bandi: 4 ta aloqa kartasi (Telegram `@aisavdo_support`,
    telefon, email, ish vaqti — bosilganda nusxalanadi), **Yangi murojaat** formasi (kategoriya, mavzu,
    buyurtma raqami, muhimlik `Oddiy / Muhim / Shoshilinch`, xabar → `#SUP-104` kabi raqam bilan saqlanadi),
    **Murojaatlarim** ro'yxati (`Kutilmoqda / Ko'rib chiqilmoqda / Hal qilindi`, ochilganda xabarlar va
    javob maydoni) hamda 5 savolli **FAQ akkordeoni** — UZ / EN / RU, tungi rejim va 390 px mobilga mos.
12. **Mobil va planshet menyusi — suzuvchi shisha kapsula (`<= 1024px`)** — pastda 12 px tepada suzuvchi
    kapsula: **Panel · Chat · Buyurtma · Boshqa** (ikonka + kichik yorliq, faol tugma qora yumaloq thumb
    ichida; Chat'da o'qilmagan xabarlar, Buyurtma'da to'lov kutilayotgan sanoq badge'i). Shu kenglikda chap
    yon menyu off-canvas bo'ladi (gamburger qoladi), kontent ostida 104 px joy qoldiriladi. `> 1024px`
    (kompyuter) da kapsula `display:none` — chap yon menyu o'zgarishsiz ishlaydi.
    **Yon menyu ochilganda kapsula pastga sirg'alib yashiriladi** (`body.drawer-open` → `translateY(100% + 28px)`
    + `opacity:0` + `pointer-events:none`, 0.32 s transition) — menyu pastidagi «Biznes» kartasini to'smaydi;
    menyu yopilganda kapsula yana silliq tepaga ko'tarilib chiqadi. (#32756)
13. **Boshqa** — Claude/Settings uslubidagi guruhlangan ro'yxat: **Katalog** (Mahsulotlar va Ombor,
    Kassa (POS), To'lovlar, Yetkazib berish, Analitika) va **Tizim**
    (Sozlamalar, Yordam) — har qatorda ikonka, nom, real holat (`11 ta mahsulot · katalog va narxlar`,
    `1 ta to'lov kutilmoqda`, `3 ta ochiq jo'natma · 3 onlayn kuryer`, `Ish vaqti 09:00–20:00`,
    `Profil, jamoa, tarif · Biznes`), o'ngda raqam va chevron; qator o'z sahifasini ochadi, kapsulada
    **Boshqa** faol qoladi.

---

## 3b. Kassa (POS), mijoz ballari, tezkor hisobot va kam qoldiq ogohlantirishi

Asosiy oqim (AI savdo + buyurtmalar) o'zgarmagan: kassa — **qo'shimcha modul**. Chap yon menyudagi
«Katalog» guruhida **«Kassa (POS)»** (`#/pos`, buyurtmalardan keyin) va **«Analitika»** (`#/analytics`,
to'lovlardan keyin) turadi; mobil pastki 4 tugmali kapsula o'zgarmaydi (kassa «Boshqa» ro'yxatidan ham ochiladi).

**Kassa (`#/pos`)**
- **Shtrix-kod / SKU:** yuqoridagi maydonga kod yozib `Enter` — mahsulot savatga tushadi. Kodlar barqaror:
  `200` + mahsulot tartibi (3 xona) + variant tartibi (2 xona) + `00000` (13 xona, masalan `2000010100000`).
  «Skanerlash» tugmasi omborda bor mahsulotning kodini «skanerlaydi» (demo). Noma'lum kod — toast bilan rad etiladi.
- **Qidiruv va kategoriya pillalari**, mahsulot kartalarida narx, qoldiq va variant chiplari (`Qora 128 · 13`);
  kartani bosish — mavjud variantni qo'shadi, chipni bosish — aynan o'sha variantni.
- **Chek paneli:** qator qo'shish/`−`/`+`/o'chirish, jami summa, **Naqd / Karta**, mijoz tanlash (telefon yoki
  `@handle` bo'yicha qidiruv, har qatorda joriy ball), ball bilan chegirma va katta **«Sotuvni yakunlash»** tugmasi.
- **«Sotuvni yakunlash»:** qoldiq yana tekshiriladi (savat ochiq turganda rezerv o'zgargan bo'lishi mumkin),
  `on_hand` sotilgan donaga kamayadi va `sale` harakati yoziladi, buyurtma `status: delivered`, `channel: pos`,
  `payment: cash|card`, `posOffline: true`, `posPoints: {earned, spent}` bilan **Buyurtmalar**ga tushadi —
  shu sabab Paneldagi tushum, maqsad va Analitika avtomatik o'sadi. Ro'yxatlarda belgisi — **«Kassa (Oflayn)»**.
- **Ballar:** har **10 000 so'm = 100 ball** (1 ball = 1 so'm chegirma), chegirma chekning **50%**idan oshmaydi.
  Yangi holatda ballar avvalgi to'langan buyurtmalardan (1%) hisoblanadi, mijoz kartasi (profil) va kassa
  oynasida ko'rinadi. Qoldiq 0 bo'lsa sotishga ruxsat berilmaydi.

**Analitika (`#/analytics`)** — boshliq so'raydigan tezkor hisobot: **Jami tushum**, **O'rtacha chek**,
**Eng katta savdo** (buyurtma raqami va eng katta kun bilan) va **7 kunlik diagramma** (Panel grafigi bilan bir
manbadan — `dailyRows`); ostida barcha onlayn va kassa sotuvlari jadvali. **«Excel yuklab olish»** tugmasi
(`Excel yuklab olish` / `Download Excel` / `Скачать Excel`) `savrix-hisobot.csv` faylini beradi: **UTF-8 BOM**
(Excel'da o'zbekcha harflar buzilmaydi), `;` ajratgich, tepada uch ko'rsatkich xulosasi, pastda barcha sotuvlar
jadvali (№, sana, kanal, mijoz, mahsulotlar, dona, chegirma, jami, to'lov, ball). Panelda ham ixcham
**«Tezkor hisobot»** chizig'i (uch raqam + kanal ulushi + Excel tugmasi) bor.

**Kam qoldiq ogohlantirishi** — har qanday sotuvdan keyin (kassa **yoki** onlayn buyurtma yetkazilganda) qoldiq
chegaradan (`minStock`, standart **5**) pastga tushsa yoki 0 bo'lsa: yuqoridagi qo'ng'iroqqa **badge**
(sariq «kam qoldi» / qizil «tugadi», son bilan), qisqa **toast** (`⚠️ Kam qoldi: … — 3 dona` / `🚫 Tugadi: …`) va
bildirishnomalar oynasida **ogohlantirish lentasi** paydo bo'ladi. Qo'ng'iroq ochilganda badge tozalanadi.
*Sozlamalar → Bildirishnomalar*da «Kam qolgan tovar ogohlantirishi» almashtirgichi, chegara maydoni va kanal
ko'rsatiladi: **Ilova + Telegram** faol, **SMS xabar** — `Tez kunda` belgisi bilan (haqiqiy SMS shlyuzi backend
bosqichida ulanadi). `state.alerts`da saqlanadi (bir variant uchun ko'rilmagan ogohlantirish takrorlanmaydi).

**Skrinshotlar:** `preview/98-pos-1440.png`, `99-pos-cart-1440.png`, `100-pos-done-1440.png`,
`101-analytics-1440.png`, `102-pos-alert.png`, `103-pos-390-top.png`, `104-pos-390-cart.png`,
`105-analytics-390.png` (1440 va 390 px, tungi rejim).

---

## 3c. Super-Admin alohida ish maydoni — `#/admin` (v2)

Platforma egasi (`mahmudjonazodov@gmail.com`, serverdan `is_superadmin: true`) **do'kon
panelini umuman ko'rmaydi**. Kirganda yoki sessiya tiklanganda darhol o'z maydoniga tushadi;
yon menyu va telefon pastidagi kapsula ham o'z bo'limlariga almashtiriladi:

| Manzil | Bo'lim | Nima bor |
|---|---|---|
| `#/admin` | **Umumiy** | Jami do'konlar · Faol / Kutilmoqda / Bloklangan · Oylik obuna tushumi · Jami sof foyda · AI javoblar & xarajat; oxirgi ro'yxatdan o'tgan do'konlar va oxirgi kirim-chiqimlar |
| `#/admin/stores` | **Do'konlar** | Qidiruv (nom, SVX-kod, email, telefon), Holat (Barchasi/Faol/Bloklangan/Faolsiz) va Tarif (Free/Start/Biznes/Pro) filtrlari; kartani bosganda batafsil oyna: egasi, email, telefon, tarif, obuna muddati, mahsulot/buyurtma/mijoz soni, tushum, tarifni almashtirish, obunani **+30 kun / +1 yil** uzaytirish, bloklash/faollashtirish |
| `#/admin/finance` | **Moliya** | Platforma egasining o'z kirim-chiqimi: Kirim / Chiqim / Sof qoldiq / 30 kunlik qoldiq, yangi yozuv formasi (kategoriya: obuna, server, API, AI, qaytarish, ish haqi, boshqa), tur bo'yicha filtr, yozuvni bekor qilish va **CSV (Excel)** yuklab olish |
| `#/admin/settings` | **Sozlamalar** | Admin profili (serverdan), til (UZ/EN/RU), platforma tariflari, ma'lumot manbai, «Do'kon ko'rinishiga o'tish» va chiqish |

- **Kirish qoidasi:** `#/dashboard` kabi eski havola ham platforma egasini `#/admin` ga
  qaytaradi. Do'kon ko'rinishi faqat Sozlamalardagi tugma bilan ochiladi va yuqori paneldagi
  qalqon tugmasi bilan qaytadi.
- **Ruxsat:** oddiy do'kon egasida admin bo'limlari umuman chizilmaydi; to'g'ridan-to'g'ri
  `#/admin` — «Kirish yopiq», admin API chaqirilmaydi. Demo rejim ham yopiq.
- **Ma'lumot manbai:** `/api/v1/admin/overview`, `/admin/stores`, `PATCH /admin/stores/{id}`
  (`plan`, `status`, `extend_days`), `/admin/movements`, `/admin/finance` (GET/POST),
  `DELETE /admin/finance/{id}` (bekor qilish), `POST /admin/ai-usage`.
- **Integratsiyalar:** faqat **Telegram (@Savrixuzbot)** «Ulangan»; Click, Uzum Bank,
  POS/ERP, AI va Instagram kartalari **«Tez kunda»** chipi bilan o'chiq turadi — soxta
  «Ulangan»/«Uzish» yo'q.

## 3d. SAVRIX AI — bitta oyna: Matn ⇄ Ovoz (#44373, #44395, #44455, #44465, #44490)

Yuqori paneldagi **✨** belgisi bitta oynani ochadi; ichida ikkita rejim bor va ular
bitta almashtirgich bilan almashadi (alohida suzuvchi mikrofon tugmasi **yo'q**):

* **Matn** — rasm biriktirish, tezkor chiplar, mahsulot qoralamasi, savdo raqamlari;
* **Ovozli suhbat** — markazda nurlanuvchi orb (orbital halqalar + ostida yorug'lik aksi),
  shisha holat kartasi (holat, javob/ulanish vaqti, suhbat taymeri), suhbat yozuvi,
  mikrofonni o'chirish va matn bilan davom etish.

**Tezlik (o'lchangan):** mikrofon va `/ai/realtime/session` **parallel** ochiladi;
sessiya va SDP ga **12 s**, ulanishga **15 s** qo'riqchi; VAD `silence_duration_ms` 600 → **450**,
`prefix_padding_ms` 300 → **200** (uzilish saqlanadi). Har bosqich vaqti konsolda
`[SAVRIX voice]` va `window.__svxVoice` da: `speech_stopped` → `response.created` →
birinchi audio (`ttfa`) → `response.done`, alohida `session_api_ms`, `provider_ms`, `sdp_ms`.
Ilova ochilishida (va har 5 daqiqada) `/health` ga jim pre-warm so'rovi ketadi — Render
bepul rejasi mikrofon bosilganda sovuq start qilmaydi.

**Xatoda cheksiz kutish yo'q:** xato matni, **«Qayta urinish»** va (kalit yo'q bo'lsa)
**«Matn rejimida davom etish»** shu oynaning o'zida chiqadi.

**Yonidagi yordamchi:** sessiya joriy bo'limni biladi (`page` + sahifa almashganda yengil
`system` xabar), javobni **bitta qadam** qilib aytadi va `navigate_to(section)` tool'i bilan
kerakli bo'limni o'zi ochadi (faqat navigatsiya — ma'lumot o'zgarmaydi, tasdiq talab qilmaydi).

**Kichraytirish:** sarlavhadagi ⌄ oynani ekran **tepasida ixcham karta** (64 px: orb, nom,
taymer, mikrofon, tugatish) qilib yig'adi — WebRTC sessiyasi uzilmaydi, pastdagi panel
(Mahsulotlar, Buyurtma, Kassa) to'liq ishlatiladi, sahifa almashsa ham karta qoladi.
Kartani bosish — to'liq oynaga qaytish. `python3 check_voice_realtime.py` — **58/58**.

## 3e. AI xotirasi — do'kon haqidagi faktlar esda qoladi (#44490+)

AI yordamchi faqat bitta ochiq suhbatni emas, **keyingi safar ham** do'konni eslaydi:
do'kon nomi, narxlar, yetkazish/to'lov shartlari, tez-tez so'raladigan savollar.

* **Server**: `ai_memory` jadvali (har do'kon uchun bitta qator — `summary`, `facts` jsonb,
  `turns`). Xotira faqat shu do'kon doirasida, `store_id` bilan filtrlanadi.
* **Yozish**: matnli suhbatda `/ai/chat` javobdan keyin fon vazifasida yozadi; ovozli suhbat
  tugagach brauzer `POST /ai/memory/note` bilan qisqa yozuvni yuboradi. Xabarlar soni
  8 dan oshsa, model ularni **qisqa xulosa + faktlarga** siqadi (tez model, `thinkingBudget 0`,
  qat'iy token chegaralari) — xotira o'sib ketmaydi.
* **O'qish**: `/ai/chat` va Realtime sessiyaning tizim ko'rsatmasiga saqlangan xulosa qo'shiladi.
* **Panel**: sahifa yangilanganda suhbat serverdan qaytadi (`GET /ai/memory`), tepada
  «Oldingi suhbatdan N xabar tiklandi · N fakt» izohi chiqadi.
* **Tozalash**: `Sozlamalar → AI → AI xotirasi` kartasi, `Xotirani tozalash` (ikki bosqichli
  tasdiq) — **faqat do'kon egasi**; xodimga server `403` qaytaradi.
* Sinov: `pytest tests/test_memory.py` (6 ta) va `python3 check_ai_memory.py` — **13/13**,
  skrinshotlar `preview/ai-memory-*.png`.

## 4. Demo ssenariy (qo'lda sinash uchun 7 qadam)

0. **Kirish:** login ekranida **«Demo do'konga kirish»** ni bosing (yoki email/parol bilan kiring,
   sessiya saqlanadi). Chiqish — avatardan ochilgan **Profil → Chiqish**.
1. **AI bilan tezkor qo'shish:** *Mahsulotlar → «AI bilan tezkor qo'shish»* → tez matnga
   `Krossovka, 10 dona, 42 razmer, qora` yozing → **Tahlil qilish** → maydonlar o'zi to'ladi
   (nom, soni, razmer, rang, katalog narxi) → rasm tanlang → **Omborga qo'shish**.
   Ombor → *Qora / 42* qoldig'i **+10** bo'ladi, jurnalga `Kirim` yoziladi.
2. **AI chat:** *Chat Inbox → AI sinov suhbati* → `iPhone 15 bormi?` deb yozing.
   AI qoldiq va narxni backend uslubida qaytaradi (`13 dona qoldi, 12 900 000 so'm`).
3. **Zakaz yaratish:** `Yangi zakaz yaratish` tugmasini bosing → buyurtma `#1054` yaratiladi,
   to'lov havolasi beriladi va **omborda shu variant rezervga o'tadi** (`Band +1`).
4. **Bekor qilish:** *Buyurtmalar → #1054 → Bekor qilish / Qaytarish → tasdiqlash* → rezerv bo'shaydi,
   `Mavjud` qiymati avvalgi holatga qaytadi, jurnalga `Rezerv bekor` yoziladi.
5. **Til:** yuqori o'ngdagi `O'zb | EN | РУС` tugmalari butun interfeysni (menyu, sarlavhalar,
   tugmalar, jadval ustunlari, statuslar) almashtiradi va tanlov sahifa yangilanganda saqlanadi.
6. **Ko'rinish:** yuqori paneldagi `🌙 Tungi rejim` va `👁 Ko'z himoyasi` (iliq sarg'ish filtr) —
   ikkalasi saqlanadi; `Mahsulotlar va Ombor / Buyurtmalar` da `☰ Ro'yxat ↔ ⊞ Karta` almashtirgichi.
7. **Operator eskalatsiyasi:** *Chat Inbox → Operatorga uzatish* (yoki mijoz shikoyat yozsa) → threadda
   «Operatorga bildirishnoma yuborildi: Push + Telegram + SMS → …» kartasi chiqadi va operator raqami
   mijozga yuboriladi, chat Operator rejimiga o'tadi.

8. **Drill-down'lar:** *Panel → To'lov kartalari → Payme* → mijoz to'lovlari ro'yxati, qidiruv va
   `Pulni qaytarish` (tasdiqlash bilan) — tranzaksiya va buyurtma `Qaytarilgan`ga o'tadi.
   *Panel → KPI karta yoki kanal mini-kartasi* → o'sha ko'rsatkich bo'yicha ro'yxat → istalgan mijoz →
   profil (telefon, buyurtmalar) → **Chatga o'tish** → o'sha suhbat Chat Inbox'da ochiladi.
   *Panel → Ombor bandligi* → variantlar bo'yicha band/mavjud va kim band qilgani.
9. **Sparkline:** *Panel → Umumiy tushum* kartasidagi chiziq ustida sichqonchani yurgizing — crosshair va
   sana + summa tooltip'i chiqadi.
10. **Grafik davrlari:** *Panel → «Tushum va buyurtmalar» → `Kun / Hafta / Oy / Yil`* — kunlik soatlik
    ustunlar, oxirgi 7 kun, oxirgi 30 kun (3 kunlik bo'laklar) va 12 oy. Istalgan ustunni bosing yoki
    ustida yurgizing — shisha tooltip: `Juma, 27-noy`, aniq summa, `AI yopgan / Operator / Kutilmoqda`
    va buyurtma soni.
11. **Yetkazib berish turlari:** *Panel → Instagram → Dilnoza A.* → profilda **MANZIL** kartasi
    (`Tahrirlash` bilan). *Buyurtmalar → #1042* → «Yetkazib berish» kartasida `O'zi olib ketadi` ni
    tanlang — filial va tayyor vaqti maydonlari chiqadi, manzil filial manziliga o'tadi va saqlanadi.
12. **Reels'dan tovar:** *Chat Inbox → Madina Q.* — mijozning Reels skrinshoti, «Shundan qolganmi?
    M razmer bormi?» savoli va AI javobi (`Ombor bilan moslik 96%`, M/L qoldig'i, 350 000 so'm).
    *Aziza R.* — ulashilgan Reels kartasi `100%` aniqlik bilan ochiladi. Istalgan AI suhbatida
    **📸 Reels skrinshot yuborish (Demo)** ni bosing — «Vision AI rasmni tahlil qilmoqda…» holati,
    so'ng ombordan topilgan mahsulot kartasi jonli chiqadi; **Rasmiylashtirish** zakaz yaratadi va
    omborda rezerv qo'yadi. Uch tilda (UZ / EN / RU) ishlaydi.
13. **2 bosqichli buyurtma:** *Chat Inbox → Madina Q. → «Rasmiylashtirish»* — AI `Buyurtma #1054 jarayonda ⏳`
    deb javob beradi va qoldiqni `Oz qoldi` / `Omborda mavjud` deb yashiradi. *Buyurtmalar → #1054 →
    «To'lovni tasdiqlash (Demo)»* ni bosing — mijozga `Buyurtmangiz yaratildi ✅`, `Buyurtma kodi: #1739` va
    kod haqidagi eslatma ketadi (To'lovlar'dagi «Webhook simulyatsiyasi» ham shu natijani beradi).
14. **AI kuryer tavsiyasi:** *Buyurtmalar → #1043* (Mirzo Ulug'bek) — «Yetkazib berish» ichida
    `✨ AI tavsiyasi: Dilshod Rahimov · 1.8 km · Oq Chevrolet Cobalt · ★4.8` va **«Tayyor · Kuryer
    chaqirish»**. Ish vaqtida bosilsa kuryer chaqiriladi (mijozga xabar hali ketmaydi — *Yetkazib berish →
    «Pochtani oldim»* bosilganda ketadi). *Sozlamalar → Bildirishnomalar → «Tungi rejim (Demo)»* ni yoqing va
    yana bosing — `Do'kon yopiq · Ertalab yig'ish uchun telefonga bildirishnoma yuborildi` chiqadi.
15. **Mobil kapsula menyu:** oynani 390 px ga (yoki planshet 1024 px) kichraytiring — pastda
    **Panel · Chat · Buyurtma · Boshqa** kapsulasi chiqadi; **Boshqa** qolgan barcha bo'limlarni bitta
    ro'yxatda ochadi. 1025 px dan katta oynada kapsula yo'qoladi va chap menyu qaytadi.

Qo'shimcha: *To'lovlar* sahifasida `Webhook simulyatsiyasi` — to'lovni `To'langan`ga o'tkazadi;
*Yetkazib berish*da `Qabul qilish` — manzil va telefonni ochadi (maxfiylik qoidasi).

---

## 5. Ombor qoidalari (muhim)

| Hodisa | Ombor ta'siri |
|---|---|
| Buyurtma yaratilishi (`draft`, `pending_payment`, `paid`, `preparing`, `ready_for_pickup`, `courier_assigned`, `picked_up`) | `Band` (rezerv) oshadi → `Mavjud` kamayadi |
| Status `Yetkazildi` | `Ombordagi` kamayadi (sotuv), rezerv yopiladi |
| `Bekor / Qaytarildi` (yetkazilmagan) | Rezerv bo'shaydi → `Mavjud` tiklanadi |
| `Bekor / Qaytarildi` (yetkazilgandan keyin) | Mahsulot `Ombordagi`ga qaytadi, to'lov `Qaytarilgan` |
| AI Intake / kirim | `Ombordagi` oshadi, `Kirim` harakati yoziladi |

Har bir o'zgarish `Ombor → Harakatlar jurnali`da ko'rinadi (kim/hujjat/nima uchun).

---

## 6. Til va valyuta

- Uch til: **O'zbek (standart)**, **English**, **Русский** — `localStorage`da saqlanadi.
- Pul birligi har bir tilda: `12 900 000 so'm` / `12,900,000 UZS` / `12 900 000 сум`.
- Sanalar va "12 daq oldin" kabi nisbiy vaqtlar ham tilga moslashadi.

---

## 7. Tekshiruv natijalari (`verify.py`)

```bash
python3 verify.py
```
**1108 ta tekshiruv** — bo'lib yuritilganda: asosiy suite (`--main-only --skip-otp --skip-ai --skip-v3 --skip-admin`) **496**, `--suite=otp` **18**, `--suite=ai` **80**, `--suite=v3` **95**, `--suite=new` **374**, `--suite=tail` **4**, `--suite=admin` **41** — hammasi **PASS**, **0 console xatosi**, **0 pageerror**, **0 yiqilgan so'rov** (to'liq yurish ~8 daqiqa; har bir suite alohida ham yuritiladi):

**30-noyabr tuzatishi — «To'lovlar» tugmasi haqiqiy hisobda ochilmasligi:** jonli (serverga ulangan) do'konda `state.fraud` massiv (`[]`) bo'lib qolardi, `fraudBlockHTML()` esa `f.checks.slice(...)` ni kutadi — shu sabab «To'lovlar» bosilganda `TypeError: Cannot read properties of undefined (reading 'slice')` chiqib, sahifa chizilmay eski sahifa ekranda qolardi (tugma «ishlamayapti» bo'lib ko'rinardi). Endi `svxBuildState()` anti-fraud holatini demo bilan bir xil `{checks, sms, seq}` shaklida yozadi, `fraudState()` esa brauzerda saqlanib qolgan eski (massiv) holatni ham tiklaydi. Regressiya: `check_to_lovlar.py` — demo va jonli holatda 390/1440 px da sahifa ochiladi, 0 xato.

- **Kassa (POS) va Analitika:** yon menyuda «Kassa (POS)» va «Analitika» bandlari (TIZIM oxirida «Yordam» qoladi); kassa sahifasida 11 mahsulot kartasi, shtrix-kod maydoni, skaner tugmasi, bo'sh savat izohi va o'chirilgan «Sotuvni yakunlash»; kod + `Enter` savatga qo'shadi, takroriy skanerlash dona oshiradi, noma'lum kod toast bilan rad etiladi; qidiruv («nike» → 1 karta), `+`/`−` dona boshqaruvi va `−` bilan qator o'chishi; demo skaner 13 xonali kodni maydonga yozadi; mijoz oynasida 14 mijoz va ball chiplari, telefon yoki karta raqami (`SRX-1003`) bo'yicha qidiruv, tanlanganda joriy ball ko'rinadi, chegirma chekning 50%idan oshmaydi va jami qayta hisoblanadi; **sotuvdan keyin:** ombor qoldig'i aynan sotilgan donaga kamayadi, buyurtma `channel: pos` / `delivered` / `paid` (naqd) bo'lib saqlanadi va `localStorage`ga yoziladi, mijozga har 10 000 so'mga 100 ball qo'shiladi, Panel tushumi shu summaga o'sadi, chek kartasi «Yangi savdo»ni taklif qiladi; Buyurtmalar ro'yxatida «Kassa (Oflayn)» belgisi, buyurtma oynasida kassa tafsiloti (kassir, to'lov turi, ballar); **Analitika:** 4 karta (jami tushum / o'rtacha chek / eng katta savdo / 7 kunlik diagramma) jonli buyurtmalar bilan aynan mos, jadvalda kassa sotuvi belgisi bilan, diagramma ustunlari karta ichida qoladi; **Excel:** `savrix-hisobot.csv` yuklanadi — UTF-8 BOM, uch ko'rsatkich xulosasi, barcha onlayn va kassa sotuvlari, sarlavha ustunlari; **kam qoldiq:** oxirgi donalar sotilganda ogohlantirish yoziladi, qo'ng'iroqda qizil badge, toast, bildirishnomalar lentasida mahsulot nomi va dona, qo'ng'iroq ochilganda badge tozalanadi, tugagan tovarni qayta sotib bo'lmaydi; Sozlamalar → Bildirishnomalarda almashtirgich, chegara (standart 5) va kanal («Ilova + Telegram» faol, «SMS» — Tez kunda), chegara 7 ga saqlanadi; 390 px da gorizontal overflow yo'q, kapsula 4 tugma, kassa tugmasi 44 px dan past emas, karta paneli ekranga sig'adi, analitika kartalari bir ustunda;
- **Harakat ritmi (blok 55, #32864):** sahifa o'tishi `pageIn` — `opacity` + `translateY(6px→0)`, **0.32 s**, `cubic-bezier(0.22, 1, 0.36, 1)`; o'tish davomida sahifa `pointer-events:auto` va ko'rinadi (klik bloklanmaydi), oxirida to'liq shaffof (opacity 1) va siljishsiz, gorizontal overflow yo'q; Sozlamalar ichki bo'limiga kirish/qaytish ham xuddi shu o'tishni o'ynaydi, bir sahifa ichidagi qayta chizish (filtr/qidiruv) esa `page.still` — butun sahifa miltillamaydi; tugma/karta/pill/menyu o'tishlari bir ritmda **0.28–0.34 s** va bir xil easing; modal `sheetIn` **0.34 s** + orqa fon `veilIn` **0.30 s**, toast `toastIn` **0.34 s**; telefonda yon menyu **0.32 s** sirg'anadi, orqa fon keskin paydo bo'lmasdan qorayadi (yopilganda `visibility:hidden` + `pointer-events:none`), pastki kapsula birga pastga suriladi — barchasi kadr-kadr o'lchangan (oraliq holatlar mavjud); `prefers-reduced-motion` da o'tishlar o'chadi, sahifa darhol ko'rinadi; 1440 px da mobil orqa fon umuman ko'rinmaydi;

- **Oylik sotuv maqsadi (#32743):** Sozlamalar → Biznes profili'da `#set-goal` raqamli maydon (standart `200 000 000`, yozganda bo'shliqlar bilan guruhlanadi, ostida «faol do'kon · panel shu summani ko'rsatadi» izohi), «Saqlash» `state.business.monthlyGoal` va faol do'kon `goal` iga yoziladi, Sozlamalar ro'yxatiga «Saqlandi» toasti bilan qaytadi; Panel kartasi yangi maqsadni (`144.5 mln / 120 mln`), `100%+` chip va «✓ Maqsad bajarildi · 24.5 mln ortiqcha»ni ko'rsatadi, katta maqsadda foiz/qoldiq qayta hisoblanadi, reload'dan keyin saqlanadi, o'z maqsadi bor do'kon o'z summasini saqlab qoladi, UZ/EN/RU tarjimalari;
- **Do'konni o'chirish (#32779):** har qatorda ixcham 🗑, tasdiq oynasi, joriy do'kon o'chirilganda birinchi qolgan do'konga avtomatik o'tish va toast, modal ro'yxati yangilanadi, nofaol do'kon joriyni o'zgartirmasdan o'chadi, oxirgi do'konda o'chirish tugmasi yo'q;
- **Mobil kapsula + yon menyu (#32756):** menyu ochilganda `body.drawer-open` bilan kapsula pastga sirg'alib yashiriladi (`opacity` 0, `pointer-events:none`, ekran ostida, 0.32 s transition) va menyu ostidagi «Biznes» kartasini to'smaydi; menyu yopilganda kapsula qaytadi (390×844 skrinshot);
- **Kuryer kartasi (#32790):** «Yetkazilgan» yorlig'i zumrad-yashil (`#34D399` tungi fonda) har bir kuryer kartasida;

- **Mobil kapsula menyu (<= 1024px):** pastda suzuvchi shisha kapsula `fixed`, 4 ta tugma Panel / Chat / Buyurtma / Boshqa, ikonka + yorliq, faol tugma qora thumb ichida, Chat va Buyurtma badge'lari, chap menyu off-canvas, kontent ostida 104 px joy, 390 px da gorizontal scroll yo'q; **1024 px da ko'rinadi, 1025 va 1440 px da `display:none`** va chap yon menyu o'z joyida;
- **«Boshqa» sahifasi:** 2 guruh, 9 qator (Mahsulotlar va Ombor, Kassa (POS), To'lovlar, Yetkazib berish, Analitika / AI sozlamalari, Integratsiyalar / Sozlamalar, Yordam), har qatorda ikonka + real holat + chevron, qator o'z sahifasini ochadi va kapsulada «Boshqa» faol qoladi, RU tarjimasi;
- **AI kuryer tavsiyasi:** buyurtma oynasining «Yetkazib berish» ichida `✨ AI tavsiyasi` kartasi, `Dilshod Rahimov · 1.8 km · Oq Chevrolet Cobalt · ★4.8` ko'rinishi, tuman mosligi eng yaqin kuryerdan ustun (Yunusobod → Jasur) va sabab chipi; «Tayyor · Kuryer chaqirish» ish vaqtida kuryerni biriktiradi (buyurtma «Olib ketishga tayyor», yetkazish maydonlari kuryer bilan to'ladi) va **mijozga xabar ketmaydi** — faqat «Pochtani oldim» dan keyin; yopiq do'konda «Do'kon yopiq · Ertalab yig'ish uchun telefonga bildirishnoma yuborildi» va kuryer chaqirilmaydi; o'zi olib ketish buyurtmalarida karta yo'q;
- **Ish vaqti sozlamasi:** Bildirishnomalarda Ochilish/Yopilish maydonlari va «Tungi rejim (Demo)» almashtirgichi saqlanadi, `storeOpenNow()` ga darhol ta'sir qiladi;
- **Sozlamalar ichki bo'limlarida «Saqlash»:** Biznes profili va Bildirishnomalarda saqlash ma'lumotni yozadi, «Saqlandi» toastini chiqaradi va oynani yopib **Sozlamalar ro'yxatiga qaytaradi** (`< Sozlamalar` bilan bir xil), sahifa tepasiga suriladi (#32661);
- **Panel → Kanallar kartalari:** mobil va planshetda ham **3 ustun yonma-yon** (`repeat(3, 1fr)`), kvadrat badge ichidagi Telegram/Instagram/Veb-sayt SVG ikonkasi markazda, yashil nuqta va `>` strelkasi bir-birini yopmaydi — 360/390/520/820/1440 px da tekshirilgan (#32681);
- **2 bosqichli buyurtma:** «Rasmiylashtirish» → `Buyurtma #1054 jarayonda ⏳` va qoldiq yashirin (`Oz qoldi` / `Omborda mavjud`, aniq dona yo'q), buyurtma suhbatga bog'lanadi (`convId`), kod berilmaydi; to'lov tasdiqlanganda (Demo tugma yoki webhook) `Buyurtmangiz yaratildi ✅`, `Buyurtma kodi: #1739` (#1740 …) va kod eslatmasi o'sha suhbatga tushadi, kod to'lovdan oldin ko'rinmaydi, UZ/EN/RU tarjimasi;

- Panel drill-down'lari: KPI/hero/kanal kartalari bosiladi va o'z ro'yxatini ochadi (mijoz `@username` bilan);
  mijoz profili va «Chatga o'tish» Chat Inbox'da o'sha suhbatni ochadi; «So'nggi buyurtmalar» yig'ilgan
  akkordeonda ochiladi/yopiladi (mobil qidiruv bilan);
- Payme/Click/Uzum hisoboti: tushum, tranzaksiya, komissiya, sof to'lov, qidiruv va **Pulni qaytarish**
  (tasdiqlash → tranzaksiya + buyurtma `Qaytarilgan`, ombor qoidasi, toast, davlatdagi summalar yangilanadi);
- iPhone uslubidagi maqsad bari (3 segment, «… qoldi», legenda) va bosiladigan «Ombor bandligi»
  (omborda/band/mavjud/kam qolgan, `Barchasi / Band / Kam qolgan`, kim band qilgani, Ombor sahifasiga o'tish);
- Hero sparkline: crosshair, tooltip sana + summa, nuqtalar orasida surish (scrub), pointer leave'da yopilishi;
- Grafik davrlari: `Kun / Hafta / Oy / Yil` (7 / 7 / 10 / 12 ustun), sarlavha almashishi, kunlik ustunlar
  yig'indisi bugungi tushumga teng, ustun bosilganda tooltip aniq summa + AI/Operator/Kutilmoqda + buyurtma
  soni bilan chiqadi, hover'da boshqa ustunga o'tadi, pointer leave'da yopiladi, EN/RU tarjimasi, mobil tap;
- Mijoz manzili: `MANZIL` kartasi profilda, tahrirlash va saqlanish; buyurtmalar tarixida yetkazish belgilari;
- Yetkazib berish: har buyurtmada turi/manzili/haydovchisi, taksi↔o'zi olib ketish almashtirish, filial va
  vaqt saqlanishi, o'zi olib ketishda yetkazish narxi 0, jadvalda uch turdagi belgilar, EN/RU tarjimasi;

- **Shisha dizayn (Glassmorphism):** orqa fonda 4 ta sekin suzuvchi nurli doira (`#ambient .orb`), sidebar/topbar/kartalar/KPI/modallar/toastlarda `backdrop-filter: blur(...)`, yarim shaffof fon va 1px shisha chegara — tungi va kunduzgi rejimda ham matn kontrasti saqlanadi, `prefers-reduced-motion` da animatsiyalar o'chadi;
- **Buyurtmalar → Taxta (Kanban):** 4 ustun (Yangi / Tayyorlanmoqda / Yo'lda / Yetkazildi), ustun sanoqlari va summalari real buyurtmalardan; kartani sichqoncha yoki sensor bilan sudrab ko'chirish (egilgan `ghost`, ustun yoritilishi, spring bilan qo'nish), `→` tugmasi bilan keyingi bosqich, «Bekor qilish» tugmali shisha toast (holat va ombor qaytadi), ko'rinish reload'dan keyin saqlanadi;
- **Kirish sahifasi:** nurli to'lqinlar canvas'i (52 ta filament, markazda tor «bel»), o'zini chizuvchi savdo o'sishi grafigi va 0 dan sanaladigan `+340% / 24/7 / 1 280+` statistikalar, shaffof oyna login kartasi, 390 px mobil mosligi;
- **Email OTP:** «Kirish» va «Boshlash» bosilganda haqiqiy 6 xonali kod `POST /api/v1/auth/send-otp` orqali **emailga** yuboriladi; karta — pop animatsiyasi, avtomatik o'tish, Backspace/strełka, paste, zumrad-yashil porlab turuvchi faol katak, serverdan kelgan xato matni, «Tasdiqlandi ✓» glowing check va panelga kirish, 60 s qayta yuborish taymeri, UZ/EN/RU. Ro'yxatdan o'tishda kod tasdiqlangach `verification_token` bilan hisob yaratiladi. Soxta/demo kod yo'q; email provayderi ulanmagan bo'lsa (503) karta buni aytadi va parol bilan davom etishni taklif qiladi;
- **P2P chek nazorati:** To'lovlar'da «Chek & Bank SMS nazorati» (bank SMS oqimi, qoidalar, chek kartalari) — `TX-984120` SMS bilan 100% mos (Tasdiqlandi ✓), `TX-771004` SMS topilmadi + dublikat (Bloklandi ⚠, operatorga yuborish); «Soxta chekni sinash (Demo)» skanerlaydi, chekni bloklaydi, to'lov `blocked` bo'lib qoladi va operatorga signal chiqadi; chatda chek belgisi To'lovlarga olib o'tadi; Payme/Click kartalarida «Tez kunda (firma ulangach)» holati;
- login ekrani (animatsiyali logo, email/parol, Google, demo kirish), sessiya, profil → chiqish;
- Reels demosi: Telegram suhbatida skrinshot + Vision AI kartasi (96% moslik, M/L qoldig'i, narx),
  Instagram DM'da ulashilgan Reels (100% moslik, Meta Reels ID), «📸 Reels skrinshot yuborish (Demo)»
  tugmasining jonli oqimi (scan → karta), kartadan zakaz yaratish va ombor rezervi, UZ/EN/RU tarjimasi,
  390 px mobil mosligi;
- AI Sotuv Maslahatchisi: 3 ta g'oya, real raqamlar, «Yangi g'oya olish» almashinuvi;
- Tungi rejim va Ko'z himoyasi: `data-theme` / `data-night`, fon ranglari, saqlanishi, 3 tildagi yorliqlar;
- Yordam sahifasi: TIZIM guruhidagi menyu bandi, 4 aloqa kartasi va nusxalash toasti, bo'sh murojaat rad etilishi,
  yangi `#SUP-104` murojaati (muhimlik + buyurtma raqami bilan), javob yozish va saqlanishi, 5 savolli FAQ
  akkordeoni, EN/RU tarjimasi, mobil 2×2 aloqa kartalari va gorizontal scroll yo'qligi;
- Ombor: desktopda 4 ustunli KPI, mobil 390 px da 2×2 Bento (bir qatordagi kartalar bir xil `top`, matn
  kesilmaydi) va kartadan ombor bandligi oynasiga o'tish;
- Mahsulotlar / Ombor / Buyurtmalar uchun Ro'yxat ↔ Karta ko'rinishi va saqlanishi;
- Telegram Business connector, Inbox filtri/badge'i, operatorga eskalatsiya (bildirishnoma + raqam);

- Panel: Bento ustunlari, 2×2 KPI (mobilda ham), grafik davr pillasi, buyurtma qidiruvi/filtrlari;
- 11 sahifaning hammasi xatosiz render bo'ladi;
- UZ → EN → RU almashtirish, sahifa yangilangach saqlanishi, jadval ustunlari va statuslar tarjimasi;
- AI Intake: matn tahlili (`Krossovka, 10 dona, 42 razmer, qora` → nom/soni/razmer/rang), rasm tanlash,
  omborga +10 qo'shish;
- AI chat: mahsulot so'rovi, buyurtma yaratish, rezerv +1, bekor qilishda rezervning tiklanishi;
- Yetkazildi → ombordan chiqim; qaytarish → omborga qaytish;
- Webhook simulyatsiyasi, kuryer qabul qilishi, integratsiya qo'shish/ulash, AI sozlamalarini saqlash;
- Mobil (390×844): gamburger menyu, off-canvas sidebar, gorizontal scroll yo'qligi.

Skrinshotlar `preview/` ichida (`python3 shots.py` — Panel animatsiyalari tugagach 22–24 ni qayta oladi):

| Fayl | Ko'rinishi |
|---|---|
| `01-dashboard-uz.png` | Boshqaruv paneli (UZ, desktop) |
| `02-inbox-ai-demo.png` | Chat Inbox + AI sinov suhbati |
| `03-products-ai-intake.png` | AI Intake modali (rasm + soni + razmer + rang) |
| `04-orders-uz.png` | Buyurtmalar va statuslar |
| `05-connectors-en.png` | Integratsiyalar (EN) |
| `06-mobile-dashboard.png` | Mobil boshqaruv paneli |
| `07-mobile-inbox.png` | Mobil chat (gorizontal suhbatlar) |
| `08-inventory-uz.png` | Ombor: qoldiq, rezerv, harakatlar |
| `09-order-detail.png` | Buyurtma tafsiloti modali |
| `10-dashboard-ru.png` | Boshqaruv paneli (RU) |
| `11-delivery-uz.png` | Yetkazib berish va kuryerlar |
| `12-settings-uz.png` | Sozlamalar, rollar va tariflar |
| `13-ai-settings-uz.png` | AI sozlamalari va tool vakolatlari |
| `1440-ai-center.png` | AI Boshqaruv Markazi: buyruq oynasi, ALLOW/ASK/NEVER ruxsatlari, harakatlar tarixi (desktop) |
| `390-ai-center.png` | AI Boshqaruv Markazi telefonda (390 px) |
| `14-payments-uz.png` | To'lovlar va webhooklar |
| `15-mobile-intake.png` | Mobil AI Intake modali |
| `16-dark-mode.png` | Tungi rejim + Ko'z himoyasi (dashboard) |
| `17-products-grid.png` | Mahsulotlar — karta ko'rinishi |
| `18-operator-handoff.png` | Chat Inbox — operatorga eskalatsiya |
| `19-inventory-grid.png` | Ombor — karta ko'rinishi |
| `20-login-uz.png` | Kirish ekrani (animatsiyali logo) |
| `21-ai-sales-advisor.png` | AI Sotuv Maslahatchisi (dashboard) |
| `22-bento-desktop.png` | Yangi Bento Grid panel (UZ, desktop) |
| `23-bento-mobile.png` | Bento panel — mobil birinchi ekran (2×2 KPI) |
| `23b-bento-mobile-full.png` | Bento panel — mobil to'liq balandlik |
| `24-bento-dark.png` | Bento panel — Tungi rejim |
| `25-panel-collapsed-mobile.png` | Mobil Panel — yig'ilgan «So'nggi buyurtmalar» tugma-kartasi |
| `26-provider-ledger.png` | Payme provayder hisoboti (qidiruv, refund tugmalari) |
| `27-kpi-channel-drilldown.png` | «AI yopgan savdo» KPI drill-down |
| `28-goal-segments.png` | «Oylik sotuv maqsadi» — kanallar bo'yicha bo'lakli bar |
| `29-stock-allocation.png` | «Ombor bandligi» drill-down (variantlar, band qilgan mijoz) |
| `30-spark-tooltip.png` | Hero sparkline crosshair + tooltip |
| `23c-mobile-bars-tooltip.png` | Mobil grafik — ustun tooltip'i (`Yil`) |
| `31-customer-address-taxi.png` | Mijoz profili — MANZIL kartasi va taksi buyurtmalari |
| `32-order-pickup-taxi.png` | Buyurtma tafsiloti — `O'zi olib ketadi` (filial, vaqt) |
| `32b-order-detail-taxi.png` | Buyurtma tafsiloti — taksi ma'lumotlari tahriri |
| `33-revenue-bars-tooltip.png` | «Tushum va buyurtmalar» — ustun tooltip'i |
| `34-inventory-bento-mobile.png` | Ombor — mobil 2×2 KPI Bento (390 px) |
| `34b-inventory-bento-mobile-grid.png` | Ombor — faqat 2×2 KPI qatori (yaqindan) |
| `35-support-page.png` | Yordam sahifasi — aloqa kartalari, murojaat formasi, Murojaatlarim |
| `35b-support-page-full.png` | Yordam — ochilgan murojaat va FAQ bilan to'liq ko'rinish |
| `36-support-mobile.png` | Yordam — mobil ko'rinish (2×2 aloqa kartalari) |
| `37-inventory-kpi-drilldown.png` | Ombor KPI kartasidan «Ombor bandligi» oynasi (`Band` filtri) |
| `38-reels-vision-demo.png` | Chat Inbox — Reels skrinshoti va Vision AI mahsulot kartasi (96% moslik) |
| `39-reels-dm-match.png` | Chat Inbox — ulashilgan Reels 100% aniqlandi (Meta Reels API) |
| `40-reels-mobile.png` | Reels demosi telefonda (390 px) — skrinshot, Vision karta, demo tugmasi |
| `41-glass-dark-dashboard.png` | Dark Glass panel — ambient orblar va shaffof Bento kartalar (2×) |
| `42-glass-orders-kanban.png` | Buyurtmalar — Kanban «Qadoqlash taxtasi» (Dark Glass, 4 ustun) |
| `42b-glass-kanban-mobile.png` | Kanban telefonda — gorizontal suriluvchi ustunlar (390 px) |
| `43-glass-mobile.png` | Mobil Dark Glass panel (390 px) |
| `44-glass-login-growth.png` | Kirish sahifasi — nurli to'lqinlar va shisha kirish kartasi (o'sish kartasi olib tashlangan) |
| `44b-glass-login-mobile.png` | Kirish sahifasi telefonda (390 px) — forma birinchi ekranda |
| `45-glass-otp-verify.png` | OTP tasdiqlash — zumrad-yashil glowing check («Tasdiqlandi ✓») |
| `46-p2p-antifraud.png` | P2P chek nazorati — tasdiqlangan va bloklangan chek, bank SMS oqimi |
| `46b-p2p-coming-soon.png` | To'lovlar — Payme/Click «Tez kunda» chipi bilan |
| `47-plans-balance.png` | Tariflar va Balans — Yillik (−15%) rejimi: ustiga chizilgan narx, yashil 425 000, rollover va paketlar |
| `48-ai-customer-limit.png` | Chat Inbox — mijoz kunlik limiti tugadi, «Operatorga o'tdi» va mijozga yuborilgan xabar |
| `49-delivery-broadcast.png` | Yetkazib berish — marshrut/km, kuryer mashinasi va «Signal yuborildi · 3 ta kuryerga» |
| `50-multi-store.png` | Do'konlar va filiallar — MACO Wear / MACO Tech / Urganch filiali / MACO Home |
| `51-settings-claude.png` | Sozlamalar — Claude uslubidagi guruhlangan ro'yxat |
| `52-mobile-pill-bar.png` | Mobil (390 px) — pastda suzuvchi shisha kapsula: Panel · Chat · Buyurtma · Boshqa |
| `52b-mobile-more.png` | «Boshqa» sahifasi — qolgan barcha bo'limlar guruhlangan ro'yxatda |
| `52c-tablet-pill-bar.png` | Planshet (1024 px) — kapsula bor, chap menyu off-canvas |
| `53-order-ai-courier.png` | Buyurtma oynasi — «✨ AI tavsiyasi» va «Tayyor · Kuryer chaqirish» |
| `53b-settings-hours.png` | Bildirishnomalar — ish vaqti va «Tungi rejim (Demo)» |
| `83-settings-back-390-after-save.png` | 390 px — «Saqlash»dan keyin «Saqlandi» toasti bilan Sozlamalar ro'yxatiga qaytish |
| `85-goal-settings-1440.png` | Biznes profili — «Oylik sotuv maqsadi (so'm)» maydoni izoh bilan |
| `86-goal-dashboard-1440.png` | Panel — maqsad bajarildi: `144.5 mln / 120 mln`, `100%+`, «✓ Maqsad bajarildi · 24.5 mln ortiqcha» |
| `87-mobile-drawer-pill-hidden.png` | 390 px — yon menyu ochiq, kapsula pastga sirg'alib yashirilgan, «Biznes» kartasi to'silmagan |
| `88-mobile-pill-back.png` | 390 px — menyu yopilgach kapsula yana pastda ko'rindi |
| `88b-drawer-pill-1024.png` / `88b-drawer-pill-820.png` | Planshet (1024 / 820 px) — menyu ochiq, kapsula yashirin |
| `89-store-delete-1440.png` | Do'konlar va filiallar — har qatorda 🗑 O'chirish tugmasi |
| `89b-store-delete-confirm.png` / `89c-store-delete-confirm-en.png` | O'chirish tasdiq oynasi (UZ / EN) |
| `89d-store-deleted-toast.png` | RU — o'chirilgandan keyingi «удалён» toasti va yangilangan ro'yxat |
| `90-courier-delivered.png` | Yetkazib berish — kuryer kartalarida zumrad-yashil «Yetkazilgan» |
| `84-channels-390-final.png` | 390 px — Kanallar: 3 ustun yonma-yon, badge markazida, nuqta + strelka |
| `84-channels-360.png` / `84-channels-520.png` / `84-channels-820.png` / `84-channels-1440.png` | Kanallar kartalari boshqa kengliklarda |
| `54-chat-order-flow.png` | Chat Inbox — `Buyurtma #1054 jarayonda ⏳` → `Buyurtmangiz yaratildi ✅`, `Buyurtma kodi: #1739` |

---

## 7b. Harakat tili (animatsiya qoidalari)

Bitta ritm — hamma o'tish shu tokenlardan oladi (`src/style.css` :root):

| Token | Qiymat | Qayerda |
|---|---|---|
| `--ease-out` | `cubic-bezier(.22, 1, .36, 1)` | barcha o'tish va kirish animatsiyalari |
| `--dur-page` | `0.32 s` | sahifadan sahifaga o'tish, yon menyu (drawer), orqa fon |
| `--dur-ui` | `0.30 s` | modal orqasi (veil) |
| `--dur-quick` | `0.24 s` | chat qatori, ro'yxat qatori fon hover'i |
| `--dur-slow` | `0.38 s` | segment pill / yon menyu indikatori sirg'anishi |

- **Sahifadan sahifaga o'tish:** `.page.anim-in` → `pageIn` (`opacity: 0 → 1` + `translateY(6px → 0)`, 0.32 s). Sozlamalar ichidagi bo'lim ham alohida «oyna» — kirish/qaytishda shu o'tish o'ynaydi. Bir sahifa ichidagi filtr/qidiruv `render()` i `.page.still` oladi va qayta animatsiya qilmaydi (miltillash yo'q).
- **Modal:** `sheetIn` 0.34 s (16 px ko'tarilib, `scale(.985 → 1)`), orqasi `veilIn` 0.30 s; toast `toastIn` 0.34 s.
- **Yon menyu:** ochish/yopish `render()` qilmaydi — `setMenu()` faqat sinflarni almashtiradi (`sidebar.open`, `overlay.on`, `body.drawer-open`), shuning uchun CSS o'tishlari haqiqatan ko'rinadi: sidebar 0.32 s sirg'anadi, orqa fon 0.32 s qorayadi, pastki kapsula birga pastga suriladi.
- **Hover/active:** tugma, karta, pill, menyu bandi, integratsiya kartasi — 0.28–0.34 s, bir xil easing; tez `0.12–0.18 s` o'tishlar olib tashlangan.
- **`prefers-reduced-motion: reduce`:** barcha o'tish/animatsiya ~0 ga tushadi, sahifa darhol to'liq ko'rinadi.

## 8. Chegaralar (demo ekanini yodda tuting)

- **Backend yo'q.** Barcha ma'lumot brauzerdagi `localStorage`da; boshqa qurilmada ko'rinmaydi.
  AI agentning savdo mantiqi (mahsulot qidirish, qoldiq tekshirish, buyurtma yaratish) demo rejimda
  qoidaga asoslangan; **egasi API kalit kiritgach** mijozga javob brauzerdan to'g'ridan-to'g'ri
  Gemini yoki Groq modeliga yuboriladi (tizim ko'rsatmasi — «Tizim ko'rsatmasi» kartasi). Kalit faqat
  shu brauzerda qoladi, serverga yozilmaydi.
- **To'lovlar simulyatsiya.** Payme/Click/Uzum webhooklari "Simulyatsiya" tugmasi bilan yasaladi;
  haqiqiy merchant kalitlari va server tasdig'i talab qilinadi.
- **Instagram/Telegram** ulanishlari ko'rsatkich uchun; Meta ruxsatlari va Bot API tokenlari yo'q.
- **Vision AI / Meta Reels** ham simulyatsiya: skrinshot va Reels ID'dan mahsulot aniqlash qoidaga
  asoslangan (haqiqiy Gemini Vision yoki Meta Graph API chaqirilmaydi), moslik foizi (96% / 100%) demo
  uchun oldindan belgilangan — lekin razmer, qoldiq va narx har doim haqiqiy ombordan olinadi.
- **AI kuryer tavsiyasi** ham qoidaga asoslangan: onlayn kuryerlar ichidan tuman mosligi → masofa → reyting
  bo'yicha tanlanadi; haqiqiy kuryer ilovasi/API chaqirilmaydi va signal shu demo ichida qoladi.
- Demo ma'lumotni har doim tiklash: *Sozlamalar → Demo ma'lumotni tiklash*.

Ishlab chiqarishga chiqarish uchun texnik hujjatdagi arxitektura kerak: Supabase + PostgreSQL,
RLS, Payme/Click webhooklari, Telegram Bot API, Meta Graph API, kuryer ilovasi va audit loglar.
