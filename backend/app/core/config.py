import os

# Comma-separated origins allowed to call the API from a browser.
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")

# Postgres in Docker/prod (postgresql+psycopg://...); local SQLite file for quick dev.
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./dev.db")

_DEV_SECRET = "dev-only-change-me-dev-only-change-me"
JWT_SECRET = os.getenv("JWT_SECRET", _DEV_SECRET)
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").lower() == "true"
TOKEN_DAYS = 7

# If set (e.g. "kiet.edu"), only emails from this domain can register.
ALLOWED_EMAIL_DOMAIN = os.getenv("ALLOWED_EMAIL_DOMAIN", "").lower()

if COOKIE_SECURE and JWT_SECRET == _DEV_SECRET:
    raise RuntimeError("Set JWT_SECRET when COOKIE_SECURE=true (production)")
