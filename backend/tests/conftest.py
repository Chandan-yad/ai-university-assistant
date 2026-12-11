import os

# Must be set before the app is imported: tests use the deterministic fake embedder.
os.environ["EMBEDDING_PROVIDER"] = "fake"
os.environ["LLM_PROVIDER"] = "fake"  # never call a real model from tests

import pymupdf
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.core import config
from app.db.session import Base, get_db
from app.main import app
from app.models import Subject
from app.seed import make_teacher, seed_catalog
from app.services.ingest import claim_next, process

PASSWORD = "correct-horse-1"
# Needs Postgres with pgvector: `docker run -p 5433:5432 -e POSTGRES_PASSWORD=test
# -e POSTGRES_DB=aiua_test pgvector/pgvector:pg17` (CI uses a service container).
TEST_URL = os.getenv(
    "TEST_DATABASE_URL", "postgresql+psycopg://postgres:test@localhost:5433/aiua_test"
)
engine = create_engine(TEST_URL)


@pytest.fixture
def db(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "STORAGE_DIR", str(tmp_path / "storage"))
    with engine.begin() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with sessionmaker(engine, expire_on_commit=False)() as session:
        seed_catalog(session)
        yield session


@pytest.fixture
def client(db):
    app.dependency_overrides[get_db] = lambda: db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def new_client(db) -> TestClient:
    """A second, independent browser (own cookie jar) on the same database."""
    return TestClient(app)


def register(c, email, program_id=1, semester=3):
    return c.post(
        "/auth/register",
        json={"email": email, "password": PASSWORD, "program_id": program_id, "semester": semester},
    )


def student_client(db, email="s@example.com", semester=3):
    c = new_client(db)
    register(c, email, semester=semester)
    return c


def teacher_client(db, email="t@example.com", codes=("KCS-301",)):
    c = new_client(db)
    register(c, email)
    make_teacher(db, email, list(codes))
    return c


def subject_id(db, code):
    return db.query(Subject).filter_by(code=code).one().id


def pdf_bytes(*pages: str) -> bytes:
    doc = pymupdf.open()
    for body in pages:
        doc.new_page().insert_textbox(pymupdf.Rect(50, 50, 550, 790), body)
    return doc.tobytes()


def upload(c, name, data, *, kind="notes", visibility="official", subject_id=None, unit_id=None):
    form = {"kind": kind, "visibility": visibility}
    if subject_id is not None:
        form["subject_id"] = str(subject_id)
    if unit_id is not None:
        form["unit_id"] = str(unit_id)
    return c.post("/resources", data=form, files={"file": (name, data)})


def run_worker(db):
    """Process every pending resource, like `python -m app.worker --once`."""
    while (resource := claim_next(db)) is not None:
        process(db, resource.id)
