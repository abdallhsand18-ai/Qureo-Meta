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


logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)

logger = logging.getLogger(__name__)


# =========================
# START
# =========================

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


# =========================
# BUTTON HANDLER
# =========================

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
                    "فتح QUREO",
                    url=QUREO
                )
            ],
            [
                InlineKeyboardButton(
                    "فتح SPX",
                    url=SPX
                )
            ],
        ]

        await query.edit_message_text(
            "تم اختيار الكورس بنجاح ✅\n\n"
            "لفحص صفحة QUREO استخدم الأمر /inspect",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )


# =========================
# TEST BROWSER
# =========================

async def testbrowser(update: Update, context: ContextTypes.DEFAULT_TYPE):

    await update.message.reply_text(
        "جارٍ اختبار المتصفح..."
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

            await page.wait_for_timeout(3000)

            status = response.status if response else "غير معروف"

            result = (
                "✅ اختبار المتصفح نجح!\n\n"
                f"عنوان الصفحة: {await page.title()}\n"
                f"حالة الاتصال: {status}\n"
                f"الرابط: {page.url}"
            )

            await browser.close()

        await update.message.reply_text(result)

    except Exception as e:

        logger.exception("Browser test failed")

        await update.message.reply_text(
            f"❌ فشل اختبار المتصفح:\n{str(e)[:1500]}"
        )


# =========================
# INSPECT QUREO
# =========================

async def inspect(update: Update, context: ContextTypes.DEFAULT_TYPE):

    await update.message.reply_text(
        "جارٍ فحص صفحة QUREO والإطارات..."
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

            await page.wait_for_timeout(7000)

            result = []

            status = response.status if response else "غير معروف"

            result.append("✅ انتهى فحص صفحة QUREO")
            result.append(f"العنوان: {await page.title()}")
            result.append(f"حالة الاتصال: {status}")
            result.append(f"الرابط: {page.url}")

            # فحص نص الصفحة الرئيسية

            result.append("\n--- نص الصفحة الرئيسية ---")

            try:

                body_text = await page.locator("body").inner_text(
                    timeout=5000
                )

                result.append(
                    body_text[:2000] if body_text else "لا يوجد نص ظاهر"
                )

            except Exception:

                result.append("تعذرت قراءة نص الصفحة")

            # فحص الإطارات

            result.append("\n--- الإطارات الموجودة ---")

            for index, frame in enumerate(page.frames):

                try:

                    frame_text = await frame.locator("body").inner_text(
                        timeout=5000
                    )

                    result.append(
                        f"\nالإطار رقم: {index}\n"
                        f"الرابط: {frame.url}\n"
                        f"النص:\n"
                        f"{frame_text[:1000] if frame_text else 'لا يوجد نص'}"
                    )

                except Exception:

                    result.append(
                        f"\nالإطار رقم {index}: تعذرت قراءة المحتوى"
                    )

            # فحص الحقول الظاهرة

            result.append("\n--- حقول الإدخال ---")

            fields = await page.locator(
                "input:visible, textarea:visible, select:visible"
            ).evaluate_all("""
                els => els.map(el => ({
                    tag: el.tagName,
                    type: el.getAttribute("type") || "",
                    name: el.getAttribute("name") || "",
                    placeholder: el.getAttribute("placeholder") || "",
                    label: el.getAttribute("aria-label") || ""
                }))
            """)

            if fields:

                for field in fields:

                    result.append(
                        f"- {field['tag']} | "
                        f"type: {field['type']} | "
                        f"name: {field['name']} | "
                        f"placeholder: {field['placeholder']}"
                    )

            else:

                result.append("لم تظهر حقول إدخال.")

            # فحص الأزرار والروابط

            result.append("\n--- الأزرار والروابط ---")

            elements = await page.locator(
                "a:visible, button:visible, [role=button]:visible"
            ).evaluate_all("""
                els => els.map(el => ({
                    tag: el.tagName,
                    text: (el.innerText || el.textContent || "").trim(),
                    href: el.getAttribute("href") || ""
                })).filter(el => el.text.length > 0).slice(0, 30)
            """)

            if elements:

                for item in elements:

                    result.append(
                        f"- {item['tag']}: {item['text'][:100]} "
                        f"| الرابط: {item['href'][:200]}"
                    )

            else:

                result.append("لم تظهر أزرار أو روابط.")

            await browser.close()

        # إرسال النتيجة على أجزاء

        message = "\n".join(result)

        for i in range(0, len(message), 3500):

            await update.message.reply_text(
                message[i:i + 3500]
            )

    except Exception as e:

        logger.exception("QUREO inspection failed")

        await update.message.reply_text(
            f"❌ حدث خطأ أثناء الفحص:\n{str(e)[:1500]}"
        )


# =========================
# MAIN
# =========================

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
