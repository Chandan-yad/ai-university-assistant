FROM python:3.12-slim
WORKDIR /srv
# Tesseract reads scanned PDFs (English data only).
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr \
    && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app app
COPY alembic alembic
COPY alembic.ini .
# /data holds uploads and the embedding model cache; compose mounts a shared volume there.
RUN useradd -m app && mkdir -p /data/uploads /data/models && chown -R app /srv /data
ENV STORAGE_DIR=/data/uploads FASTEMBED_CACHE_PATH=/data/models
USER app
EXPOSE 8000
# Apply migrations, add any catalog subjects that are missing (idempotent, so every update brings new subjects),
# then serve. The worker service overrides this command with `python -m app.worker`.
CMD ["sh", "-c", "alembic upgrade head && python -m app.seed && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
