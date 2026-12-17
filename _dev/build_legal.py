#!/usr/bin/env python3
"""SAVRIX — Maxfiylik siyosati va Ommaviy oferta sahifalari (UZ / RU / EN).

Ikki mustaqil sahifa yozadi (GitHub Pages uchun haqiqiy manzillar):

    privacy/index.html  ->  https://savrix.uz/privacy/
    terms/index.html    ->  https://savrix.uz/terms/

Sahifalar bitta HTML ichida uch tilni saqlaydi; yuqoridagi tugmalar tilni
almashtiradi (`?lang=ru` bilan ham ochiladi). Meta App Review uchun barqaror,
tashqi JavaScript'ga bog'liq bo'lmagan manzillar kerak — shuning uchun alohida
fayllar, ilova bundle'idan tashqarida.
"""

from __future__ import annotations

import html
import pathlib
import re
from string import Template

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent

UPDATED = "2026-12-04"
SUPPORT = "support@savrix.uz"
TELEGRAM = "@Savrixuzbot"

# --------------------------------------------------------------------------
# Matnlar
# --------------------------------------------------------------------------
PRIVACY = {
    "uz": [
        ("1. Umumiy ma'lumot", [
            "SAVRIX — O'zbekistondagi onlayn do'konlar uchun savdo platformasi (sayt: https://savrix.uz, keyingi o'rinlarda «Platforma»). Ushbu Maxfiylik siyosati Platforma qanday shaxsiy ma'lumot yig'ishi, nima uchun ishlatishi, kim bilan bo'lishishi va siz ularni qanday o'chirishni tushuntiradi.",
            "Platformadan foydalanish orqali siz ushbu siyosatda yozilgan qoidalarga rozilik bildirasiz. Yuridik shaxs ma'lumotlari (nomi, STIR) so'rov bo'yicha " + SUPPORT + " orqali beriladi; xizmat ko'rsatuvchi tomon — SAVRIX jamoasi, Toshkent, O'zbekiston.",
            "Bog'lanish: " + SUPPORT + " · Telegram: " + TELEGRAM + " · ish vaqti 09:00–22:00 (Toshkent).",
        ]),
        ("2. Qanday ma'lumotlarni yig'amiz", [
            "Hisob ma'lumotlari: ism, email, telefon raqami, parol (faqat shifrlangan holda — kalit so'zning o'zi saqlanmaydi), kirish vaqti va qurilma turi.",
            "Do'kon ma'lumotlari: do'kon nomi, manzil, telefon, katalog (mahsulot nomi, narxi, rasmlari, qoldig'i), buyurtmalar, mijozlar (ismi, telefoni, manzili, yozishmalari) — bularni do'kon egasi o'zi kiritadi yoki ulangan kanaldan keladi.",
            "Kanal xabarlari: Telegram Bot orqali kelgan xabarlar (matn, rasm). Instagram Direct Meta ruxsati berilgach qo'shiladi.",
            "AI suhbatlari: AI sotuvchiga yozilgan matnlar va uning javoblari; ovozli rejim ishlatilsa — ovoz yozuvi matnga aylantiriladi.",
            "To'lov ma'lumotlari: tarif to'lovi bo'yicha karta egasi, karta raqamining oxirgi 4 raqami va P2P chek rasmi. To'liq karta raqami faqat do'kon o'zi kiritganda shifrlangan holda saqlanadi.",
            "Texnik ma'lumotlar: IP manzil, brauzer turi, xatolik jurnallari, xavfsizlik uchun so'rov vaqti.",
        ]),
        ("3. Ma'lumot nima uchun ishlatiladi", [
            "Xizmatni ko'rsatish: do'kon va katalogini ko'rsatish, buyurtma qabul qilish, ombor qoldig'ini yuritish.",
            "AI javoblari: mijoz savoliga do'kon katalogi asosida javob tayyorlash (matn va ovoz).",
            "To'lov va tarifni yuritish: tarif limitlarini hisoblash, chekni tekshirish, obunani faollashtirish.",
            "Xavfsizlik va qo'llab-quvvatlash: firibgarlikning oldini olish, xatolarni tuzatish, murojaatga javob berish.",
            "Yaxshilash: umumlashtirilgan, shaxsga bog'lanmagan statistik ko'rsatkichlar.",
            "Biz sizning ma'lumotingizni reklama maqsadida sotmaymiz va uchinchi tomon reklama tarmoqlariga bermaymiz.",
        ]),
        ("4. Huquqiy asos", [
            "Shartnomani bajarish (xizmatni ko'rsatish), sizning roziligingiz (AI va ovozli suhbat, ixtiyoriy bildirishnomalar), qonuniy majburiyat (buxgalteriya va soliq hujjatlari) hamda qonuniy manfaat (xavfsizlik, firibgarlikka qarshi kurash).",
        ]),
        ("5. Kim bilan bo'lishamiz", [
            "Xizmat ko'rsatuvchi provayderlar (faqat kerakli hajmda):",
            "• Google (Gemini) va Groq — AI matn javoblari; OpenAI — ovozli suhbat (hozircha ulanmagan).",
            "• Supabase (PostgreSQL baza, Singapore) va Render (server, Singapore) — ma'lumotni saqlash va ishlov berish.",
            "• Telegram — mijoz bilan xabar almashish.",
            "• To'lov provayderlari (Payme, Click, Uzum Bank) — faqat ulangan bo'lsa va faqat to'lov ma'lumoti.",
            "Qonuniy talab bo'lsa — vakolatli davlat organlariga, faqat so'ralgan doirada.",
            "Chet elda ishlov berish: serverlar Singapurda joylashgan, shu sababli ma'lumot O'zbekistondan tashqarida qayta ishlanishi mumkin. Biz shartnoma va xavfsizlik choralari bilan himoya qilamiz.",
        ]),
        ("6. Saqlash muddati", [
            "Hisob va do'kon ma'lumotlari — hisob faol bo'lganda; o'chirish so'ralganda 30 kun ichida o'chiriladi.",
            "Buyurtma va to'lov hujjatlari — buxgalteriya uchun qonunda talab qilingan muddat (odatda 5 yil), faqat summa va sana darajasida.",
            "Xatolik jurnallari — 30 kun. Chek rasmlari — tekshirilgandan keyin 90 kun.",
        ]),
        ("7. Sizning huquqlaringiz va ma'lumotni o'chirish tartibi", [
            "Siz o'z ma'lumotingizni ko'rish, tuzatish, nusxasini olish va o'chirishni so'rash huquqiga egasiz. Rozilikni istalgan vaqtda qaytarib olishingiz mumkin.",
            "O'chirish tartibi:",
            "1) " + SUPPORT + " manziliga «Ma'lumotlarimni o'chirish» mavzusi bilan yozing yoki Telegram'da " + TELEGRAM + " ga murojaat qiling. Do'kon kodi (SVX-XXXXX) va ro'yxatdan o'tgan emailni ko'rsating.",
            "2) Biz 3 ish kuni ichida murojaatni tasdiqlaymiz (hisob egasiligini tekshirish uchun qo'shimcha savol berishimiz mumkin).",
            "3) Hisob, do'kon, katalog, mijozlar va AI suhbat tarixi 30 kun ichida butunlay o'chiriladi; faqat qonun bo'yicha saqlanishi shart bo'lgan to'lov yozuvlari qoladi.",
            "4) O'chirish yakunlangach tasdiq xati yuboriladi. Zaxira nusxalardan ma'lumot 90 kun ichida chiqib ketadi.",
            "Do'kon egasi o'z mijozlari ma'lumotini o'chirishni xohlasa — uni panel orqali o'zi qiladi yoki bizga yozadi; biz do'kon egasining ko'rsatmasiga ko'ra bajariladi.",
        ]),
        ("8. Cookies va lokal xotira", [
            "Platforma ishlashi uchun brauzerda lokal xotira (localStorage) ishlatiladi: kirish belgisi, til va ko'rinish sozlamalari. Kuzatuvchi reklama cookies ishlatilmaydi.",
        ]),
        ("9. Xavfsizlik", [
            "Parollar bcrypt bilan, maxfiy kalitlar AES-256-GCM bilan shifrlanadi. Barcha so'rovlar HTTPS orqali. Kirish JWT tokeni va emailga keladigan kod bilan himoyalanadi. Shu bilan birga, internetdagi hech bir tizim 100% xavfsiz emas — shubhali holatni ko'rsangiz darhol bizga yozing.",
        ]),
        ("10. Bolalar", [
            "Platforma tadbirkorlar uchun mo'ljallangan va 18 yoshga to'lmagan shaxslardan ataylab ma'lumot yig'maydi.",
        ]),
        ("11. Siyosat o'zgarishi", [
            "Siyosat o'zgarsa, sahifada yangilangan sana ko'rsatiladi; muhim o'zgarish bo'lsa, do'kon egasiga email yoki panel orqali xabar beriladi. Oxirgi yangilanish: " + UPDATED + ".",
        ]),
        ("12. Aloqa", [
            "Savollar va murojaatlar: " + SUPPORT + " · Telegram: " + TELEGRAM + ". Javob muddati — 2 ish kuni.",
        ]),
    ],
    "ru": [
        ("1. Общие сведения", [
            "SAVRIX — платформа для онлайн-магазинов в Узбекистане (сайт: https://savrix.uz, далее «Платформа»). Настоящая Политика конфиденциальности объясняет, какие персональные данные Платформа собирает, зачем использует, кому передаёт и как вы можете их удалить.",
            "Пользуясь Платформой, вы соглашаетесь с правилами этой политики. Реквизиты юридического лица (название, ИНН) предоставляются по запросу на " + SUPPORT + "; услугу оказывает команда SAVRIX, Ташкент, Узбекистан.",
            "Контакты: " + SUPPORT + " · Telegram: " + TELEGRAM + " · время работы 09:00–22:00 (Ташкент).",
        ]),
        ("2. Какие данные мы собираем", [
            "Данные аккаунта: имя, email, телефон, пароль (только в зашифрованном виде — сам пароль не хранится), время входа и тип устройства.",
            "Данные магазина: название, адрес, телефон, каталог (название, цена, фото, остаток), заказы, клиенты (имя, телефон, адрес, переписка) — их вводит владелец магазина или они приходят из подключённого канала.",
            "Сообщения каналов: сообщения через Telegram Bot (текст, фото). Instagram Direct добавится после разрешения Meta.",
            "Диалоги с AI: тексты, отправленные AI-продавцу, и его ответы; в голосовом режиме запись преобразуется в текст.",
            "Платёжные данные: владелец карты, последние 4 цифры и фото P2P-чека. Полный номер карты хранится в зашифрованном виде только если владелец сам его ввёл.",
            "Технические данные: IP-адрес, тип браузера, журналы ошибок, время запросов для безопасности.",
        ]),
        ("3. Для чего используются данные", [
            "Оказание услуги: показ магазина и каталога, приём заказов, учёт остатков.",
            "Ответы AI: подготовка ответа клиенту по каталогу магазина (текст и голос).",
            "Оплата и тариф: подсчёт лимитов, проверка чека, активация подписки.",
            "Безопасность и поддержка: предотвращение мошенничества, исправление ошибок, ответы на обращения.",
            "Улучшение: обезличенная статистика.",
            "Мы не продаём ваши данные и не передаём их рекламным сетям.",
        ]),
        ("4. Правовые основания", [
            "Исполнение договора (оказание услуги), ваше согласие (AI и голосовой режим, необязательные уведомления), законная обязанность (бухгалтерские и налоговые документы), законный интерес (безопасность, борьба с мошенничеством).",
        ]),
        ("5. Кому передаём", [
            "Поставщики услуг (только в необходимом объёме):",
            "• Google (Gemini) и Groq — текстовые ответы AI; OpenAI — голосовой режим (пока не подключён).",
            "• Supabase (база PostgreSQL, Сингапур) и Render (сервер, Сингапур) — хранение и обработка.",
            "• Telegram — обмен сообщениями с клиентом.",
            "• Платёжные провайдеры (Payme, Click, Uzum Bank) — только при подключении и только платёжные данные.",
            "По законному требованию — уполномоченным органам, только в запрошенном объёме.",
            "Обработка за рубежом: серверы находятся в Сингапуре, поэтому данные могут обрабатываться за пределами Узбекистана. Мы защищаем их договором и мерами безопасности.",
        ]),
        ("6. Сроки хранения", [
            "Аккаунт и данные магазина — пока аккаунт активен; при запросе удаления удаляются в течение 30 дней.",
            "Заказы и платёжные документы — срок, установленный законом для бухгалтерии (обычно 5 лет), только на уровне суммы и даты.",
            "Журналы ошибок — 30 дней. Фото чеков — 90 дней после проверки.",
        ]),
        ("7. Ваши права и порядок удаления данных", [
            "Вы вправе просматривать, исправлять, получать копию и требовать удаления своих данных, а также отозвать согласие в любое время.",
            "Порядок удаления:",
            "1) Напишите на " + SUPPORT + " с темой «Удалить мои данные» или в Telegram " + TELEGRAM + ". Укажите код магазина (SVX-XXXXX) и email регистрации.",
            "2) Мы подтвердим обращение в течение 3 рабочих дней (можем задать дополнительный вопрос для проверки владельца аккаунта).",
            "3) Аккаунт, магазин, каталог, клиенты и история AI-диалогов удаляются в течение 30 дней; остаются только платёжные записи, которые обязан хранить закон.",
            "4) После удаления мы направим подтверждение. Из резервных копий данные исчезают в течение 90 дней.",
            "Если владелец магазина хочет удалить данные своих клиентов — он делает это в панели сам или пишет нам; мы выполняем по указанию владельца.",
        ]),
        ("8. Cookies и локальное хранилище", [
            "Для работы Платформы используется localStorage браузера: признак входа, язык и настройки вида. Рекламные cookies не используются.",
        ]),
        ("9. Безопасность", [
            "Пароли хешируются bcrypt, секретные ключи шифруются AES-256-GCM, все запросы идут по HTTPS, вход защищён JWT-токеном и кодом на email. При этом ни одна система в интернете не безопасна на 100% — если заметили подозрительное, сразу напишите нам.",
        ]),
        ("10. Дети", [
            "Платформа предназначена для предпринимателей и сознательно не собирает данные лиц младше 18 лет.",
        ]),
        ("11. Изменения политики", [
            "При изменении политики обновляется дата на странице; о существенных изменениях владелец магазина уведомляется по email или в панели. Последнее обновление: " + UPDATED + ".",
        ]),
        ("12. Контакты", [
            "Вопросы и обращения: " + SUPPORT + " · Telegram: " + TELEGRAM + ". Срок ответа — 2 рабочих дня.",
        ]),
    ],
    "en": [
        ("1. About this policy", [
            "SAVRIX is a commerce platform for online shops in Uzbekistan (site: https://savrix.uz, the “Platform”). This Privacy Policy explains what personal data the Platform collects, why it is used, who it is shared with, and how you can have it deleted.",
            "By using the Platform you agree to this policy. Legal entity details (name, tax ID) are available on request at " + SUPPORT + "; the service is operated by the SAVRIX team, Tashkent, Uzbekistan.",
            "Contact: " + SUPPORT + " · Telegram: " + TELEGRAM + " · support hours 09:00–22:00 (Tashkent).",
        ]),
        ("2. What we collect", [
            "Account data: name, email, phone number, password (stored hashed only — the password itself is never kept), sign-in time and device type.",
            "Store data: store name, address, phone, catalog (title, price, photos, stock), orders, customers (name, phone, address, chats) — entered by the store owner or received from a connected channel.",
            "Channel messages: messages received through the Telegram Bot (text, photos). Instagram Direct will be added after Meta approval.",
            "AI conversations: text sent to the AI seller and its replies; in voice mode the recording is transcribed to text.",
            "Payment data: cardholder name, last four digits and the P2P receipt photo. The full card number is stored encrypted only when the owner enters it.",
            "Technical data: IP address, browser type, error logs, request times for security.",
        ]),
        ("3. Why we use it", [
            "To provide the service: show the store and catalog, take orders, track stock.",
            "AI replies: prepare an answer to a customer from the store catalog (text and voice).",
            "Payment and plans: count plan limits, verify receipts, activate a subscription.",
            "Security and support: prevent fraud, fix errors, answer requests.",
            "Improvement: aggregated, non-identifying statistics.",
            "We never sell your data or pass it to advertising networks.",
        ]),
        ("4. Legal bases", [
            "Performance of a contract (providing the service), your consent (AI and voice mode, optional notifications), legal obligation (accounting and tax records), legitimate interest (security, anti-fraud).",
        ]),
        ("5. Who we share it with", [
            "Service providers, only as far as needed:",
            "• Google (Gemini) and Groq — AI text replies; OpenAI — voice mode (not connected yet).",
            "• Supabase (PostgreSQL database, Singapore) and Render (server, Singapore) — storage and processing.",
            "• Telegram — exchanging messages with a customer.",
            "• Payment providers (Payme, Click, Uzum Bank) — only when connected and only payment data.",
            "Where legally required — to competent authorities, only within the requested scope.",
            "Processing abroad: servers are in Singapore, so data may be processed outside Uzbekistan. We protect it with contracts and security measures.",
        ]),
        ("6. How long we keep it", [
            "Account and store data — while the account is active; deleted within 30 days of a deletion request.",
            "Orders and payment records — for the period accounting law requires (usually 5 years), at the level of amount and date only.",
            "Error logs — 30 days. Receipt images — 90 days after verification.",
        ]),
        ("7. Your rights and how to delete your data", [
            "You may access, correct, obtain a copy of and request deletion of your data, and withdraw consent at any time.",
            "How deletion works:",
            "1) Email " + SUPPORT + " with the subject “Delete my data”, or message " + TELEGRAM + " on Telegram. Include the store code (SVX-XXXXX) and the registration email.",
            "2) We confirm the request within 3 business days (we may ask one extra question to verify ownership).",
            "3) The account, store, catalog, customers and AI conversation history are deleted within 30 days; only payment records that law requires us to keep remain.",
            "4) We send a confirmation once deletion is complete. Backups are purged within 90 days.",
            "If a store owner wants their customers' data deleted, they can do it in the panel or ask us; we act on the owner's instruction.",
        ]),
        ("8. Cookies and local storage", [
            "The Platform uses browser localStorage to work: sign-in marker, language and appearance settings. No advertising or tracking cookies are used.",
        ]),
        ("9. Security", [
            "Passwords are hashed with bcrypt, secrets are encrypted with AES-256-GCM, every request goes over HTTPS, and sign-in is protected by a JWT token plus an emailed code. No internet system is 100% secure — if you notice anything suspicious, tell us right away.",
        ]),
        ("10. Children", [
            "The Platform is built for business owners and does not knowingly collect data from anyone under 18.",
        ]),
        ("11. Changes", [
            "When the policy changes, the date on this page changes; material changes are announced by email or in the panel. Last updated: " + UPDATED + ".",
        ]),
        ("12. Contact", [
            "Questions and requests: " + SUPPORT + " · Telegram: " + TELEGRAM + ". We answer within 2 business days.",
        ]),
    ],
}

