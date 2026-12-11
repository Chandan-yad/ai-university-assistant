FROM python:3.12-slim
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app app
COPY alembic alembic
COPY alembic.ini .
RUN useradd -m app && chown -R app /srv
USER app
EXPOSE 8000
# Apply migrations, then serve. Seed the catalog once with: docker compose exec api python -m app.seed
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
