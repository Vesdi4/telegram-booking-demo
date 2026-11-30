"""
Telegram booking bot with a Mini App, for barbers, salons and other appointment businesses.

Clients
- Book in a Mini App inside Telegram: service, master, date, time (RU / ET / EN)
- Live availability that respects service length, breaks and opening hours
- Reminders the day before and 2 hours before
- See, cancel or move their bookings
- After the visit: rating. 4-5 stars -> Google review link, 1-3 -> private feedback to the owner
- Win-back message if they haven't booked again after N days
- Can write to the salon; the owner answers by replying in Telegram

Owner
- Every booking with Confirm / Decline (or auto-confirm)
- Add phone and walk-in clients through the same Mini App
- Close a day for one master or the whole salon
- Today / tomorrow / week schedule, 09:00 morning digest, 30-day stats

Demo mode (DEMO=1): a visitor books as a client, sees what the owner gets,
then the reminder, rating and win-back flow within ~30 seconds.

Env: BOT_TOKEN, OWNER_CHAT_ID, WEBAPP_URL, optional DEMO=1, CONFIG=path, DB=file
    pip install "python-telegram-bot[job-queue]>=21,<22"
"""
import hashlib
import html
import json
import logging
import math
import os
import sqlite3
from datetime import date, datetime, time as dtime, timedelta
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

from telegram import (
    BotCommand, BotCommandScopeChat, InlineKeyboardButton as Btn, InlineKeyboardMarkup as Kb,
    KeyboardButton, ReplyKeyboardMarkup, Update, WebAppInfo,
)
from telegram.constants import ParseMode
from telegram.ext import (
    Application, CallbackQueryHandler, CommandHandler, ContextTypes, MessageHandler, filters,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logging.getLogger("httpx").setLevel(logging.WARNING)
log = logging.getLogger("bot")

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.environ.get("CONFIG", os.path.join(HERE, "docs", "config.json")), encoding="utf-8") as f:
    CFG = json.load(f)
TZ = ZoneInfo(CFG.get("timezone", "Europe/Tallinn"))
OWNER = int(os.environ.get("OWNER_CHAT_ID", "0"))
WEBAPP_URL = os.environ["WEBAPP_URL"]
DEMO = os.environ.get("DEMO") == "1"
STEP = CFG.get("step", 30)
SERVICES = {s["id"]: s for s in CFG["services"]}
PROS = {p["id"]: p for p in CFG["pros"]}
WINBACK = CFG.get("winback_days", 28)
CONTACT = CFG.get("contact", "")
H = ParseMode.HTML
esc = html.escape

