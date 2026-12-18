FROM python:3.14-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    QUREO_DATA_DIR=/tmp/qureo_meta \
    QUREO_DOWNLOAD_DIR=/tmp/qureo_meta/downloads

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
    && mkdir -p /tmp/qureo_meta/downloads

CMD ["python", "bot.py"]
