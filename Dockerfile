FROM python:3.14-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    QUREO_DATA_DIR=/data/qureo_meta \
    BROWSER_PROFILE_DIR=/data/qureo_meta/browser_profiles \
    QUREO_DOWNLOAD_DIR=/data/qureo_meta/downloads

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates libatomic1 fonts-noto-core fonts-dejavu-core fonts-liberation2 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt \
    && python -m pip check
RUN python -m playwright install --with-deps chromium

COPY . .
RUN python -m py_compile bot.py lesson_solver.py database.py \
    && mkdir -p /data/qureo_meta/browser_profiles /data/qureo_meta/downloads

CMD ["python", "bot.py"]
