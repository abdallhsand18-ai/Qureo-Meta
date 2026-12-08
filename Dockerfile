FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1

WORKDIR /app

# تثبيت مكتبات النظام المطلوبة
RUN apt-get update && apt-get install -y --no-install-recommends 
    libatomic1 
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

# تثبيت Chromium ومكتباته المطلوبة
RUN playwright install --with-deps chromium

COPY . .

CMD ["python", "bot.py"]