# ---------------------------------------------------------------- texts
T = {
    "ru": {
        "welcome": "Здравствуйте, {first}! 👋\n\nЭто онлайн-запись в <b>{shop}</b>.\nНажмите «{book}» внизу: выберите услугу, мастера и время. Это займёт секунд 20.",
        "demo_intro": "🧪 <b>Это демо</b> бота онлайн-записи для салонов и барбершопов.\nЗапишитесь как обычный клиент: сразу увидите, что в этот момент получает владелец, а через несколько секунд — напоминание и просьбу об отзыве.",
        "btn_book": "✂️ Записаться", "btn_my": "📋 Мои записи", "btn_info": "📍 Контакты",
        "btn_owner_view": "👀 Глазами владельца", "btn_client_view": "👤 Глазами клиента",
        "btn_add": "➕ Записать клиента", "btn_today": "📅 Сегодня", "btn_tomorrow": "📅 Завтра",
        "btn_week": "🗓 Неделя", "btn_off": "⛔ Выходной", "btn_stats": "📊 Статистика",
        "btn_confirm": "✅ Подтвердить", "btn_decline": "❌ Отклонить",
        "btn_cancel": "Отменить", "btn_move": "Перенести", "btn_review": "⭐ Оставить отзыв",
        "today": "Сегодня", "tomorrow": "Завтра",
        "wd": ["пн", "вт", "ср", "чт", "пт", "сб", "вс"],
        "mon": ["янв", "фев", "мар", "апр", "мая", "июн", "июл", "авг", "сен", "окт", "ноя", "дек"],
        "datefmt": "{wd}, {d} {m}", "min": "мин",
        "st_pending": "⏳ Ждёт подтверждения", "st_confirmed": "✅ Подтверждено",
        "st_declined": "❌ Отклонено", "st_cancelled": "🚫 Отменено",
        "received": "Заявка принята 🎉",
        "tail_pending": "Салон скоро подтвердит. Напомним за день и за 2 часа до визита.",
        "tail_auto": "Вы записаны. Напомним за день и за 2 часа до визита.",
        "anything": "Что-нибудь ещё? 👇",
        "slot_gone": "😕 Это время только что заняли. Выберите, пожалуйста, другое.",
        "bad": "Что-то пошло не так с заявкой. Попробуйте ещё раз.",
        "no_upcoming": "Предстоящих записей нет. Нажмите «{book}», чтобы записаться.",
        "cancelled": "Запись отменена",
        "too_late": "До визита меньше 2 часов. Чтобы отменить, позвоните: {phone}",
        "not_yours": "Это не ваша запись", "owner_only": "Только для владельца", "already": "Уже обработано",
        "confirmed_msg": "Запись подтверждена. Ждём вас! ✂️",
        "declined_msg": "К сожалению, это время не получится. Выберите, пожалуйста, другое.",
        "moved": "Старая запись отменена. Выберите новое время кнопкой внизу 👇",
        "rem24": "⏰ Напоминаем: вы записаны на завтра", "rem2": "⏰ Ждём вас через 2 часа",
        "rate_q": "Как прошёл визит в {shop}? Поставьте оценку 👇",
        "rate_good": "Спасибо! 🙏 Оставите пару слов в Google? Нам это очень помогает.",
        "rate_bad": "Жаль, что не всё понравилось. Напишите, что было не так, — это увидит только владелец.",
        "fb_thanks": "Спасибо, владелец получил ваше сообщение.",
        "winback": "{first}, давно не виделись! Пора освежить стрижку? ✂️\nЗаписаться в {shop} — кнопка внизу 👇",
        "info": "<b>{shop}</b>\n📍 {addr}\n📞 {phone}\n🕒 {hours}", "closed": "выходной",
        "fwd_ok": "Передали сообщение салону. Ответ придёт сюда 👌",
        "sent": "✉️ Отправлено клиенту", "from_shop": "💬 <b>{shop}</b>:",
        "lang_pick": "Выберите язык", "lang_set": "Готово ✅",
        "demo_owner_sees": "👀 <b>А вот что в этот момент приходит владельцу салона.</b> Нажмите «Подтвердить»:",
        "demo_rem": "🧪 <i>Демо: такое напоминание клиент получает за 2 часа до визита (и ещё одно — за день):</i>",
        "demo_rate": "🧪 <i>Демо: после визита бот просит оценку. 4–5 звёзд → клиента зовут оставить отзыв в Google, 1–3 → жалоба уходит только владельцу, а не в интернет. Попробуйте:</i>",
        "demo_winback": "🧪 <i>Демо: если клиент не записался снова за {days} дней, бот сам ему напомнит:</i>",
        "demo_end": "Вот и весь цикл 🙂\n\nХотите такой бот для своего салона? Ваши услуги, мастера и цены, настройка за 1–2 дня, первые 2 недели бесплатно.\n👉 Пишите: {contact}",
        "demo_fb": "🧪 <i>Демо: это сообщение увидит только владелец:</i>",
        "owner_hello": "Режим владельца 👇\n• «{add}» — внести запись по телефону или живую очередь\n• «{off}» — закрыть день для мастера\n• Ответьте на пересланное сообщение клиента — ответ уйдёт ему в бот",
        "client_hello": "Режим клиента 👇",
        "new_booking": "🔔 Новая запись", "owner_added": "✅ Запись добавлена",
        "cust_cancelled": "🚫 Клиент отменил запись",
        "sched_empty": "{day}: записей пока нет.", "sched_head": "{day}: {n} зап. · {sum}",
        "week_empty": "На ближайшие 7 дней записей нет.",
        "off_pick": "Какой день закрыть? Нажмите на дату.", "off_who": "Кто не работает: {day}?",
        "everyone": "Весь салон",
        "off_done": "⛔ {day}: {who} — выходной. На это время больше не запишутся.",
        "off_warn": "⚠️ На этот день уже есть записи, предупредите клиентов:",
        "off_list": "Закрытые дни (нажмите, чтобы открыть):", "off_removed": "День снова открыт",
        "day_off": "выходной",
        "digest": "☀️ Доброе утро! Записи на сегодня:",
        "lead_open": "👀 Демо открыл: {who}", "lead_book": "📝 Демо-запись: {who}",
        "fb_from": "💬 Отзыв {stars}★ (видите только вы) от {who}:",
        "msg_from": "💬 Сообщение от {who}:",
        "reply_hint": "↩️ Ответьте на это сообщение — клиент получит ответ в боте.",
        "masked": "Клиент",
        "stats": "📊 <b>Последние 30 дней</b>\nЗаписей: {n}\nВыручка: {rev}\nОтмен: {canc}\nКлиентов: {clients} (пришли повторно: {ret})\nСредняя оценка: {avg}\n\n🌙 Записались в нерабочее время: <b>{night}</b> — раньше это были бы пропущенные звонки.",
        "cmd_start": "Начать", "cmd_my": "Мои записи", "cmd_lang": "Язык",
        "cmd_today": "Записи на сегодня", "cmd_tomorrow": "Записи на завтра", "cmd_week": "Неделя",
        "cmd_off": "Закрыть день", "cmd_stats": "Статистика",
        "about": "Онлайн-запись в {shop}: выберите услугу, мастера и удобное время за 20 секунд. Подтверждение и напоминание придут сюда.",
        "about_short": "Онлайн-запись в {shop} за 20 секунд",
        "owner_help": "Не понял 🙂 Пользуйтесь кнопками внизу.",
    },
    "et": {
        "welcome": "Tere, {first}! 👋\n\nSiin saab broneerida aja salongi <b>{shop}</b>.\nVajuta all „{book}“: vali teenus, meister ja aeg. See võtab umbes 20 sekundit.",
        "demo_intro": "🧪 <b>See on demo</b> salongide ja juuksurite broneerimisbotist.\nBroneeri nagu tavaline klient: näed kohe, mida samal ajal saab omanik, ja mõne sekundi pärast meeldetuletust ning tagasiside küsimist.",
        "btn_book": "✂️ Broneeri", "btn_my": "📋 Minu broneeringud", "btn_info": "📍 Kontakt",
        "btn_owner_view": "👀 Omaniku vaade", "btn_client_view": "👤 Kliendi vaade",
        "btn_add": "➕ Lisa klient", "btn_today": "📅 Täna", "btn_tomorrow": "📅 Homme",
        "btn_week": "🗓 Nädal", "btn_off": "⛔ Vaba päev", "btn_stats": "📊 Statistika",
        "btn_confirm": "✅ Kinnita", "btn_decline": "❌ Keeldu",
        "btn_cancel": "Tühista", "btn_move": "Muuda aega", "btn_review": "⭐ Jäta arvustus",
        "today": "Täna", "tomorrow": "Homme",
        "wd": ["E", "T", "K", "N", "R", "L", "P"],
        "mon": ["jaan", "veebr", "märts", "apr", "mai", "juuni", "juuli", "aug", "sept", "okt", "nov", "dets"],
        "datefmt": "{wd}, {d}. {m}", "min": "min",
        "st_pending": "⏳ Ootab kinnitust", "st_confirmed": "✅ Kinnitatud",
        "st_declined": "❌ Tagasi lükatud", "st_cancelled": "🚫 Tühistatud",
        "received": "Broneering vastu võetud 🎉",
        "tail_pending": "Salong kinnitab peagi. Tuletame meelde päev ja 2 tundi enne.",
        "tail_auto": "Aeg on broneeritud. Tuletame meelde päev ja 2 tundi enne.",
        "anything": "Veel midagi? 👇",
        "slot_gone": "😕 Keegi võttis selle aja just ära. Palun vali teine aeg.",
        "bad": "Broneeringuga läks midagi valesti. Palun proovi uuesti.",
        "no_upcoming": "Eelseisvaid broneeringuid pole. Vajuta „{book}“, et aeg panna.",
        "cancelled": "Tühistatud",
        "too_late": "Visiidini on alla 2 tunni. Tühistamiseks helista: {phone}",
        "not_yours": "See pole sinu broneering", "owner_only": "Ainult omanikule", "already": "Juba töödeldud",
        "confirmed_msg": "Broneering kinnitatud. Ootame sind! ✂️",
        "declined_msg": "Kahjuks see aeg ei sobi. Palun vali teine.",
        "moved": "Vana broneering on tühistatud. Vali uus aeg all oleva nupuga 👇",
        "rem24": "⏰ Meeldetuletus: sul on aeg homme", "rem2": "⏰ Ootame sind 2 tunni pärast",
        "rate_q": "Kuidas visiit salongis {shop} läks? Pane hinne 👇",
        "rate_good": "Aitäh! 🙏 Kas jätaksid Google'isse paar sõna? See aitab meid väga.",
        "rate_bad": "Kahju, et kõik ei meeldinud. Kirjuta, mis läks valesti — seda näeb ainult omanik.",
        "fb_thanks": "Aitäh, omanik sai su sõnumi.",
        "winback": "{first}, pole ammu näinud! Aeg soengut värskendada? ✂️\nBroneeri salongi {shop} all oleva nupuga 👇",
        "info": "<b>{shop}</b>\n📍 {addr}\n📞 {phone}\n🕒 {hours}", "closed": "suletud",
        "fwd_ok": "Edastasime sõnumi salongile. Vastus tuleb siia 👌",
        "sent": "✉️ Saadetud kliendile", "from_shop": "💬 <b>{shop}</b>:",
        "lang_pick": "Vali keel", "lang_set": "Valmis ✅",
        "demo_owner_sees": "👀 <b>Just seda saab samal hetkel salongi omanik.</b> Vajuta „Kinnita“:",
        "demo_rem": "🧪 <i>Demo: sellise meeldetuletuse saab klient 2 tundi enne visiiti (ja veel ühe päev enne):</i>",
        "demo_rate": "🧪 <i>Demo: pärast visiiti küsib bot hinnet. 4–5 tärni → klienti kutsutakse Google'isse arvustust jätma, 1–3 → kaebus läheb ainult omanikule, mitte internetti. Proovi:</i>",
        "demo_winback": "🧪 <i>Demo: kui klient pole {days} päeva jooksul uuesti broneerinud, tuletab bot end ise meelde:</i>",
        "demo_end": "See ongi kogu tsükkel 🙂\n\nTahad sellist botti oma salongile? Sinu teenused, meistrid ja hinnad, seadistus 1–2 päevaga, esimesed 2 nädalat tasuta.\n👉 Kirjuta: {contact}",
        "demo_fb": "🧪 <i>Demo: seda sõnumit näeb ainult omanik:</i>",
        "owner_hello": "Omaniku režiim 👇\n• „{add}“ — lisa telefoni teel või kohapeal tulnud klient\n• „{off}“ — sulge meistri päev\n• Vasta edastatud kliendi sõnumile — vastus läheb talle botti",
        "client_hello": "Kliendi režiim 👇",
        "new_booking": "🔔 Uus broneering", "owner_added": "✅ Broneering lisatud",
        "cust_cancelled": "🚫 Klient tühistas broneeringu",
        "sched_empty": "{day}: broneeringuid veel pole.", "sched_head": "{day}: {n} broneer. · {sum}",
        "week_empty": "Järgmise 7 päeva jooksul broneeringuid pole.",
        "off_pick": "Millise päeva sulgeda? Vajuta kuupäeval.", "off_who": "Kes ei tööta: {day}?",
        "everyone": "Kogu salong",
        "off_done": "⛔ {day}: {who} — vaba päev. Sellele ajale enam ei broneerita.",
        "off_warn": "⚠️ Sel päeval on juba broneeringud, teavita kliente:",
        "off_list": "Suletud päevad (vajuta, et avada):", "off_removed": "Päev on jälle avatud",
        "day_off": "vaba päev",
        "digest": "☀️ Tere hommikust! Tänased broneeringud:",
        "lead_open": "👀 Demo avas: {who}", "lead_book": "📝 Demo-broneering: {who}",
        "fb_from": "💬 Tagasiside {stars}★ (näed ainult sina), saatja {who}:",
        "msg_from": "💬 Sõnum, saatja {who}:",
        "reply_hint": "↩️ Vasta sellele sõnumile — klient saab vastuse botis.",
        "masked": "Klient",
        "stats": "📊 <b>Viimased 30 päeva</b>\nBroneeringuid: {n}\nKäive: {rev}\nTühistamisi: {canc}\nKliente: {clients} (tulid tagasi: {ret})\nKeskmine hinne: {avg}\n\n🌙 Broneeriti väljaspool tööaega: <b>{night}</b> — varem oleksid need olnud vastamata kõned.",
        "cmd_start": "Alusta", "cmd_my": "Minu broneeringud", "cmd_lang": "Keel",
        "cmd_today": "Tänased broneeringud", "cmd_tomorrow": "Homsed broneeringud", "cmd_week": "Nädal",
        "cmd_off": "Sulge päev", "cmd_stats": "Statistika",
        "about": "Broneeri aeg salongis {shop}: vali teenus, meister ja sobiv aeg 20 sekundiga. Kinnitus ja meeldetuletus tulevad siia.",
        "about_short": "Broneeri aeg salongis {shop} 20 sekundiga",
        "owner_help": "Ei saanud aru 🙂 Kasuta all olevaid nuppe.",
    },
    "en": {
        "welcome": "Hi {first}! 👋\n\nThis is online booking for <b>{shop}</b>.\nTap “{book}” below to pick a service, a specialist and a time. It takes about 20 seconds.",
        "demo_intro": "🧪 <b>This is a demo</b> of a booking bot for salons and barbershops.\nBook like a normal client: you'll see what the owner gets at that moment, and a few seconds later the reminder and the review request.",
        "btn_book": "✂️ Book", "btn_my": "📋 My bookings", "btn_info": "📍 Contacts",
        "btn_owner_view": "👀 Owner view", "btn_client_view": "👤 Client view",
        "btn_add": "➕ Add a client", "btn_today": "📅 Today", "btn_tomorrow": "📅 Tomorrow",
        "btn_week": "🗓 Week", "btn_off": "⛔ Day off", "btn_stats": "📊 Stats",
        "btn_confirm": "✅ Confirm", "btn_decline": "❌ Decline",
        "btn_cancel": "Cancel", "btn_move": "Change time", "btn_review": "⭐ Leave a review",
        "today": "Today", "tomorrow": "Tomorrow",
        "wd": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
        "mon": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
        "datefmt": "{wd} {d} {m}", "min": "min",
        "st_pending": "⏳ Waiting for confirmation", "st_confirmed": "✅ Confirmed",
        "st_declined": "❌ Declined", "st_cancelled": "🚫 Cancelled",
        "received": "Booking received 🎉",
        "tail_pending": "We'll confirm shortly and remind you the day before and 2 hours before.",
        "tail_auto": "You're booked. We'll remind you the day before and 2 hours before.",
        "anything": "Anything else? 👇",
        "slot_gone": "😕 Someone just took that time. Please pick another one.",
        "bad": "Something looked off with that booking. Please try again.",
        "no_upcoming": "You have no upcoming bookings. Tap “{book}” to make one.",
        "cancelled": "Cancelled",
        "too_late": "Less than 2 hours left. To cancel, please call {phone}",
        "not_yours": "Not your booking", "owner_only": "Owner only", "already": "Already handled",
        "confirmed_msg": "Your booking is confirmed. See you there! ✂️",
        "declined_msg": "Sorry, we can't take this time. Please choose another one.",
        "moved": "Your old booking is cancelled. Pick a new time with the button below 👇",
        "rem24": "⏰ Reminder: your appointment is tomorrow", "rem2": "⏰ See you in 2 hours",
        "rate_q": "How was your visit to {shop}? Tap a rating 👇",
        "rate_good": "Thank you! 🙏 Would you leave a few words on Google? It really helps us.",
        "rate_bad": "Sorry it wasn't perfect. Tell us what went wrong. Only the owner will see it.",
        "fb_thanks": "Thank you, the owner got your message.",
        "winback": "{first}, it's been a while! Time for a fresh cut? ✂️\nBook at {shop} with the button below 👇",
        "info": "<b>{shop}</b>\n📍 {addr}\n📞 {phone}\n🕒 {hours}", "closed": "closed",
        "fwd_ok": "We passed your message to the salon. The answer will come here 👌",
        "sent": "✉️ Sent to the client", "from_shop": "💬 <b>{shop}</b>:",
        "lang_pick": "Choose a language", "lang_set": "Done ✅",
        "demo_owner_sees": "👀 <b>This is what the salon owner gets at this moment.</b> Tap “Confirm”:",
        "demo_rem": "🧪 <i>Demo: the client gets this reminder 2 hours before the visit (and one the day before):</i>",
        "demo_rate": "🧪 <i>Demo: after the visit the bot asks for a rating. 4–5 stars → the client is invited to review you on Google, 1–3 → the complaint goes only to the owner, not the internet. Try it:</i>",
        "demo_winback": "🧪 <i>Demo: if the client hasn't booked again in {days} days, the bot reminds them:</i>",
        "demo_end": "That's the whole cycle 🙂\n\nWant this for your salon? Your services, staff and prices, set up in 1–2 days, first 2 weeks free.\n👉 Message me: {contact}",
        "demo_fb": "🧪 <i>Demo: only the owner sees this message:</i>",
        "owner_hello": "Owner mode 👇\n• “{add}”: add a phone or walk-in client\n• “{off}”: close a day for someone\n• Reply to a forwarded client message and the answer goes to them in the bot",
        "client_hello": "Client mode 👇",
        "new_booking": "🔔 New booking", "owner_added": "✅ Booking added",
        "cust_cancelled": "🚫 Client cancelled",
        "sched_empty": "{day}: no bookings yet.", "sched_head": "{day}: {n} bookings · {sum}",
        "week_empty": "No bookings in the next 7 days.",
        "off_pick": "Which day do you want to close? Tap a date.", "off_who": "Who is off on {day}?",
        "everyone": "Whole salon",
        "off_done": "⛔ {day}: {who} off. Nobody can book that time now.",
        "off_warn": "⚠️ There are already bookings that day, let these clients know:",
        "off_list": "Closed days (tap to reopen):", "off_removed": "Day reopened",
        "day_off": "day off",
        "digest": "☀️ Good morning! Today's bookings:",
        "lead_open": "👀 Demo opened by {who}", "lead_book": "📝 Demo booking by {who}",
        "fb_from": "💬 {stars}★ feedback (only you see this) from {who}:",
        "msg_from": "💬 Message from {who}:",
        "reply_hint": "↩️ Reply to this message and the client gets your answer in the bot.",
        "masked": "Client",
        "stats": "📊 <b>Last 30 days</b>\nBookings: {n}\nRevenue: {rev}\nCancelled: {canc}\nClients: {clients} (came back: {ret})\nAverage rating: {avg}\n\n🌙 Booked outside working hours: <b>{night}</b>. Those used to be missed calls.",
        "cmd_start": "Start", "cmd_my": "My bookings", "cmd_lang": "Language",
        "cmd_today": "Today's bookings", "cmd_tomorrow": "Tomorrow's bookings", "cmd_week": "Week",
        "cmd_off": "Close a day", "cmd_stats": "Stats",
        "about": "Book {shop} online: pick a service, a specialist and a time in 20 seconds. Confirmation and reminders arrive here.",
        "about_short": "Book {shop} in 20 seconds",
        "owner_help": "Didn't get that 🙂 Please use the buttons below.",
    },
}
LANG_NAMES = {"ru": "🇷🇺 Русский", "et": "🇪🇪 Eesti", "en": "🇬🇧 English"}
BUTTON_KEYS = ["btn_my", "btn_info", "btn_owner_view", "btn_client_view", "btn_today",
               "btn_tomorrow", "btn_week", "btn_off", "btn_stats"]
