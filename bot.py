import os
import logging

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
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


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("حكومي عربي 🇪🇬", callback_data="ar")],
        [InlineKeyboardButton("لغات 🌍", callback_data="en")],
    ]

    await update.message.reply_text(
        "مرحبًا بك في Qureo Meta 🤖\n\nاختر نوع المدرسة:",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


async def testbrowser(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = await update.message.reply_text(
        "⏳ جاري اختبار فتح موقع QUREO..."
    )

    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(
                headless=True,
                args=[
                    "--no-sandbox",
                    "--disable-dev-shm-usage",
                    "--disable-gpu",
                ],
            )

            page = await browser.new_page()

            response = await page.goto(
                QUREO,
                wait_until="domcontentloaded",
                timeout=45000,
            )

            title = await page.title()
            current_url = page.url
            status = response.status if response else "غير معروف"

            await browser.close()

        await message.edit_text(
            "✅ اختبار المتصفح نجح!\n\n"
            f"عنوان الصفحة: {title}\n"
            f"حالة الاتصال: {status}\n"
            f"الرابط: {current_url}"
        )

    except Exception as e:
        logger.exception("Browser test failed")
        await message.edit_text(
            "❌ اختبار المتصفح فشل.\n\n"
            f"تفاصيل الخطأ:\n{str(e)[-2500:]}"
        )


async def inspect(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = await update.message.reply_text(
        "⏳ جاري فحص صفحة QUREO..."
    )

    browser = None

    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(
                headless=True,
                args=[
                    "--no-sandbox",
                    "--disable-dev-shm-usage",
                    "--disable-gpu",
                ],
            )

            page = await browser.new_page()

            response = await page.goto(
                QUREO,
                wait_until="domcontentloaded",
                timeout=45000,
            )

            await page.wait_for_timeout(4000)

            title = await page.title()
            current_url = page.url
            status = response.status if response else "غير معروف"

            fields = await page.locator(
                "input:visible, textarea:visible, select:visible"
            ).evaluate_all(
                """elements => elements.map(el => ({
                    tag: el.tagName,
                    type: el.getAttribute('type') || '',
                    name: el.getAttribute('name') || '',
                    placeholder: el.getAttribute('placeholder') || '',
                    label: el.getAttribute('aria-label') || ''
                }))"""
            )

            buttons = await page.locator(
                "button:visible, input[type=submit]:visible"
            ).evaluate_all(
                """elements => elements.map(el => ({
                    text: (el.innerText || el.value || '').trim()
                }))"""
            )

            await browser.close()
            browser = None

        result = (
            "✅ انتهى فحص صفحة QUREO\n\n"
            f"عنوان الصفحة: {title}\n"
            f"حالة الاتصال: {status}\n"
            f"الرابط الحالي: {current_url}\n\n"
            "📌 الحقول الظاهرة:\n"
        )

        if fields:
            for field in fields[:15]:
                result += (
                    f"- النوع: {field['tag']} / {field['type']}\n"
                    f"  الاسم: {field['name']}\n"
                    f"  Placeholder: {field['placeholder']}\n"
                    f"  Label: {field['label']}\n"
                )
        else:
            result += "لم تظهر حقول إدخال في الصفحة.\n"

        result += "\n📌 الأزرار الظاهرة:\n"

        if buttons:
            for button in buttons[:15]:
                result += f"- {button['text'] or 'زر بدون نص'}\n"
        else:
            result += "لم تظهر أزرار في الصفحة.\n"

        result += "\nملاحظة: الفحص لا يقرأ كلمات المرور أو محتويات الحقول."

        await message.edit_text(result[:4000])

    except Exception as e:
        logger.exception("QUREO inspection failed")

        if browser:
            await browser.close()

        await message.edit_text(
            "❌ فشل فحص صفحة QUREO:\n"
            f"{str(e)[-2500:]}"
        )


async def inspect_spx(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = await update.message.reply_text(
        "⏳ جاري فحص صفحة تسجيل الدخول للثقافة المالية SPX..."
    )

    browser = None

    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(
                headless=True,
                args=[
                    "--no-sandbox",
                    "--disable-dev-shm-usage",
                    "--disable-gpu",
                ],
            )

            page = await browser.new_page()

            response = await page.goto(
                SPX,
                wait_until="domcontentloaded",
                timeout=45000,
            )

            await page.wait_for_timeout(4000)

            title = await page.title()
            current_url = page.url
            status = response.status if response else "غير معروف"

            fields = await page.locator(
                "input:visible, textarea:visible, select:visible"
            ).evaluate_all(
                """elements => elements.map(el => ({
                    tag: el.tagName,
                    type: el.getAttribute('type') || '',
                    name: el.getAttribute('name') || '',
                    placeholder: el.getAttribute('placeholder') || '',
                    label: el.getAttribute('aria-label') || ''
                }))"""
            )

            buttons = await page.locator(
                "button:visible, input[type=submit]:visible"
            ).evaluate_all(
                """elements => elements.map(el => ({
                    text: (el.innerText || el.value || '').trim()
                }))"""
            )

            await browser.close()
            browser = None

        result = (
            "✅ انتهى فحص صفحة SPX\n\n"
            f"عنوان الصفحة: {title}\n"
            f"حالة الاتصال: {status}\n"
            f"الرابط الحالي: {current_url}\n\n"
            "📌 الحقول الظاهرة:\n"
        )

        if fields:
            for field in fields[:15]:
                result += (
                    f"- النوع: {field['tag']} / {field['type']}\n"
                    f"  الاسم: {field['name']}\n"
                    f"  Placeholder: {field['placeholder']}\n"
                    f"  Label: {field['label']}\n"
                )
        else:
            result += "لم تظهر حقول إدخال في الصفحة.\n"

        result += "\n📌 الأزرار الظاهرة:\n"

        if buttons:
            for button in buttons[:15]:
                result += f"- {button['text'] or 'زر بدون نص'}\n"
        else:
            result += "لم تظهر أزرار في الصفحة.\n"

        result += (
            "\nملاحظة: الفحص لا يقرأ كلمات المرور "
            "أو محتويات الحقول."
        )

        await message.edit_text(result[:4000])

    except Exception as e:
        logger.exception("SPX inspection failed")

        if browser:
            await browser.close()

        await message.edit_text(
            "❌ فشل فحص صفحة SPX:\n"
            f"{str(e)[-2500:]}"
        )


async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    data = query.data

    if data in ("ar", "en"):
        context.user_data["school"] = data

        keyboard = [
            [InlineKeyboardButton("أولى ثانوي", callback_data="first")],
            [InlineKeyboardButton("تانية ثانوي", callback_data="second")],
        ]

        await query.edit_message_text(
            "اختر الصف الدراسي:",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )

    elif data in ("first", "second"):
        context.user_data["grade"] = data

        if data == "first":
            courses = [
                [InlineKeyboardButton("JavaScript - 42 فصل", callback_data="js1")]
            ]
        else:
            courses = [
                [InlineKeyboardButton("JavaScript - 54 فصل", callback_data="js2")],
                [InlineKeyboardButton("Python - 25 فصل", callback_data="py")],
                [InlineKeyboardButton("الثقافة المالية - 134 درس", callback_data="spx")],
            ]

        await query.edit_message_text(
            "اختر الكورس:",
            reply_markup=InlineKeyboardMarkup(courses),
        )

    elif data in ("js1", "js2", "py", "spx"):
        courses = {
            "js1": ("JavaScript أولى ثانوي", QUREO),
            "js2": ("JavaScript تانية ثانوي", QUREO),
            "py": ("Python تانية ثانوي", QUREO),
            "spx": ("الثقافة المالية", SPX),
        }

        name, url = courses[data]

        keyboard = [
            [InlineKeyboardButton("فتح المنصة", url=url)],
        ]

        await query.edit_message_text(
            f"اخترت: {name}\n\n"
            "افتح المنصة وسجّل الدخول من الموقع الرسمي.\n"
            "لا ترسل كلمة المرور في محادثة البوت.\n\n"
            "محرك الدخول الآلي لم يتم ربطه بعد.",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )


def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN is missing")

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("testbrowser", testbrowser))
    app.add_handler(CommandHandler("inspect", inspect))
    app.add_handler(CommandHandler("inspect_spx", inspect_spx))
    app.add_handler(CallbackQueryHandler(buttons))

    print("Qureo Meta is running")
    app.run_polling()


if __name__ == "__main__":
    main()
