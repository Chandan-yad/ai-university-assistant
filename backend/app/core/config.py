import os

# Comma-separated origins allowed to call the API from a browser.
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")
