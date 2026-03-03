"""
TickerMasterBot — Ariana Grande ticket tracker
Polls the Ticketmaster Discovery API for new events and emails you when found.
"""

import json
import os
import smtplib
import time
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv()

# ── Config (set these in .env) ─────────────────────────────────────────────
TM_API_KEY      = os.getenv("TM_API_KEY", "")
GMAIL_USER      = os.getenv("GMAIL_USER", "")       # your Gmail address
GMAIL_APP_PASS  = os.getenv("GMAIL_APP_PASS", "")   # Gmail App Password
NOTIFY_EMAIL    = os.getenv("NOTIFY_EMAIL", "")     # address to notify
POLL_INTERVAL   = int(os.getenv("POLL_INTERVAL_SECONDS", "600"))  # default 10 min
ARTIST_NAME     = os.getenv("ARTIST_NAME", "Ariana Grande")

SEEN_EVENTS_FILE = Path("seen_events.json")
TM_API_URL = "https://app.ticketmaster.com/discovery/v2/events.json"

# ── Seen-events persistence ────────────────────────────────────────────────

def load_seen_events() -> set:
    if SEEN_EVENTS_FILE.exists():
        with open(SEEN_EVENTS_FILE, "r") as f:
            return set(json.load(f))
    return set()


def save_seen_events(seen: set) -> None:
    with open(SEEN_EVENTS_FILE, "w") as f:
        json.dump(list(seen), f)


# ── Ticketmaster API ───────────────────────────────────────────────────────

def fetch_events() -> list[dict]:
    """Return a list of event dicts from the Ticketmaster API."""
    params = {
        "apikey": TM_API_KEY,
        "keyword": ARTIST_NAME,
        "classificationName": "music",
        "size": 50,
        "sort": "date,asc",
    }
    try:
        resp = requests.get(TM_API_URL, params=params, timeout=15)
        resp.raise_for_status()
        data = resp.json()
        return data.get("_embedded", {}).get("events", [])
    except requests.RequestException as e:
        print(f"[{now()}] API error: {e}")
        return []


def parse_event(event: dict) -> dict:
    """Extract the fields we care about from a raw event dict."""
    dates = event.get("dates", {})
    start = dates.get("start", {})
    venue = (
        event.get("_embedded", {})
        .get("venues", [{}])[0]
    )
    price_ranges = event.get("priceRanges", [])
    price_str = "N/A"
    if price_ranges:
        pr = price_ranges[0]
        currency = pr.get("currency", "")
        price_str = f"{pr.get('min', '?')}–{pr.get('max', '?')} {currency}"

    return {
        "id": event.get("id"),
        "name": event.get("name", "Unknown event"),
        "date": start.get("localDate", "TBA"),
        "time": start.get("localTime", "TBA"),
        "venue": venue.get("name", "TBA"),
        "city": venue.get("city", {}).get("name", "TBA"),
        "country": venue.get("country", {}).get("name", "TBA"),
        "price": price_str,
        "url": event.get("url", ""),
        "sale_start": event.get("sales", {}).get("public", {}).get("startDateTime", "TBA"),
    }


# ── Email ──────────────────────────────────────────────────────────────────

def build_email_body(new_events: list[dict]) -> str:
    lines = [
        f"<h2>🎤 New {ARTIST_NAME} tickets found on Ticketmaster!</h2>",
        f"<p>Checked at: {now()}</p>",
        "<hr>",
    ]
    for ev in new_events:
        lines += [
            f"<h3>{ev['name']}</h3>",
            f"<b>Date:</b> {ev['date']} {ev['time']}<br>",
            f"<b>Venue:</b> {ev['venue']}, {ev['city']}, {ev['country']}<br>",
            f"<b>Price range:</b> {ev['price']}<br>",
            f"<b>Sale starts:</b> {ev['sale_start']}<br>",
            f"<b><a href='{ev['url']}'>Buy tickets →</a></b>",
            "<hr>",
        ]
    return "\n".join(lines)


def send_email(new_events: list[dict]) -> None:
    if not all([GMAIL_USER, GMAIL_APP_PASS, NOTIFY_EMAIL]):
        print(f"[{now()}] Email config missing — skipping notification.")
        return

    subject = f"[TickerMasterBot] {len(new_events)} new {ARTIST_NAME} event(s) found!"
    body_html = build_email_body(new_events)

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"]    = GMAIL_USER
    msg["To"]      = NOTIFY_EMAIL
    msg.attach(MIMEText(body_html, "html"))

    try:
        with smtplib.SMTP("smtp.gmail.com", 587) as server:
            server.ehlo()
            server.starttls()
            server.login(GMAIL_USER, GMAIL_APP_PASS)
            server.sendmail(GMAIL_USER, NOTIFY_EMAIL, msg.as_string())
        print(f"[{now()}] Email sent to {NOTIFY_EMAIL} ({len(new_events)} new event(s)).")
    except smtplib.SMTPException as e:
        print(f"[{now()}] Failed to send email: {e}")


# ── Main loop ──────────────────────────────────────────────────────────────

def now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def check_once() -> None:
    print(f"[{now()}] Checking Ticketmaster for '{ARTIST_NAME}' events…")
    events = fetch_events()

    if not events:
        print(f"[{now()}] No events returned (API may be unavailable or no results).")
        return

    seen = load_seen_events()
    new_events = []

    for raw in events:
        parsed = parse_event(raw)
        if parsed["id"] not in seen:
            new_events.append(parsed)
            seen.add(parsed["id"])

    if new_events:
        print(f"[{now()}] Found {len(new_events)} new event(s)!")
        for ev in new_events:
            print(f"  • {ev['name']} — {ev['date']} @ {ev['venue']}, {ev['city']}")
        send_email(new_events)
        save_seen_events(seen)
    else:
        print(f"[{now()}] No new events (total known: {len(seen)}).")


def main() -> None:
    if not TM_API_KEY:
        print("ERROR: TM_API_KEY is not set. Please add it to your .env file.")
        return

    print(f"TickerMasterBot started. Polling every {POLL_INTERVAL}s for '{ARTIST_NAME}'.")
    print("Press Ctrl+C to stop.\n")

    while True:
        check_once()
        print(f"[{now()}] Next check in {POLL_INTERVAL}s…\n")
        time.sleep(POLL_INTERVAL)


if __name__ == "__main__":
    main()
