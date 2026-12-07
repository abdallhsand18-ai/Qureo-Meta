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

QUREO = "https://me-portal.qureo.education/"
SPX = "https://egy.app.spx-learning-square.com/login"

MANIFEST_URL = (
    "https://me-portal.qureo.education/"
    "assets/manifest-0a4c9b4f.js"
)

CHROME_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)

logger = logging.getLogger(__name__)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    keyboard = [
        [
            InlineKeyboardButton("حكومي عربي 🇪🇬", callback_data="school_ar"),
            InlineKeyboardButton("لغات 🌍", callback_data="school_en"),
        ]
    ]

    await update.message.reply_text(
        "أهلاً بك في Qureo Meta 🤖\n\nاختر نوع المدرسة:",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):

    query = update.callback_query
    await query.answer()

    data = query.data

    if data.startswith("school_"):

        context.user_data["school"] = data

        keyboard = [
            [
                InlineKeyboardButton("أولى ثانوي", callback_data="grade_1"),
                InlineKeyboardButton("تانية ثانوي", callback_data="grade_2"),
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
                        callback_data="course_js1",
                    )
                ]
            ]
        else:
            courses = [
                [
                    InlineKeyboardButton(
                        "JavaScript - 54 فصل",
                        callback_data="course_js2",
                    )
                ],
                [
                    InlineKeyboardButton(
                        "Python - 25 فصل",
                        callback_data="course_py",
                    )
                ],
                [
                    InlineKeyboardButton(
                        "الثقافة المالية - 134 درس",
                        callback_data="course_finance",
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
                    url=QUREO,
                )
            ],
            [
                InlineKeyboardButton(
                    "فتح SPX",
                    url=SPX,
                )
            ],
            [
                InlineKeyboardButton(
                    "فحص QUREO",
                    callback_data="inspect_qureo",
                )
            ],
        ]

        await query.edit_message_text(
            "تم اختيار الكورس بنجاح ✅\n\n"
            "اضغط تسجيل الدخول للتعلّم لفتح صفحة QUREO.",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )

    elif data == "inspect_qureo":

        await query.message.reply_text(
            "استخدم الأمر /inspect لفحص الموقع."
        )


async def testbrowser(update: Update, context: ContextTypes.DEFAULT_TYPE):

    await update.message.reply_text("جارٍ اختبار صفحة QUREO...")

    browser = None

    try:
        async with async_playwright() as p:

            browser = await p.chromium.launch(headless=True)

            page = await browser.new_page(
                user_agent=CHROME_UA,
                viewport={"width": 1365, "height": 900},
                locale="en-US",
            )

            response = await page.goto(
                QUREO,
                wait_until="domcontentloaded",
                timeout=60000,
            )

            await page.wait_for_timeout(5000)

            status = response.status if response else "غير معروف"

            await update.message.reply_text(
                "✅ انتهى اختبار المتصفح\n\n"
                f"العنوان: {await page.title()}\n"
                f"HTTP: {status}\n"
                f"الرابط: {page.url}\n"
                f"User-Agent: {CHROME_UA[:70]}..."
            )

    except Exception as e:
        logger.exception("Browser test failed")
        await update.message.reply_text(
            f"❌ فشل الاختبار:\n{str(e)[:1200]}"
        )

    finally:
        if browser:
            await browser.close()


