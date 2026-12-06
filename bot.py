import os

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
)

# ضع توكن البوت الجديد في متغير البيئة BOT_TOKEN، ولا تكتبه داخل الملف.
TOKEN = os.getenv("BOT_TOKEN")

if not TOKEN:
    raise RuntimeError("لم يتم ضبط BOT_TOKEN. أضف توكن البوت كمتغير بيئة أولاً.")


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("🎓 أولى ثانوي", callback_data="first")],
        [InlineKeyboardButton("🎓 تانية ثانوي", callback_data="second")],
        [InlineKeyboardButton("💰 الثقافة المالية", callback_data="finance")],
    ]

    await update.message.reply_text(
        "🌟 أهلاً بيك في المساعد التعليمي\n\nاختار القسم الخاص بيك:",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.data == "first":
        text = "🎓 أنت اخترت أولى ثانوي\n\nاكتب /start للعودة."

    elif query.data == "second":
        keyboard = [
            [InlineKeyboardButton("🟨 JavaScript", callback_data="js")],
            [InlineKeyboardButton("🐍 Python", callback_data="python")],
            [InlineKeyboardButton("🔙 رجوع", callback_data="home")],
        ]
        await query.edit_message_text(
            "🎓 تانية ثانوي\n\nاختار لغة البرمجة:",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return

    elif query.data == "js":
        text = "🟨 اخترت JavaScript\n\nسيتم تجهيز القسم."

    elif query.data == "python":
        text = "🐍 اخترت Python\n\nسيتم تجهيز القسم."

    elif query.data == "finance":
        text = "💰 اخترت الثقافة المالية\n\nسيتم تجهيز القسم."

    elif query.data == "home":
        keyboard = [
            [InlineKeyboardButton("🎓 أولى ثانوي", callback_data="first")],
            [InlineKeyboardButton("🎓 تانية ثانوي", callback_data="second")],
            [InlineKeyboardButton("💰 الثقافة المالية", callback_data="finance")],
        ]
        await query.edit_message_text(
            "🌟 القائمة الرئيسية\nاختار القسم:",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return

    else:
        text = "اختيار غير معروف."

    keyboard = [
        [InlineKeyboardButton("🔙 القائمة الرئيسية", callback_data="home")]
    ]
    await query.edit_message_text(
        text,
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(buttons))

    print("BOT IS RUNNING!")
    app.run_polling()


if __name__ == "__main__":
    main()
