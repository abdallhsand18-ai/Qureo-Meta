import os
import logging

from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)

from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
)

from playwright.async_api import async_playwright


TOKEN = os.getenv("BOT_TOKEN")

# صفحة تسجيل الدخول للتعلّم مباشرة
QUREO = "https://me-portal.qureo.education/login"

SPX = "https://egy.app.spx-learning-square.com/login"


logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)

logger = logging.getLogger(__name__)


# =====================================
# START
# =====================================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    keyboard = [
        [
            InlineKeyboardButton(
                "حكومي عربي 🇪🇬",
                callback_data="school_ar"
            ),
            InlineKeyboardButton(
                "لغات 🌍",
                callback_data="school_en"
            ),
        ]
    ]

    await update.message.reply_text(
        "أهلاً بك في Qureo Meta 🤖\n\nاختر نوع المدرسة:",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


# =====================================
# BUTTON HANDLER
# =====================================

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):

    query = update.callback_query
    await query.answer()

    data = query.data

    if data.startswith("school_"):

        context.user_data["school"] = data

        keyboard = [
            [
                InlineKeyboardButton(
                    "أولى ثانوي",
                    callback_data="grade_1"
                ),
                InlineKeyboardButton(
                    "تانية ثانوي",
                    callback_data="grade_2"
                ),
            ]
        ]

        await query.edit_message_text(
            "اختر الصف الدراسي:",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )

    elif data.startswith("grade_"):

        context.user_data["grade"] = data

        if data == "grade_1":

            courses = [
                [
                    InlineKeyboardButton(
                        "JavaScript - 42 فصل",
                        callback_data="course_js1"
                    )
                ]
            ]

        else:

            courses = [
                [
                    InlineKeyboardButton(
                        "JavaScript - 54 فصل",
                        callback_data="course_js2"
                    )
                ],
                [
                    InlineKeyboardButton(
                        "Python - 25 فصل",
                        callback_data="course_py"
                    )
                ],
                [
                    InlineKeyboardButton(
                        "الثقافة المالية - 134 درس",
                        callback_data="course_finance"
                    )
                ],
            ]

        await query.edit_message_text(
            "اختر الكورس:",
            reply_markup=InlineKeyboardMarkup(courses),
        )

    elif data.startswith("course_"):

        context.user_data["course"] = data

        keyboard = [
            [
                InlineKeyboardButton(
                    "تسجيل الدخول للتعلّم 📚",
                    url=QUREO
                )
            ],
            [
                InlineKeyboardButton(
                    "فتح SPX",
                    url=SPX
                )
            ],
            [
                InlineKeyboardButton(
                    "فحص QUREO",
                    callback_data="inspect_qureo"
                )
            ],
        ]

        await query.edit_message_text(
            "تم اختيار الكورس بنجاح ✅\n\n"
            "اضغط تسجيل الدخول للتعلّم لفتح صفحة QUREO الصحيحة.",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )

    elif data == "inspect_qureo":

        await query.message.reply_text(
            "استخدم الأمر /inspect لفحص الموقع."
        )


# =====================================
# TEST BROWSER
# =====================================

async def testbrowser(update: Update, context: ContextTypes.DEFAULT_TYPE):

    await update.message.reply_text(
        "جارٍ اختبار صفحة تسجيل الدخول..."
    )

    try:

        async with async_playwright() as p:

            browser = await p.chromium.launch(headless=True)

            page = await browser.new_page()

            response = await page.goto(
                QUREO,
                wait_until="domcontentloaded",
                timeout=60000,
            )

            await page.wait_for_timeout(5000)

            status = response.status if response else "غير معروف"

            result = (
                "✅ انتهى اختبار صفحة تسجيل الدخول\n\n"
                f"عنوان الصفحة: {await page.title()}\n"
                f"حالة الاتصال: {status}\n"
                f"الرابط الحالي: {page.url}"
            )

            await browser.close()

        await update.message.reply_text(result)

    except Exception as e:

        logger.exception("Browser test failed")

        await update.message.reply_text(
            f"❌ فشل اختبار المتصفح:\n{str(e)[:1500]}"
        )


# =====================================
# INSPECT QUREO
# =====================================

