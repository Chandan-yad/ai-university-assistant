import os
import subprocess
import sys
from pathlib import Path

from sqlalchemy import inspect, text

from app.db.session import Base
from app.models import Program, Subject, User
from app.seed import make_teacher, seed_catalog
from tests.conftest import TEST_URL, engine, new_client, register


def test_programs_is_public(client):
    r = client.get("/programs")
    assert r.status_code == 200 and r.json()[0]["name"] == "B.Tech CSE"


def test_seed_is_idempotent(db):
    seed_catalog(db)
    assert db.query(Subject).count() == 3 and db.query(Program).count() == 1


def test_student_sees_only_their_semester(client, db):
    db.add(Subject(program_id=1, semester=4, code="KCS-401", name="Sem 4 subject"))
    db.commit()
    register(client, "a@example.com", semester=3)
    codes = [s["code"] for s in client.get("/subjects").json()]
    assert codes == ["KCS-301", "KCS-302", "KCS-303"]


def test_subject_detail_has_units_and_topics(client):
    register(client, "a@example.com")
    sid = client.get("/subjects").json()[0]["id"]
    d = client.get(f"/subjects/{sid}").json()
    assert [u["number"] for u in d["units"]] == [1, 2, 3, 4, 5]
    assert d["units"][0]["topics"]


def test_student_cannot_open_other_semester_subject(client, db):
    other = Subject(program_id=1, semester=4, code="KCS-401", name="Sem 4 subject")
    db.add(other)
    db.commit()
    register(client, "a@example.com", semester=3)
    assert client.get(f"/subjects/{other.id}").status_code == 404


def test_anonymous_is_rejected(client):
    assert client.get("/subjects").status_code == 401
    assert client.get("/subjects/1").status_code == 401
    assert client.get("/teacher/subjects").status_code == 401


def test_student_is_refused_teacher_routes(client):
    register(client, "a@example.com")
    assert client.get("/teacher/subjects").status_code == 403


def test_teacher_sees_only_assigned_subjects(client, db):
    register(new_client(db), "t@example.com")
    make_teacher(db, "t@example.com", ["KCS-301"])
    t = new_client(db)
    t.post("/auth/login", json={"email": "t@example.com", "password": "correct-horse-1"})
    assert [s["code"] for s in t.get("/teacher/subjects").json()] == ["KCS-301"]
    assert t.get("/subjects").status_code == 403  # student-only list
    ids = {s.code: s.id for s in db.query(Subject)}
    assert t.get(f"/subjects/{ids['KCS-301']}").status_code == 200
    assert t.get(f"/subjects/{ids['KCS-302']}").status_code == 404


def test_make_teacher_changes_role(db, client):
    register(client, "t@example.com")
    make_teacher(db, "t@example.com", ["KCS-301"])
    assert db.query(User).one().role == "teacher"


def test_migrations_create_every_model_table():
    with engine.begin() as conn:  # start from an empty schema so every migration really runs
        conn.execute(text("DROP SCHEMA public CASCADE"))
        conn.execute(text("CREATE SCHEMA public"))
    backend = Path(__file__).resolve().parents[1]
    subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"],
                   cwd=backend, env={**os.environ, "DATABASE_URL": TEST_URL}, check=True)
    assert set(Base.metadata.tables) <= set(inspect(engine).get_table_names())
