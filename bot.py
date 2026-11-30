"""
Telegram booking bot with a Mini App, for barbers, salons and other appointment businesses.

Clients
- Book in a Mini App inside Telegram: service, master, date, time (RU / ET / EN)
- Only free times are shown; service length, breaks and opening hours are respected
- Name and phone are remembered after the first booking
- One clear card per booking with Add to calendar, Directions, Move, Cancel
- Reminders the day before and 2 hours before
- After the visit: rating. 4-5 stars -> Google review link, 1-3 -> private feedback to the owner
- Win-back message if they haven't booked again after N days
- Questions about prices, hours or the address are answered at once; other messages go to the owner

Owner
- Every booking with Confirm / Decline (or auto-confirm)
- Add phone and walk-in clients through the same Mini App
- Close a day for one master or the whole salon
- Today / tomorrow / week schedule, 09:00 morning digest, 30-day stats
- Reply to a forwarded client message and the client gets the answer in the bot

Demo mode (DEMO=1): a visitor books as a client, sees what the owner gets,
then the reminder, rating and win-back flow within about 30 seconds.

Env: BOT_TOKEN, OWNER_CHAT_ID, WEBAPP_URL, optional DEMO=1, CONFIG=path, DB=file
    pip install "python-telegram-bot[job-queue]>=21,<22"
"""
import asyncio
import hashlib
import html
import json
import logging
import math
import os
import sqlite3
from datetime import date, datetime, time as dtime, timedelta
from urllib.parse import quote, urlencode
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
        "welcome": "Здравствуйте, {first}! 👋\nЭто онлайн-запись в <b>{shop}</b>.\n\nНажмите «{book}» внизу — это займёт меньше минуты.",
        "demo_welcome": "Здравствуйте, {first}! 👋\nЭто <b>демо</b> онлайн-записи для салонов.\n\nЗапишитесь как обычный клиент — кнопка «{book}» внизу. Сразу увидите, что в этот момент получает владелец.",
        "placeholder": "Напишите вопрос салону…",
        "btn_book": "✂️ Записаться", "btn_my": "📋 Мои записи", "btn_info": "📍 Адрес и часы",
        "btn_owner_view": "👀 Глазами владельца", "btn_client_view": "👤 Глазами клиента",
        "btn_add": "➕ Записать клиента", "btn_today": "📅 Сегодня", "btn_tomorrow": "📅 Завтра",
        "btn_week": "🗓 Неделя", "btn_off": "⛔ Выходной", "btn_stats": "📊 Статистика",
        "btn_confirm": "✅ Подтвердить", "btn_decline": "❌ Отклонить",
        "btn_cancel": "Отменить", "btn_move": "Перенести", "btn_yes_cancel": "Да, отменить", "btn_keep": "Нет, оставить",
        "btn_calendar": "📅 В календарь", "btn_route": "📍 Маршрут", "btn_review": "⭐ Оставить отзыв",
        "today": "сегодня", "tomorrow": "завтра",
        "wd": ["пн", "вт", "ср", "чт", "пт", "сб", "вс"],
        "mon": ["января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября", "ноября", "декабря"],
        "datefmt": "{wd}, {d} {m}", "at": "{day} в {time}", "what": "{svc}, мастер {pro}", "min": "мин",
        "c_pending": "⏳ Заявка отправлена", "c_confirmed": "✅ Вы записаны", "c_declined": "😕 Время не подошло",
        "c_cancelled": "Запись отменена", "c_moved": "Перенесено на другое время", "c_moved_new": "🔁 Запись перенесена",
        "tail_pending": "Салон скоро подтвердит — мы сразу напишем.",
        "tail_confirmed": "Напомним накануне и за 2 часа до визита.",
        "confirmed_push": "✅ <b>Салон подтвердил запись</b>\n{when}, {svc}.\nЖдём вас!",
        "declined_push": "😕 <b>Это время не получилось</b>\nСалон не сможет принять вас {when}. Выберите другое время — кнопка «{book}» внизу 👇",
        "slot_gone": "😕 Это время только что заняли. Выберите другое — кнопка «{book}» внизу.",
        "bad": "Не получилось отправить заявку. Попробуйте ещё раз — кнопка «{book}» внизу.",
        "no_upcoming": "У вас пока нет записей. Нажмите «{book}» внизу 👇",
        "cancel_q": "Отменить запись {when}?",
        "cancelled_toast": "Запись отменена",
        "too_late": "До визита меньше 2 часов. Чтобы отменить, позвоните: {phone}",
        "not_yours": "Это не ваша запись", "owner_only": "Только для владельца", "already": "Уже сделано",
        "move_hint": "Выберите новое время — кнопка «{book}» внизу 👇\nТекущая запись ({when}) отменится сама, когда выберете новую.",
        "rem24": "⏰ <b>Напоминаем: {when}</b>\n{what}\n📍 {addr}\n\nЕсли планы изменились, перенесите или отмените запись 👇",
        "rem2": "⏰ <b>Ждём вас {when}</b>\n{what}\n📍 {addr}",
        "rate_q": "Как прошёл визит в {shop}? Поставьте оценку 👇",
        "rate_good": "Спасибо! 🙏 Оставите пару слов в Google? Нам это очень помогает.",
        "rate_bad": "Жаль, что не всё понравилось. Напишите, что было не так, — это увидит только владелец.",
        "fb_thanks": "Спасибо! Владелец получил ваше сообщение.",
        "winback": "{first}, давно не виделись! Пора освежить стрижку? ✂️\nЗаписаться в {shop} — кнопка «{book}» внизу 👇",
        "info": "<b>{shop}</b>\n📍 {addr}\n📞 {phone}\n🕒 {hours}", "closed": "выходной", "prices": "Цены",
        "faq_tail": "Если вопрос другой — салон ответит здесь.",
        "fwd_ok": "Передали ваш вопрос салону — ответ придёт сюда 👌",
        "sent": "✉️ Отправлено клиенту", "from_shop": "💬 <b>{shop}</b>:",
        "lang_pick": "Выберите язык", "lang_set": "Готово ✅",
        "demo_owner": "👀 <b>Так это видит владелец салона:</b>",
        "demo_owner_tap": "Нажмите «{confirm}» 👇",
        "demo_owner_done": "✅ Подтверждено — клиенту сразу пришло уведомление.",
        "demo_rem": "🧪 <i>За 2 часа до визита клиент получит:</i>",
        "demo_rate": "🧪 <i>После визита бот попросит оценку. Поставьте 5 — или 2, чтобы посмотреть, что будет:</i>",
        "demo_good": "🧪 <i>Так довольные клиенты попадают в ваши отзывы в Google.</i>",
        "demo_bad": "🧪 <i>Это увидел только владелец — в интернет ничего не попало:</i>",
        "demo_end": "🧪 <i>И последнее: если клиент не записался снова за {days} дней, бот сам ему напишет:</i>\n<blockquote>{winback}</blockquote>\n\nВот и весь цикл 🙂\nХотите такой бот для своего салона? Ваши услуги, мастера и цены, настройка за 1–2 дня, 2 недели бесплатно.",
        "demo_contact": "👉 Пишите: {contact}",
        "owner_hello": "<b>Режим владельца</b> 👇\n• «{add}» — записать того, кто позвонил или пришёл сам\n• «{off}» — закрыть день\n• Чтобы ответить клиенту, просто ответьте на его сообщение",
        "client_hello": "Режим клиента 👇",
        "o_new": "🔔 Новая запись", "o_added": "✅ Запись добавлена", "o_cancelled": "🚫 Клиент отменил запись",
        "o_moved": "🔁 Клиент перенёс запись (было: {old})",
        "o_st_confirmed": "✅ Подтверждено", "o_st_declined": "❌ Отклонено", "o_st_cancelled": "🚫 Отменено", "o_st_moved": "🔁 Перенесено",
        "sched_empty": "{day}: записей пока нет.", "sched_head": "{day}: {n} зап., {sum}",
        "week_empty": "На ближайшие 7 дней записей нет.",
        "off_pick": "Какой день закрыть? Нажмите на дату.", "off_who": "Кто не работает {day}?",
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
        "cmd_start": "Записаться", "cmd_my": "Мои записи", "cmd_lang": "Язык",
        "cmd_today": "Записи на сегодня", "cmd_tomorrow": "Записи на завтра", "cmd_week": "Неделя",
        "cmd_off": "Закрыть день", "cmd_stats": "Статистика",
        "about": "Онлайн-запись в {shop}: выберите услугу, мастера и удобное время меньше чем за минуту. Подтверждение и напоминания придут сюда.",
        "about_short": "Онлайн-запись в {shop}",
        "owner_help": "Не понял 🙂 Пользуйтесь кнопками внизу.",
    },
    "et": {
        "welcome": "Tere, {first}! 👋\nSiin saab broneerida aja salongi <b>{shop}</b>.\n\nVajuta all „{book}“ — see võtab alla minuti.",
        "demo_welcome": "Tere, {first}! 👋\nSee on salongide broneerimisboti <b>demo</b>.\n\nBroneeri nagu tavaline klient — nupp „{book}“ all. Näed kohe, mida samal ajal saab omanik.",
        "placeholder": "Kirjuta salongile küsimus…",
        "btn_book": "✂️ Broneeri", "btn_my": "📋 Minu broneeringud", "btn_info": "📍 Aadress ja ajad",
        "btn_owner_view": "👀 Omaniku vaade", "btn_client_view": "👤 Kliendi vaade",
        "btn_add": "➕ Lisa klient", "btn_today": "📅 Täna", "btn_tomorrow": "📅 Homme",
        "btn_week": "🗓 Nädal", "btn_off": "⛔ Vaba päev", "btn_stats": "📊 Statistika",
        "btn_confirm": "✅ Kinnita", "btn_decline": "❌ Keeldu",
        "btn_cancel": "Tühista", "btn_move": "Muuda aega", "btn_yes_cancel": "Jah, tühista", "btn_keep": "Ei, jäta alles",
        "btn_calendar": "📅 Kalendrisse", "btn_route": "📍 Teekond", "btn_review": "⭐ Jäta arvustus",
        "today": "täna", "tomorrow": "homme",
        "wd": ["E", "T", "K", "N", "R", "L", "P"],
        "mon": ["jaanuar", "veebruar", "märts", "aprill", "mai", "juuni", "juuli", "august", "september", "oktoober", "november", "detsember"],
        "datefmt": "{wd}, {d}. {m}", "at": "{day} kell {time}", "what": "{svc}, meister {pro}", "min": "min",
        "c_pending": "⏳ Päring saadetud", "c_confirmed": "✅ Aeg on broneeritud", "c_declined": "😕 See aeg ei sobinud",
        "c_cancelled": "Broneering tühistatud", "c_moved": "Viidud teisele ajale", "c_moved_new": "🔁 Aeg muudetud",
        "tail_pending": "Salong kinnitab peagi — anname kohe teada.",
        "tail_confirmed": "Tuletame meelde päev enne ja 2 tundi enne visiiti.",
        "confirmed_push": "✅ <b>Salong kinnitas broneeringu</b>\n{when}, {svc}.\nOotame sind!",
        "declined_push": "😕 <b>See aeg ei sobinud</b>\nSalong ei saa sind vastu võtta {when}. Vali teine aeg — nupp „{book}“ all 👇",
        "slot_gone": "😕 Keegi võttis selle aja just ära. Vali teine — nupp „{book}“ all.",
        "bad": "Päringut ei õnnestunud saata. Proovi uuesti — nupp „{book}“ all.",
        "no_upcoming": "Sul pole veel broneeringuid. Vajuta all „{book}“ 👇",
        "cancel_q": "Kas tühistada broneering ({when})?",
        "cancelled_toast": "Tühistatud",
        "too_late": "Visiidini on alla 2 tunni. Tühistamiseks helista: {phone}",
        "not_yours": "See pole sinu broneering", "owner_only": "Ainult omanikule", "already": "Juba tehtud",
        "move_hint": "Vali uus aeg — nupp „{book}“ all 👇\nPraegune broneering ({when}) tühistatakse ise, kui uue valid.",
        "rem24": "⏰ <b>Meeldetuletus: {when}</b>\n{what}\n📍 {addr}\n\nKui plaanid muutusid, muuda või tühista broneering 👇",
        "rem2": "⏰ <b>Ootame sind {when}</b>\n{what}\n📍 {addr}",
        "rate_q": "Kuidas visiit salongis {shop} läks? Pane hinne 👇",
        "rate_good": "Aitäh! 🙏 Kas jätaksid Google'isse paar sõna? See aitab meid väga.",
        "rate_bad": "Kahju, et kõik ei meeldinud. Kirjuta, mis läks valesti — seda näeb ainult omanik.",
        "fb_thanks": "Aitäh! Omanik sai su sõnumi.",
        "winback": "{first}, pole ammu näinud! Aeg soengut värskendada? ✂️\nBroneeri salongi {shop} — nupp „{book}“ all 👇",
        "info": "<b>{shop}</b>\n📍 {addr}\n📞 {phone}\n🕒 {hours}", "closed": "suletud", "prices": "Hinnad",
        "faq_tail": "Kui küsimus on muu, vastab salong siin.",
        "fwd_ok": "Edastasime küsimuse salongile — vastus tuleb siia 👌",
        "sent": "✉️ Saadetud kliendile", "from_shop": "💬 <b>{shop}</b>:",
        "lang_pick": "Vali keel", "lang_set": "Valmis ✅",
        "demo_owner": "👀 <b>Nii näeb seda salongi omanik:</b>",
        "demo_owner_tap": "Vajuta „{confirm}“ 👇",
        "demo_owner_done": "✅ Kinnitatud — klient sai kohe teate.",
        "demo_rem": "🧪 <i>2 tundi enne visiiti saab klient:</i>",
        "demo_rate": "🧪 <i>Pärast visiiti küsib bot hinnet. Pane 5 — või 2, et näha, mis juhtub:</i>",
        "demo_good": "🧪 <i>Nii jõuavad rahulolevad kliendid sinu Google'i arvustustesse.</i>",
        "demo_bad": "🧪 <i>Seda nägi ainult omanik — internetti ei jõudnud midagi:</i>",
        "demo_end": "🧪 <i>Ja viimane: kui klient pole {days} päeva jooksul uuesti broneerinud, kirjutab bot talle ise:</i>\n<blockquote>{winback}</blockquote>\n\nSee ongi kogu tsükkel 🙂\nTahad sellist botti oma salongile? Sinu teenused, meistrid ja hinnad, seadistus 1–2 päevaga, 2 nädalat tasuta.",
        "demo_contact": "👉 Kirjuta: {contact}",
        "owner_hello": "<b>Omaniku režiim</b> 👇\n• „{add}“ — lisa klient, kes helistas või tuli ise\n• „{off}“ — sulge päev\n• Kliendile vastamiseks vasta lihtsalt tema sõnumile",
        "client_hello": "Kliendi režiim 👇",
        "o_new": "🔔 Uus broneering", "o_added": "✅ Broneering lisatud", "o_cancelled": "🚫 Klient tühistas broneeringu",
        "o_moved": "🔁 Klient muutis aega (oli: {old})",
        "o_st_confirmed": "✅ Kinnitatud", "o_st_declined": "❌ Tagasi lükatud", "o_st_cancelled": "🚫 Tühistatud", "o_st_moved": "🔁 Aeg muudetud",
        "sched_empty": "{day}: broneeringuid veel pole.", "sched_head": "{day}: {n} broneer., {sum}",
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
        "cmd_start": "Broneeri", "cmd_my": "Minu broneeringud", "cmd_lang": "Keel",
        "cmd_today": "Tänased broneeringud", "cmd_tomorrow": "Homsed broneeringud", "cmd_week": "Nädal",
        "cmd_off": "Sulge päev", "cmd_stats": "Statistika",
        "about": "Broneeri aeg salongis {shop}: vali teenus, meister ja sobiv aeg alla minutiga. Kinnitus ja meeldetuletused tulevad siia.",
        "about_short": "Broneeri aeg salongis {shop}",
        "owner_help": "Ei saanud aru 🙂 Kasuta all olevaid nuppe.",
    },
    "en": {
        "welcome": "Hi {first}! 👋\nThis is online booking for <b>{shop}</b>.\n\nTap “{book}” below. It takes less than a minute.",
        "demo_welcome": "Hi {first}! 👋\nThis is a <b>demo</b> of online booking for salons.\n\nBook like a normal client with the “{book}” button below. You'll see what the owner gets at the same moment.",
        "placeholder": "Ask the salon anything…",
        "btn_book": "✂️ Book", "btn_my": "📋 My bookings", "btn_info": "📍 Address and hours",
        "btn_owner_view": "👀 Owner view", "btn_client_view": "👤 Client view",
        "btn_add": "➕ Add a client", "btn_today": "📅 Today", "btn_tomorrow": "📅 Tomorrow",
        "btn_week": "🗓 Week", "btn_off": "⛔ Day off", "btn_stats": "📊 Stats",
        "btn_confirm": "✅ Confirm", "btn_decline": "❌ Decline",
        "btn_cancel": "Cancel", "btn_move": "Change time", "btn_yes_cancel": "Yes, cancel", "btn_keep": "No, keep it",
        "btn_calendar": "📅 Add to calendar", "btn_route": "📍 Directions", "btn_review": "⭐ Leave a review",
        "today": "today", "tomorrow": "tomorrow",
        "wd": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
        "mon": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"],
        "datefmt": "{wd} {d} {m}", "at": "{day} at {time}", "what": "{svc} with {pro}", "min": "min",
        "c_pending": "⏳ Request sent", "c_confirmed": "✅ You're booked", "c_declined": "😕 That time didn't work",
        "c_cancelled": "Booking cancelled", "c_moved": "Moved to another time", "c_moved_new": "🔁 Booking moved",
        "tail_pending": "The salon will confirm shortly and we'll message you right away.",
        "tail_confirmed": "We'll remind you the day before and 2 hours before.",
        "confirmed_push": "✅ <b>The salon confirmed your booking</b>\n{when}, {svc}.\nSee you there!",
        "declined_push": "😕 <b>That time didn't work</b>\nThe salon can't take you {when}. Pick another time with the “{book}” button below 👇",
        "slot_gone": "😕 Someone just took that time. Pick another one with the “{book}” button below.",
        "bad": "The request didn't go through. Try again with the “{book}” button below.",
        "no_upcoming": "You have no bookings yet. Tap “{book}” below 👇",
        "cancel_q": "Cancel your booking {when}?",
        "cancelled_toast": "Booking cancelled",
        "too_late": "Less than 2 hours left. To cancel, please call {phone}",
        "not_yours": "Not your booking", "owner_only": "Owner only", "already": "Already done",
        "move_hint": "Pick a new time with the “{book}” button below 👇\nYour current booking ({when}) is cancelled automatically once you choose.",
        "rem24": "⏰ <b>Reminder: {when}</b>\n{what}\n📍 {addr}\n\nIf your plans changed, move or cancel it here 👇",
        "rem2": "⏰ <b>See you {when}</b>\n{what}\n📍 {addr}",
        "rate_q": "How was your visit to {shop}? Tap a rating 👇",
        "rate_good": "Thank you! 🙏 Would you leave a few words on Google? It really helps us.",
        "rate_bad": "Sorry it wasn't perfect. Tell us what went wrong. Only the owner will see it.",
        "fb_thanks": "Thank you! The owner got your message.",
        "winback": "{first}, it's been a while! Time for a fresh cut? ✂️\nBook at {shop} with the “{book}” button below 👇",
        "info": "<b>{shop}</b>\n📍 {addr}\n📞 {phone}\n🕒 {hours}", "closed": "closed", "prices": "Prices",
        "faq_tail": "If your question is about something else, the salon will answer here.",
        "fwd_ok": "We passed your question to the salon. The answer will come here 👌",
        "sent": "✉️ Sent to the client", "from_shop": "💬 <b>{shop}</b>:",
        "lang_pick": "Choose a language", "lang_set": "Done ✅",
        "demo_owner": "👀 <b>This is what the salon owner sees:</b>",
        "demo_owner_tap": "Tap “{confirm}” 👇",
        "demo_owner_done": "✅ Confirmed. The client got a message right away.",
        "demo_rem": "🧪 <i>2 hours before the visit the client gets:</i>",
        "demo_rate": "🧪 <i>After the visit the bot asks for a rating. Tap 5, or 2 to see what happens:</i>",
        "demo_good": "🧪 <i>This is how happy clients end up in your Google reviews.</i>",
        "demo_bad": "🧪 <i>Only the owner saw this. Nothing went public:</i>",
        "demo_end": "🧪 <i>One more thing: if a client hasn't booked again in {days} days, the bot writes to them:</i>\n<blockquote>{winback}</blockquote>\n\nThat's the whole cycle 🙂\nWant this for your salon? Your services, staff and prices, set up in 1–2 days, 2 weeks free.",
        "demo_contact": "👉 Message me: {contact}",
        "owner_hello": "<b>Owner mode</b> 👇\n• “{add}”: add someone who called or walked in\n• “{off}”: close a day\n• To answer a client, just reply to their message",
        "client_hello": "Client mode 👇",
        "o_new": "🔔 New booking", "o_added": "✅ Booking added", "o_cancelled": "🚫 Client cancelled",
        "o_moved": "🔁 Client moved their booking (was: {old})",
        "o_st_confirmed": "✅ Confirmed", "o_st_declined": "❌ Declined", "o_st_cancelled": "🚫 Cancelled", "o_st_moved": "🔁 Moved",
        "sched_empty": "{day}: no bookings yet.", "sched_head": "{day}: {n} bookings, {sum}",
        "week_empty": "No bookings in the next 7 days.",
        "off_pick": "Which day do you want to close? Tap a date.", "off_who": "Who is off {day}?",
        "everyone": "Whole salon",
        "off_done": "⛔ {day}: {who} off. Nobody can book that time now.",
        "off_warn": "⚠️ There are already bookings that day. Let these clients know:",
        "off_list": "Closed days (tap to reopen):", "off_removed": "Day reopened",
        "day_off": "day off",
        "digest": "☀️ Good morning! Today's bookings:",
        "lead_open": "👀 Demo opened by {who}", "lead_book": "📝 Demo booking by {who}",
        "fb_from": "💬 {stars}★ feedback (only you see this) from {who}:",
        "msg_from": "💬 Message from {who}:",
        "reply_hint": "↩️ Reply to this message and the client gets your answer in the bot.",
        "masked": "Client",
        "stats": "📊 <b>Last 30 days</b>\nBookings: {n}\nRevenue: {rev}\nCancelled: {canc}\nClients: {clients} (came back: {ret})\nAverage rating: {avg}\n\n🌙 Booked outside working hours: <b>{night}</b>. Those used to be missed calls.",
        "cmd_start": "Book", "cmd_my": "My bookings", "cmd_lang": "Language",
        "cmd_today": "Today's bookings", "cmd_tomorrow": "Tomorrow's bookings", "cmd_week": "Week",
        "cmd_off": "Close a day", "cmd_stats": "Stats",
        "about": "Book {shop} online: pick a service, a specialist and a time in under a minute. Confirmation and reminders arrive here.",
        "about_short": "Book {shop} online",
        "owner_help": "Didn't get that 🙂 Please use the buttons below.",
    },
}
LANG_NAMES = {"ru": "🇷🇺 Русский", "et": "🇪🇪 Eesti", "en": "🇬🇧 English"}
BUTTON_KEYS = ["btn_my", "btn_info", "btn_owner_view", "btn_client_view", "btn_today",
               "btn_tomorrow", "btn_week", "btn_off", "btn_stats"]
