import os
import logging
import re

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
QUREO_LOGIN = "https://me-portal.qureo.education/login"
SPX = "https://egy.app.spx-learning-square.com/login"

MANIFEST_URL = (
    "https://me-portal.qureo.education/"
    "assets/manifest-0a4c9b4f.js"
)

ANDROID_USER_AGENT = (
    "Mozilla/5.0 (Linux; Android 10; K) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Mobile Safari/537.36"
)


logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)

# تقليل ظهور روابط طلبات تيليجرام التي قد تحتوي على التوكن في السجلات
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("telegram").setLevel(logging.WARNING)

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


async def open_learning_login(message):

    await message.reply_text(
        "🌐 جاري فتح متصفح QUREO...\n"
        "والبحث عن زر تسجيل الدخول للتعلّم."
    )

    browser = None

    try:

        async with async_playwright() as p:

            browser = await p.chromium.launch(headless=True)

            page = await browser.new_page(
                viewport={
                    "width": 1365,
                    "height": 900
                },
                locale="en-US",
            )

            response = await page.goto(
                QUREO_LOGIN,
                wait_until="domcontentloaded",
                timeout=60000,
            )

            await page.wait_for_timeout(5000)

            if response and response.status != 200:

                await message.reply_text(
                    f"❌ الموقع رجع HTTP {response.status}"
                )
                return

            learning_button = page.get_by_role(
                "button",
                name=re.compile(
                    "Go to Learning Login",
                    re.IGNORECASE
                )
            )

            if await learning_button.count() == 0:

                learning_button = page.get_by_text(
                    "Go to Learning Login",
                    exact=False
                )

            if await learning_button.count() == 0:

                await message.reply_text(
                    "❌ لم أجد زر Go to Learning Login.\n\n"
                    f"عنوان الصفحة: {await page.title()}\n"
                    f"الرابط: {page.url}\n\n"
                    "قد تكون ملفات JavaScript لم تُحمّل "
                    "بشكل صحيح داخل الاستضافة."
                )
                return

            await learning_button.first.click(timeout=15000)

            await page.wait_for_timeout(2500)

            username = page.locator("#student_id")
            password = page.locator("#password")

            username_found = await username.count() > 0
            password_found = await password.count() > 0

            if username_found and password_found:

                await message.reply_text(
                    "✅ نجح فتح تسجيل الدخول للتعلّم!\n\n"
                    "✅ تم الضغط على Go to Learning Login.\n"
                    "✅ ظهر حقل اسم المستخدم.\n"
                    "✅ ظهر حقل كلمة المرور.\n\n"
                    "الخطوة دي نجحت، ولسه تسجيل الدخول "
                    "نفسه لم يتم تنفيذه."
                )

            else:

                await message.reply_text(
                    "⚠️ تم الضغط على الزر، لكن لم أجد "
                    "حقول تسجيل الدخول.\n\n"
                    f"اسم المستخدم: "
                    f"{'موجود' if username_found else 'غير موجود'}\n"
                    f"كلمة المرور: "
                    f"{'موجودة' if password_found else 'غير موجودة'}\n"
                    f"الرابط الحالي: {page.url}"
                )

    except Exception as e:

        logger.exception("Learning login failed")

        await message.reply_text(
            "❌ حصل خطأ أثناء فتح صفحة تسجيل الدخول:\n\n"
            f"{str(e)[:1200]}"
        )

    finally:

        if browser:
            await browser.close()


async def learning_login_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    await open_learning_login(update.message)


async def button_handler(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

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
                    callback_data="open_learning"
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
            "اضغط تسجيل الدخول للتعلّم "
            "ليفتح البوت متصفح QUREO.",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )

    elif data == "open_learning":

        await open_learning_login(query.message)

    elif data == "inspect_qureo":

        await query.message.reply_text(
            "استخدم الأمر /inspect لفحص الموقع."
        )


async def testbrowser(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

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

            status = (
                response.status
                if response
                else "غير معروف"
            )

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


async def inspect(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    await update.message.reply_text(
        "🔍 بفحص ملف JavaScript بطريقتين...\n"
        "1- Chromium العادي.\n"
        "2- Chromium باستخدام User-Agent أندرويد.\n\n"
        "انتظر حتى ينتهي الفحص."
    )

    browser = None
    contexts = []

    try:

        async with async_playwright() as p:

            browser = await p.chromium.launch(headless=True)

            results = []

            # الاختبار الأول: Chromium الافتراضي
            default_context = await browser.new_context()
            contexts.append(default_context)

            default_page = await default_context.new_page()

            # الاختبار الثاني: User-Agent أندرويد
            android_context = await browser.new_context(
                user_agent=ANDROID_USER_AGENT,
                viewport={
                    "width": 412,
                    "height": 915
                },
                is_mobile=True,
                has_touch=True,
            )

            contexts.append(android_context)

            android_page = await android_context.new_page()

            tests = [
                ("Chromium العادي", default_page),
                ("User-Agent أندرويد", android_page),
            ]

            for test_name, page in tests:

                try:

                    response = await page.goto(
                        MANIFEST_URL,
                        wait_until="domcontentloaded",
                        timeout=60000,
                    )

                    if response:

                        headers = await response.all_headers()
                        body = await response.text()

                        results.extend([
                            "",
                            f"===== {test_name} =====",
                            f"HTTP: {response.status}",
                            f"Content-Type: "
                            f"{headers.get('content-type', 'unknown')}",
                            f"Server: "
                            f"{headers.get('server', 'unknown')}",
                            f"بداية المحتوى: "
                            f"{body[:350].replace(chr(10), ' ')}",
                        ])

                    else:

                        results.extend([
                            "",
                            f"===== {test_name} =====",
                            "لم يتم الحصول على استجابة."
                        ])

                except Exception as error:

                    results.extend([
                        "",
                        f"===== {test_name} =====",
                        f"خطأ: {str(error)[:300]}"
                    ])

            # اختبار الصفحة الرئيسية في Chromium العادي
            try:

                home_response = await default_page.goto(
                    QUREO,
                    wait_until="domcontentloaded",
                    timeout=60000,
                )

                await default_page.wait_for_timeout(5000)

                results.extend([
                    "",
                    "===== الصفحة الرئيسية =====",
                    f"HTTP: "
                    f"{home_response.status if home_response else 'غير معروف'}",
                    f"العنوان: {await default_page.title()}",
                    f"الرابط: {default_page.url}",
                ])

            except Exception as error:

                results.append(
                    f"خطأ الصفحة الرئيسية: {str(error)[:300]}"
                )

            # النتيجة النهائية
            report = [
                "✅ تقرير مقارنة QUREO",
                *results,
                "",
                "===== تفسير مبدئي =====",
                "إذا كان الاختباران يرجعان text/html، "
                "فالمشكلة ليست بسبب User-Agent على الأرجح.",
                "إذا اختلفت النتيجتان، سنفحص سبب الاختلاف."
            ]

            full_report = "\n".join(report)

            for i in range(0, len(full_report), 3500):

                await update.message.reply_text(
                    full_report[i:i + 3500]
                )

    except Exception as e:

        logger.exception("QUREO inspection failed")

        await update.message.reply_text(
            f"❌ خطأ أثناء الفحص:\n{str(e)[:1000]}"
        )

    finally:

        for context_item in contexts:

            try:
                await context_item.close()
            except Exception:
                pass

        if browser:
            await browser.close()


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
        CommandHandler("learning_login", learning_login_command)
    )

    app.add_handler(
        CallbackQueryHandler(button_handler)
    )

    logger.info("Qureo Meta bot started")

    app.run_polling()


if __name__ == "__main__":
    main()
