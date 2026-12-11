import asyncio
import logging
import os
import re
from typing import Dict, Any

from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ContextTypes,
    filters,
)
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeoutError


# =========================================================
# Qureo Meta - Telegram bot
# Required environment variable: BOT_TOKEN
# =========================================================

TOKEN = os.getenv("BOT_TOKEN")

QUREO = "https://me-portal.qureo.education/login"
SPX = "https://egy.app.spx-learning-square.com/login"

ANDROID_USER_AGENT = (
    "Mozilla/5.0 (Linux; Android 10; K) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Mobile Safari/537.36"
)

# Keep live browser sessions in memory only.
# Passwords are never written to files, databases, or logs.
SESSIONS: Dict[int, Dict[str, Any]] = {}

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("telegram").setLevel(logging.WARNING)
logger = logging.getLogger("qureo_meta")


SCHOOL_NAMES = {
    "school_ar": "حكومي عربي 🇪🇬",
    "school_en": "لغات 🌍",
}

COURSE_NAMES = {
    "course_js1": "JavaScript - أولى ثانوي",
    "course_js2": "JavaScript - تانية ثانوي",
    "course_py": "Python - تانية ثانوي",
    "course_finance": "الثقافة المالية - تانية ثانوي",
}


def is_private(update: Update) -> bool:
    return bool(
        update.effective_chat
        and update.effective_chat.type == "private"
    )


def main_menu_keyboard():
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("🚀 البداية", callback_data="restart"),
            InlineKeyboardButton("🧹 إنهاء الجلسة", callback_data="close_session"),
        ],
    ])


def home_keyboard():
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("🏫 حكومي عربي 🇪🇬", callback_data="school_ar"),
            InlineKeyboardButton("🌍 لغات", callback_data="school_en"),
        ],
    ])


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_private(update):
        await update.effective_message.reply_text(
            "🔒 من فضلك استخدم البوت في محادثة خاصة لحماية بيانات حسابك."
        )
        return

    context.user_data.clear()
    await update.effective_message.reply_text(
        "╔════════════════════╗\n"
        "     ✨ *QUREO META* 🤖\n"
        "╚════════════════════╝\n\n"
        "🎓 مساعدك للوصول إلى منصات التعلم\n"
        "📚 اختر نوع المدرسة للمتابعة:",
        reply_markup=home_keyboard(),
        parse_mode="Markdown",
    )


async def show_grade(query):
    keyboard = [
        [
            InlineKeyboardButton("📘 أولى ثانوي", callback_data="grade_1"),
            InlineKeyboardButton("📗 تانية ثانوي", callback_data="grade_2"),
        ],
        [InlineKeyboardButton("↩️ رجوع", callback_data="back_school")],
    ]
    await query.edit_message_text(
        "🎓 *اختيار الصف الدراسي*\n\n"
        "حدد الصف الدراسي لعرض المواد المتاحة:",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown",
    )


async def show_courses(query, grade):
    if grade == "grade_1":
        rows = [[
            InlineKeyboardButton(
                "💻 JavaScript · أولى ثانوي",
                callback_data="course_js1",
            )
        ]]
    else:
        rows = [
            [InlineKeyboardButton("💻 JavaScript · تانية ثانوي", callback_data="course_js2")],
            [InlineKeyboardButton("🐍 Python · تانية ثانوي", callback_data="course_py")],
            [InlineKeyboardButton("💰 الثقافة المالية · SPX", callback_data="course_finance")],
        ]

    rows.append([InlineKeyboardButton("↩️ رجوع", callback_data="back_grade")])
    await query.edit_message_text(
        "📚 *المواد الدراسية*\n\n"
        "اختر المادة التي تريد فتحها:",
        reply_markup=InlineKeyboardMarkup(rows),
        parse_mode="Markdown",
    )


async def ask_username(message, context):
    context.user_data["credential_step"] = "username"
    await message.reply_text(
        "🔐 *تسجيل الدخول إلى QUREO*\n\n"
        "اكتب اسم المستخدم الخاص بحسابك الآن.\n"
        "📌 أرسل البيانات في هذه المحادثة الخاصة فقط.",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("❌ إلغاء", callback_data="cancel_login")]
        ]),
    )


