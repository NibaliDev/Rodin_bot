# TickerMasterBot

Polls Ticketmaster for new **Ariana Grande** ticket listings and emails you the moment they appear.

---

## Setup

### 1. Install Python dependencies

```bash
pip install -r requirements.txt
```

### 2. Get a free Ticketmaster API key

1. Go to <https://developer.ticketmaster.com/>
2. Click **Get Your API Key** and create a free account
3. Copy the **Consumer Key** from your app dashboard — that is your `TM_API_KEY`

### 3. Create a Gmail App Password

> Regular Gmail passwords won't work — Google requires an **App Password** for SMTP access.

1. Make sure **2-Step Verification** is enabled on your Google account:
   <https://myaccount.google.com/security>
2. Go to App Passwords:
   <https://myaccount.google.com/apppasswords>
3. Choose app → **Mail**, device → **Other (TickerMasterBot)** → click **Generate**
4. Copy the 16-character password shown

### 4. Configure `.env`

Copy the example file and fill in your values:

```bash
cp .env.example .env
```

Edit `.env`:

```
TM_API_KEY=your_ticketmaster_key_here
GMAIL_USER=yourgmail@gmail.com
GMAIL_APP_PASS=xxxx xxxx xxxx xxxx
NOTIFY_EMAIL=whereyouwantnotifications@example.com
POLL_INTERVAL_SECONDS=600
ARTIST_NAME=Ariana Grande
```

### 5. Run the bot

```bash
python tracker.py
```

The bot will:
- Check Ticketmaster immediately on startup
- Re-check every `POLL_INTERVAL_SECONDS` seconds (default: 10 minutes)
- Send you an HTML email with event details and a direct buy link the first time it sees each event
- Remember seen events in `seen_events.json` so you're never emailed the same event twice

Press **Ctrl+C** to stop.

---

## Changing the artist

Edit `ARTIST_NAME` in your `.env` file:

```
ARTIST_NAME=Taylor Swift
```

---

## Files

| File | Purpose |
|------|---------|
| `tracker.py` | Main application |
| `.env` | Your private config (never commit this) |
| `.env.example` | Template for `.env` |
| `seen_events.json` | Auto-created; stores IDs of already-notified events |
| `requirements.txt` | Python dependencies |