ACTIONS = {T[l][k]: k for l in T for k in BUTTON_KEYS}


def t(lang, key, **kw):
    s = T.get(lang, T["en"]).get(key, T["en"].get(key, key))
    return s.format(**kw) if kw else s


def L(v, lang):
    if isinstance(v, dict):
        return v.get(lang) or v.get("en") or next(iter(v.values()))
    return v


def money(x) -> str:
    return f"{CFG.get('currency', '€')}{x:g}"


# ---------------------------------------------------------------- database
DB = sqlite3.connect(os.path.join(HERE, os.environ.get("DB", "bookings3.db")), check_same_thread=False)
DB.row_factory = sqlite3.Row
DB.executescript("""
CREATE TABLE IF NOT EXISTS bookings(
    id INTEGER PRIMARY KEY, user_id INTEGER, name TEXT, phone TEXT, note TEXT,
    service TEXT, pro TEXT, day TEXT, time TEXT, minutes INTEGER, price REAL,
    status TEXT DEFAULT 'pending', source TEXT DEFAULT 'client', created TEXT,
    r24 INTEGER DEFAULT 0, r2 INTEGER DEFAULT 0, review INTEGER DEFAULT 0,
    winback INTEGER DEFAULT 0, rating INTEGER);
CREATE UNIQUE INDEX IF NOT EXISTS slot_active ON bookings(pro, day, time)
    WHERE status IN ('pending','confirmed');
CREATE TABLE IF NOT EXISTS blocks(id INTEGER PRIMARY KEY, pro TEXT, day TEXT, by INTEGER, created TEXT);
CREATE TABLE IF NOT EXISTS users(user_id INTEGER PRIMARY KEY, lang TEXT, first TEXT, username TEXT, mode TEXT);
CREATE TABLE IF NOT EXISTS msgs(owner_msg_id INTEGER PRIMARY KEY, user_id INTEGER);
""")
DB.commit()
ACTIVE = "('pending','confirmed')"


