# bot.py
NEXTCLOUD_URL = "https://cloud.mydomain.com"   # your Nextcloud URL
ROOM_TOKEN = "abcd1234"                         # from Talk room link
BOT_USERNAME = "faqbot"                            # bot account username
APP_PASSWORD = "S3cr3tP@ss"                   # app password from Nextcloud

import requests
import time
import json
import schedule
from requests.auth import HTTPBasicAuth
from datetime import datetime
from faq_parser import load_faqs_from_md, find_best_faq, add_faq_to_md

# ---------- CONFIG ----------
NEXTCLOUD_URL = "https://your-nextcloud.example.com"   # no trailing slash
ROOM_TOKEN = "ROOM_TOKEN_FROM_ROOM_URL"                # e.g. from talk room link
BOT_USERNAME = "bot_user"
APP_PASSWORD = "app_password_generated_in_nextcloud"
POLL_INTERVAL_SECONDS = 5      # how often to poll messages
QUOTE_TIME = "09:00"           # daily time to post quote (24hr HH:MM)
QUOTES_FILE = "quotes.json"
FAQ_MD = "faqs.md"
MIN_FAQ_SCORE = 60             # fuzzy match threshold
# ----------------------------

HEADERS = {"OCS-APIRequest": "true", "Content-Type": "application/x-www-form-urlencoded"}
AUTH = HTTPBasicAuth(BOT_USERNAME, APP_PASSWORD)
CHAT_BASE = f"{NEXTCLOUD_URL}/ocs/v2.php/apps/spreed/api/v1/chat/{ROOM_TOKEN}"

# Keep track of last processed message id to avoid duplicates
state = {
    "last_msg_id": 0
}

def send_message(text):
    data = {"message": text}
    r = requests.post(CHAT_BASE, headers=HEADERS, data=data, auth=AUTH, timeout=15)
    if r.status_code not in (200, 201):
        print("Failed to send message", r.status_code, r.text)
    return r

def fetch_messages(limit=20):
    # GET messages; Nextcloud returns JSON (ocs.data)
    url = CHAT_BASE + "?limit=" + str(limit)
    r = requests.get(url, headers=HEADERS, auth=AUTH, timeout=15)
    if r.status_code != 200:
        print("Failed to fetch messages", r.status_code, r.text)
        return []
    # Response is an OCS response; get nested data
    payload = r.json()
    # Defensive: check payload structure
    try:
        msgs = payload["ocs"]["data"]["messages"]
    except Exception as e:
        print("Unexpected fetch structure:", e, payload)
        return []
    # messages are likely in chronological order; ensure sorted by id
    msgs_sorted = sorted(msgs, key=lambda m: int(m.get("message_id", 0)))
    return msgs_sorted

def process_commands():
    faqs = load_faqs_from_md(FAQ_MD)
    msgs = fetch_messages(limit=50)
    if not msgs:
        return
    # find newest messages after last_msg_id
    new_msgs = []
    for m in msgs:
        try:
            mid = int(m.get("message_id", 0))
        except:
            mid = 0
        if mid > state["last_msg_id"]:
            new_msgs.append((mid, m))
    if not new_msgs:
        return
    # update last_msg_id to newest
    state["last_msg_id"] = max(mid for mid, _ in new_msgs)

    for mid, m in new_msgs:
        text = m.get("message", "").strip()
        sender = m.get("display_name") or m.get("user") or "unknown"
        # Ignore messages the bot itself posted
        if sender.lower() == BOT_USERNAME.lower():
            continue
        # Command: /faq <term>
        if text.lower().startswith("/faq"):
            parts = text.split(None, 1)
            if len(parts) == 1 or not parts[1].strip():
                send_message("Usage: `/faq <topic>` — try `/faq wifi`.")
                continue
            query = parts[1].strip()
            faq, score = find_best_faq(faqs, query, min_score=MIN_FAQ_SCORE)
            if faq:
                send_message(f"**{faq.key}**\n{faq.answer}\n\n(match score: {score})")
            else:
                send_message(f"Sorry, I couldn't find an FAQ for \"{query}\". You can add one using:\n`/addfaq <topic> :: <answer>`")
            continue

        # Command: /addfaq <topic> :: <answer>
        if text.lower().startswith("/addfaq"):
            # Syntax: /addfaq topic :: answer
            payload = text[len("/addfaq"):].strip()
            if "::" not in payload:
                send_message("Usage: `/addfaq <topic> :: <answer>` — separate topic and answer with `::`.")
                continue
            topic, answer = [p.strip() for p in payload.split("::", 1)]
            if not topic or not answer:
                send_message("Both topic and answer are required. Example:\n`/addfaq wifi :: Connect to campus_wifi password welcome123`")
                continue
            # naive variant: include topic as variant
            add_faq_to_md(FAQ_MD, topic, [topic], answer)
            send_message(f"FAQ added for **{topic}**. Reloading FAQs.")
            continue

        # Command: /quote (manual)
        if text.lower().strip() == "/quote":
            q = pick_random_quote()
            send_message("💡 Quote: " + q)
            continue

def pick_random_quote():
    arr = json.load(open(QUOTES_FILE, "r", encoding="utf-8"))
    import random
    return random.choice(arr)

def send_daily_quote():
    q = pick_random_quote()
    ts = datetime.now().strftime("%Y-%m-%d %H:%M")
    send_message(f"💡 Quote of the Day ({ts}):\n\n{q}")

def main_loop():
    # schedule daily
    schedule.every().day.at(QUOTE_TIME).do(send_daily_quote)
    # Also send at startup for convenience (optional)
    print("Sending startup quote...")
    send_daily_quote()

    while True:
        try:
            schedule.run_pending()
            process_commands()
        except Exception as e:
            print("Error in main loop:", e)
        time.sleep(POLL_INTERVAL_SECONDS)

if __name__ == "__main__":
    main_loop()
