import os
import logging
import google.generativeai as genai
from telegram import Update
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes,
)

# ---------- Logging (serverdə baş verənləri görmək üçün) ----------
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# ---------- Tokenləri mühit dəyişənlərindən oxu (kodun içinə yazma!) ----------
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")

if not TELEGRAM_TOKEN:
    raise ValueError("TELEGRAM_TOKEN mühit dəyişəni tapılmadı. Railway -> Variables bölməsinə əlavə edin.")
if not GEMINI_API_KEY:
    raise ValueError("GEMINI_API_KEY mühit dəyişəni tapılmadı. Railway -> Variables bölməsinə əlavə edin.")

# ---------- Gemini quraşdırması ----------
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel("gemini-3.5-flash-lite")

# Hər istifadəçinin söhbət tarixçəsini yaddaşda saxlamaq üçün (sadə versiya)
user_chats = {}


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user_chats[user_id] = model.start_chat(history=[])
    await update.message.reply_text(
        "Salam! Mən Gemini AI ilə işləyən bir botam. Mənə istənilən sualını yaza bilərsən.\n\n"
        "Söhbəti sıfırlamaq üçün /reset yaz."
    )


async def reset(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user_chats[user_id] = model.start_chat(history=[])
    await update.message.reply_text("Söhbət tarixçəsi sıfırlandı.")


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user_text = update.message.text

    if user_id not in user_chats:
        user_chats[user_id] = model.start_chat(history=[])

    chat = user_chats[user_id]

    try:
        await update.message.chat.send_action("typing")
        response = chat.send_message(user_text)
        await update.message.reply_text(response.text)
    except Exception as e:
        logger.error(f"Gemini xətası: {e}")
        await update.message.reply_text(
            "Üzr istəyirəm, cavab verərkən xəta baş verdi. Bir az sonra yenidən cəhd et."
        )


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE):
    logger.error(f"Xəta baş verdi: {context.error}")


def main():
    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("reset", reset))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.add_error_handler(error_handler)

    logger.info("Bot işə düşdü, mesajları gözləyir...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