ACTIONS = {T[l][k]: k for l in T for k in BUTTON_KEYS}
ACTIONS.update({"📍 Location": "btn_info", "📍 Contacts": "btn_info", "📍 Контакты": "btn_info", "📍 Kontakt": "btn_info"})

# words that make a client message a question we can answer straight away
FAQ_WORDS = {
    "prices": ("цен", "стоит", "стоимост", "прайс", "сколько", "hind", "hinna", "maksab", "kui palju", "price",
               "cost", "how much"),
    "hours": ("работает", "работаете", "часы работы", "открыт", "график", "до скольки", "во сколько", "выходн",
              "lahti", "avatud", "tööaeg", "kinni", "mis kell", "open", "hours", "closing"),
    "address": ("адрес", "где ", "где?", "добрат", "находит", "aadress", "kus ", "kus?", "asukoht", "asute",
                "address", "where", "location"),
}


def t(lang, key, **kw):
    s = (CFG.get("bot_texts", {}).get(lang, {}).get(key) or T.get(lang, T["en"]).get(key)
         or T["en"].get(key, key))
    return s.format(**kw) if kw else s


def L(v, lang):
    if isinstance(v, dict):
        return v.get(lang) or v.get("en") or next(iter(v.values()))
    return v


def cap(s: str) -> str:
    return s[:1].upper() + s[1:]


