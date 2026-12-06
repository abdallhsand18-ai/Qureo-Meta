import os
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
)

logging.basicConfig(level=logging.INFO)

TOKEN = os.getenv("BOT_TOKEN")

COURSES = {
    "first_js": ("JavaScript - أولى ثانوي", 42, "فصل"),
    "second_js": ("JavaScript - تانية ثانوي", 54, "فصل"),
    "second_python": ("Python - تانية ثانوي", 25, "فصل"),
    "finance": ("الثقافة المالية", 134, "درس"),
}


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("حكومي عربي 🇪🇬", callback_data="ar")],
        [InlineKeyboardButton("لغات 🌍", callback_data="en")],
    ]

    await update.message.reply_text(
        "أهلاً بك في Qureo Meta 🤖\n\n"
        "اختر نوع المدرسة:",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    data = query.data

    if data in ["ar", "en"]:
        context.user_data["school"] = data

        keyboard = [
            [InlineKeyboardButton("أولى ثانوي", callback_data="first")],
            [InlineKeyboardButton("تانية ثانوي", callback_data="second")],
        ]

        await query.edit_message_text(
            "اختر الصف الدراسي:",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )

    elif data in ["first", "second"]:
        context.user_data["grade"] = data

        if data == "first":
            keyboard = [
                [InlineKeyboardButton("JavaScript", callback_data="first_js")]
            ]
        else:
            keyboard = [
                [InlineKeyboardButton("JavaScript", callback_data="second_js")],
                [InlineKeyboardButton("Python", callback_data="second_python")],
                [InlineKeyboardButton("الثقافة المالية", callback_data="finance")],
            ]

        await query.edit_message_text(
            "اختر الكورس المطلوب:",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )

    elif data in COURSES:
        name, count, unit = COURSES[data]
        context.user_data["course"] = data

        await query.edit_message_text(
            f"✅ تم اختيار الكورس:\n\n"
            f"📚 {name}\n"
            f"📊 المحتوى: {count} {unit}\n\n"
            "المرحلة التالية: تسجيل الدخول الآمن إلى المنصة.\n\n"
            "⚠️ تسجيل الدخول ومحرك حل التدريبات لم يتم ربطهما بعد."
        )


async def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN is missing")

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(buttons))

    print("QUREO META IS RUNNING!")
    await app.initialize()
    await app.start()
    await app.updater.start_polling()
    await __import__("asyncio").Event().wait()


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