TERMS = {
    "uz": [
        ("1. Umumiy qoidalar", [
            "Ushbu Ommaviy oferta (keyingi o'rinlarda «Oferta») SAVRIX platformasidan (https://savrix.uz) foydalanish shartlarini belgilaydi. Platformadan ro'yxatdan o'tish yoki undan foydalanish Oferta shartlariga to'liq rozilik hisoblanadi.",
            "Tomonlar: «Platforma» — SAVRIX xizmati (Toshkent, O'zbekiston; aloqa: " + SUPPORT + "), «Foydalanuvchi» — ro'yxatdan o'tgan do'kon egasi yoki uning xodimi.",
            "Oferta O'zbekiston Respublikasi qonunchiligiga muvofiq tuzilgan. O'zbek tilidagi matn asosiy hisoblanadi; rus va ingliz tilidagi tarjimalar tushunish uchun berilgan.",
        ]),
        ("2. Hisob va ro'yxatdan o'tish", [
            "Foydalanuvchi haqiqiy va to'g'ri ma'lumot kiritadi, hisob parolini va email kodini o'zi saqlaydi. Hisob orqali qilingan barcha amallar uchun javobgarlik Foydalanuvchida.",
            "Bitta do'kon — bitta hisob; bitta akkauntda bir nechta do'kon faqat Biznes yoki Pro tarifida ochiladi.",
            "Xodim qo'shish va rollar (menejer, operator, kassir, omborchi) Biznes va Pro tarifida ochiq. Xodimning har bir amali do'kon egasining javobgarligida.",
        ]),
        ("3. Tariflar, narxlar va limitlar", [
            "Tariflar so'mda, oyiga hisoblanadi; yillik to'lovda −20%. Narxlar Platforma sahifasida ko'rsatilgan va o'zgarsa, kamida 10 kun oldin xabar beriladi.",
            "Har bir tarifning limitlari:",
            "• Start — 49 900 so'm: oyiga 1 500 AI javob, 200 mahsulot, 2 do'kon, Telegram + Instagram (Telegram Business va veb-sayt yopiq), xodim va rollar.",
            "• Biznes — 149 900 so'm: oyiga 4 000 AI javob, 700 mahsulot, 3 do'kon, Telegram + Instagram + Telegram Business, ovozli AI (oyiga 30 daqiqa), xodim va rollar.",
            "• Pro — 299 900 so'm: oyiga 8 000 AI javob, cheksiz mahsulot, 5 do'kon, barcha kanallar va veb-sayt (tez kunda), ovozli AI (oyiga 60 daqiqa), xodim va rollar.",
            "Kengaytirilgan analitika (har mahsulot bo'yicha tahlil, to'liq savdo jadvali va Excel hisoboti) Biznes va Pro tarifida ochiladi; Start'da asosiy ko'rsatkichlar (tushum, o'rtacha chek, kunlik grafik) ishlaydi.",
            "Ombor uchun AI bilan mahsulot qo'shish va P2P chekni tekshirish «AI javoblar» limitidan hisoblanmaydi — ular uchun alohida model xarajati yoziladi, mijozga berilgan javob soni esa kamaymaydi.",
            "AI javoblar oyning 1-sanasida tiklanadi; ishlatilmagan javob keyingi oyga o'tmaydi. Limit tugasa AI to'xtaydi va mijoz operatorga uzatiladi — bu nosozlik emas, tarif sharti.",
            "Qo'shimcha AI javob paketlari alohida sotiladi. Paketlar shu oy uchun amal qiladi.",
        ]),
        ("4. Tarifni sinab ko'rish", [
            "Yangi akkaunt bepul muddat olmaydi: tarif tanlanmaguncha do'kon to'lov oynasida turadi va savdo amallari ochilmaydi.",
            "Har bir tarifni 3 kun bepul sinab ko'rish imkoniyati akkauntda bir marta beriladi. Sinov tugagach faqat to'lov bilan davom etiladi.",
            "Sinovni qayta olish uchun yangi akkaunt yoki boshqa telefon/email ishlatish taqiqlanadi; bunday holat aniqlansa, hisob to'xtatiladi.",
        ]),
        ("5. To'lov va faollashtirish", [
            "Hozircha to'lov karta o'tkazmasi orqali amalga oshiriladi: Foydalanuvchi tarif summasini Platformaning kartasiga o'tkazadi va chekni yuboradi. Tarif 1 ish kuni ichida faollashtiriladi.",
            "Payme, Click va Uzum Bank orqali onlayn to'lov ulanganda, to'lov o'sha provayder orqali amalga oshiriladi. Ulanish uchun do'kon egasida YaTT yoki MChJ va provayderdagi Merchant ID bo'lishi kerak.",
            "Tarif muddati tugasa, do'kon to'lov oynasiga o'tadi: kirish, sozlamalar va to'lov doim ochiq, savdo amallari to'lovdan keyin tiklanadi.",
        ]),
        ("6. Qaytarish", [
            "Agar Platforma ishlamasa yoki pullik funksiya ko'rsatilmagan bo'lsa, Foydalanuvchi to'lovdan keyin 7 kun ichida yozma murojaat qilib, foydalanilmagan davr uchun to'lovni qaytarishni so'rashi mumkin.",
            "Foydalanilgan davr va uchinchi tomon xarajatlari (masalan, SMS yoki to'lov provayderi komissiyasi) ushlab qolinadi. Qaytarish 10 ish kuni ichida amalga oshiriladi.",
        ]),
        ("7. Kontent va mijoz ma'lumotlari", [
            "Katalog, narxlar, rasmlar va mijozlar ma'lumotlari Foydalanuvchiga tegishli. Platforma ularni faqat xizmatni ko'rsatish uchun ishlatadi.",
            "Foydalanuvchi o'z mijozlariga xabar yuborishga ularning roziligi borligi, tovar qonuniy ekani va narx/izohlar to'g'riligi uchun javob beradi.",
            "Foydalanuvchi yuklagan materiallar uchinchi tomon huquqini buzmasligi kerak.",
        ]),
        ("8. AI xizmatining chegaralari (muhim)", [
            "AI sotuvchi do'kon katalogi asosida javob beradi, lekin xato qilishi mumkin: narx, qoldiq yoki yetkazish shartida noaniqlik bo'lsa, AI javobi yakuniy taklif hisoblanmaydi.",
            "Do'kon egasi AI javoblarini kuzatib borishi va «AI sozlamalari» ichida chegaralarni (masalan, maksimal chegirma) belgilashi shart. AI yuridik, tibbiy yoki moliyaviy maslahat bermaydi.",
            "AI javobiga asoslanib tuzilgan bitim uchun javobgarlik do'kon egasida.",
            "Instagram Direct hozircha Meta App Review jarayonida — tasdiqlanmaguncha u orqali xabar qabul qilinmaydi va tarifda uni yoqish mumkin emas. Ovozli suhbat OpenAI kaliti ulangach ishga tushadi; ungacha matn rejimi ishlaydi.",
        ]),
        ("9. Taqiqlangan foydalanish", [
            "Qonunga xilof tovar yoki xizmat (qurol, giyohvandlik, qalbaki hujjat va boshqalar), aldov, spam, boshqa shaxs ma'lumotini ruxsatsiz ishlatish, tarif limitlarini chetlab o'tishga urinish, platformani buzish yoki undan nusxa ko'chirish taqiqlanadi.",
            "Qoidabuzarlik aniqlansa, Platforma ogohlantirishsiz hisobni to'xtatishga haqli; to'lov qaytarilmaydi.",
        ]),
        ("10. Xizmat ko'rsatish darajasi", [
            "Platforma mavjudlikni 99% darajada ushlab turishga harakat qiladi. Rejali texnik ishlar oldindan e'lon qilinadi.",
            "Internet, uyali aloqa, Telegram yoki uchinchi tomon xizmatlaridagi uzilishlar Platforma nazoratida emas.",
        ]),
        ("11. Javobgarlik chegarasi", [
            "Platforma bilvosita zarar, yo'qotilgan foyda yoki mijoz yo'qotish uchun javobgar emas. Har qanday holatda Platformaning javobgarligi Foydalanuvchi oxirgi 1 oyda to'lagan summa bilan cheklanadi.",
        ]),
        ("12. Shartnomani bekor qilish", [
            "Foydalanuvchi istalgan vaqtda hisobni yopishni so'rashi mumkin; 30 kun ichida ma'lumot o'chiriladi (Maxfiylik siyosatiga muvofiq), katalog va buyurtmalarni CSV/Excel ko'rinishida yuklab olish mumkin.",
            "Platforma shartlarni buzgan hisobni to'xtatishi mumkin, sababini yozma ravishda bildirib.",
        ]),
        ("13. O'zgarishlar", [
            "Platforma Ofertaga o'zgartirish kiritishi mumkin; muhim o'zgarishlar kamida 10 kun oldin email yoki panel orqali e'lon qilinadi. O'zgarishdan keyin foydalanishni davom ettirish rozilik hisoblanadi.",
        ]),
        ("14. Nizolar va qo'llaniladigan huquq", [
            "Nizolar avval muzokara yo'li bilan hal qilinadi. Kelishuv bo'lmasa — O'zbekiston Respublikasi qonunchiligiga muvofiq Toshkent shahar sudida ko'riladi.",
        ]),
        ("15. Aloqa", [
            "Savollar va murojaatlar: " + SUPPORT + " · Telegram: " + TELEGRAM + " · 09:00–22:00 (Toshkent). Kuchga kirgan sana: " + UPDATED + ".",
        ]),
    ],
    "ru": [
        ("1. Общие положения", [
            "Настоящая Публичная оферта (далее «Оферта») определяет условия использования платформы SAVRIX (https://savrix.uz). Регистрация или использование Платформы означает полное согласие с Офертой.",
            "Стороны: «Платформа» — сервис SAVRIX (Ташкент, Узбекистан; контакт: " + SUPPORT + "), «Пользователь» — зарегистрированный владелец магазина или его сотрудник.",
            "Оферта составлена по законодательству Республики Узбекистан. Основным является текст на узбекском языке; переводы на русский и английский даны для понимания.",
        ]),
        ("2. Аккаунт и регистрация", [
            "Пользователь указывает достоверные данные, сам хранит пароль и код из email. За все действия через аккаунт отвечает Пользователь.",
            "Один магазин — один аккаунт; несколько магазинов в одном аккаунте доступны только на тарифе Бизнес или Про.",
            "Добавление сотрудников и роли (менеджер, оператор, кассир, кладовщик) доступны на Бизнес и Про. За действия сотрудника отвечает владелец магазина.",
        ]),
        ("3. Тарифы, цены и лимиты", [
            "Тарифы указаны в сумах за месяц; при годовой оплате −20%. Цены опубликованы на сайте; об изменении сообщается минимум за 10 дней.",
            "Лимиты тарифов:",
            "• Start — 49 900 сум: 1 500 ответов AI в месяц, 200 товаров, 2 магазина, Telegram + Instagram (Telegram Business и сайт закрыты), сотрудники и роли.",
            "• Бизнес — 149 900 сум: 4 000 ответов AI, 700 товаров, 3 магазина, Telegram + Instagram + Telegram Business, голосовой AI (30 минут в месяц), сотрудники и роли.",
            "• Про — 299 900 сум: 8 000 ответов AI, неограниченно товаров, 5 магазинов, все каналы и сайт (скоро), голосовой AI (60 минут в месяц), сотрудники и роли.",
            "Расширенная аналитика (разбор по каждому товару, полная таблица продаж и Excel-отчёт) входит в Бизнес и Pro; на Start работают основные показатели (выручка, средний чек, график по дням).",
            "Добавление товаров через AI и проверка P2P-чеков не расходуют лимит «ответов AI» — по ним учитывается отдельная стоимость модели, а число ответов клиентам не уменьшается.",
            "Ответы AI обновляются 1-го числа; неиспользованные не переносятся. При исчерпании лимита AI останавливается и клиент переходит к оператору — это условие тарифа, а не сбой.",
            "Дополнительные пакеты ответов AI продаются отдельно и действуют только в текущем месяце.",
        ]),
        ("4. Пробный период", [
            "Новый аккаунт не получает бесплатного срока: пока тариф не выбран, магазин остаётся на шаге оплаты и торговые операции закрыты.",
            "Попробовать каждый тариф 3 дня бесплатно можно один раз на аккаунт. После окончания — только платное продолжение.",
            "Для повторного получения пробного периода запрещено создавать новый аккаунт или использовать другой телефон/email; при выявлении аккаунт блокируется.",
        ]),
        ("5. Оплата и активация", [
            "Сейчас оплата — переводом на карту: Пользователь переводит сумму тарифа на карту Платформы и присылает чек. Тариф активируется в течение 1 рабочего дня.",
            "При подключении онлайн-оплаты Payme, Click и Uzum Bank оплата идёт через эти провайдеры. Для подключения владельцу нужны ЯТТ или ООО и Merchant ID у провайдера.",
            "По окончании срока магазин переходит к окну оплаты: вход, настройки и оплата всегда открыты, торговые операции возобновляются после оплаты.",
        ]),
        ("6. Возврат", [
            "Если Платформа не работает или платная функция не оказана, Пользователь может в течение 7 дней после оплаты письменно попросить возврат за неиспользованный период.",
            "Удерживаются использованный период и расходы третьих сторон (например, SMS или комиссия провайдера). Возврат — в течение 10 рабочих дней.",
        ]),
        ("7. Контент и данные клиентов", [
            "Каталог, цены, фото и данные клиентов принадлежат Пользователю. Платформа использует их только для оказания услуги.",
            "Пользователь отвечает за согласие своих клиентов на сообщения, законность товара и достоверность цен и описаний.",
            "Загружаемые материалы не должны нарушать права третьих лиц.",
        ]),
        ("8. Ограничения AI (важно)", [
            "AI-продавец отвечает по каталогу магазина, но может ошибаться: при неточности цены, остатка или условий доставки ответ AI не является окончательным предложением.",
            "Владелец магазина обязан следить за ответами AI и задавать ограничения (например, максимальную скидку) в «Настройках AI». AI не даёт юридических, медицинских или финансовых консультаций.",
            "Ответственность за сделку, основанную на ответе AI, несёт владелец магазина.",
            "Instagram Direct пока на проверке Meta — до одобрения сообщения оттуда не принимаются и включить его в тарифе нельзя. Голосовой режим заработает после подключения ключа OpenAI; до этого работает текст.",
        ]),
        ("9. Запрещённое использование", [
            "Запрещены незаконные товары и услуги (оружие, наркотики, поддельные документы и т. п.), обман, спам, использование чужих данных без разрешения, попытки обойти лимиты тарифа, взлом или копирование платформы.",
            "При нарушении Платформа вправе без предупреждения остановить аккаунт; оплата не возвращается.",
        ]),
        ("10. Уровень сервиса", [
            "Платформа стремится поддерживать доступность на уровне 99%. Плановые работы объявляются заранее. На бесплатном тарифе гарантий по перерывам нет.",
            "Перерывы интернета, мобильной связи, Telegram или сторонних сервисов вне контроля Платформы.",
        ]),
        ("11. Предел ответственности", [
            "Платформа не отвечает за косвенный ущерб, упущенную выгоду и потерю клиентов. В любом случае ответственность ограничена суммой, уплаченной Пользователем за последний 1 месяц.",
        ]),
        ("12. Расторжение", [
            "Пользователь может в любое время попросить закрыть аккаунт; данные удаляются в течение 30 дней (по Политике конфиденциальности), каталог и заказы можно выгрузить в CSV/Excel.",
            "Платформа может остановить аккаунт, нарушивший условия, письменно указав причину.",
        ]),
        ("13. Изменения", [
            "Платформа может менять Оферту; о существенных изменениях сообщается минимум за 10 дней по email или в панели. Продолжение использования означает согласие.",
        ]),
        ("14. Споры и применимое право", [
            "Споры решаются сначала переговорами. При отсутствии согласия — в суде города Ташкента по законодательству Республики Узбекистан.",
        ]),
        ("15. Контакты", [
            "Вопросы и обращения: " + SUPPORT + " · Telegram: " + TELEGRAM + " · 09:00–22:00 (Ташкент). Дата вступления в силу: " + UPDATED + ".",
        ]),
    ],
    "en": [
        ("1. General", [
            "This Public Offer (the “Offer”) sets the terms for using the SAVRIX platform (https://savrix.uz). Registering or using the Platform means full acceptance of the Offer.",
            "Parties: the “Platform” — the SAVRIX service (Tashkent, Uzbekistan; contact: " + SUPPORT + "); the “User” — a registered store owner or their staff member.",
            "The Offer is governed by the law of the Republic of Uzbekistan. The Uzbek text prevails; Russian and English translations are provided for understanding.",
        ]),
        ("2. Account and registration", [
            "The User provides accurate details and keeps their password and email code safe. The User is responsible for every action taken through the account.",
            "One store — one account; several stores in one account are available only on Biznes or Pro.",
            "Adding staff and roles (manager, operator, cashier, warehouse) is available on Biznes and Pro. The store owner is responsible for a staff member's actions.",
        ]),
        ("3. Plans, prices and limits", [
            "Prices are in UZS per month; yearly payment is −20%. Prices are published on the site and changes are announced at least 10 days in advance.",
            "Plan limits:",
            "• Start — 49,900 UZS: 1,500 AI replies a month, 200 products, 2 stores, Telegram + Instagram (Telegram Business and web closed), staff and roles.",
            "• Biznes — 149,900 UZS: 4,000 AI replies a month, 700 products, 3 stores, Telegram + Instagram + Telegram Business, voice AI (30 minutes a month), staff and roles.",
            "• Pro — 299,900 UZS: 8,000 AI replies a month, unlimited products, 5 stores, all channels and website (coming soon), voice AI (60 minutes a month), staff and roles.",
            "Advanced analytics (per-product breakdown, the full sales table and the Excel report) is included in Biznes and Pro; on Start the basic figures (revenue, average check, daily chart) stay open.",
            "Using AI to add products to stock and checking P2P receipts do not count against the AI reply limit — they carry their own model cost, and the number of customer replies is not reduced.",
            "AI replies reset on the 1st of each month; unused replies do not roll over. When the limit is reached the AI stops and the customer is handed to the operator — that is the plan, not a fault.",
            "Extra AI reply packs are sold separately and apply to the current month only.",
        ]),
        ("4. Trying a plan", [
            "A new account gets no free period: until a plan is chosen the store stays on the payment step and trading operations stay closed.",
            "Each plan can be tried for 3 days, once per account. After the trial only paid continuation is possible.",
            "To prevent abuse, creating another account or using another phone/email to obtain a second trial is forbidden; the account is suspended if detected.",
        ]),
        ("5. Payment and activation", [
            "For now payment is a card transfer: the User sends the plan amount to the Platform card and submits the receipt. The plan is activated within one business day.",
            "Once online payment with Payme, Click or Uzum Bank is connected, payment goes through that provider. The owner needs a sole proprietorship/company and a Merchant ID with the provider.",
            "When the period ends the store moves to the payment screen: sign-in, settings and payment stay open; trading resumes after payment.",
        ]),
        ("6. Refunds", [
            "If the Platform does not work or a paid feature was not delivered, the User may request a refund for the unused period in writing within 7 days of payment.",
            "The used period and third-party costs (for example SMS or provider commission) are deducted. Refunds are made within 10 business days.",
        ]),
        ("7. Content and customer data", [
            "The catalog, prices, photos and customer data belong to the User. The Platform uses them only to provide the service.",
            "The User is responsible for having their customers' consent to receive messages, for the legality of goods, and for correct prices and descriptions.",
            "Uploaded material must not infringe third-party rights.",
        ]),
        ("8. AI limitations (important)", [
            "The AI seller answers from the store catalog but can make mistakes: if a price, stock level or delivery term is unclear, the AI reply is not a final offer.",
            "The store owner must review AI replies and set limits (for example the maximum discount) in “AI settings”. The AI does not give legal, medical or financial advice.",
            "The store owner is responsible for a deal made on the basis of an AI reply.",
            "Instagram Direct is still in Meta review — no messages are accepted from it until approval, and it cannot be enabled in the plan. Voice mode starts once an OpenAI key is connected; until then text works.",
        ]),
        ("9. Prohibited use", [
            "Illegal goods or services (weapons, drugs, forged documents and the like), fraud, spam, using someone else's data without permission, attempts to bypass plan limits, breaking into or copying the Platform are prohibited.",
            "On a violation the Platform may suspend the account without warning; payment is not refunded.",
        ]),
        ("10. Service level", [
            "The Platform aims to keep availability at 99%. Planned maintenance is announced in advance.",
            "Internet, mobile network, Telegram or third-party outages are outside the Platform's control.",
        ]),
        ("11. Limitation of liability", [
            "The Platform is not liable for indirect damage, lost profit or lost customers. In any case liability is limited to the amount the User paid in the last month.",
        ]),
        ("12. Termination", [
            "The User may ask to close the account at any time; data is deleted within 30 days (see the Privacy Policy), and the catalog and orders can be exported as CSV/Excel.",
            "The Platform may suspend an account that breaks these terms, stating the reason in writing.",
        ]),
        ("13. Changes", [
            "The Platform may change the Offer; material changes are announced at least 10 days in advance by email or in the panel. Continued use means acceptance.",
        ]),
        ("14. Disputes and applicable law", [
            "Disputes are first settled by negotiation. Failing agreement, they go to the Tashkent city court under the law of the Republic of Uzbekistan.",
        ]),
        ("15. Contact", [
            "Questions and requests: " + SUPPORT + " · Telegram: " + TELEGRAM + " · 09:00–22:00 (Tashkent). Effective date: " + UPDATED + ".",
        ]),
    ],
}

