from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import auth, catalog, health
from app.core.config import CORS_ORIGINS

app = FastAPI(title="AI University Assistant")
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
    allow_credentials=True,
)
app.include_router(health.router)
app.include_router(auth.router)
app.include_router(catalog.router)
