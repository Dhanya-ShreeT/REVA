# Nextcloud Talk Bots
Simple Quote-of-the-Day and FAQ bot for Nextcloud Talk.

## Setup
1. Create a bot user in Nextcloud (Settings → Users).
2. For the bot user, create an **App password** (Settings → Security → App passwords) and copy it.
3. Open the Talk room where you want the bot. Extract the ROOM_TOKEN from the room's link or developer tools (it's the chat token used in the talk URL).
4. Edit `bot.py` and set:
   - NEXTCLOUD_URL
   - ROOM_TOKEN
   - BOT_USERNAME
   - APP_PASSWORD
   - QUOTES_FILE, FAQ_MD (optional)
5. Install Python deps:
   ```bash
   python -m pip install -r requirements.txt
   ```
6. Run:
   ```bash
   python bot.py
   ```

## Commands
- `/faq <term>` — bot replies with the best-matching FAQ.
- `/addfaq <topic> :: <answer>` — append a new FAQ to `faqs.md`.
- `/quote` — bot posts an immediate quote.

## Deployment
- For 24/7 runtime, host on a small VPS or service (Railway/Render/Heroku/VPS).
- Use `systemd`, `supervisord`, or Docker to keep it running.

### Example systemd unit
```
[Unit]
Description=Nextcloud Talk Bot
After=network.target

[Service]
User=ubuntu
WorkingDirectory=/home/ubuntu/nextcloud-talk-bots
ExecStart=/usr/bin/python3 /home/ubuntu/nextcloud-talk-bots/bot.py
Restart=always

[Install]
WantedBy=multi-user.target
```

## Security
- Keep app password secret.
- If deploying publicly, run behind VPN or internal network as appropriate.