TITLES = {
    "privacy": {"uz": "Maxfiylik siyosati", "ru": "Политика конфиденциальности", "en": "Privacy Policy"},
    "terms": {"uz": "Ommaviy oferta", "ru": "Публичная оферта", "en": "Terms of Service"},
}
KICKERS = {
    "privacy": {"uz": "SAVRIX · huquqiy hujjat", "ru": "SAVRIX · правовой документ", "en": "SAVRIX · legal"},
    "terms": {"uz": "SAVRIX · foydalanish shartlari", "ru": "SAVRIX · условия использования", "en": "SAVRIX · terms"},
}
INTRO = {
    "privacy": {
        "uz": "Bu sahifa sizning ma'lumotingiz qanday yig'ilishi, ishlatilishi va o'chirilishini tushuntiradi. Oxirgi yangilanish: " + UPDATED + ".",
        "ru": "Эта страница объясняет, какие данные собираются, как используются и как удаляются. Последнее обновление: " + UPDATED + ".",
        "en": "This page explains what data is collected, how it is used and how it is deleted. Last updated: " + UPDATED + ".",
    },
    "terms": {
        "uz": "Platformadan foydalanish shartlari, tariflar, cheklovlar va to'lov qoidalari. Kuchga kirgan sana: " + UPDATED + ".",
        "ru": "Условия использования платформы, тарифы, лимиты и правила оплаты. Дата вступления в силу: " + UPDATED + ".",
        "en": "Terms of using the platform, plans, limits and payment rules. Effective date: " + UPDATED + ".",
    },
}

