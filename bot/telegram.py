"""
bot/telegram.py — Personal Telegram bot for Tuya control (text commands).

Send Persian text like:  «تست سوئیچ یک روشن»  /  «همه خاموش»
It maps your words to a device + switch and controls it locally (same
lib/tuya.py the web app uses).

Voice control itself lives in the web page (free browser fa-IR speech-to-text);
this bot is the quick, carry-anywhere text remote. Locked to your own chat id.

Env:
  TELEGRAM_BOT_TOKEN   token from @BotFather
  TELEGRAM_CHAT_ID     your numeric chat id (bot ignores everyone else)

Run:  python3 -m bot.telegram      (or the systemd unit)
"""
import os
import sys

# allow "python3 bot/telegram.py" as well as "-m bot.telegram"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from telegram import Update
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from lib import tuya

TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
ALLOWED = os.environ.get("TELEGRAM_CHAT_ID", "").strip()

NUMBER_WORDS = {
    "یک": 1, "اول": 1, "۱": 1, "1": 1,
    "دو": 2, "دوم": 2, "۲": 2, "2": 2,
    "سه": 3, "سوم": 3, "۳": 3, "3": 3,
    "چهار": 4, "چهارم": 4, "۴": 4, "4": 4,
    "پنج": 5, "۵": 5, "5": 5,
    "شش": 6, "۶": 6, "6": 6,
}
ON_WORDS = ("روشن", "باز", "on")
OFF_WORDS = ("خاموش", "ببند", "بسته", "off")


def _authorized(update: Update) -> bool:
    if not ALLOWED:
        return True  # no lock configured
    return str(update.effective_chat.id) == ALLOWED


def _pick_device(text):
    """Match a device by its Persian/English name; fall back to the only device."""
    registry = tuya.load_registry()
    for d in registry:
        for label in (d.get("fa_name"), d.get("name")):
            if label and label in text:
                return d
    return registry[0] if len(registry) == 1 else None


def _pick_switch(device, text):
    """Match a switch by its fa_name, then by number word."""
    for s in device.get("switches", []):
        if s.get("fa_name") and s["fa_name"] in text:
            return s["number"]
    for word, num in NUMBER_WORDS.items():
        if word in text:
            if any(s["number"] == num for s in device.get("switches", [])):
                return num
    return None


def parse(text):
    """Return (reply_text, action_callable) for a free-form Persian command."""
    text = text.strip()
    action = "on" if any(w in text for w in ON_WORDS) else \
             "off" if any(w in text for w in OFF_WORDS) else None
    if not action:
        return "دستور روشن یا خاموش را نفهمیدم 🤔", None

    device = _pick_device(text)
    if not device:
        names = "، ".join(d.get("fa_name") or d["name"] for d in tuya.load_registry())
        return f"کدام دستگاه؟ نام دستگاه را بگو: {names}", None

    on = action == "on"
    label_dev = device.get("fa_name") or device["name"]

    if "همه" in text or "هم " in text:
        return (f"همه سوئیچ‌های «{label_dev}» {'روشن' if on else 'خاموش'} شد ✅",
                lambda: tuya.set_all(device["id"], on))

    number = _pick_switch(device, text)
    if number is None:
        return "کدام سوئیچ؟ شماره یا نامش را بگو (مثلاً: سوئیچ یک)", None

    return (f"«{label_dev}» سوئیچ {number} {'روشن' if on else 'خاموش'} شد ✅",
            lambda: tuya.set_switch(device["id"], number, on))


async def cmd_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not _authorized(update):
        return
    await update.message.reply_text(
        "سلام! 🏠 کنترل خانه هوشمند.\n"
        "مثال: «تست سوئیچ یک روشن» یا «همه خاموش».\n"
        "/list فهرست دستگاه‌ها — /scan جستجوی شبکه"
    )


async def cmd_list(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not _authorized(update):
        return
    lines = []
    for d in tuya.load_registry():
        sw = "، ".join(f"{s['number']}:{s.get('fa_name','')}" for s in d.get("switches", []))
        lines.append(f"• {d.get('fa_name') or d['name']}  ({sw})")
    await update.message.reply_text("دستگاه‌ها:\n" + ("\n".join(lines) or "خالی"))


async def cmd_scan(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not _authorized(update):
        return
    await update.message.reply_text("در حال جستجوی شبکه… 🔎")
    found = tuya.scan_lan()
    await update.message.reply_text(f"پیدا شد: {len(found)} دستگاه")


async def on_text(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not _authorized(update):
        return
    reply, action = parse(update.message.text or "")
    if action:
        ok, msg = action()
        if not ok:
            reply = f"❌ {msg}"
    await update.message.reply_text(reply)


def main():
    if not TOKEN:
        raise SystemExit("TELEGRAM_BOT_TOKEN is not set (see .env)")
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("list", cmd_list))
    app.add_handler(CommandHandler("scan", cmd_scan))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))
    print("Telegram bot running…")
    app.run_polling()


if __name__ == "__main__":
    main()
