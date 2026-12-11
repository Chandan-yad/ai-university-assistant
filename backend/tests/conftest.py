import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.session import Base, get_db
from app.main import app
from app.seed import seed_catalog

PASSWORD = "correct-horse-1"


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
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
