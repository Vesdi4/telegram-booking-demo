# Telegram booking bot with Mini App

Online booking for barbers, salons and other appointment businesses, inside Telegram. Russian, Estonian and English.

Try it: [@arseni_devbot](https://t.me/arseni_devbot)

![screens](screenshots/miniapp-steps.png)

## For clients
- Book in a few taps inside Telegram: each choice moves straight to the next step, and only free times are shown
- Live availability that respects service length, breaks and opening hours
- Name and phone are remembered after the first booking, or shared from Telegram with one tap
- One booking card in the chat with Add to calendar, Directions, Change time and Cancel. Cancel asks first, and a time change keeps the old booking until the new time is booked
- Reminders the day before and 2 hours before
- Questions about prices, hours or the address get an answer straight away. Anything else goes to the salon, and the reply comes back in the chat
- Follows the Telegram theme, light or dark

## For the owner
- Every booking in Telegram with Confirm / Decline, or auto-confirm. The card updates itself when the client changes the time or cancels
- Add phone and walk-in clients through the same screen, so the time is blocked for others
- Close a day for one person or the whole salon. The bot lists who to warn
- Today, tomorrow and week schedule, plus a 09:00 morning digest
- Stats for 30 days: bookings, revenue, returning clients, average rating, bookings made outside working hours
- Reply to client messages straight from Telegram

## Brings clients back
- After the visit the bot asks for a rating. 4–5 stars: link to Google reviews. 1–3: private feedback to the owner only
- If a client hasn't booked again after 4 weeks, the bot invites them back

## Demo mode
With `DEMO=1` a visitor books as a client, sees what the owner receives, confirms it, and then gets the reminder, rating and win-back messages within about 30 seconds, in about 7 messages.

## Setup for a new business
Everything is in `docs/config.json`: name, address, phone, hours, breaks, services with durations and prices, staff, review link, directions link (`maps_url`, defaults to a map search for the address), ticket colours (`ticket`), and wording overrides per language (`texts` for the Mini App, `bot_texts` for the bot).

## Run it
```
pip install "python-telegram-bot[job-queue]>=21,<22"
export BOT_TOKEN=...        # from @BotFather
export OWNER_CHAT_ID=...    # send /myid to the bot
export WEBAPP_URL=https://<you>.github.io/telegram-booking-demo/
python bot.py
```
The Mini App lives in `docs/` and is served by GitHub Pages. Tech: Python, python-telegram-bot 21, SQLite, plain HTML/CSS/JS with the Telegram WebApp API. Runs as a systemd service on a Raspberry Pi.

## Website demo
A one-page barbershop site where every "Book" button opens the bot: https://vesdi4.github.io/telegram-booking-demo/site/

- RU/ET/EN, live "open until" status in Tallinn time, prices, barbers, reviews, hours, map and FAQ.
- The hero shows the same booking ticket the Mini App issues (next open day, 16:00, a fade with Liis), with the barber-pole stub.
- Uses the same services, prices, barbers and hours as `docs/config.json`.
- Source in `site/` (Vite, React, Tailwind, lucide icons). Text lives in `site/src/content.ts`, colours in `site/src/index.css`.
- Build with `cd site && npm install && npm run build`. The output goes to `docs/site/`, which GitHub Pages serves.
- Marked `noindex`, because the shop, barbers and reviews are examples.
