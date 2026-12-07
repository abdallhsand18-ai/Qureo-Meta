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


logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)

logger = logging.getLogger(__name__)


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
        "أهلاً بك في Qureo Meta 🤖\n\n"
        "اختر نوع المدرسة:",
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
            "اضغط تسجيل الدخول للتعلّم لفتح صفحة QUREO.",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )

    elif data == "inspect_qureo":

        await query.message.reply_text(
            "استخدم الأمر /inspect لفحص الموقع."
        )


async def testbrowser(update: Update, context: ContextTypes.DEFAULT_TYPE):

    await update.message.reply_text(
        "جارٍ اختبار صفحة QUREO..."
    )

    browser = None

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
                "✅ انتهى اختبار صفحة QUREO\n\n"
                f"عنوان الصفحة: {await page.title()}\n"
                f"حالة الاتصال: {status}\n"
                f"الرابط الحالي: {page.url}"
            )

            await update.message.reply_text(result)

    except Exception as e:

        logger.exception("Browser test failed")

        await update.message.reply_text(
            f"❌ فشل اختبار المتصفح:\n{str(e)[:1500]}"
        )

    finally:

        if browser:
            await browser.close()


async def inspect(update: Update, context: ContextTypes.DEFAULT_TYPE):

    await update.message.reply_text(
        "🔍 بفحص تحميل ملفات QUREO...\n"
        "انتظر حتى ينتهي الفحص."
    )

    browser = None

    try:

        async with async_playwright() as p:

            browser = await p.chromium.launch(headless=True)

            page = await browser.new_page(
                viewport={"width": 1365, "height": 900}
            )

            script_responses = []

            async def capture(response):

                if response.request.resource_type == "script":
                    script_responses.append(response)

            page.on("response", capture)

            # الطلب المباشر للـ Manifest

            direct_result = None

            try:

                direct_response = await page.request.get(
                    MANIFEST_URL,
                    timeout=60000
                )

                direct_headers = direct_response.headers
                direct_body = await direct_response.text()

                direct_result = {
                    "status": direct_response.status,
                    "content_type": direct_headers.get(
                        "content-type", "unknown"
                    ),
                    "server": direct_headers.get(
                        "server", "unknown"
                    ),
                    "body": direct_body[:300].replace("\n", " "),
                    "is_javascript": (
                        "window.__remixManifest" in direct_body
                        or "javascript" in direct_headers.get(
                            "content-type", ""
                        ).lower()
                    )
                }

            except Exception as error:

                direct_result = {
                    "error": str(error)[:300]
                }

            # تحميل الصفحة داخل Chromium

            response = await page.goto(
                QUREO,
                wait_until="domcontentloaded",
                timeout=60000
            )

            await page.wait_for_timeout(8000)

            result = [
                "✅ تقرير مقارنة تحميل QUREO",
                "",
                "--- الطلب المباشر من الاستضافة ---",
            ]

            if "error" in direct_result:

                result.append(
                    f"فشل الطلب المباشر: {direct_result['error']}"
                )

            else:

                result.extend([
                    f"HTTP: {direct_result['status']}",
                    f"Content-Type: {direct_result['content_type']}",
                    f"Server: {direct_result['server']}",
                    f"JavaScript محتمل: {direct_result['is_javascript']}",
                    f"بداية المحتوى: {direct_result['body']}",
                ])

            result.extend([
                "",
                "--- تحميل الصفحة داخل Chromium ---",
                f"HTTP الصفحة: {response.status if response else 'غير معروف'}",
                f"العنوان: {await page.title()}",
                f"الرابط: {page.url}",
                f"عدد استجابات Scripts: {len(script_responses)}",
            ])

            for script_response in script_responses[:10]:

                try:

                    body = await script_response.text()

                    body = (
                        body[:300]
                        .replace("\n", " ")
                        .replace("\r", " ")
                    )

                    headers = script_response.headers

                    content_type = headers.get(
                        "content-type", "unknown"
                    )

                    is_html = (
                        "<!DOCTYPE html" in body.upper()
                        or "<HTML" in body.upper()
                    )

                    result.extend([
                        "",
                        "--------------------",
                        f"الرابط: {script_response.url}",
                        f"HTTP: {script_response.status}",
                        f"Content-Type: {content_type}",
                        f"Server: {headers.get('server', 'unknown')}",
                        f"هل المحتوى HTML؟ {is_html}",
                        f"بداية المحتوى: {body}",
                    ])

                except Exception as error:

                    result.append(
                        f"تعذر قراءة الاستجابة: {str(error)[:150]}"
                    )

            message = "\n".join(result)

            for i in range(0, len(message), 3500):

                await update.message.reply_text(
                    message[i:i + 3500]
                )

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

    app.add_handler(
        CallbackQueryHandler(button_handler)
    )

    logger.info("Qureo Meta bot started")

    app.run_polling()


if __name__ == "__main__":
    main()
