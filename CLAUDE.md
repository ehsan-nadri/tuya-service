# tuya-service — start here (orientation for any new session)

Persian **voice + Telegram** control for Tuya / SmartLife switches (e.g. the office
**showroom** lights). Runs **locally** on the LAN — no cloud at control time, no
Docker, light enough for a Raspberry Pi.

> If you're a new Claude session: this file is your map. Deep detail is in
> `README.md`; the account-linking walkthrough is in `docs/tuya-linking-guide.pdf`.

---

## ⚠️ Two different "runs" — don't confuse them

| You want to… | Command | What it is |
| --- | --- | --- |
| **Run the app** (control lights by voice) | `cd ~/tuya-service && ./run.sh both` | Starts the web voice UI on `:3000` + the device-control Telegram bot. **This is "running the project."** |
| Ask Claude to work on / explain the project | `cd ~/tuya-service && claude` | Launches Claude Code (the AI assistant). Does NOT control any lights. |

`./run.sh` options: `web` · `bot` · `both` · `refresh [--dry-run]`

---

## Current status (as of 2026-05-29)

**Done**
- Project rebuilt in Python/Flask (the old Node version is preserved in `legacy/`).
- New Tuya developer account wired into `.env` (Access ID `9at74xefjra7qe8rwspm`,
  region `sg`). Auth verified, APIs active.
- A separate **"ask Claude over Telegram"** assistant is set up and running (see below).

**Still TODO before the app can control anything** (this is "Part B"):
1. **Link the showroom SmartLife account** to the new Tuya project — scan the QR in
   the Tuya IoT console. Full steps: `docs/tuya-linking-guide.pdf`.
2. **Pull the devices:** `./run.sh refresh` (preview first with `./run.sh refresh --dry-run`).
   This fills `devices.json` with the real showroom switches + their local keys.
   Right now `devices.json` only has an old "test" device from the *previous* account.
3. **Run it on the same network as the devices** — local control only works when the
   machine is on the **showroom Wi-Fi**. So the app is meant to run on the **Pi at the
   office**, not the home PC.
4. After refresh, edit each `fa_name` in `devices.json` to the Persian words you'll say.

---

## The app, briefly
- `app.py` — Flask: serves `public/index.html` + `/control`, `/devices`, `/scan`, `/health`.
- `public/index.html` — Persian RTL voice UI; the **browser** does free `fa-IR`
  speech-to-text (zero load on the Pi). Needs `https` or `localhost` for the mic.
- `lib/tuya.py` — shared local control (tinytuya) + the `devices.json` registry.
- `bot/telegram.py` — a small bot for **text** device commands («تست سوئیچ یک روشن»).
- `scripts/refresh_devices.py` — rebuilds `devices.json` from the linked account.
- `systemd/` — units to auto-start the app on the Pi (no Docker).

---

## The "ask Claude over Telegram" assistant (separate thing!)

This lets Ehsan DM **@claudedsexy_bot** and get answers about this project from the
home PC, when away. It is the official Claude Code Telegram plugin, NOT part of the
app above.

- Runs as a systemd user service: `claude-telegram-tuya` (enabled + linger, survives reboot/logout).
- Manage: `systemctl --user {status,restart,stop} claude-telegram-tuya`
- Health check: `ss -tnp | grep 10808` should show `bun` long-poll connections
  (the TUI uses an alt-screen, so `journalctl` won't show its banner).
- Locked to Ehsan's Telegram id `105307478` only (`~/.claude/channels/telegram/access.json`,
  `dmPolicy: allowlist`). Read-only-ish posture in `.claude/settings.json`.

### Gotchas that WILL bite you (already solved — keep them solved)
- **Proxy:** the machine's default shell proxy `127.0.0.1:2090` does NOT route
  `api.telegram.org`. Must use `127.0.0.1:10808`. The launcher + service force it.
- **No TTY under systemd** → `claude` drops into `--print` mode and exits. The service
  wraps the launcher in `script -qfc … /dev/null` to give it a PTY.
- The Telegram **reply tool** permission id is `mcp__plugin_telegram_telegram__reply`
  (allowlisted in `.claude/settings.json`).
- Never `pkill -f`/`pgrep -f` with a pattern that appears in your own shell command —
  it self-matches and kills the shell. Use `ps -eo pid,args | awk '/[c]…/'`.

---

## Secrets
`.env`, `devices.json`, and `~/.claude/channels/telegram/.env` hold API secrets,
device `local_key`s, and the bot token. They're git-ignored. Don't paste them publicly;
rotate in the Tuya console / BotFather if leaked.