def get(bid):
    return DB.execute("SELECT * FROM bookings WHERE id=?", (bid,)).fetchone()


def set_fields(bid, **kw):
    DB.execute(f"UPDATE bookings SET {','.join(k + '=?' for k in kw)} WHERE id=?", (*kw.values(), bid))
    DB.commit()


# ---------------------------------------------------------------- time and availability
def now() -> datetime:
    return datetime.now(TZ)


def today() -> date:
    return now().date()


def to_min(s: str) -> int:
    h, m = map(int, s.split(":"))
    return h * 60 + m


def hhmm(m: int) -> str:
    return f"{m // 60:02d}:{m % 60:02d}"


BREAKS = [(to_min(a), to_min(b)) for a, b in CFG.get("breaks", [])]
ALL_SLOTS = set(range(24 * 60 // STEP))


def hours_for(d: date):
    h = CFG["hours"].get(str((d.weekday() + 1) % 7))  # config keys follow JS getDay(): 0 = Sunday
    return (to_min(h[0]), to_min(h[1])) if h else None


def in_break(m: int) -> bool:
    return any(a <= m < b for a, b in BREAKS)


def starts_at(b) -> datetime:
    return datetime.combine(date.fromisoformat(b["day"]), dtime(*map(int, b["time"].split(":"))), tzinfo=TZ)


def demo_busy(pro, day, idx) -> bool:
    """Demo only: a stable, realistic-looking load (~30% of hours taken)."""
    return hashlib.md5(f"{pro}{day}{idx // 2}".encode()).digest()[0] < 76


def occupied(pro: str, day: str) -> set:
    d = date.fromisoformat(day)
    hrs = hours_for(d)
    if not hrs or DB.execute("SELECT 1 FROM blocks WHERE day=? AND pro IN (?, '*')", (day, pro)).fetchone():
        return set(ALL_SLOTS)
    occ = set()
    for b in DB.execute(f"SELECT time, minutes FROM bookings WHERE pro=? AND day=? AND status IN {ACTIVE}", (pro, day)):
        s = to_min(b["time"]) // STEP
        occ.update(range(s, s + math.ceil(b["minutes"] / STEP)))
    if DEMO:
        occ.update(i for i in range(hrs[0] // STEP, hrs[1] // STEP) if demo_busy(pro, day, i))
    return occ


def fits(pro: str, day: str, time_s: str, minutes: int) -> bool:
    hrs = hours_for(date.fromisoformat(day))
    s = to_min(time_s)
    if not hrs or s % STEP or s < hrs[0] or s + minutes > hrs[1]:
        return False
    occ = occupied(pro, day)
    return all((s + k * STEP) // STEP not in occ and not in_break(s + k * STEP)
               for k in range(math.ceil(minutes / STEP)))


def taken_param() -> str:
    """Occupied slots for the next 15 days as pro~YYYYMMDD~hexbitmask, joined with dots."""
    out = []
    for i in range(15):
        d = today() + timedelta(days=i)
        if not hours_for(d):
            continue
        for p in PROS:
            mask = sum(1 << j for j in occupied(p, d.isoformat()))
            if mask:
                out.append(f"{p}~{d.strftime('%Y%m%d')}~{mask:x}")
    return ".".join(out)


# ---------------------------------------------------------------- users and keyboards
def remember(u) -> bool:
    new = DB.execute("SELECT 1 FROM users WHERE user_id=?", (u.id,)).fetchone() is None
    if new:
        code = (u.language_code or "")[:2]
        DB.execute("INSERT INTO users(user_id, lang, first, username) VALUES(?,?,?,?)",
                   (u.id, code if code in T else CFG.get("default_lang", "ru"), u.first_name, u.username))
    else:
        DB.execute("UPDATE users SET first=?, username=? WHERE user_id=?", (u.first_name, u.username, u.id))
    DB.commit()
    return new


def urow(uid):
    return DB.execute("SELECT * FROM users WHERE user_id=?", (uid,)).fetchone()


def lang_of(uid) -> str:
    r = urow(uid)
    return r["lang"] if r and r["lang"] in T else CFG.get("default_lang", "ru")


def can_manage(uid) -> bool:
    return uid == OWNER or DEMO


def owner_view(uid) -> bool:
    r = urow(uid)
    if r and r["mode"]:
        return r["mode"] == "owner" and can_manage(uid)
    return uid == OWNER and not DEMO


def who(uid=None, name=None, username=None) -> str:
    if uid is not None:
        r = urow(uid)
        if r:
            name, username = r["first"], r["username"]
    return esc(name or "?") + (f" (@{esc(username)})" if username else "")


def webapp_url(lang, owner=False) -> str:
    q = {"lang": lang, "t": taken_param()}
    if owner:
        q["owner"] = "1"
    return f"{WEBAPP_URL}?{urlencode(q)}"


def kb(uid, lang=None):
    lang = lang or lang_of(uid)
    B = KeyboardButton
    if owner_view(uid):
        rows = [[B(t(lang, "btn_add"), web_app=WebAppInfo(webapp_url(lang, owner=True)))],
                [B(t(lang, "btn_today")), B(t(lang, "btn_tomorrow")), B(t(lang, "btn_week"))],
                [B(t(lang, "btn_off")), B(t(lang, "btn_stats"))],
                [B(t(lang, "btn_client_view"))]]
    else:
        rows = [[B(t(lang, "btn_book"), web_app=WebAppInfo(webapp_url(lang)))],
                [B(t(lang, "btn_my")), B(t(lang, "btn_info"))]]
        if can_manage(uid):
            rows.append([B(t(lang, "btn_owner_view"))])
    return ReplyKeyboardMarkup(rows, resize_keyboard=True)


# ---------------------------------------------------------------- formatting
def nice_day(day: str, lang) -> str:
    d = date.fromisoformat(day)
    if d == today():
        return t(lang, "today")
    if d == today() + timedelta(days=1):
        return t(lang, "tomorrow")
    return t(lang, "datefmt", wd=t(lang, "wd")[d.weekday()], d=d.day, m=t(lang, "mon")[d.month - 1])


def client_label(b, viewer, lang) -> str:
    if DEMO and viewer != OWNER and b["user_id"] != viewer:
        return t(lang, "masked")  # demo visitors never see each other's details
    return esc(b["name"]) + (f" · {esc(b['phone'])}" if b["phone"] else "")


def card(b, lang, title=None, viewer=None) -> str:
    s = SERVICES[b["service"]]
    lines = [f"<b>{title}</b>", ""] if title else []
    lines += [f"✂️ <b>{esc(L(s['name'], lang))}</b> · {esc(PROS[b['pro']]['name'])}",
              f"📅 {nice_day(b['day'], lang)}, {b['time']}–{hhmm(to_min(b['time']) + b['minutes'])}",
              f"💶 {money(b['price'])}"]
    if viewer is None:
        lines.append(f"📍 {esc(CFG['address'])}")
    else:
        lines.append(f"👤 {client_label(b, viewer, lang)}")
        if b["note"]:
            lines.append(f"💬 {esc(b['note'])}")
    lines += ["", f"{t(lang, 'st_' + b['status'])} · #{b['id']}"]
    return "\n".join(lines)


def hours_text(lang) -> str:
    wd, groups = t(lang, "wd"), []
    for i, k in enumerate(["1", "2", "3", "4", "5", "6", "0"]):
        h = CFG["hours"].get(k)
        v = f"{h[0]}–{h[1]}" if h else t(lang, "closed")
        if groups and groups[-1][2] == v:
            groups[-1][1] = i
        else:
            groups.append([i, i, v])
    return " · ".join((wd[a] if a == b else f"{wd[a]}–{wd[b]}") + " " + v for a, b, v in groups)


async def send(bot, chat_id, text, **kw):
    try:
        return await bot.send_message(chat_id, text, parse_mode=H, **kw)
    except Exception as e:  # blocked bot, deleted account, etc.
        log.warning("send to %s failed: %s", chat_id, e)


# ---------------------------------------------------------------- client side
async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    new = remember(u)
    lang = lang_of(u.id)
    text = t(lang, "welcome", first=esc(u.first_name or ""), shop=esc(CFG["shop"]), book=t(lang, "btn_book"))
    if DEMO:
        text = t(lang, "demo_intro") + "\n\n" + text
        if new and OWNER and u.id != OWNER:
            await send(ctx.bot, OWNER, t(lang_of(OWNER), "lead_open", who=who(u.id)))
    await update.message.reply_text(text, parse_mode=H, reply_markup=kb(u.id, lang))


async def lang_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    remember(update.effective_user)
    await update.message.reply_text(
        t(lang_of(update.effective_user.id), "lang_pick"),
        reply_markup=Kb([[Btn(n, callback_data=f"lang:{c}") for c, n in LANG_NAMES.items()]]))


async def info(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    lang = lang_of(uid)
    if CFG.get("lat"):
        await ctx.bot.send_venue(update.effective_chat.id, CFG["lat"], CFG["lng"], CFG["shop"], CFG["address"])
    await update.message.reply_text(
        t(lang, "info", shop=esc(CFG["shop"]), addr=esc(CFG["address"]), phone=esc(CFG.get("phone", "")),
          hours=hours_text(lang)), parse_mode=H, reply_markup=kb(uid, lang))


async def my_bookings(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    lang = lang_of(uid)
    rows = [b for b in DB.execute(
        f"SELECT * FROM bookings WHERE user_id=? AND source='client' AND status IN {ACTIVE} AND day>=? ORDER BY day,time",
        (uid, today().isoformat())) if starts_at(b) > now()]
    if not rows:
        await update.message.reply_text(t(lang, "no_upcoming", book=t(lang, "btn_book")), reply_markup=kb(uid, lang))
        return
    for b in rows:
        await update.message.reply_text(card(b, lang), parse_mode=H, reply_markup=client_buttons(b, lang))


def client_buttons(b, lang):
    return Kb([[Btn(t(lang, "btn_move"), callback_data=f"mv:{b['id']}"),
                Btn(t(lang, "btn_cancel"), callback_data=f"cx:{b['id']}")]])


def owner_buttons(b, lang):
    return Kb([[Btn(t(lang, "btn_confirm"), callback_data=f"ok:{b['id']}"),
                Btn(t(lang, "btn_decline"), callback_data=f"no:{b['id']}")]])


async def web_app_data(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    remember(u)
    lang = lang_of(u.id)
    msg = update.effective_message
    try:
        d = json.loads(msg.web_app_data.data)
        by_owner = bool(d.get("owner")) and can_manage(u.id)
        svc = SERVICES[d["service"]]
        assert d["pro"] in PROS
        day = date.fromisoformat(d["date"])
        when = datetime.combine(day, dtime(*map(int, d["time"].split(":"))), tzinfo=TZ)
        assert when > now() - timedelta(minutes=15 if by_owner else 0)
        assert day <= today() + timedelta(days=60)
        name, phone = str(d["name"]).strip()[:60], str(d.get("phone", "")).strip()[:30]
        note = str(d.get("note", "")).strip()[:200]
        assert len(name) > 1 and (phone or by_owner)
    except Exception:
        await msg.reply_text(t(lang, "bad"), reply_markup=kb(u.id, lang))
        return

    candidates = [d["pro"]] + ([p for p in PROS if p != d["pro"]] if d.get("any") else [])
    pro = next((p for p in candidates if fits(p, d["date"], d["time"], svc["min"])), None)
    if not pro:
        await msg.reply_text(t(lang, "slot_gone"), reply_markup=kb(u.id, lang))
        return

    left = when - now()
    quiet = by_owner or DEMO  # no automatic messages for phone clients or demo visitors
    status = "confirmed" if by_owner or CFG.get("auto_confirm") else "pending"
    try:
        cur = DB.execute(
            "INSERT INTO bookings(user_id,name,phone,note,service,pro,day,time,minutes,price,status,source,created,"
            "r24,r2,review,winback) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (u.id, name, phone, note, svc["id"], pro, d["date"], d["time"], svc["min"], svc["price"], status,
             "owner" if by_owner else "client", now().isoformat(timespec="seconds"),
             int(quiet or left < timedelta(hours=30)), int(quiet or left < timedelta(hours=3)),
             int(quiet), int(quiet)))
        DB.commit()
    except sqlite3.IntegrityError:
        await msg.reply_text(t(lang, "slot_gone"), reply_markup=kb(u.id, lang))
        return
    b = get(cur.lastrowid)

    if by_owner:
        await msg.reply_text(card(b, lang, t(lang, "owner_added"), viewer=u.id), parse_mode=H, reply_markup=kb(u.id, lang))
        return

    tail = t(lang, "tail_auto" if status == "confirmed" else "tail_pending")
    await msg.reply_text(card(b, lang, t(lang, "received")) + "\n\n" + tail, parse_mode=H,
                         reply_markup=client_buttons(b, lang))
    await msg.reply_text(t(lang, "anything"), reply_markup=kb(u.id, lang))

    if DEMO:
        await send(ctx.bot, u.id, t(lang, "demo_owner_sees"))
        await send(ctx.bot, u.id, card(b, lang, t(lang, "new_booking"), viewer=u.id), reply_markup=owner_buttons(b, lang))
        if OWNER and u.id != OWNER:
            await send(ctx.bot, OWNER, t(lang_of(OWNER), "lead_book", who=who(u.id)) + f" · {esc(name)} {esc(phone)}")
    elif OWNER:
        ol = lang_of(OWNER)
        await send(ctx.bot, OWNER, card(b, ol, t(ol, "new_booking"), viewer=OWNER),
                   reply_markup=owner_buttons(b, ol) if status == "pending" else None)


# ---------------------------------------------------------------- buttons
async def on_button(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    uid = q.from_user.id
    lang = lang_of(uid)
    parts = q.data.split(":")
    action = parts[0]

    if action == "lang":
        DB.execute("UPDATE users SET lang=? WHERE user_id=?", (parts[1], uid))
        DB.commit()
        await q.answer()
        await q.edit_message_text(t(parts[1], "lang_set"))
        await send(ctx.bot, uid, t(parts[1], "anything"), reply_markup=kb(uid, parts[1]))
        return
    if action in ("off", "offp", "offx"):
        return await day_off_button(q, ctx, parts, uid, lang)

    b = get(int(parts[1]))
    if not b:
        await q.answer("?")
        return

    if action in ("cx", "mv"):
        if uid != b["user_id"]:
            return await q.answer(t(lang, "not_yours"))
        if b["status"] not in ("pending", "confirmed"):
            return await q.answer(t(lang, "already"))
        if starts_at(b) - now() < timedelta(hours=2):
            return await q.answer(t(lang, "too_late", phone=CFG.get("phone", "")), show_alert=True)
        set_fields(b["id"], status="cancelled")
        b = get(b["id"])
        await q.answer(t(lang, "cancelled"))
        await q.edit_message_text(card(b, lang), parse_mode=H)
        if action == "mv":
            await send(ctx.bot, uid, t(lang, "moved"), reply_markup=kb(uid, lang))
        if OWNER and not DEMO:
            ol = lang_of(OWNER)
            await send(ctx.bot, OWNER, card(b, ol, t(ol, "cust_cancelled"), viewer=OWNER))
        return

    if action == "rate":
        if uid != b["user_id"]:
            return await q.answer(t(lang, "not_yours"))
        if b["rating"]:
            return await q.answer(t(lang, "already"))
        n = int(parts[2])
        set_fields(b["id"], rating=n)
        await q.answer("⭐" * n)
        await q.edit_message_text(t(lang, "rate_q", shop=esc(CFG["shop"])) + "\n\n" + "⭐" * n, parse_mode=H)
        if n >= 4:
            url = CFG.get("review_url")
            await send(ctx.bot, uid, t(lang, "rate_good"),
                       reply_markup=Kb([[Btn(t(lang, "btn_review"), url=url)]]) if url else None)
            if DEMO:
                demo_finale(ctx, uid, b["id"])
        else:
            ctx.user_data["feedback_for"] = b["id"]
            await send(ctx.bot, uid, t(lang, "rate_bad"))
        return

    # owner: confirm / decline
    if not (uid == OWNER or (DEMO and uid == b["user_id"])):
        return await q.answer(t(lang, "owner_only"))
    if b["status"] != "pending":
        return await q.answer(t(lang, "already"))
    new = "confirmed" if action == "ok" else "declined"
    set_fields(b["id"], status=new)
    b = get(b["id"])
    await q.answer(t(lang, "st_" + new))
    await q.edit_message_text(card(b, lang, t(lang, "new_booking"), viewer=uid), parse_mode=H)
    cl = lang_of(b["user_id"])
    await send(ctx.bot, b["user_id"],
               card(b, cl) + "\n\n" + t(cl, "confirmed_msg" if new == "confirmed" else "declined_msg"),
               reply_markup=client_buttons(b, cl) if new == "confirmed" else kb(b["user_id"], cl))
    if DEMO and new == "confirmed":
        for delay, step in ((4, "rem"), (11, "rate")):
            ctx.job_queue.run_once(demo_step, delay, data={"uid": b["user_id"], "bid": b["id"], "step": step})


# ---------------------------------------------------------------- demo walkthrough
def demo_finale(ctx, uid, bid):
    for delay, step in ((5, "winback"), (11, "end")):
        ctx.job_queue.run_once(demo_step, delay, data={"uid": uid, "bid": bid, "step": step})


async def demo_step(ctx: ContextTypes.DEFAULT_TYPE):
    d = ctx.job.data
    uid, b = d["uid"], get(d["bid"])
    lang = lang_of(uid)
    if not b:
        return
    if d["step"] == "rem":
        await send(ctx.bot, uid, t(lang, "demo_rem"))
        await send(ctx.bot, uid, card(b, lang, t(lang, "rem2")))
    elif d["step"] == "rate":
        await send(ctx.bot, uid, t(lang, "demo_rate"))
        await send_rate(ctx.bot, b)
    elif d["step"] == "winback":
        await send(ctx.bot, uid, t(lang, "demo_winback", days=WINBACK))
        await send_winback(ctx.bot, b)
    elif d["step"] == "end":
        await send(ctx.bot, uid, t(lang, "demo_end", contact=esc(CONTACT)), reply_markup=kb(uid, lang))


# ---------------------------------------------------------------- automatic messages
async def send_rate(bot, b):
    lang = lang_of(b["user_id"])
    await send(bot, b["user_id"], t(lang, "rate_q", shop=esc(CFG["shop"])),
               reply_markup=Kb([[Btn(f"{n}⭐", callback_data=f"rate:{b['id']}:{n}") for n in range(1, 6)]]))


async def send_winback(bot, b):
    lang = lang_of(b["user_id"])
    r = urow(b["user_id"])
    await send(bot, b["user_id"], t(lang, "winback", first=esc((r and r["first"]) or ""), shop=esc(CFG["shop"])),
               reply_markup=kb(b["user_id"], lang))


async def tick(ctx: ContextTypes.DEFAULT_TYPE):
    n = now()
    since = (today() - timedelta(days=3)).isoformat()
    for b in DB.execute(f"SELECT * FROM bookings WHERE status IN {ACTIVE} AND day>=?", (since,)).fetchall():
        left, lang = starts_at(b) - n, lang_of(b["user_id"])
        if not b["r24"] and timedelta(0) < left <= timedelta(hours=24):
            set_fields(b["id"], r24=1)
            await send(ctx.bot, b["user_id"], card(b, lang, t(lang, "rem24")), reply_markup=client_buttons(b, lang))
        if not b["r2"] and timedelta(0) < left <= timedelta(hours=2):
            set_fields(b["id"], r2=1)
            await send(ctx.bot, b["user_id"], card(b, lang, t(lang, "rem2")))
        if (not b["review"] and b["status"] == "confirmed" and 9 <= n.hour < 21
                and n >= starts_at(b) + timedelta(minutes=b["minutes"] + 60)):
            set_fields(b["id"], review=1)
            await send_rate(ctx.bot, b)

    if 11 <= n.hour < 19:
        cutoff = (today() - timedelta(days=WINBACK)).isoformat()
        for b in DB.execute("SELECT * FROM bookings WHERE status='confirmed' AND winback=0 AND day<=?", (cutoff,)).fetchall():
            set_fields(b["id"], winback=1)
            later = DB.execute(f"SELECT 1 FROM bookings WHERE user_id=? AND id!=? AND day>=? AND status IN {ACTIVE}",
                               (b["user_id"], b["id"], b["day"])).fetchone()
            if not later and (b["rating"] or 5) >= 3:
                await send_winback(ctx.bot, b)

    if DEMO:  # demo visitors' bookings and closed days disappear after 2 hours
        old = (n - timedelta(hours=2)).isoformat(timespec="seconds")
        DB.execute(f"UPDATE bookings SET status='cancelled' WHERE user_id!=? AND status IN {ACTIVE} AND created<?", (OWNER, old))
        DB.execute("DELETE FROM blocks WHERE by!=? AND created<?", (OWNER, old))
        DB.commit()


async def digest(ctx: ContextTypes.DEFAULT_TYPE):
    if not OWNER or DEMO:
        return
    lang = lang_of(OWNER)
    if DB.execute(f"SELECT 1 FROM bookings WHERE day=? AND status IN {ACTIVE}", (today().isoformat(),)).fetchone():
        await send(ctx.bot, OWNER, t(lang, "digest") + "\n\n" + schedule_text(lang, OWNER, 0, 1))


# ---------------------------------------------------------------- owner side
def schedule_text(lang, viewer, offset, days) -> str:
    out = []
    for i in range(offset, offset + days):
        day = (today() + timedelta(days=i)).isoformat()
        rows = DB.execute(f"SELECT * FROM bookings WHERE day=? AND status IN {ACTIVE} ORDER BY time, pro", (day,)).fetchall()
        blocks = DB.execute("SELECT pro FROM blocks WHERE day=?", (day,)).fetchall()
        if days > 1 and not rows and not blocks:
            continue
        if not rows and not blocks:
            out.append(t(lang, "sched_empty", day=nice_day(day, lang)))
            continue
        out.append(t(lang, "sched_head", day=f"<b>{nice_day(day, lang)}</b>", n=len(rows),
                     sum=money(sum(b["price"] for b in rows))))
        for bl in blocks:
            out.append(f"⛔ {t(lang, 'everyone') if bl['pro'] == '*' else esc(PROS[bl['pro']]['name'])}: {t(lang, 'day_off')}")
        for b in rows:
            mark = "✅" if b["status"] == "confirmed" else "⏳"
            out.append(f"{mark} <b>{b['time']}</b> {esc(PROS[b['pro']]['name'])} · "
                       f"{esc(L(SERVICES[b['service']]['name'], lang))} · {client_label(b, viewer, lang)}")
        out.append("")
    return "\n".join(out).strip() or t(lang, "week_empty")


async def show_schedule(update: Update, offset, days):
    uid = update.effective_user.id
    if not can_manage(uid):
        return
    lang = lang_of(uid)
    await update.message.reply_text(schedule_text(lang, uid, offset, days), parse_mode=H, reply_markup=kb(uid, lang))


async def today_cmd(update, ctx): await show_schedule(update, 0, 1)
async def tomorrow_cmd(update, ctx): await show_schedule(update, 1, 1)
async def week_cmd(update, ctx): await show_schedule(update, 0, 7)


def day_off_markup(lang):
    days = [today() + timedelta(days=i) for i in range(21)]
    days = [d for d in days if hours_for(d)][:15]
    rows = [[Btn(nice_day(d.isoformat(), lang), callback_data=f"off:{d.isoformat()}") for d in days[i:i + 3]]
            for i in range(0, len(days), 3)]
    blocks = DB.execute("SELECT * FROM blocks WHERE day>=? ORDER BY day", (today().isoformat(),)).fetchall()
    for bl in blocks:
        who_s = t(lang, "everyone") if bl["pro"] == "*" else PROS[bl["pro"]]["name"]
        rows.append([Btn(f"❌ {nice_day(bl['day'], lang)} · {who_s}", callback_data=f"offx:{bl['id']}")])
    return Kb(rows), bool(blocks)


async def day_off_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if not can_manage(uid):
        return
    lang = lang_of(uid)
    markup, has_blocks = day_off_markup(lang)
    await update.message.reply_text(t(lang, "off_pick") + ("\n\n" + t(lang, "off_list") if has_blocks else ""),
                                    reply_markup=markup)


async def day_off_button(q, ctx, parts, uid, lang):
    if not can_manage(uid):
        return await q.answer(t(lang, "owner_only"))
    if parts[0] == "off":
        day = parts[1]
        rows = [[Btn(p["name"], callback_data=f"offp:{day}:{p['id']}") for p in CFG["pros"]],
                [Btn(t(lang, "everyone"), callback_data=f"offp:{day}:*")]]
        await q.answer()
        await q.edit_message_text(t(lang, "off_who", day=nice_day(day, lang)), reply_markup=Kb(rows))
    elif parts[0] == "offp":
        day, pro = parts[1], parts[2]
        if not DB.execute("SELECT 1 FROM blocks WHERE day=? AND pro=?", (day, pro)).fetchone():
            DB.execute("INSERT INTO blocks(pro, day, by, created) VALUES(?,?,?,?)",
                       (pro, day, uid, now().isoformat(timespec="seconds")))
            DB.commit()
        who_s = t(lang, "everyone") if pro == "*" else esc(PROS[pro]["name"])
        text = t(lang, "off_done", day=nice_day(day, lang), who=who_s)
        q_sql = f"SELECT * FROM bookings WHERE day=? AND status IN {ACTIVE}" + ("" if pro == "*" else " AND pro=?")
        clash = DB.execute(q_sql + " ORDER BY time", (day,) if pro == "*" else (day, pro)).fetchall()
        if clash:
            text += "\n\n" + t(lang, "off_warn") + "\n" + "\n".join(
                f"• {b['time']} {esc(PROS[b['pro']]['name'])} · {client_label(b, uid, lang)}" for b in clash)
        await q.answer("⛔")
        await q.edit_message_text(text, parse_mode=H)
    elif parts[0] == "offx":
        bl = DB.execute("SELECT * FROM blocks WHERE id=?", (int(parts[1]),)).fetchone()
        if bl and (uid == OWNER or bl["by"] == uid):
            DB.execute("DELETE FROM blocks WHERE id=?", (bl["id"],))
            DB.commit()
        await q.answer(t(lang, "off_removed"))
        markup, has_blocks = day_off_markup(lang)
        await q.edit_message_text(t(lang, "off_pick") + ("\n\n" + t(lang, "off_list") if has_blocks else ""),
                                  reply_markup=markup)


async def stats_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if not can_manage(uid):
        return
    lang = lang_of(uid)
    since = (today() - timedelta(days=30)).isoformat()
    rows = DB.execute("SELECT * FROM bookings WHERE day>=? AND day<=?", (since, today().isoformat())).fetchall()
    active = [b for b in rows if b["status"] in ("pending", "confirmed")]
    key = lambda b: f"u{b['user_id']}" if b["source"] == "client" else f"p{b['phone'] or b['name']}"
    clients = {key(b) for b in active}
    counts = {}
    for b in DB.execute(f"SELECT * FROM bookings WHERE status IN {ACTIVE} AND day<=?", (today().isoformat(),)):
        counts[key(b)] = counts.get(key(b), 0) + 1
    night = 0
    for b in active:
        if b["source"] != "client" or not b["created"]:
            continue
        c = datetime.fromisoformat(b["created"]).astimezone(TZ)
        hrs = hours_for(c.date())
        m = c.hour * 60 + c.minute
        if not hrs or not hrs[0] <= m < hrs[1]:
            night += 1
    rated = [b["rating"] for b in rows if b["rating"]]
    await update.message.reply_text(
        t(lang, "stats", n=len(active), rev=money(sum(b["price"] for b in active)),
          canc=sum(b["status"] == "cancelled" for b in rows), clients=len(clients),
          ret=sum(counts.get(c, 0) > 1 for c in clients),
          avg=f"{sum(rated) / len(rated):.1f}⭐" if rated else "—", night=night),
        parse_mode=H, reply_markup=kb(uid, lang))


# ---------------------------------------------------------------- free text
async def on_text(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    remember(u)
    lang = lang_of(u.id)
    msg = update.message
    text = msg.text.strip()

    act = ACTIONS.get(text)
    if act:
        ctx.user_data.pop("feedback_for", None)
        if act in ("btn_owner_view", "btn_client_view"):
            mode = "owner" if act == "btn_owner_view" else "client"
            if mode == "owner" and not can_manage(u.id):
                return
            DB.execute("UPDATE users SET mode=? WHERE user_id=?", (mode, u.id))
            DB.commit()
            hello = (t(lang, "owner_hello", add=t(lang, "btn_add"), off=t(lang, "btn_off")) if mode == "owner"
                     else t(lang, "client_hello"))
            await msg.reply_text(hello, reply_markup=kb(u.id, lang))
            return
        handler = {"btn_my": my_bookings, "btn_info": info, "btn_today": today_cmd, "btn_tomorrow": tomorrow_cmd,
                   "btn_week": week_cmd, "btn_off": day_off_cmd, "btn_stats": stats_cmd}[act]
        return await handler(update, ctx)

    fb = ctx.user_data.pop("feedback_for", None)
    if fb and (b := get(fb)):
        target = u.id if DEMO else OWNER
        if target:
            tl = lang_of(target)
            head = t(tl, "demo_fb") + "\n" if DEMO else ""
            await send(ctx.bot, target, head + t(tl, "fb_from", stars=b["rating"], who=who(u.id)) +
                       f" · {esc(b['phone'])}\n\n{esc(text)}")
        await msg.reply_text(t(lang, "fb_thanks"), reply_markup=kb(u.id, lang))
        if DEMO:
            demo_finale(ctx, u.id, b["id"])
        return

    if u.id == OWNER and msg.reply_to_message:
        r = DB.execute("SELECT user_id FROM msgs WHERE owner_msg_id=?", (msg.reply_to_message.message_id,)).fetchone()
        if r:
            cl = lang_of(r["user_id"])
            await send(ctx.bot, r["user_id"], t(cl, "from_shop", shop=esc(CFG["shop"])) + "\n" + esc(text))
            await msg.reply_text(t(lang, "sent"))
            return

    if u.id != OWNER and OWNER:  # client writes to the salon -> forward to the owner
        ol = lang_of(OWNER)
        sent = await send(ctx.bot, OWNER, t(ol, "msg_from", who=who(u.id)) + f"\n\n{esc(text)}\n\n<i>{t(ol, 'reply_hint')}</i>")
        if sent:
            DB.execute("INSERT OR REPLACE INTO msgs(owner_msg_id, user_id) VALUES(?,?)", (sent.message_id, u.id))
            DB.commit()
        await msg.reply_text(t(lang, "fwd_ok"), reply_markup=kb(u.id, lang))
        return
    await msg.reply_text(t(lang, "owner_help"), reply_markup=kb(u.id, lang))


async def myid(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(f"Your chat id: {update.effective_chat.id}")


# ---------------------------------------------------------------- startup
async def on_startup(app: Application):
    global CONTACT
    if OWNER and not CONTACT:
        try:
            c = await app.bot.get_chat(OWNER)
            CONTACT = f"@{c.username}" if c.username else ""
        except Exception as e:
            log.warning("owner chat lookup failed: %s", e)
    shop = CFG["shop"]
    for lang in [*T, None]:
        l = lang or "en"
        cmds = [BotCommand(c, t(l, "cmd_" + c)) for c in ("start", "my", "lang")]
        try:
            await app.bot.set_my_commands(cmds, language_code=lang)
            await app.bot.set_my_description(t(l, "about", shop=shop), language_code=lang)
            await app.bot.set_my_short_description(t(l, "about_short", shop=shop), language_code=lang)
        except Exception as e:
            log.warning("bot profile update failed: %s", e)
    if OWNER:
        ol = lang_of(OWNER)
        try:
            await app.bot.set_my_commands(
                [BotCommand(c, t(ol, "cmd_" + c)) for c in ("start", "my", "lang", "today", "tomorrow", "week", "off", "stats")],
                scope=BotCommandScopeChat(OWNER))
        except Exception as e:
            log.warning("owner commands failed: %s", e)
    app.job_queue.run_repeating(tick, 60, first=10)
    app.job_queue.run_daily(digest, dtime(9, 0, tzinfo=TZ))
    log.info("started, demo=%s, contact=%s", DEMO, CONTACT)


def main():
    app = Application.builder().token(os.environ["BOT_TOKEN"]).post_init(on_startup).build()
    for name, fn in (("start", start), ("book", start), ("my", my_bookings), ("lang", lang_cmd),
                     ("today", today_cmd), ("tomorrow", tomorrow_cmd), ("week", week_cmd),
                     ("off", day_off_cmd), ("stats", stats_cmd), ("myid", myid), ("contacts", info)):
        app.add_handler(CommandHandler(name, fn))
    app.add_handler(MessageHandler(filters.StatusUpdate.WEB_APP_DATA, web_app_data))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))
    app.add_handler(CallbackQueryHandler(on_button))
    app.run_polling()


if __name__ == "__main__":
    main()
