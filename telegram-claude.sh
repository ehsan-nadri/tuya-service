#!/usr/bin/env bash
# Launch a Claude Code session for the tuya-service project, connected to your
# private Telegram bot. Talk to it from your phone when away from the PC.
#
# Read-only by default (see .claude/settings.json: plan mode + deny rules), and
# locked to your paired Telegram ID only (set up once with /telegram:access).
#
# Usage:
#   ./telegram-claude.sh            # interactive (use this the FIRST time, to pair)
#   (after pairing, run unattended via the systemd service — see README)

export PATH="$HOME/.nvm/versions/node/v22.22.0/bin:$HOME/.bun/bin:$PATH"

# Force the WORKING xray proxy (10808). Your shell's default (2090) does NOT
# route api.telegram.org, which silently breaks the bot. Clear the socks
# ALL_PROXY so it can't override.
export HTTP_PROXY=http://127.0.0.1:10808
export HTTPS_PROXY=http://127.0.0.1:10808
export http_proxy=http://127.0.0.1:10808
export https_proxy=http://127.0.0.1:10808
export NO_PROXY=localhost,127.0.0.1,::1
export no_proxy=localhost,127.0.0.1,::1
unset ALL_PROXY all_proxy

cd "$HOME/tuya-service" || exit 1
exec claude --channels plugin:telegram@claude-plugins-official "$@"
