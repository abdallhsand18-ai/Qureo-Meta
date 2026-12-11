FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1
ENV PLAYWRIGHT_BROWSERS_PATH=/ms-playwright

WORKDIR /app

# تثبيت المكتبات المطلوبة
RUN apt-get update && apt-get install -y --no-install-recommends \
    libatomic1 \
    && rm -rf /var/lib/apt/lists/*

# تثبيت مكتبات البوت
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# تحميل المتصفحات الأربعة
RUN playwright install --with-deps chromium chrome firefox webkit

# نسخ ملفات المشروع
COPY . .

CMD ["python", "bot.py"]
