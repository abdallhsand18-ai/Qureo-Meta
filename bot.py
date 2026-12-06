import os
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

TOKEN = os.getenv("BOT_TOKEN")

logging.basicConfig(level=logging.INFO)


def main_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("أولى ثانوي", callback_data="first")],
        [InlineKeyboardButton("تانية ثانوي", callback_data="second")],
        [InlineKeyboardButton("الثقافة المالية", callback_data="finance")],
    ])


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "أهلاً بيك في Qureo Meta 👋\n"
        "اختار الصف أو المادة:",
        reply_markup=main_menu()
    )


async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.data == "first":
        keyboard = [
            [InlineKeyboardButton("JavaScript", callback_data="js")],
            [InlineKeyboardButton("رجوع", callback_data="home")]
        ]
        await query.edit_message_text(
            "اختر المادة:",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    elif query.data == "second":
        keyboard = [
            [InlineKeyboardButton("JavaScript", callback_data="js")],
            [InlineKeyboardButton("Python", callback_data="python")],
            [InlineKeyboardButton("رجوع", callback_data="home")]
        ]
        await query.edit_message_text(
            "اختر لغة البرمجة:",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    elif query.data == "finance":
        await query.edit_message_text(
            "الثقافة المالية\n"
            "رابط المنصة:\n"
            "https://egy.app.spx-learning-square.com/dashboard"
        )

    elif query.data in ["js", "python"]:
        subject = "JavaScript" if query.data == "js" else "Python"
        await query.edit_message_text(
            f"تم اختيار {subject}.\n\n"
            "رابط منصة QUREO:\n"
            "https://me-portal.qureo.education/\n\n"
            "يمكنك إرسال سؤال تدريبي هنا للحصول على المساعدة."
        )

    elif query.data == "home":
        await query.edit_message_text(
            "اختار الصف أو المادة:",
            reply_markup=main_menu()
        )


async def messages(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "وصل سؤالك 👍\n"
        "إصدار المساعد التعليمي قيد التجهيز."
    )


def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN غير موجود")

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(buttons))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, messages))

    print("QUREO META IS RUNNING!")
    app.run_polling()


if __name__ == "__main__":
    main()
