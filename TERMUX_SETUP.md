# تشغيل Qureo Meta على Termux

## المتطلبات
- Python 3
- Chromium وChromeDriver بإصدارين متوافقين
- مفاتيح البوت وGemini التي تستخدمها بالفعل

## تثبيت الحزم
من مجلد المشروع:

```bash
pkg update && pkg upgrade
pkg install python chromium
python -m pip install --upgrade pip
pip install -r requirements.txt
```

إذا كان ChromeDriver مثبتًا في مسار مختلف عن مسار Termux الافتراضي، اضبطه:

```bash
export CHROMIUM_BINARY="$(command -v chromium-browser)"
export CHROMEDRIVER_PATH="$(command -v chromedriver)"
```

تأكد من ظهور الإصدارين:

```bash
chromium-browser --version
chromedriver --version
```

## إعداد مفاتيح التشغيل
ضع المتغيرات السرية في ملف `.env` داخل مجلد المشروع، ولا ترفع الملف إلى GitHub:

```env
BOT_TOKEN=ضع_توكن_البوت
GEMINI_API_KEY=ضع_مفتاح_Gemini
GEMINI_TASKS_API_KEY=ضع_مفتاح_Gemini_للمهام
CHROME_HEADLESS=1
```

ثم شغّل:

```bash
python bot.py
```

يعتمد البوت الآن على Selenium وChromium المحلي في جميع بيئات التشغيل؛ لم يعد يحتاج إلى Playwright.

## ما نُقل إلى Selenium حاليًا
- فتح Chromium محليًا.
- تسجيل الدخول إلى QUREO أو SPX ومحاولة استعادة ملف الجلسة المحفوظ.
- حفظ الكوكيز وبيانات localStorage وsessionStorage مشفرة في قاعدة بيانات المشروع.
- اكتشاف روابط الدروس وفتحها.
- حل التدريبات الظاهرة فقط والتحقق من رد المنصة.
- قراءة مؤشرات التقدم التي تعرضها الصفحة الحالية.

## ما لم يُنقل بعد
تنزيل مرفقات الدروس لم يُنقل بعد إلى Selenium. زر اكتشاف الملفات يعرض تنبيهًا واضحًا بدل محاولة تشغيل متصفح مختلف.

## ملاحظات أمان وتشغيل
- لا ترسل `.env` أو كلمات مرور حساب QUREO إلى أي شخص.
- لكل مستخدم جلسة Chromium مستقلة.
- لا يتم التعامل مع الامتحانات أو التقييمات الرسمية.
- لا تعتبر محاولة الحل ناجحة إلا إذا أكدت المنصة ذلك.
- اختبر تسجيل الدخول أولًا بحسابك قبل إتاحة البوت للمستخدمين.
