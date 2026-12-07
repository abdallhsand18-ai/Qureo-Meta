import os
import re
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
                [InlineKeyboardButton(
                    "JavaScript - 42 فصل",
                    callback_data="course_js1",
                )]
            ]
        else:
            courses = [
                [InlineKeyboardButton(
                    "JavaScript - 54 فصل",
                    callback_data="course_js2",
                )],
                [InlineKeyboardButton(
                    "Python - 25 فصل",
                    callback_data="course_py",
                )],
                [InlineKeyboardButton(
                    "الثقافة المالية - 134 درس",
                    callback_data="course_finance",
                )],
            ]

        await query.edit_message_text(
            "اختر الكورس:",
            reply_markup=InlineKeyboardMarkup(courses),
        )

    elif data.startswith("course_"):
        context.user_data["course"] = data

        keyboard = [
            [InlineKeyboardButton("فتح QUREO", url=QUREO)],
            [InlineKeyboardButton("فتح SPX", url=SPX)],
        ]

        await query.edit_message_text(
            "تم اختيار الكورس بنجاح ✅\n\n"
            "لفحص صفحة QUREO استخدم الأمر /inspect",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )


async def testbrowser(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("جارٍ اختبار المتصفح...")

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


async def inspect(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "جارٍ فتح QUREO والبحث عن خيار التعلّم..."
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

            await page.wait_for_timeout(4000)

            # البحث عن خيار التعلّم بالعربي أو الإنجليزي.
            clicked = await page.evaluate("""
            () => {
                const elements = Array.from(
                    document.querySelectorAll(
                        'a, button, [role="button"], div, span'
                    )
                );

                const candidates = elements
                    .map(el => {
                        const text = (el.innerText || el.textContent || "")
                            .replace(/\\\\s+/g, " ")
                            .trim();

                        const rect = el.getBoundingClientRect();
                        const style = window.getComputedStyle(el);

                        const visible =
                            rect.width > 0 &&
                            rect.height > 0 &&
                            style.display !== "none" &&
                            style.visibility !== "hidden";

                        const learning =
                            /التعلّم|التعلم|تعلم|learning/i.test(text);

                        const spx = /spx|سبريكس/i.test(text);

                        return {el, text, visible, learning, spx};
                    })
                    .filter(item =>
                        item.visible &&
                        item.learning &&
                        !item.spx &&
                        item.text.length > 0 &&
                        item.text.length < 250
                    )
                    .sort((a, b) => a.text.length - b.text.length);

                if (candidates.length === 0) {
                    return {
                        clicked: false,
                        options: elements
                            .filter(el => {
                                const r = el.getBoundingClientRect();
                                const s = getComputedStyle(el);
                                return r.width > 0 &&
                                    r.height > 0 &&
                                    s.display !== "none" &&
                                    s.visibility !== "hidden";
                            })
                            .map(el => ({
                                text: (el.innerText || el.textContent || "")
                                    .replace(/\\\\s+/g, " ")
                                    .trim(),
                                tag: el.tagName
                            }))
                            .filter(x => x.text.length > 0 && x.text.length < 120)
                            .slice(0, 25)
                    };
                }

                const chosen = candidates[0];
                chosen.el.click();

                return {
                    clicked: true,
                    text: chosen.text
                };
            }
            """)

            await page.wait_for_timeout(5000)

            status = response.status if response else "غير معروف"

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

            buttons = await page.locator(
                "button:visible, a:visible, [role=button]:visible"
            ).evaluate_all("""
                els => els.map(el =>
                    (el.innerText || el.textContent || "").trim()
                ).filter(x => x.length > 0).slice(0, 25)
            """)

            title = await page.title()
            current_url = page.url

            await browser.close()

        result = (
            "✅ انتهى فحص صفحة QUREO\n\n"
            f"عنوان الصفحة: {title}\n"
            f"حالة الاتصال: {status}\n"
            f"الرابط الحالي: {current_url}\n\n"
        )

        if clicked.get("clicked"):
            result += (
                "✅ تم الضغط على خيار التعلّم:\n"
                f"{clicked.get('text')}\n\n"
            )
        else:
            result += "⚠️ لم أجد خيار التعلّم بشكل واضح.\n"
            result += "العناصر الظاهرة على الصفحة:\n"

            for item in clicked.get("options", [])[:15]:
                result += f"- {item['text'][:100]}\n"

            result += "\nلم يتم الضغط على أي خيار عشوائيًا.\n"

        result += "📌 الحقول الظاهرة:\n"

        if fields:
            for field in fields:
                result += (
                    f"- {field['tag']} | "
                    f"type: {field['type']} | "
                    f"name: {field['name']} | "
                    f"placeholder: {field['placeholder']}\n"
                )
        else:
            result += "لم تظهر حقول إدخال في الصفحة.\n"

        result += "\n📌 الأزرار والروابط الظاهرة:\n"

        if buttons:
            for item in buttons:
                result += f"- {item[:100]}\n"
        else:
            result += "لم تظهر أزرار أو روابط.\n"

        await update.message.reply_text(result[:4000])

    except Exception as e:
        logger.exception("QUREO inspection failed")
        await update.message.reply_text(
            f"❌ حدث خطأ أثناء الفحص:\n{str(e)[:1500]}"
        )


def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN غير موجود في متغيرات البيئة.")

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("testbrowser", testbrowser))
    app.add_handler(CommandHandler("inspect", inspect))
    app.add_handler(CallbackQueryHandler(button_handler))

    logger.info("Qureo Meta bot started")
    app.run_polling()


if __name__ == "__main__":
    main()
