# AI University Assistant

Syllabus and PYQ-aware exam prep with cited answers (AKTU first).
Plan: see `AI_University_Assistant_Blueprint_v2.docx`. Current milestone: **M0 Foundation**.

## Run locally

Backend (http://localhost:8000/health):

    cd backend
    python3.12 -m venv .venv && source .venv/bin/activate
    pip install -r requirements-dev.txt
    uvicorn app.main:app --reload
    pytest

Frontend (http://localhost:3000):

    cd frontend
    npm ci && npm run dev

Everything in containers:

    cp .env.example .env   # set a real POSTGRES_PASSWORD
    docker compose up --build

## Layout

`backend/app/{api,core}` FastAPI · `frontend/` Next.js · `.github/workflows/ci.yml` lint, test, build.
