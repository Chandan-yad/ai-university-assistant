# AI University Assistant

Syllabus and PYQ-aware exam prep with cited answers (AKTU first).
Plan: see `AI_University_Assistant_Blueprint_v2.docx`. Done so far: **M0 Foundation**, **M1 Auth + catalog**, **M2 Ingestion + search**.

## Run everything (Docker)

    cp .env.example .env        # set POSTGRES_PASSWORD and JWT_SECRET
    docker compose up --build
    docker compose exec api python -m app.seed

Open http://localhost:3000. Services: `db` (Postgres + pgvector), `api` (applies migrations, then serves), `worker` (processes uploads), `web` (Next.js).

The first upload downloads the embedding model (BAAI/bge-small-en-v1.5, about 130 MB) into the `appdata` volume. Set `EMBEDDING_PROVIDER=fake` in `.env` to skip it for offline dev (search then works on word overlap only).

## Develop without Docker for the app

Start only the database, then run the pieces yourself:

    docker compose up -d db
    cd backend
    python3.12 -m venv .venv && source .venv/bin/activate
    pip install -r requirements-dev.txt
    export DATABASE_URL=postgresql+psycopg://aiua:<POSTGRES_PASSWORD>@localhost:5432/aiua
    alembic upgrade head && python -m app.seed
    uvicorn app.main:app --reload        # http://localhost:8000/docs
    python -m app.worker                 # second terminal: processes uploads

    cd frontend && npm ci && npm run dev  # http://localhost:3000, proxies /api/* to the backend

## Tests

Backend tests need Postgres with pgvector (hybrid search uses it), and use a fake embedder:

    docker run -d --name aiua-test-pg -p 5433:5432 -e POSTGRES_PASSWORD=test \
      -e POSTGRES_DB=aiua_test pgvector/pgvector:pg17
    cd backend && pytest

CI runs the same against a service container.

## How uploads work

Upload (`POST /resources`) validates the file, stores it and marks it `pending`. The worker claims it, extracts text per page (PDF via PyMuPDF, or plain text), splits it into chunks that never cross a page, embeds them and stores them with a full-text index. Status: `pending → processing → ready | failed`. Failed uploads show the reason to the uploader and can be retried. Search (`GET /search`) merges keyword and semantic matches, and the access filter is inside both SQL queries.

Supported now: PDF and TXT. DOCX/PPTX (via LibreOffice) and OCR for scanned PDFs are not built yet.

## Roles

Everyone who signs up is a **student**. To make someone a teacher (they must register first):

    docker compose exec api python -m app.seed teacher teacher@example.com KCS-301 KCS-302

Teachers upload official material to their subjects; students upload private files only they can see. Set `ALLOWED_EMAIL_DOMAIN=kiet.edu` to restrict sign-up to college emails.

The catalog in `backend/app/seed.py` is a **sample outline**, not the official syllabus. Replace it before real use.

## Layout

`backend/app/{api,core,db,services}` FastAPI and logic, `backend/app/worker.py` background worker, `backend/alembic` migrations · `frontend/` Next.js · `.github/workflows/ci.yml` lint, test, build.