async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data

    if not is_private(update):
        await query.edit_message_text("🔒 استخدم البوت في محادثة خاصة.")
        return

    if data == "restart":
        context.user_data.clear()
        await query.edit_message_text(
            "✨ *QUREO META* 🤖\n\n🏫 اختر نوع المدرسة:",
            reply_markup=home_keyboard(),
            parse_mode="Markdown",
        )
        return

    if data == "back_school":
        await query.edit_message_text(
            "اختر نوع المدرسة:",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("🏫 حكومي عربي", callback_data="school_ar"),
                InlineKeyboardButton("🌍 لغات", callback_data="school_en"),
            ]]),
        )
        return

    if data == "back_grade":
        await show_grade(query)
        return

    if data == "cancel_login":
        context.user_data.pop("credential_step", None)
        context.user_data.pop("username", None)
        await query.edit_message_text(
            "تم إلغاء تسجيل الدخول. يمكنك البدء من جديد.",
            reply_markup=main_menu_keyboard(),
        )
        return

    if data == "close_session":
        await close_user_session(update.effective_user.id)
        context.user_data.pop("credential_step", None)
        context.user_data.pop("username", None)
        await query.edit_message_text(
            "🧹 تم إنهاء جلسة المتصفح وحذف بيانات الجلسة المؤقتة.",
            reply_markup=main_menu_keyboard(),
        )
        return

    if data.startswith("school_"):
        context.user_data["school"] = data
        await show_grade(query)
        return

    if data.startswith("grade_"):
        context.user_data["grade"] = data
        await show_courses(query, data)
        return

    if data.startswith("course_"):
        context.user_data["course"] = data
        await query.edit_message_text(
            "✅ *تم اختيار الكورس*\n\n"
            f"🏫 المدرسة: {SCHOOL_NAMES.get(context.user_data.get('school'), 'غير محدد')}\n"
            f"🎓 الصف: {'أولى ثانوي' if context.user_data.get('grade') == 'grade_1' else 'تانية ثانوي'}\n"
            f"📚 الكورس: {COURSE_NAMES.get(data, data)}\n\n"
            "اضغط للمتابعة وتسجيل الدخول:",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🔐 تسجيل الدخول إلى QUREO", callback_data="begin_login")],
                [InlineKeyboardButton("🌐 فتح SPX", url=SPX)],
                [InlineKeyboardButton("↩️ اختيار كورس آخر", callback_data="back_grade")],
            ]),
            parse_mode="Markdown",
        )
        return

    if data == "begin_login":
        await ask_username(query.message, context)
        return


async def credential_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_private(update):
        return

    message = update.effective_message
    user_id = update.effective_user.id
    step = context.user_data.get("credential_step")

    if not step:
        await message.reply_text("اكتب /start للبدء.")
        return

    value = (message.text or "").strip()
    if not value:
        await message.reply_text("الرسالة فارغة. حاول مرة أخرى.")
        return

    if step == "username":
        if len(value) > 200:
            await message.reply_text("اسم المستخدم طويل جدًا. أعد إدخاله.")
            return

        context.user_data["username"] = value
        context.user_data["credential_step"] = "password"
        await message.reply_text(
            "🔑 تمام. اكتب كلمة مرور حساب QUREO الآن.\n\n"
            "⚠️ لا تستخدم كلمة مرور تستعملها في مواقع أخرى. "
            "سيحاول البوت حذف رسالة كلمة المرور بعد استلامها."
        )
        return

    if step == "password":
        password = value

        # Best-effort deletion so the password is not left visible in chat.
        try:
            await message.delete()
        except Exception:
            logger.warning("Could not delete password message for user session.")

        username = context.user_data.pop("username", None)
        context.user_data.pop("credential_step", None)

        if not username:
            await message.reply_text("انتهت خطوة اسم المستخدم. ابدأ من جديد باستخدام /start.")
            return

        status_message = await message.reply_text(
            "⏳ جاري فتح QUREO وتجربة تسجيل الدخول...\n"
            "قد يستغرق ذلك بعض الوقت."
        )

        try:
            selected_course = context.user_data.get("course")
            result = await login_to_qureo(
                user_id, username, password, selected_course
            )
            if result["ok"]:
                await status_message.edit_text(
                    "✅ *تم الوصول إلى صفحة حساب QUREO*\n\n"
                    "📚 الكورس المختار: "
                    f"{COURSE_NAMES.get(context.user_data.get('course'), 'غير محدد')}\n\n"
                    f"المتصفح المستخدم: {result.get('browser', 'غير معروف')}\\n"
                    "تم الاحتفاظ بجلسة المتصفح مؤقتًا في ذاكرة البوت.\n"
                    "الخطوة التالية هي فحص واجهة الكورس والفصل لتحديد عناصره الفعلية.",
                    parse_mode="Markdown",
                    reply_markup=main_menu_keyboard(),
                )
            else:
                await status_message.edit_text(
                    "⚠️ لم أتمكن من تأكيد تسجيل الدخول.\n\n"
                    f"السبب: {result['reason']}\n\n"
                    "تأكد من البيانات، وإذا ظهرت حماية تحقق أو CAPTCHA "
                    "أكملها يدويًا على المنصة؛ البوت لا يتجاوز أنظمة الحماية.",
                    reply_markup=main_menu_keyboard(),
                )
        except Exception:
            logger.exception("QUREO login flow failed (credentials omitted)")
            await status_message.edit_text(
                "❌ حصل خطأ أثناء الاتصال بـ QUREO. "
                "راجع سجلات الاستضافة، وتأكد من عدم تسجيل أي بيانات دخول."
            )
        finally:
            # Drop the local reference as soon as the login attempt completes.
            password = None