def money(x) -> str:
    return f"{CFG.get('currency', '€')}{x:g}"


def sname(sid, lang) -> str:
    s = SERVICES.get(sid)
    return L(s["name"], lang) if s else sid


def pname(pid) -> str:
    return PROS[pid]["name"] if pid in PROS else pid


# ---------------------------------------------------------------- database
DB = sqlite3.connect(os.path.join(HERE, os.environ.get("DB", "bookings3.db")), check_same_thread=False)
DB.row_factory = sqlite3.Row
DB.executescript("""
CREATE TABLE IF NOT EXISTS bookings(
    id INTEGER PRIMARY KEY, user_id INTEGER, name TEXT, phone TEXT, note TEXT,
    service TEXT, pro TEXT, day TEXT, time TEXT, minutes INTEGER, price REAL,
    status TEXT DEFAULT 'pending', source TEXT DEFAULT 'client', created TEXT,
    r24 INTEGER DEFAULT 0, r2 INTEGER DEFAULT 0, review INTEGER DEFAULT 0,
    winback INTEGER DEFAULT 0, rating INTEGER, cmsg INTEGER, omsg INTEGER, moved_from INTEGER);
CREATE UNIQUE INDEX IF NOT EXISTS slot_active ON bookings(pro, day, time)
    WHERE status IN ('pending','confirmed');
CREATE TABLE IF NOT EXISTS blocks(id INTEGER PRIMARY KEY, pro TEXT, day TEXT, by INTEGER, created TEXT);
CREATE TABLE IF NOT EXISTS users(user_id INTEGER PRIMARY KEY, lang TEXT, first TEXT, username TEXT, mode TEXT,
    name TEXT, phone TEXT);
CREATE TABLE IF NOT EXISTS msgs(owner_msg_id INTEGER PRIMARY KEY, user_id INTEGER);
""")
for _table, _col, _type in (("users", "name", "TEXT"), ("users", "phone", "TEXT"), ("bookings", "cmsg", "INTEGER"),
                           ("bookings", "omsg", "INTEGER"), ("bookings", "moved_from", "INTEGER")):
    if _col not in {r[1] for r in DB.execute(f"PRAGMA table_info({_table})")}:
        DB.execute(f"ALTER TABLE {_table} ADD COLUMN {_col} {_type}")
