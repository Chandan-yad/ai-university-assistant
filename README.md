# AI University Assistant

Syllabus and PYQ-aware exam prep with cited answers (AKTU first).
Plan: see `AI_University_Assistant_Blueprint_v2.docx`. Done so far: **M0 Foundation**, **M1 Auth + catalog**.

## Run locally

Backend (http://localhost:8000/docs), uses a local SQLite file `dev.db`:

    cd backend
    python3.12 -m venv .venv && source .venv/bin/activate
    pip install -r requirements-dev.txt
    alembic upgrade head          # create tables
    python -m app.seed            # load the sample catalog
    uvicorn app.main:app --reload
    pytest

Frontend (http://localhost:3000, proxies `/api/*` to the backend):

    cd frontend
    npm ci && npm run dev

Everything in containers (Postgres):

    cp .env.example .env   # set POSTGRES_PASSWORD and JWT_SECRET
    docker compose up --build
    docker compose exec api python -m app.seed

## Roles

Everyone who signs up is a **student**. To make someone a teacher (they must register first):

    python -m app.seed teacher teacher@example.com KCS-301 KCS-302

Set `ALLOWED_EMAIL_DOMAIN=kiet.edu` to restrict sign-up to college emails.

The catalog in `backend/app/seed.py` is a **sample outline**, not the official syllabus. Replace it before real use.

## Layout

`backend/app/{api,core,db}` FastAPI, `backend/alembic` migrations · `frontend/` Next.js · `.github/workflows/ci.yml` lint, test, build.