async def inspect(update: Update, context: ContextTypes.DEFAULT_TYPE):

    await update.message.reply_text(
        "🔍 بفحص صفحة تسجيل الدخول في QUREO...\n"
        "انتظر حتى ينتهي الفحص."
    )

    try:

        async with async_playwright() as p:

            browser = await p.chromium.launch(headless=True)

            page = await browser.new_page(
                viewport={
                    "width": 1365,
                    "height": 900
                }
            )

            script_responses = []
            console_errors = []
            failed_requests = []
            page_errors = []

            page.on(
                "response",
                lambda response: script_responses.append({
                    "url": response.url,
                    "status": response.status,
                    "type": response.request.resource_type,
                    "content_type": response.headers.get(
                        "content-type",
                        "unknown"
                    )
                })
                if response.request.resource_type == "script"
                else None
            )

            page.on(
                "console",
                lambda msg: console_errors.append(
                    msg.text[:400]
                )
                if msg.type == "error"
                else None
            )

            page.on(
                "pageerror",
                lambda error: page_errors.append(
                    str(error)[:400]
                )
            )

            page.on(
                "requestfailed",
                lambda request: failed_requests.append(
                    f"{request.method} {request.url[:250]} "
                    f"| {request.failure}"
                )
            )

            response = await page.goto(
                QUREO,
                wait_until="domcontentloaded",
                timeout=60000
            )

            await page.wait_for_timeout(8000)

            html = await page.content()

            scripts = await page.locator(
                "script"
            ).evaluate_all("""
                els => els.map(el => ({
                    src: el.src || "inline",
                    type: el.type || "classic"
                }))
            """)

            fields = await page.locator(
                "input"
            ).evaluate_all("""
                els => els.map(el => ({
                    type: el.type,
                    name: el.name,
                    placeholder: el.placeholder,
                    id: el.id
                }))
            """)

            buttons = await page.locator(
                "button"
            ).evaluate_all("""
                els => els.map(el => ({
                    text: (el.innerText || "").trim(),
                    type: el.type
                }))
            """)

            status = response.status if response else "غير معروف"

            result = [
                "✅ تقرير فحص صفحة تسجيل الدخول",
                f"HTTP: {status}",
                f"العنوان: {await page.title()}",
                f"الرابط: {page.url}",
                f"حجم HTML: {len(html)}",
                "\n--- حقول الإدخال ---"
            ]

            result.extend(
                [
                    f"النوع: {item['type']} | "
                    f"الاسم: {item['name']} | "
                    f"المعرف: {item['id']} | "
                    f"Placeholder: {item['placeholder']}"
                    for item in fields[:20]
                ] or ["لم يتم العثور على حقول إدخال."]
            )

            result.append("\n--- الأزرار ---")

            result.extend(
                [
                    f"{item['text']} | النوع: {item['type']}"
                    for item in buttons[:20]
                ] or ["لم يتم العثور على أزرار."]
            )

            result.append("\n--- ملفات JavaScript ---")

            result.extend(
                [
                    f"HTTP: {item['status']} | "
                    f"Content-Type: {item['content_type']}\n"
                    f"{item['url'][:250]}"
                    for item in script_responses[:20]
                ] or ["لم يتم تسجيل ملفات JavaScript."]
            )

            result.append("\n--- أخطاء JavaScript ---")

            result.extend(
                page_errors[:10]
                or ["لا توجد أخطاء JavaScript مسجلة."]
            )

            result.append("\n--- أخطاء Console ---")

            result.extend(
                console_errors[:10]
                or ["لا توجد أخطاء Console."]
            )

            result.append("\n--- الطلبات الفاشلة ---")

            result.extend(
                failed_requests[:10]
                or ["لا توجد طلبات فاشلة."]
            )

            await browser.close()

        message = "\n".join(result)

        for i in range(0, len(message), 3500):

            await update.message.reply_text(
                message[i:i + 3500]
            )

    except Exception as e:

        logger.exception("QUREO diagnostic failed")

        await update.message.reply_text(
            f"❌ حدث خطأ أثناء الفحص:\n{str(e)[:1000]}"
        )


# =====================================
# MAIN
# =====================================

def main():

    if not TOKEN:

        raise RuntimeError(
            "BOT_TOKEN غير موجود في متغيرات البيئة."
        )

    app = Application.builder().token(TOKEN).build()

    app.add_handler(
        CommandHandler("start", start)
    )

    app.add_handler(
        CommandHandler("testbrowser", testbrowser)
    )

    app.add_handler(
        CommandHandler("inspect", inspect)
    )

    app.add_handler(
        CallbackQueryHandler(button_handler)
    )

    logger.info("Qureo Meta bot started")

    app.run_polling()


if __name__ == "__main__":

    main()
