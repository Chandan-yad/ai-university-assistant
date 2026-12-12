from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import (
    admin,
    ai,
    auth,
    catalog,
    health,
    practice,
    progress,
    resources,
    search,
)
from app.core import sentry
from app.core.config import CORS_ORIGINS

sentry.init()  # before the app is built, so its integrations see the FastAPI app

app = FastAPI(title="AI University Assistant")
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type"],
    allow_credentials=True,
)
app.include_router(health.router)
app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(catalog.router)
app.include_router(resources.router)
app.include_router(search.router)
app.include_router(ai.router)
app.include_router(practice.router)
app.include_router(progress.router)
