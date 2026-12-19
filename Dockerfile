FROM python:3.14-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    QUREO_DATA_DIR=/tmp/qureo_meta \
    QUREO_DOWNLOAD_DIR=/tmp/qureo_meta/downloads \
    CHROMIUM_BINARY=/usr/bin/chromium \
    CHROMEDRIVER_PATH=/usr/bin/chromedriver \
    CHROME_HEADLESS=1

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates libatomic1 chromium chromium-driver fonts-noto-core fonts-dejavu-core fonts-liberation2 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt \
    && python -m pip check

COPY . .
RUN python -m py_compile bot.py database.py selenium_browser.py selenium_login.py selenium_runtime.py selenium_lesson_solver.py \
    && mkdir -p /tmp/qureo_meta/downloads

CMD ["python", "bot.py"]