async def inspect(update: Update, context: ContextTypes.DEFAULT_TYPE):

    await update.message.reply_text(
        "🔍 جاري اختبار QUREO بطريقتين...\n"
        "قد يستغرق الفحص بعض الوقت."
    )

    browser = None
    report = []

    try:
        async with async_playwright() as p:

            # الاختبار الأول: طلب مباشر مع ترويسات متصفح
            report.extend([
                "===== 1. الطلب المباشر =====",
            ])

            try:
                request_context = await p.request.new_context(
                    user_agent=CHROME_UA,
                    extra_http_headers={
                        "Accept": (
                            "text/javascript, application/javascript, "
                            "*/*;q=0.8"
                        ),
                        "Referer": QUREO,
                    },
                    timeout=60000,
                )

                direct_response = await request_context.get(
                    MANIFEST_URL
                )

                direct_headers = direct_response.headers
                direct_body = await direct_response.text()

                report.extend([
                    f"HTTP: {direct_response.status}",
                    f"Content-Type: {direct_headers.get('content-type', 'unknown')}",
                    f"Server: {direct_headers.get('server', 'unknown')}",
                    f"Final URL: {direct_response.url}",
                    f"JavaScript: {'نعم' if 'window.__remixManifest' in direct_body else 'لا'}",
                    f"بداية المحتوى: {direct_body[:200].replace(chr(10), ' ')}",
                ])

                await request_context.dispose()

            except Exception as e:
                report.append(f"فشل الطلب المباشر: {str(e)[:250]}")

            # الاختبار الثاني: متصفح Chromium بإعدادات Chrome
            report.extend([
                "",
                "===== 2. Chromium بإعدادات Chrome =====",
            ])

            browser = await p.chromium.launch(headless=True)

            context_browser = await browser.new_context(
                user_agent=CHROME_UA,
                viewport={"width": 1365, "height": 900},
                locale="en-US",
                timezone_id="Africa/Cairo",
                extra_http_headers={
                    "Accept-Language": "en-US,en;q=0.9",
                },
            )

            page = await context_browser.new_page()

            script_responses = []
            failed_requests = []
            console_errors = []
            page_errors = []

            page.on(
                "response",
                lambda response: script_responses.append(response)
                if response.request.resource_type == "script"
                else None,
            )

            page.on(
                "requestfailed",
                lambda request: failed_requests.append(
                    f"{request.url}: {request.failure}"
                ),
            )

            page.on(
                "console",
                lambda message: console_errors.append(message.text)
                if message.type == "error"
                else None,
            )

            page.on(
                "pageerror",
                lambda error: page_errors.append(str(error)),
            )

            response = await page.goto(
                QUREO,
                wait_until="domcontentloaded",
                timeout=60000,
            )

            await page.wait_for_timeout(8000)

            report.extend([
                f"HTTP الصفحة: {response.status if response else 'غير معروف'}",
                f"العنوان: {await page.title()}",
                f"الرابط: {page.url}",
                f"عدد ملفات Scripts: {len(script_responses)}",
            ])

            for script in script_responses[:8]:

                try:
                    body = await script.text()
                    headers = script.headers

                    is_js = (
                        "window.__remixManifest" in body
                        or "javascript" in headers.get(
                            "content-type", ""
                        ).lower()
                    )

                    report.extend([
                        "",
                        "--- ملف ---",
                        f"الرابط: {script.url}",
                        f"HTTP: {script.status}",
                        f"Content-Type: {headers.get('content-type', 'unknown')}",
                        f"JavaScript محتمل: {is_js}",
                        f"بداية المحتوى: {body[:180].replace(chr(10), ' ')}",
                    ])

                except Exception as e:
                    report.append(f"خطأ قراءة الملف: {str(e)[:150]}")

            report.extend([
                "",
                "===== 3. الأخطاء =====",
                f"عدد الطلبات الفاشلة: {len(failed_requests)}",
                f"عدد أخطاء Console: {len(console_errors)}",
                f"عدد أخطاء الصفحة: {len(page_errors)}",
            ])

            for item in failed_requests[:3]:
                report.append(f"طلب فاشل: {item[:250]}")

            for item in console_errors[:3]:
                report.append(f"Console: {item[:250]}")

            for item in page_errors[:3]:
                report.append(f"Page Error: {item[:250]}")

            await context_browser.close()

        message = "\n".join(report)

        for i in range(0, len(message), 3500):
            await update.message.reply_text(message[i:i + 3500])

    except Exception as e:
        logger.exception("QUREO inspection failed")

        await update.message.reply_text(
            f"❌ خطأ أثناء الفحص:\n{str(e)[:1000]}"
        )

    finally:
        if browser:
            await browser.close()


def main():

    if not TOKEN:
        raise RuntimeError(
            "BOT_TOKEN غير موجود في متغيرات البيئة."
        )

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("testbrowser", testbrowser))
    app.add_handler(CommandHandler("inspect", inspect))

    app.add_handler(CallbackQueryHandler(button_handler))

    logger.info("Qureo Meta bot started")

    app.run_polling()


if __name__ == "__main__":
    main()
