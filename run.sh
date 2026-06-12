#!/usr/bin/env bash
# Dev runner: starts the web app and the Telegram bot together, loading .env.
# For production on the Pi, use the systemd units instead (see systemd/).
set -a
[ -f .env ] && . ./.env
set +a

cd "$(dirname "$0")"

case "${1:-web}" in
  web)   exec python3 app.py ;;
  bot)   exec python3 -m bot.telegram ;;
  refresh) shift; exec python3 scripts/refresh_devices.py "$@" ;;  # pulls devices.json (add --dry-run to preview)
  both)
    python3 app.py & WEB=$!
    python3 -m bot.telegram & BOT=$!
    trap "kill $WEB $BOT 2>/dev/null" INT TERM
    wait ;;
  *) echo "usage: ./run.sh [web|bot|both|refresh [--dry-run]]"; exit 1 ;;
esac
