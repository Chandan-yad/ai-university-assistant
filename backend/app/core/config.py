import os

# Comma-separated origins allowed to call the API from a browser.
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")

# Postgres with the pgvector extension (see docker-compose.yml: `docker compose up db`).
DATABASE_URL = os.getenv(
    "DATABASE_URL", "postgresql+psycopg://aiua:change-me@localhost:5432/aiua"
)

# Uploaded files live here (a shared volume in Docker; S3 later).
STORAGE_DIR = os.getenv("STORAGE_DIR", "./storage")
MAX_UPLOAD_BYTES = 20 * 1024 * 1024

# Must match the embedding model: bge-small-en-v1.5 and the test "fake" embedder are 384-d.
EMBEDDING_DIM = 384

_DEV_SECRET = "dev-only-change-me-dev-only-change-me"
JWT_SECRET = os.getenv("JWT_SECRET", _DEV_SECRET)
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").lower() == "true"
TOKEN_DAYS = 7

# If set (e.g. "kiet.edu"), only emails from this domain can register.
ALLOWED_EMAIL_DOMAIN = os.getenv("ALLOWED_EMAIL_DOMAIN", "").lower()

if COOKIE_SECURE and JWT_SECRET == _DEV_SECRET:
    raise RuntimeError("Set JWT_SECRET when COOKIE_SECURE=true (production)")
