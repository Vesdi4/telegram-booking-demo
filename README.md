# Telegram booking bot with Mini App

Online booking for barbers, salons and other appointment businesses, inside Telegram. Russian, Estonian and English.

Try it: [@arseni_devbot](https://t.me/arseni_devbot)

![screens](screenshots/miniapp-steps.png)

## For clients
- Book in an app-style screen inside Telegram: service, specialist, date, time
- Live availability that respects service length, breaks and opening hours
- Reminders the day before and 2 hours before
- See, cancel or move their bookings
- Write to the salon from the bot

## For the owner
- Every booking in Telegram with Confirm / Decline, or auto-confirm
- Add phone and walk-in clients through the same screen, so the time is blocked for others
- Close a day for one person or the whole salon. The bot lists who to warn
- Today, tomorrow and week schedule, plus a 09:00 morning digest
- Stats for 30 days: bookings, revenue, returning clients, average rating, bookings made outside working hours
- Reply to client messages straight from Telegram

## Brings clients back
- After the visit the bot asks for a rating. 4–5 stars: link to Google reviews. 1–3: private feedback to the owner only
- If a client hasn't booked again after 4 weeks, the bot invites them back

## Demo mode
With `DEMO=1` a visitor books as a client, sees what the owner receives, confirms it, and then gets the reminder, rating and win-back messages within about 30 seconds.

## Setup for a new business
Everything is in `docs/config.json`: name, address, phone, hours, breaks, services with durations and prices, staff, review link, languages.

## Run it
```
pip install "python-telegram-bot[job-queue]>=21,<22"
export BOT_TOKEN=...        # from @BotFather
export OWNER_CHAT_ID=...    # send /myid to the bot
export WEBAPP_URL=https://<you>.github.io/telegram-booking-demo/
python bot.py
```
The Mini App lives in `docs/` and is served by GitHub Pages. Tech: Python, python-telegram-bot 21, SQLite, plain HTML/CSS/JS with the Telegram WebApp API. Runs as a systemd service on a Raspberry Pi.