DB.commit()
ACTIVE = "('pending','confirmed')"


def get(bid):
    return DB.execute("SELECT * FROM bookings WHERE id=?", (bid,)).fetchone()


def set_fields(bid, **kw):
    DB.execute(f"UPDATE bookings SET {','.join(k + '=?' for k in kw)} WHERE id=?", (*kw.values(), bid))
    DB.commit()


def is_active(b) -> bool:
    return b["status"] in ("pending", "confirmed")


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


def occupied(pro: str, day: str, exclude=None) -> set:
    d = date.fromisoformat(day)
    hrs = hours_for(d)
    if not hrs or DB.execute("SELECT 1 FROM blocks WHERE day=? AND pro IN (?, '*')", (day, pro)).fetchone():
        return set(ALL_SLOTS)
    occ = set()
    for b in DB.execute(f"SELECT id, time, minutes FROM bookings WHERE pro=? AND day=? AND status IN {ACTIVE}",
                        (pro, day)):
        if b["id"] == exclude:
            continue
        s = to_min(b["time"]) // STEP
        occ.update(range(s, s + math.ceil(b["minutes"] / STEP)))
    if DEMO:
        occ.update(i for i in range(hrs[0] // STEP, hrs[1] // STEP) if demo_busy(pro, day, i))
    return occ


def fits(pro: str, day: str, time_s: str, minutes: int, exclude=None) -> bool:
    hrs = hours_for(date.fromisoformat(day))
    s = to_min(time_s)
    if not hrs or s % STEP or s < hrs[0] or s + minutes > hrs[1]:
        return False
    occ = occupied(pro, day, exclude)
    return all((s + k * STEP) // STEP not in occ and not in_break(s + k * STEP)
               for k in range(math.ceil(minutes / STEP)))


def taken_param(exclude=None) -> str:
    """Occupied slots for the next 15 days as pro~YYYYMMDD~hexbitmask, joined with dots."""
    out = []
    for i in range(15):
        d = today() + timedelta(days=i)
        if not hours_for(d):
            continue
        for p in PROS:
            mask = sum(1 << j for j in occupied(p, d.isoformat(), exclude))
            if mask:
                out.append(f"{p}~{d.strftime('%Y%m%d')}~{mask:x}")
    return ".".join(out)


# ---------------------------------------------------------------- users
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


# ---------------------------------------------------------------- links and keyboards
def webapp_url(lang, uid=None, owner=False, move=None) -> str:
    q = {"lang": lang, "t": taken_param(exclude=move["id"] if move else None)}
    if owner:
        q["owner"] = "1"
    elif uid:
        r = urow(uid)
        if r and (r["name"] or r["first"]):
            q["nm"] = r["name"] or r["first"]
        if r and r["phone"]:
            q["ph"] = r["phone"]
    if move:
        q.update(move=move["id"], svc=move["service"], pro=move["pro"])
    return f"{WEBAPP_URL}?{urlencode(q)}"


def route_url() -> str:
    return CFG.get("maps_url") or "https://www.google.com/maps/search/?api=1&query=" + quote(CFG["address"])


def gcal_url(b, lang) -> str:
    st = starts_at(b)
    en = st + timedelta(minutes=b["minutes"])
    return "https://calendar.google.com/calendar/render?" + urlencode({
        "action": "TEMPLATE", "text": f"{sname(b['service'], lang)}, {CFG['shop']}",
        "dates": f"{st:%Y%m%dT%H%M%S}/{en:%Y%m%dT%H%M%S}", "ctz": CFG.get("timezone", "Europe/Tallinn"),
        "location": CFG["address"], "details": f"{pname(b['pro'])}, {CFG.get('phone', '')}"})


def kb(uid, lang=None, move=None):
    lang = lang or lang_of(uid)
    B = KeyboardButton
    if owner_view(uid):
        rows = [[B(t(lang, "btn_add"), web_app=WebAppInfo(webapp_url(lang, owner=True)))],
                [B(t(lang, "btn_today")), B(t(lang, "btn_tomorrow")), B(t(lang, "btn_week"))],
                [B(t(lang, "btn_off")), B(t(lang, "btn_stats"))],
                [B(t(lang, "btn_client_view"))]]
        return ReplyKeyboardMarkup(rows, resize_keyboard=True, is_persistent=True)
    rows = [[B(t(lang, "btn_book"), web_app=WebAppInfo(webapp_url(lang, uid, move=move)))],
            [B(t(lang, "btn_my")), B(t(lang, "btn_info"))]]
    if can_manage(uid):
        rows.append([B(t(lang, "btn_owner_view"))])
    return ReplyKeyboardMarkup(rows, resize_keyboard=True, is_persistent=True,
                               input_field_placeholder=t(lang, "placeholder"))


def client_buttons(b, lang):
    if not is_active(b):
        return None
    return Kb([[Btn(t(lang, "btn_calendar"), url=gcal_url(b, lang)), Btn(t(lang, "btn_route"), url=route_url())],
               [Btn(t(lang, "btn_move"), callback_data=f"mv:{b['id']}"),
                Btn(t(lang, "btn_cancel"), callback_data=f"cx:{b['id']}")]])


def owner_buttons(b, lang):
    return Kb([[Btn(t(lang, "btn_confirm"), callback_data=f"ok:{b['id']}"),
                Btn(t(lang, "btn_decline"), callback_data=f"no:{b['id']}")]])


def stars(b):
    return Kb([[Btn(f"{n}⭐", callback_data=f"rate:{b['id']}:{n}") for n in range(1, 6)]])


# ---------------------------------------------------------------- formatting
def nice_day(day: str, lang) -> str:
    d = date.fromisoformat(day)
    if d == today():
        return t(lang, "today")
    if d == today() + timedelta(days=1):
        return t(lang, "tomorrow")
    return t(lang, "datefmt", wd=t(lang, "wd")[d.weekday()], d=d.day, m=t(lang, "mon")[d.month - 1])


def when_text(b, lang) -> str:
    return t(lang, "at", day=nice_day(b["day"], lang), time=b["time"])


def what_text(b, lang) -> str:
    return t(lang, "what", svc=f"<b>{esc(sname(b['service'], lang))}</b>", pro=esc(pname(b["pro"])))


def client_card(b, lang, title=None, tail=None) -> str:
    lines = [f"<b>{title or t(lang, 'c_' + b['status'])}</b>", "",
             "✂️ " + what_text(b, lang),
             (f"📅 {cap(when_text(b, lang))}, {b['minutes']} {t(lang, 'min')}" if is_active(b)
              else f"📅 <s>{cap(when_text(b, lang))}, {b['minutes']} {t(lang, 'min')}</s>"),
             f"📍 {esc(CFG['address'])}",
             f"💶 {money(b['price'])}"]
    if tail:
        lines += ["", tail]
    return "\n".join(lines)


def client_label(b, viewer, lang) -> str:
    if DEMO and viewer != OWNER and b["user_id"] != viewer:
        return t(lang, "masked")  # demo visitors never see each other's details
    return esc(b["name"]) + (f", {esc(b['phone'])}" if b["phone"] else "")


def owner_card(b, lang, viewer, title=None, status=True) -> str:
    lines = [f"<b>{title}</b>", ""] if title else []
    lines += ["✂️ " + what_text(b, lang),
              f"📅 {cap(nice_day(b['day'], lang))}, {b['time']}–{hhmm(to_min(b['time']) + b['minutes'])}",
              f"👤 {client_label(b, viewer, lang)}"]
    if b["note"]:
        lines.append(f"💬 {esc(b['note'])}")
    lines.append(f"💶 {money(b['price'])}")
    if status and b["status"] != "pending":
        lines += ["", t(lang, "o_st_" + b["status"])]
    return "\n".join(lines)


def owner_title(b, lang) -> str:
    old = get(b["moved_from"]) if b["moved_from"] else None
    return t(lang, "o_moved", old=when_text(old, lang)) if old else t(lang, "o_new")


def demo_owner_text(b, lang, viewer) -> str:
    foot = {"pending": t(lang, "demo_owner_tap", confirm=t(lang, "btn_confirm")),
            "confirmed": t(lang, "demo_owner_done")}.get(b["status"], t(lang, "o_st_" + b["status"]))
    return (t(lang, "demo_owner") + "\n<blockquote>" + owner_card(b, lang, viewer, owner_title(b, lang), status=False)
            + "</blockquote>\n" + foot)


def hours_text(lang) -> str:
    wd, groups = t(lang, "wd"), []
    for i, k in enumerate(["1", "2", "3", "4", "5", "6", "0"]):
        h = CFG["hours"].get(k)
        v = f"{h[0]}–{h[1]}" if h else t(lang, "closed")
        if groups and groups[-1][2] == v:
            groups[-1][1] = i
        else:
            groups.append([i, i, v])
    return ", ".join((wd[a] if a == b else f"{wd[a]}–{wd[b]}") + " " + v for a, b, v in groups)


def prices_text(lang) -> str:
    return "\n".join([f"<b>{t(lang, 'prices')}</b>"] + [
        f"{esc(L(s['name'], lang))}: {money(s['price'])}, {s['min']} {t(lang, 'min')}" for s in CFG["services"]])


def winback_text(uid, lang) -> str:
    r = urow(uid)
    return t(lang, "winback", first=esc((r and r["first"]) or ""), shop=esc(CFG["shop"]), book=t(lang, "btn_book"))


async def send(bot, chat_id, text, **kw):
    try:
        return await bot.send_message(chat_id, text, parse_mode=H, **kw)
    except Exception as e:  # blocked bot, deleted account, etc.
        log.warning("send to %s failed: %s", chat_id, e)


async def edit_client_card(bot, b, lang, title=None, tail=None):
    if not b["cmsg"]:
        return
    try:
        await bot.edit_message_text(client_card(b, lang, title, tail), chat_id=b["user_id"], message_id=b["cmsg"],
                                    parse_mode=H, reply_markup=client_buttons(b, lang))
    except Exception as e:
        log.info("card edit skipped: %s", e)


async def refresh_owner_card(bot, b):
    """Re-render the owner's card for this booking (in demo it lives in the visitor's chat)."""
    if not b["omsg"]:
        return
    chat = b["user_id"] if DEMO else OWNER
    lang = lang_of(chat)
    text = demo_owner_text(b, lang, chat) if DEMO else owner_card(b, lang, OWNER, owner_title(b, lang))
    try:
        await bot.edit_message_text(text, chat_id=chat, message_id=b["omsg"], parse_mode=H)
    except Exception as e:
        log.info("owner card edit skipped: %s", e)


def hello_text(uid, lang, first) -> str:
    if owner_view(uid):
        return t(lang, "owner_hello", add=t(lang, "btn_add"), off=t(lang, "btn_off"))
    return t(lang, "demo_welcome" if DEMO else "welcome", first=esc(first or ""), shop=esc(CFG["shop"]),
             book=t(lang, "btn_book"))


# ---------------------------------------------------------------- client side
async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    new = remember(u)
    lang = lang_of(u.id)
    await update.message.reply_text(hello_text(u.id, lang, u.first_name), parse_mode=H, reply_markup=kb(u.id, lang))
    if DEMO and new and OWNER and u.id != OWNER:
        await send(ctx.bot, OWNER, t(lang_of(OWNER), "lead_open", who=who(u.id)))


async def lang_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    remember(update.effective_user)
    await update.message.reply_text(
        t(lang_of(update.effective_user.id), "lang_pick"),
        reply_markup=Kb([[Btn(n, callback_data=f"lang:{c}") for c, n in LANG_NAMES.items()]]))


async def info(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    lang = lang_of(update.effective_user.id)
    await update.message.reply_text(
        t(lang, "info", shop=esc(CFG["shop"]), addr=esc(CFG["address"]), phone=esc(CFG.get("phone", "")),
          hours=hours_text(lang)) + "\n\n" + prices_text(lang),
        parse_mode=H, reply_markup=Kb([[Btn(t(lang, "btn_route"), url=route_url())]]))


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
        await update.message.reply_text(client_card(b, lang), parse_mode=H, reply_markup=client_buttons(b, lang))


async def on_contact(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """A client shared their number from the Mini App: keep it for this and future bookings."""
    u, c = update.effective_user, update.message.contact
    remember(u)
    if c and c.user_id == u.id and c.phone_number:
        p = c.phone_number.strip()
        DB.execute("UPDATE users SET phone=? WHERE user_id=?", (p if p.startswith("+") else "+" + p, u.id))
        DB.commit()


async def web_app_data(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    remember(u)
    lang = lang_of(u.id)
    msg = update.effective_message
    book = t(lang, "btn_book")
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
        if not phone and not by_owner:
            r = urow(u.id)
            phone = (r and r["phone"]) or ""
        assert len(name) > 1 and (phone or by_owner)
    except Exception:
        await msg.reply_text(t(lang, "bad", book=book), reply_markup=kb(u.id, lang))
        return

    old = None
    if d.get("move") and not by_owner:
        try:
            o = get(int(d["move"]))
        except (TypeError, ValueError):
            o = None
        if (o and o["user_id"] == u.id and o["source"] == "client" and is_active(o)
                and starts_at(o) - now() >= timedelta(hours=2)):
            old = o
    exclude = old["id"] if old else None
    candidates = [d["pro"]] + ([p for p in PROS if p != d["pro"]] if d.get("any") else [])
    pro = next((p for p in candidates if fits(p, d["date"], d["time"], svc["min"], exclude)), None)
    if not pro:
        await msg.reply_text(t(lang, "slot_gone", book=book), reply_markup=kb(u.id, lang))
        return

    left = when - now()
    quiet = by_owner or DEMO  # no automatic messages for phone clients or demo visitors
    status = "confirmed" if by_owner or CFG.get("auto_confirm") else "pending"
    try:
        if old:
            DB.execute("UPDATE bookings SET status='moved' WHERE id=?", (old["id"],))
        cur = DB.execute(
            "INSERT INTO bookings(user_id,name,phone,note,service,pro,day,time,minutes,price,status,source,created,"
            "r24,r2,review,winback,moved_from) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (u.id, name, phone, note, svc["id"], pro, d["date"], d["time"], svc["min"], svc["price"], status,
             "owner" if by_owner else "client", now().isoformat(timespec="seconds"),
             int(quiet or left < timedelta(hours=30)), int(quiet or left < timedelta(hours=3)),
             int(quiet), int(quiet), exclude))
        DB.commit()
    except sqlite3.IntegrityError:
        DB.rollback()
        await msg.reply_text(t(lang, "slot_gone", book=book), reply_markup=kb(u.id, lang))
        return
    b = get(cur.lastrowid)

    if by_owner:
        await msg.reply_text(owner_card(b, lang, u.id, t(lang, "o_added")), parse_mode=H, reply_markup=kb(u.id, lang))
        return

    DB.execute("UPDATE users SET name=?, phone=? WHERE user_id=?", (name, phone, u.id))
    DB.commit()
    if old:
        old = get(old["id"])
        await edit_client_card(ctx.bot, old, lang)
        await refresh_owner_card(ctx.bot, old)
    tail = t(lang, "tail_confirmed" if status == "confirmed" else "tail_pending")
    m = await msg.reply_text(client_card(b, lang, t(lang, "c_moved_new") if old else None, tail), parse_mode=H,
                             reply_markup=client_buttons(b, lang))
    set_fields(b["id"], cmsg=m.message_id)

    om = None
    if DEMO:
        om = await send(ctx.bot, u.id, demo_owner_text(b, lang, u.id),
                        reply_markup=owner_buttons(b, lang) if status == "pending" else None)
        if OWNER and u.id != OWNER:
            await send(ctx.bot, OWNER, t(lang_of(OWNER), "lead_book", who=who(u.id)) + f": {esc(name)}, {esc(phone)}")
    elif OWNER:
        ol = lang_of(OWNER)
        om = await send(ctx.bot, OWNER, owner_card(b, ol, OWNER, owner_title(b, ol)),
                        reply_markup=owner_buttons(b, ol) if status == "pending" else None)
    if om:
        set_fields(b["id"], omsg=om.message_id)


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
        await q.edit_message_text(f"{LANG_NAMES.get(parts[1], parts[1])} ✅")
        await send(ctx.bot, uid, hello_text(uid, parts[1], q.from_user.first_name), reply_markup=kb(uid, parts[1]))
        return
    if action in ("off", "offp", "offx"):
        return await day_off_button(q, ctx, parts, uid, lang)

    b = get(int(parts[1]))
    if not b:
        await q.answer("?")
        return

    if action in ("cx", "cxy", "cxn", "mv"):
        if uid != b["user_id"]:
            return await q.answer(t(lang, "not_yours"))
        if action == "cxn":
            await q.answer()
            await q.edit_message_text(client_card(b, lang), parse_mode=H, reply_markup=client_buttons(b, lang))
            return
        if not is_active(b):
            await q.answer(t(lang, "already"))
            await q.edit_message_text(client_card(b, lang), parse_mode=H)
            return
        if starts_at(b) - now() < timedelta(hours=2):
            return await q.answer(t(lang, "too_late", phone=CFG.get("phone", "")), show_alert=True)
        if action == "mv":
            await q.answer()
            await send(ctx.bot, uid, t(lang, "move_hint", book=t(lang, "btn_book"), when=when_text(b, lang)),
                       reply_markup=kb(uid, lang, move=b))
            return
        if action == "cx":  # ask first, so a stray tap doesn't cancel a visit
            await q.answer()
            await q.edit_message_text(
                t(lang, "cancel_q", when=when_text(b, lang)),
                reply_markup=Kb([[Btn(t(lang, "btn_yes_cancel"), callback_data=f"cxy:{b['id']}"),
                                  Btn(t(lang, "btn_keep"), callback_data=f"cxn:{b['id']}")]]))
            return
        set_fields(b["id"], status="cancelled")
        b = get(b["id"])
        await q.answer(t(lang, "cancelled_toast"))
        await q.edit_message_text(client_card(b, lang), parse_mode=H)
        if b["cmsg"] and b["cmsg"] != q.message.message_id:
            await edit_client_card(ctx.bot, b, lang)
        await refresh_owner_card(ctx.bot, b)
        if OWNER and not DEMO:
            ol = lang_of(OWNER)
            await send(ctx.bot, OWNER, owner_card(b, ol, OWNER, t(ol, "o_cancelled"), status=False))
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
            await send(ctx.bot, uid, t(lang, "rate_good") + ("\n\n" + t(lang, "demo_good") if DEMO else ""),
                       reply_markup=Kb([[Btn(t(lang, "btn_review"), url=url)]]) if url else None)
            if DEMO:
                ctx.job_queue.run_once(demo_step, 6, data={"uid": uid, "bid": b["id"], "step": "end"})
        else:
            ctx.user_data["feedback_for"] = b["id"]
            await send(ctx.bot, uid, t(lang, "rate_bad"))
        return

    # owner: confirm / decline
    demo_self = DEMO and uid == b["user_id"]
    if not (uid == OWNER or demo_self):
        return await q.answer(t(lang, "owner_only"))
    if b["status"] != "pending":
        return await q.answer(t(lang, "already"))
    new = "confirmed" if action == "ok" else "declined"
    set_fields(b["id"], status=new)
    b = get(b["id"])
    await q.answer(t(lang, "o_st_" + new))
    await q.edit_message_text(demo_owner_text(b, lang, uid) if demo_self else owner_card(b, lang, uid, owner_title(b, lang)),
                              parse_mode=H)
    cl = lang_of(b["user_id"])
    await edit_client_card(ctx.bot, b, cl, tail=t(cl, "tail_confirmed") if new == "confirmed" else None)
    if new == "confirmed":
        await send(ctx.bot, b["user_id"], t(cl, "confirmed_push", when=cap(when_text(b, cl)),
                                             svc=esc(sname(b["service"], cl))), reply_markup=kb(b["user_id"], cl))
        if DEMO and not b["moved_from"]:
            for delay, step in ((4, "rem"), (10, "rate")):
                ctx.job_queue.run_once(demo_step, delay, data={"uid": b["user_id"], "bid": b["id"], "step": step})
    else:
        await send(ctx.bot, b["user_id"], t(cl, "declined_push", when=when_text(b, cl), book=t(cl, "btn_book")),
                   reply_markup=kb(b["user_id"], cl))


# ---------------------------------------------------------------- demo walkthrough
async def demo_step(ctx: ContextTypes.DEFAULT_TYPE):
    d = ctx.job.data
    uid, b = d["uid"], get(d["bid"])
    lang = lang_of(uid)
    if not b:
        return
    if d["step"] == "rem":
        reminder = t(lang, "rem2", when=t(lang, "at", day=t(lang, "today"), time=b["time"]),
                     what=what_text(b, lang), addr=esc(CFG["address"]))
        await send(ctx.bot, uid, t(lang, "demo_rem") + "\n<blockquote>" + reminder + "</blockquote>")
    elif d["step"] == "rate":
        await send(ctx.bot, uid, t(lang, "demo_rate") + "\n\n" + t(lang, "rate_q", shop=esc(CFG["shop"])),
                   reply_markup=stars(b))
    elif d["step"] == "end":
        text = t(lang, "demo_end", days=WINBACK, winback=winback_text(uid, lang))
        if CONTACT:
            text += "\n" + t(lang, "demo_contact", contact=esc(CONTACT))
        await send(ctx.bot, uid, text, reply_markup=kb(uid, lang))


# ---------------------------------------------------------------- automatic messages
async def tick(ctx: ContextTypes.DEFAULT_TYPE):
    n = now()
    since = (today() - timedelta(days=3)).isoformat()
    for b in DB.execute(f"SELECT * FROM bookings WHERE status IN {ACTIVE} AND day>=?", (since,)).fetchall():
        left, lang = starts_at(b) - n, lang_of(b["user_id"])
        kw = dict(when=when_text(b, lang), what=what_text(b, lang), addr=esc(CFG["address"]))
        if not b["r24"] and timedelta(0) < left <= timedelta(hours=24):
            set_fields(b["id"], r24=1)
            if left > timedelta(hours=3):
                await send(ctx.bot, b["user_id"], t(lang, "rem24", **kw), reply_markup=client_buttons(b, lang))
        if not b["r2"] and timedelta(0) < left <= timedelta(hours=2):
            set_fields(b["id"], r2=1)
            await send(ctx.bot, b["user_id"], t(lang, "rem2", **kw),
                       reply_markup=Kb([[Btn(t(lang, "btn_route"), url=route_url())]]))
        if (not b["review"] and b["status"] == "confirmed" and 9 <= n.hour < 21
                and n >= starts_at(b) + timedelta(minutes=b["minutes"] + 60)):
            set_fields(b["id"], review=1)
            await send(ctx.bot, b["user_id"], t(lang, "rate_q", shop=esc(CFG["shop"])), reply_markup=stars(b))

    if 11 <= n.hour < 19:
        cutoff = (today() - timedelta(days=WINBACK)).isoformat()
        for b in DB.execute("SELECT * FROM bookings WHERE status='confirmed' AND winback=0 AND day<=?", (cutoff,)).fetchall():
            set_fields(b["id"], winback=1)
            later = DB.execute(f"SELECT 1 FROM bookings WHERE user_id=? AND id!=? AND day>=? AND status IN {ACTIVE}",
                               (b["user_id"], b["id"], b["day"])).fetchone()
            if not later and (b["rating"] or 5) >= 3:
                lang = lang_of(b["user_id"])
                await send(ctx.bot, b["user_id"], winback_text(b["user_id"], lang), reply_markup=kb(b["user_id"], lang))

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
            out.append(t(lang, "sched_empty", day=cap(nice_day(day, lang))))
            continue
        out.append(t(lang, "sched_head", day=f"<b>{cap(nice_day(day, lang))}</b>", n=len(rows),
                     sum=money(sum(b["price"] for b in rows))))
        for bl in blocks:
            out.append(f"⛔ {t(lang, 'everyone') if bl['pro'] == '*' else esc(pname(bl['pro']))}: {t(lang, 'day_off')}")
        for b in rows:
            mark = "✅" if b["status"] == "confirmed" else "⏳"
            out.append(f"{mark} <b>{b['time']}</b> {esc(pname(b['pro']))}, "
                       f"{esc(sname(b['service'], lang))}: {client_label(b, viewer, lang)}")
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
    rows = [[Btn(cap(nice_day(d.isoformat(), lang)), callback_data=f"off:{d.isoformat()}") for d in days[i:i + 3]]
            for i in range(0, len(days), 3)]
    blocks = DB.execute("SELECT * FROM blocks WHERE day>=? ORDER BY day", (today().isoformat(),)).fetchall()
    for bl in blocks:
        who_s = t(lang, "everyone") if bl["pro"] == "*" else pname(bl["pro"])
        rows.append([Btn(f"❌ {cap(nice_day(bl['day'], lang))}, {who_s}", callback_data=f"offx:{bl['id']}")])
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
        who_s = t(lang, "everyone") if pro == "*" else esc(pname(pro))
        text = t(lang, "off_done", day=cap(nice_day(day, lang)), who=who_s)
        q_sql = f"SELECT * FROM bookings WHERE day=? AND status IN {ACTIVE}" + ("" if pro == "*" else " AND pro=?")
        clash = DB.execute(q_sql + " ORDER BY time", (day,) if pro == "*" else (day, pro)).fetchall()
        if clash:
            text += "\n\n" + t(lang, "off_warn") + "\n" + "\n".join(
                f"• {b['time']} {esc(pname(b['pro']))}: {client_label(b, uid, lang)}" for b in clash)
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
    active = [b for b in rows if is_active(b)]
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
def faq_topics(text: str) -> list:
    s = f" {text.lower()} "
    return [k for k, words in FAQ_WORDS.items() if any(w in s for w in words)]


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
            await msg.reply_text(hello, parse_mode=H, reply_markup=kb(u.id, lang))
            return
        handler = {"btn_my": my_bookings, "btn_info": info, "btn_today": today_cmd, "btn_tomorrow": tomorrow_cmd,
                   "btn_week": week_cmd, "btn_off": day_off_cmd, "btn_stats": stats_cmd}[act]
        return await handler(update, ctx)

    fb = ctx.user_data.pop("feedback_for", None)
    if fb and (b := get(fb)):
        if DEMO:
            await msg.reply_text(t(lang, "fb_thanks") + "\n\n" + t(lang, "demo_bad") +
                                 f"\n<blockquote>{t(lang, 'fb_from', stars=b['rating'], who=who(u.id))}\n{esc(text)}</blockquote>",
                                 parse_mode=H)
            ctx.job_queue.run_once(demo_step, 5, data={"uid": u.id, "bid": b["id"], "step": "end"})
        else:
            if OWNER:
                ol = lang_of(OWNER)
                await send(ctx.bot, OWNER, t(ol, "fb_from", stars=b["rating"], who=who(u.id)) +
                           f", {esc(b['phone'])}\n\n{esc(text)}")
            await msg.reply_text(t(lang, "fb_thanks"), reply_markup=kb(u.id, lang))
        return

    if u.id == OWNER and msg.reply_to_message:
        r = DB.execute("SELECT user_id FROM msgs WHERE owner_msg_id=?", (msg.reply_to_message.message_id,)).fetchone()
        if r:
            cl = lang_of(r["user_id"])
            await send(ctx.bot, r["user_id"], t(cl, "from_shop", shop=esc(CFG["shop"])) + "\n" + esc(text))
            await msg.reply_text(t(lang, "sent"))
            return

    topics = faq_topics(text)
    if u.id != OWNER and OWNER:  # the salon sees every client question
        ol = lang_of(OWNER)
        sent = await send(ctx.bot, OWNER, t(ol, "msg_from", who=who(u.id)) +
                          f"\n\n{esc(text)}\n\n<i>{t(ol, 'reply_hint')}</i>")
        if sent:
            DB.execute("INSERT OR REPLACE INTO msgs(owner_msg_id, user_id) VALUES(?,?)", (sent.message_id, u.id))
            DB.commit()
    if topics:  # answer the common questions right away
        parts = []
        if "prices" in topics:
            parts.append(prices_text(lang))
        if "hours" in topics:
            parts.append(f"🕒 {hours_text(lang)}")
        if "address" in topics:
            parts.append(f"📍 {esc(CFG['address'])}")
        await msg.reply_text("\n\n".join(parts) + "\n\n" + t(lang, "faq_tail"), parse_mode=H,
                             reply_markup=Kb([[Btn(t(lang, "btn_route"), url=route_url())]]) if "address" in topics else None)
    elif u.id != OWNER and OWNER:
        await msg.reply_text(t(lang, "fwd_ok"), reply_markup=kb(u.id, lang))
    else:
        await msg.reply_text(t(lang, "owner_help"), reply_markup=kb(u.id, lang))


async def myid(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(f"Your chat id: {update.effective_chat.id}")


# ---------------------------------------------------------------- startup
async def retry(what, call, tries=3):
    for i in range(tries):
        try:
            return await call()
        except Exception as e:
            if i == tries - 1:
                log.warning("%s failed: %s", what, e)
                return None
            await asyncio.sleep(5)


async def setup_profile(ctx: ContextTypes.DEFAULT_TYPE):
    """Owner contact, commands and profile texts. Runs in the background with retries, so a slow
    Telegram API neither delays polling nor leaves an old description behind."""
    global CONTACT
    bot = ctx.bot
    if OWNER and not CONTACT:
        c = await retry("owner chat lookup", lambda: bot.get_chat(OWNER))
        CONTACT = f"@{c.username}" if c and c.username else ""
    shop = CFG["shop"]
    for lang in [*T, None]:
        l = lang or "en"
        await retry(f"commands {lang}", lambda: bot.set_my_commands(
            [BotCommand(c, t(l, "cmd_" + c)) for c in ("start", "my", "lang")], language_code=lang))
        await retry(f"description {lang}", lambda: bot.set_my_description(
            t(l, "about", shop=shop), language_code=lang))
        await retry(f"short description {lang}", lambda: bot.set_my_short_description(
            t(l, "about_short", shop=shop), language_code=lang))
    if OWNER:
        ol = lang_of(OWNER)
        await retry("owner commands", lambda: bot.set_my_commands(
            [BotCommand(c, t(ol, "cmd_" + c)) for c in ("start", "my", "lang", "today", "tomorrow", "week", "off", "stats")],
            scope=BotCommandScopeChat(OWNER)))
    log.info("profile set, contact=%s", CONTACT)


async def on_startup(app: Application):
    app.job_queue.run_once(setup_profile, 1)
    app.job_queue.run_repeating(tick, 60, first=10)
    app.job_queue.run_daily(digest, dtime(9, 0, tzinfo=TZ))
    log.info("started, demo=%s", DEMO)


def main():
    app = Application.builder().token(os.environ["BOT_TOKEN"]).post_init(on_startup).build()
    for name, fn in (("start", start), ("book", start), ("my", my_bookings), ("lang", lang_cmd),
                     ("today", today_cmd), ("tomorrow", tomorrow_cmd), ("week", week_cmd),
                     ("off", day_off_cmd), ("stats", stats_cmd), ("myid", myid), ("contacts", info)):
        app.add_handler(CommandHandler(name, fn))
    app.add_handler(MessageHandler(filters.StatusUpdate.WEB_APP_DATA, web_app_data))
    app.add_handler(MessageHandler(filters.CONTACT, on_contact))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))
    app.add_handler(CallbackQueryHandler(on_button))
    app.run_polling()


if __name__ == "__main__":
    main()
