FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1
ENV PLAYWRIGHT_BROWSERS_PATH=/ms-playwright

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

# تثبيت Chromium و Google Chrome و Firefox و WebKit
RUN playwright install --with-deps chromium chrome firefox webkit

COPY . .

CMD ["python", "bot.py"]