PAGE = """<!doctype html>
<html lang="uz">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="description" content="${desc}">
<meta name="theme-color" content="#080A0E">
<title>${title} — SAVRIX</title>
<meta property="og:title" content="${title} — SAVRIX">
<meta property="og:type" content="website">
<meta property="og:url" content="https://savrix.uz/${slug}/">
<link rel="canonical" href="https://savrix.uz/${slug}/">
<link rel="icon" type="image/png" href="/favicon.png">
<style>
:root{--canvas:#080A0E;--surface:#0E1116;--line:#232935;--ink:#EDEFF3;--ink-2:#B6BECC;--ink-3:#8D97A7;--accent:#34D399;--accent-soft:rgba(52,211,153,.12)}
*{box-sizing:border-box}
html,body{margin:0;background:var(--canvas);color:var(--ink);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Inter,Manrope,system-ui,sans-serif;-webkit-font-smoothing:antialiased}
a{color:var(--accent);text-decoration:none}
a:hover{text-decoration:underline}
.wrap{max-width:820px;margin:0 auto;padding:28px 20px 72px}
.top{display:flex;align-items:center;gap:12px;flex-wrap:wrap;margin-bottom:28px}
.brand{display:flex;align-items:center;gap:10px;font-weight:800;letter-spacing:.02em}
.brand img{height:26px;width:auto}
.spacer{flex:1}
.lang{display:flex;gap:6px;background:var(--surface);border:1px solid var(--line);border-radius:999px;padding:3px}
.lang button{appearance:none;border:0;background:transparent;color:var(--ink-3);font:inherit;font-size:13px;font-weight:600;padding:7px 12px;border-radius:999px;cursor:pointer}
.lang button[aria-pressed="true"]{background:var(--accent-soft);color:var(--accent)}
.back{font-size:13px;color:var(--ink-3)}
.kicker{font-size:12px;letter-spacing:.12em;text-transform:uppercase;color:var(--accent);font-weight:700;margin:0 0 8px}
h1{font-size:clamp(26px,5vw,38px);line-height:1.15;margin:0 0 12px;letter-spacing:-.02em}
.intro{color:var(--ink-2);font-size:15px;line-height:1.6;margin:0 0 26px}
.doc section{border-top:1px solid var(--line);padding:20px 0}
.doc h2{font-size:16px;margin:0 0 10px;letter-spacing:-.01em}
.doc p{color:var(--ink-2);font-size:14.5px;line-height:1.7;margin:0 0 10px}
.doc p:last-child{margin-bottom:0}
.doc p.bullet{padding-left:14px;position:relative}
.doc p.bullet:before{content:"";position:absolute;left:0;top:.72em;width:5px;height:5px;border-radius:50%;background:var(--accent)}
.doc p.step{padding-left:22px;position:relative;counter-increment:step}
footer{border-top:1px solid var(--line);margin-top:32px;padding-top:20px;color:var(--ink-3);font-size:13px;display:flex;gap:14px;flex-wrap:wrap}
footer a{color:var(--ink-2)}
[hidden]{display:none !important}
@media (max-width:480px){.wrap{padding:22px 16px 60px}.doc p{font-size:14px}}
</style>
</head>
<body>
<div class="wrap">
  <div class="top">
    <a class="brand" href="https://savrix.uz/" aria-label="SAVRIX"><img src="/assets/savrix-logo.png" alt="SAVRIX"></a>
    <span class="spacer"></span>
    <div class="lang" role="group" aria-label="Til / Язык / Language">
      <button type="button" data-lang="uz" aria-pressed="true">UZ</button>
      <button type="button" data-lang="ru" aria-pressed="false">RU</button>
      <button type="button" data-lang="en" aria-pressed="false">EN</button>
    </div>
    <a class="back" href="https://savrix.uz/">← savrix.uz</a>
  </div>
  <p class="kicker">${kicker}</p>
  <h1>${h1}</h1>
  <p class="intro">${intro}</p>
  <div class="doc">
${body}
  </div>
  <footer>
    <a href="https://savrix.uz/privacy/">Maxfiylik siyosati / Privacy</a>
    <a href="https://savrix.uz/terms/">Ommaviy oferta / Terms</a>
    <a href="mailto:${support}">${support}</a>
    <a href="https://t.me/Savrixuzbot">@Savrixuzbot</a>
  </footer>
</div>
<script>
(function(){
  var buttons = document.querySelectorAll(".lang button");
  function pick(lang){
    var ok = ["uz","ru","en"].indexOf(lang) >= 0 ? lang : "uz";
    document.documentElement.lang = ok;
    buttons.forEach(function(b){ b.setAttribute("aria-pressed", b.dataset.lang === ok ? "true" : "false"); });
    document.querySelectorAll(".doc-section").forEach(function(sec){
      if (sec.dataset.lang === ok) { sec.removeAttribute("hidden"); } else { sec.setAttribute("hidden",""); }
    });
    var t = document.querySelector('.title-' + ok);
    if (t) document.title = t.getAttribute("data-title") + " — SAVRIX";
    try { var u = new URL(location.href); u.searchParams.set("lang", ok); history.replaceState(null,"",u); } catch(e){}
  }
  buttons.forEach(function(b){ b.addEventListener("click", function(){ pick(b.dataset.lang); }); });
  var q = null;
  try { q = new URL(location.href).searchParams.get("lang"); } catch(e){}
  pick(q || "uz");
})();
</script>
</body>
</html>
"""


