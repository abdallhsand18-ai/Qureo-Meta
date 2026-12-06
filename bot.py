import os
import sqlite3
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, ContextTypes, filters

TOKEN = os.getenv("BOT_TOKEN") or os.getenv("TELEGRAM_BOT_TOKEN") or os.getenv("TOKEN")
DB_PATH = os.getenv("DB_PATH", "/data/qureo_meta.sqlite3")
QUREO_URL = "https://me-portal.qureo.education/"
SPX_URL = "https://egy.app.spx-learning-square.com/dashboard"

if not TOKEN:
    raise RuntimeError("Set BOT_TOKEN in FadeHost Environment variables.")

def database():
    os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)
    con = sqlite3.connect(DB_PATH)
    con.execute("""CREATE TABLE IF NOT EXISTS progress (
        telegram_id INTEGER, course TEXT, item TEXT, completed_at TEXT,
        PRIMARY KEY (telegram_id, course, item))""")
    con.commit()
    return con

def home_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🎓 أولى ثانوي — QUREO", callback_data="first")],
        [InlineKeyboardButton("🎓 تانية ثانوي", callback_data="second")],
        [InlineKeyboardButton("💰 الثقافة المالية — SPX", callback_data="finance")],
        [InlineKeyboardButton("🔐 الخصوصية والمساعدة", callback_data="privacy")],
    ])

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text(
        "أهلاً بيك في Qureo Meta 🌟\nاختار الصف أو المادة.\n\n"
        "سجّل الدخول على المنصة الرسمية بنفسك؛ ما تبعتش كلمة المرور أو كود الطالب في الشات.",
        reply_markup=home_keyboard())

async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    d = q.data

    if d == "first":
        context.user_data["course"] = "أولى ثانوي QUREO"
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("🌐 فتح منصة QUREO", url=QUREO_URL)],
            [InlineKeyboardButton("📚 سؤال تدريبي", callback_data="ask:first")],
            [InlineKeyboardButton("🔙 القائمة الرئيسية", callback_data="home")]])
        await q.edit_message_text(
            "اخترت أولى ثانوي. افتح QUREO وسجّل الدخول بنفسك، ثم ارجع هنا لو محتاج مساعدة في تدريب.",
            reply_markup=kb)
    elif d == "second":
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("🟨 JavaScript", callback_data="js")],
            [InlineKeyboardButton("🐍 Python", callback_data="py")],
            [InlineKeyboardButton("🔙 القائمة الرئيسية", callback_data="home")]])
        await q.edit_message_text("تانية ثانوي — اختار اللغة:", reply_markup=kb)
    elif d in ("js", "py"):
        context.user_data["course"] = "JavaScript" if d == "js" else "Python"
        context.user_data["awaiting_question"] = True
        await q.edit_message_text("ابعت نص سؤال تدريبي أو جزء الكود (من غير بيانات دخول).")
    elif d == "finance":
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("🌐 فتح منصة SPX", url=SPX_URL)],
            [InlineKeyboardButton("📚 سؤال تدريبي", callback_data="ask:finance")],
            [InlineKeyboardButton("🔙 القائمة الرئيسية", callback_data="home")]])
        await q.edit_message_text("اخترت الثقافة المالية. افتح منصة SPX وسجّل الدخول بنفسك.", reply_markup=kb)
    elif d.startswith("ask:"):
        context.user_data["course"] = d.split(":", 1)[1]
        context.user_data["awaiting_question"] = True
        await q.edit_message_text("ابعت نص السؤال التدريبي فقط، من غير اسم مستخدم أو كلمة مرور.")
    elif d == "privacy":
        await q.edit_message_text(
            "🔐 الخصوصية: لا ترسل اسم المستخدم أو كلمة المرور أو كود الطالب للبوت. "
            "الدخول يتم على الموقع الرسمي. هذه النسخة لا تسجل الدخول آليًا ولا تدّعي إتمام الدروس. "
            "يمكنها استقبال سؤال تدريبي؛ ربط محرك الشرح ومتابعة التقدم الحقيقي يحتاجان تكاملًا معتمدًا من المنصة.",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 الرئيسية", callback_data="home")]]))
    elif d == "home":
        context.user_data.clear()
        await q.edit_message_text("القائمة الرئيسية:", reply_markup=home_keyboard())

async def receive_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if context.user_data.get("awaiting_question"):
        context.user_data["last_question"] = update.message.text[:4000]
        await update.message.reply_text(
            "وصل السؤال 👍 لكن محرك تحليل الأسئلة غير مربوط في هذه النسخة، لذلك لن أخمّن إجابة. "
            "سنضيفه بعد اختيار خدمة شرح وربطها.")
    else:
        await update.message.reply_text("اكتب /start لعرض القائمة. لا ترسل بيانات تسجيل الدخول.")

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("اكتب /start لعرض الأقسام. لا ترسل بيانات الدخول في المحادثة.")

def main():
    con = database()
    con.close()
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CallbackQueryHandler(buttons))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, receive_text))
    print("QUREO META IS RUNNING")
    app.run_polling()

if __name__ == "__main__":
    main()
