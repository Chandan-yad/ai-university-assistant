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

# The first admin account, created (once) when the API starts. Admins then create faculty accounts in the app.
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "").strip().lower()
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "")
# Load the invented sample notes and past papers (owned by a system account) on every start. Set to
# "false" once you have real material.
LOAD_SAMPLE_MATERIAL = os.getenv("LOAD_SAMPLE_MATERIAL", "true").lower() != "false"

if COOKIE_SECURE and JWT_SECRET == _DEV_SECRET:
    raise RuntimeError("Set JWT_SECRET when COOKIE_SECURE=true (production)")

# --- AI assistant
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "anthropic")  # "anthropic" | "openai" (any compatible server) | "fake"
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "")  # for provider "openai", e.g. http://localhost:11434/v1
LLM_API_KEY = os.getenv("LLM_API_KEY", "")  # for provider "openai"; Ollama needs none
LLM_MODEL = os.getenv("LLM_MODEL", "claude-haiku-5-5")  # cheap and fast; set claude-opus-5-5 for max quality
# Cosine similarity (bge-small) below which we answer "not enough evidence" without calling the LLM.
# Measured on a tiny sample: irrelevant queries ~0.44, relevant 0.64-0.77. Tune with the eval set.
MIN_SIMILARITY = float(os.getenv("MIN_SIMILARITY", "0.55"))
# Per-user cap on LLM tokens per UTC day (input + output). Keeps a public deployment's bill bounded.
DAILY_TOKEN_LIMIT = int(os.getenv("DAILY_TOKEN_LIMIT", "60000"))

# --- launch safety
MAX_PRIVATE_FILES = int(os.getenv("MAX_PRIVATE_FILES", "30"))  # per student; teachers are not capped
SENTRY_DSN = os.getenv("SENTRY_DSN", "")  # empty = error tracking off

# Scanned PDFs: pages with no text layer are read with Tesseract when it is installed (the Docker image has it).
# Slow (a few seconds a page), so the worker stops after this many pages per file.
OCR_MAX_PAGES = int(os.getenv("OCR_MAX_PAGES", "60"))