async def login_to_qureo(
    user_id: int,
    username_value: str,
    password_value: str,
    selected_course: str | None = None,
):
    # Close an older browser session for this Telegram user.
    await close_user_session(user_id)

    playwright = await async_playwright().start()
    browser = None
    context = None
    page = None

    # Try each installed browser engine in order. A failure in one engine
    # should not prevent the bot from trying the next one.
    browser_attempts = [
        ("Chromium", playwright.chromium, {}),
        ("Google Chrome", playwright.chromium, {"channel": "chrome"}),
        ("Firefox", playwright.firefox, {}),
        ("WebKit", playwright.webkit, {}),
    ]
    browser_errors = []

    try:
        for browser_name, browser_engine, launch_options in browser_attempts:
            candidate_browser = None
            candidate_context = None
            try:
                candidate_browser = await browser_engine.launch(
                    headless=True, **launch_options
                )
                candidate_context = await candidate_browser.new_context(
                    viewport={"width": 1365, "height": 900},
                    locale="en-US",
                    user_agent=ANDROID_USER_AGENT,
                )
                browser = candidate_browser
                context = candidate_context
                logger.info("Browser started successfully: %s", browser_name)
                break
            except Exception as browser_error:
                browser_errors.append(
                    f"{browser_name}: {type(browser_error).__name__}: "
                    f"{str(browser_error)[:250]}"
                )
                logger.warning(
                    "Browser %s failed; trying next browser. Error: %s",
                    browser_name,
                    type(browser_error).__name__,
                )
                if candidate_context:
                    try:
                        await candidate_context.close()
                    except Exception:
                        pass
                if candidate_browser:
                    try:
                        await candidate_browser.close()
                    except Exception:
                        pass

        if browser is None or context is None:
            await playwright.stop()
            return {
                "ok": False,
                "reason": (
                    "تعذر تشغيل كل المتصفحات المثبتة. "
                    + " | ".join(browser_errors)
                ),
            }

        page = await context.new_page()

        # SPX is the separate entry point described for Financial Culture.
        # Other QUREO courses start from the QUREO portal.
        entry_url = SPX if selected_course == "course_finance" else QUREO
        response = await page.goto(
            entry_url,
            wait_until="domcontentloaded",
            timeout=60000,
        )
        await page.wait_for_timeout(3500)

        if response and response.status >= 400:
            await context.close()
            await browser.close()
            await playwright.stop()
            return {"ok": False, "reason": f"صفحة QUREO رجعت HTTP {response.status}."}

        # Find the learning-login entry point.
        learning_button = page.get_by_role(
            "button",
            name=re.compile(
                r"Go to Learning Login|انتقل إلى تسجيل الدخول للتعلّم",
                re.IGNORECASE,
            ),
        )
        if await learning_button.count() == 0:
            learning_button = page.get_by_text(
                re.compile(
                    r"Go to Learning Login|انتقل إلى تسجيل الدخول للتعلّم",
                    re.IGNORECASE,
                )
            )

        if await learning_button.count() > 0:
            await learning_button.first.click(timeout=15000)
            await page.wait_for_timeout(2500)

        # Discover visible form fields instead of assuming fixed IDs.
        visible_inputs = page.locator("input:visible")
        input_count = await visible_inputs.count()
        username_field = None
        password_field = None
        field_summary = []

        for index in range(min(input_count, 20)):
            field = visible_inputs.nth(index)
            try:
                field_type = (await field.get_attribute("type") or "text").lower()
                field_name = await field.get_attribute("name") or ""
                field_id = await field.get_attribute("id") or ""
                placeholder = await field.get_attribute("placeholder") or ""
                aria_label = await field.get_attribute("aria-label") or ""
                # Only metadata is collected; never read or log entered values.
                field_summary.append(
                    f"type={field_type}, name={field_name[:40]}, "
                    f"id={field_id[:40]}, placeholder={placeholder[:40]}, "
                    f"label={aria_label[:40]}"
                )
                if field_type == "password" and password_field is None:
                    password_field = field
                elif field_type not in ("hidden", "submit", "button", "checkbox", "radio") and username_field is None:
                    username_field = field
            except Exception:
                continue

        if username_field is None or password_field is None:
            try:
                page_title = await page.title()
            except Exception:
                page_title = "غير معروف"
            try:
                visible_text = (await page.locator("body").inner_text())[:1200]
            except Exception:
                visible_text = "لا يوجد نص قابل للقراءة"
            diagnostic = (
                f"العنوان: {page_title[:120]} | الرابط: {page.url[:250]} | "
                f"الحقول الظاهرة: {field_summary or 'لا توجد حقول'} | "
                f"النص الظاهر: {visible_text[:500]}"
            )
            await context.close()
            await browser.close()
            await playwright.stop()
            return {
                "ok": False,
                "reason": (
                    "لم أتعرف تلقائيًا على حقلي اسم المستخدم وكلمة المرور. "
                    "قد تكون صفحة الدخول داخل إطار أو لم تكتمل. "
                    "تفاصيل الفحص: " + diagnostic
                ),
            }

        await username_field.fill(username_value)
        await password_field.fill(password_value)

        # Submit through Enter; do not guess a submit selector.
        await password_field.press("Enter")
        try:
            await page.wait_for_load_state("domcontentloaded", timeout=20000)
        except PlaywrightTimeoutError:
            pass
        await page.wait_for_timeout(5000)

        current_url = page.url.lower()
        body_text = (await page.locator("body").inner_text())[:5000].lower()

        # Conservative success detection: URL changed away from login, and
        # credential form is no longer visible. Never claim success otherwise.
        login_form_visible = (
            await username_field.count() > 0
            and await password_field.count() > 0
            and await username_field.first.is_visible()
            and await password_field.first.is_visible()
        )

        failure_words = [
            "invalid", "incorrect", "wrong password",
            "ユーザー名またはパスワード", "اسم المستخدم أو كلمة المرور",
            "كلمة المرور غير صحيحة", "بيانات الدخول غير صحيحة",
        ]
        if any(word in body_text for word in failure_words):
            await context.close()
            await browser.close()
            await playwright.stop()
            return {"ok": False, "reason": "المنصة أظهرت أن بيانات الدخول غير صحيحة."}

        if login_form_visible or "login" in current_url:
            await context.close()
            await browser.close()
            await playwright.stop()
            return {
                "ok": False,
                "reason": "ما زالت صفحة تسجيل الدخول ظاهرة؛ لم يتم تأكيد الدخول.",
            }

        # Financial Culture landing page has two choices in the supplied
        # walkthrough. Click only the exact "ابدأ"/"Start" control, never "لعبة".
        if selected_course == "course_finance":
            start_button = page.get_by_role(
                "button", name=re.compile(r"^\\s*(ابدأ|Start)\\s*$", re.IGNORECASE)
            )
            if await start_button.count() > 0:
                await start_button.first.click(timeout=10000)
                await page.wait_for_timeout(2000)

        SESSIONS[user_id] = {
            "playwright": playwright,
            "browser": browser,
            "context": context,
            "page": page,
            "browser_name": browser_name,
        }
        return {"ok": True, "url": page.url, "browser": browser_name}

    except Exception:
        if context:
            try:
                await context.close()
            except Exception:
                pass
        if browser:
            try:
                await browser.close()
            except Exception:
                pass
        try:
            await playwright.stop()
        except Exception:
            pass
        raise


async def close_user_session(user_id: int):
    session = SESSIONS.pop(user_id, None)
    if not session:
        return

    for key in ("context", "browser"):
        item = session.get(key)
        if item:
            try:
                await item.close()
            except Exception:
                pass

    playwright = session.get("playwright")
    if playwright:
        try:
            await playwright.stop()
        except Exception:
            pass


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE):
    logger.error(
        "Unhandled Telegram update error",
        exc_info=context.error,
    )


async def post_shutdown(application: Application):
    for user_id in list(SESSIONS.keys()):
        await close_user_session(user_id)


def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN غير موجود في متغيرات البيئة.")

    app = (
        Application.builder()
        .token(TOKEN)
        .post_shutdown(post_shutdown)
        .build()
    )

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("cancel", start))
    app.add_handler(CallbackQueryHandler(button_handler))
    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, credential_handler)
    )
    app.add_error_handler(error_handler)

    logger.info("Qureo Meta bot started")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
