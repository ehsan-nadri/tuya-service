# Tuya voice-control (local, Raspberry-Pi friendly)

Control Tuya / SmartLife switches by **Persian voice** (web page) and **Persian
text** (Telegram bot), directly over the **local network** — no cloud at control
time, no Docker, light enough for a weak Raspberry Pi.

```
app.py                 Flask web app: serves the voice UI + /control, /devices, /scan
public/index.html      Persian RTL voice UI (browser does free fa-IR speech-to-text)
bot/telegram.py        Personal Telegram bot (text commands), locked to your chat id
lib/tuya.py            shared local-control library (tinytuya) + device registry
devices.json           your devices (id, local_key, ip, Persian names) — generated
scripts/refresh_devices.py   rebuild devices.json from your linked Tuya account
systemd/               auto-start units for the Pi (no Docker)
run.sh                 dev runner: ./run.sh web | bot | both
legacy/                the original Node/Express + Docker version (kept for reference)
```

## How control works
Devices are controlled **locally**: the Pi talks straight to each switch on the
Wi-Fi using its `local_key` + LAN IP (via `tinytuya`). The cloud is only touched
**once**, by `refresh_devices.py`, to fetch the device list and keys.

Voice recognition runs **in the browser** (`webkitSpeechRecognition`, `fa-IR`),
so the Pi does no audio work.

---

## Setup on the Raspberry Pi

```bash
# 1. dependencies
sudo apt install -y python3-pip
pip3 install -r requirements.txt          # flask, tinytuya, python-telegram-bot

# 2. pull your office devices (see "Linking the account" below) — one time
python3 scripts/refresh_devices.py        # writes devices.json

# 3. run (dev)
./run.sh both                             # web on :3000 + telegram bot
#   open http://<pi-ip>:3000  in Chrome on your phone
```

### Linking the office SmartLife/Tuya account (one time, needs your phone)
1. Go to https://iot.tuya.com → **Cloud → Development → Create Cloud Project**
   (or use the existing one; keys are in `.env`).
2. **Cloud → Devices → Link Tuya App Account → Add App Account** → scan the QR
   with the **office SmartLife/Tuya app**. Every office device is now in the project.
3. Run `python3 scripts/refresh_devices.py`. It pulls all devices + keys, scans
   the LAN for their IPs, and writes `devices.json`.
4. (Optional) Open `devices.json` and set each `fa_name` to the Persian words you
   want to **say** (e.g. `"چراغ اتاق"`). Your labels survive future refreshes.

> Tip: if you don't have a cloud project yet, `python3 -m tinytuya wizard` walks
> you through it and creates the credentials this project reads.

---

## Voice / text commands
- Web (speak): **«سوئیچ یک روشن»**, **«سوئیچ دو خاموش»**, **«تست همه روشن»**
- Telegram (type): same phrasing, e.g. **«تست سوئیچ یک روشن»**, **«همه خاموش»**
- If you have several devices, include the device's `fa_name` so it knows which.

### Telegram setup
1. Talk to **@BotFather** → `/newbot` → copy the token into `.env` `TELEGRAM_BOT_TOKEN`.
2. Talk to **@userinfobot** → copy your numeric id into `.env` `TELEGRAM_CHAT_ID`
   (this locks the bot to only you).
3. `./run.sh bot` — then message your bot. `/list` shows devices, `/scan` re-finds IPs.

---

## Auto-start on boot (no Docker)
```bash
# edit User=/paths in the unit files first (they default to user 'pi')
sudo cp systemd/tuya-web.service systemd/tuya-bot.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now tuya-web tuya-bot
systemctl status tuya-web tuya-bot
```

## Notes & gotchas
- **Browser mic needs `https://` or `localhost`.** On a LAN IP, Chrome blocks the
  mic. For phone voice over the LAN, either use a reverse proxy with a cert, a
  tunnel (e.g. Cloudflare Tunnel / Tailscale), or open the page on the Pi itself.
  The toggle buttons and the Telegram bot work over plain http anywhere.
- **Same network required:** local control only works while the Pi is on the same
  Wi-Fi as the devices.
- **Secrets:** `.env` and `devices.json` hold API secrets and device `local_key`s.
  Keep them private; they're git-ignored.
- **Protocol version:** if a newer device doesn't respond, set its `version` in
  `devices.json` to `"3.4"` or `"3.5"`.
