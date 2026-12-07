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
            [
                InlineKeyboardButton(
                    "فحص QUREO",
                    callback_data="inspect_qureo"
                )
            ],
        ]

        await query.edit_message_text(
            "تم اختيار الكورس بنجاح ✅\n\n"
            "يمكنك فحص صفحة QUREO من هنا:",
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

            await page.wait_for_timeout(5000)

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


# =====================================
# INSPECT QUREO
# =====================================

async def inspect(update: Update, context: ContextTypes.DEFAULT_TYPE):

    await update.message.reply_text(
        "🔍 جارٍ فحص QUREO بعمق...\n"
        "قد يستغرق الفحص بعض الوقت."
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

            js_errors = []
            failed_requests = []
            bad_responses = []
            console_errors = []

            # أخطاء JavaScript

            page.on(
                "pageerror",
                lambda error: js_errors.append(str(error)[:300])
            )

            # أخطاء Console

            page.on(
                "console",
                lambda msg: console_errors.append(msg.text[:300])
                if msg.type == "error" else None
            )

            # الطلبات الفاشلة

            page.on(
                "requestfailed",
                lambda request: failed_requests.append(
                    f"{request.method} {request.url[:200]} "
                    f"| {request.failure}"
                )
            )

            # استجابات HTTP غير الناجحة

            page.on(
                "response",
                lambda response: bad_responses.append(
                    f"{response.status} {response.url[:200]}"
                )
                if response.status >= 400 else None
            )

            response = await page.goto(
                QUREO,
                wait_until="domcontentloaded",
                timeout=60000,
            )

            # انتظار تشغيل الموقع

            await page.wait_for_timeout(15000)

            status = response.status if response else "غير معروف"

            # معلومات الصفحة

            info = await page.evaluate("""
                () => {

                    const scripts = Array.from(
                        document.scripts
                    ).map(s => s.src || "Inline JavaScript");

                    const styles = Array.from(
                        document.querySelectorAll(
                            'link[rel="stylesheet"]'
                        )
                    ).map(s => s.href);

                    const frames = Array.from(
                        document.querySelectorAll("iframe")
                    ).map(f => ({
                        src: f.src,
                        title: f.title
                    }));

                    const elements = Array.from(
                        document.querySelectorAll(
                            'a, button, [role="button"]'
                        )
                    ).map(el => ({
                        tag: el.tagName,
                        text: (
                            el.innerText ||
                            el.textContent ||
                            ""
                        ).trim().slice(0, 150),
                        href: el.getAttribute("href") || ""
                    })).slice(0, 30);

                    const learningOptions = Array.from(
                        document.querySelectorAll(
                            'a, button, [role="button"], div, span'
                        )
                    ).map(el => ({
                        text: (
                            el.innerText ||
                            el.textContent ||
                            ""
                        ).replace(/\\\\s+/g, " ").trim(),
                        tag: el.tagName
                    })).filter(el =>
                        /التعلّم|التعلم|تعلم|learning/i.test(el.text) &&
                        !/spx|سبريكس/i.test(el.text) &&
                        el.text.length > 0 &&
                        el.text.length < 250
                    ).slice(0, 15);

                    return {
                        title: document.title,
                        url: location.href,
                        readyState: document.readyState,
                        bodyText: document.body?.innerText || "",
                        bodyLength: document.body?.innerHTML.length || 0,
                        htmlLength: document.documentElement?.innerHTML.length || 0,
                        scripts,
                        styles,
                        frames,
                        elements,
                        learningOptions,
                        userAgent: navigator.userAgent
                    };
                }
            """)

            # فحص الإطارات

            frame_results = []

            for index, frame in enumerate(page.frames):

                try:

                    frame_text = await frame.locator(
                        "body"
                    ).inner_text(timeout=5000)

                    frame_results.append(
                        f"الإطار {index}\n"
                        f"الرابط: {frame.url}\n"
                        f"النص: {frame_text[:800] or 'فارغ'}"
                    )

                except Exception as e:

                    frame_results.append(
                        f"الإطار {index}: {str(e)[:200]}"
                    )

            # إنشاء التقرير

            result = []

            result.append("✅ تقرير فحص QUREO")
            result.append(f"HTTP: {status}")
            result.append(f"العنوان: {info['title']}")
            result.append(f"الرابط: {info['url']}")
            result.append(f"حالة التحميل: {info['readyState']}")

            result.append(
                f"حجم HTML: {info['htmlLength']}"
            )

            result.append(
                f"حجم محتوى BODY: {info['bodyLength']}"
            )

            result.append("\n--- نص الصفحة ---")

            result.append(
                info["bodyText"][:1000] or "لا يوجد نص ظاهر"
            )

            result.append("\n--- خيارات التعلّم المحتملة ---")

            if info["learningOptions"]:

                for item in info["learningOptions"]:

                    result.append(
                        f"- {item['tag']}: {item['text']}"
                    )

            else:

                result.append(
                    "لم يتم العثور على خيار التعلّم."
                )

            result.append("\n--- ملفات JavaScript ---")

            for script in info["scripts"][:15]:

                result.append(f"- {script[:200]}")

            result.append("\n--- ملفات CSS ---")

            for style in info["styles"][:10]:

                result.append(f"- {style[:200]}")

            result.append("\n--- الإطارات ---")

            result.extend(frame_results[:10])

            result.append("\n--- العناصر التفاعلية ---")

            for item in info["elements"]:

                result.append(
                    f"- {item['tag']}: {item['text'][:100]} "
                    f"| {item['href'][:120]}"
                )

            result.append("\n--- أخطاء JavaScript ---")

            result.extend(
                js_errors[:10] or ["لا توجد أخطاء مسجلة"]
            )

            result.append("\n--- أخطاء Console ---")

            result.extend(
                console_errors[:10] or ["لا توجد أخطاء مسجلة"]
            )

            result.append("\n--- الطلبات الفاشلة ---")

            result.extend(
                failed_requests[:10] or ["لا توجد طلبات فاشلة"]
            )

            result.append("\n--- استجابات HTTP الفاشلة ---")

            result.extend(
                bad_responses[:10] or ["لا توجد استجابات فاشلة"]
            )

            await browser.close()

        # إرسال التقرير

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