def render_doc(lang: str, sections, title: str) -> str:
    parts: list[str] = []
    for heading, paragraphs in sections:
        parts.append('<section class="doc-section" data-lang="%s">' % lang)
        parts.append("<h2>%s</h2>" % html.escape(heading))
        for text in paragraphs:
            cls = "bullet" if text.startswith("•") else ("step" if re.match(r"^\d\)", text) else "")
            body = html.escape(text)
            body = body.replace(SUPPORT, '<a href="mailto:%s">%s</a>' % (SUPPORT, SUPPORT))
            body = body.replace(TELEGRAM, '<a href="https://t.me/Savrixuzbot">%s</a>' % TELEGRAM)
            body = body.replace("https://savrix.uz", '<a href="https://savrix.uz/">https://savrix.uz</a>')
            parts.append('<p%s>%s</p>' % (' class="%s"' % cls if cls else "", body))
        parts.append("</section>")
    return "\n".join(parts)


def build(slug: str) -> tuple[pathlib.Path, pathlib.Path]:
    data = PRIVACY if slug == "privacy" else TERMS
    bodies = []
    for lang in ("uz", "ru", "en"):
        title = TITLES[slug][lang]
        body = render_doc(lang, data[lang], title)
        # sarlavha <title> almashishi uchun (mitti yordamchi element)
        bodies.append('<div class="title-%s" data-title="%s" hidden></div>' % (lang, html.escape(title)))
        bodies.append(body)
    page = Template(PAGE).substitute(
        desc=html.escape(INTRO[slug]["uz"]),
        title=html.escape(TITLES[slug]["uz"]),
        slug=slug,
        kicker=html.escape(KICKERS[slug]["uz"]),
        h1=html.escape(TITLES[slug]["uz"]),
        intro=html.escape(INTRO[slug]["uz"]).replace(SUPPORT, '<a href="mailto:%s">%s</a>' % (SUPPORT, SUPPORT)),
        body="\n".join(bodies),
        support=SUPPORT,
    )
    out_dir = ROOT / slug
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / "index.html"
    out.write_text(page, encoding="utf-8")
    return out, out_dir


if __name__ == "__main__":
    for slug in ("privacy", "terms"):
        path, folder = build(slug)
        print(f"{path} — {path.stat().st_size} bytes")
