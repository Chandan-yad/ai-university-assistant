import pytest

from app import seed
from app.models import Question, Resource, Subject, Topic, Unit
from app.services import pyq
from tests.conftest import (
    new_client,
    register,
    run_worker,
    student_client,
    subject_id,
    teacher_client,
)

SAMPLED = {"KCS301", "KCS302", "KCS303"}  # the subjects that have sample notes and papers


def test_aktu_catalog_is_well_formed():
    assert len(seed.AKTU_CATALOG) >= 8  # students asked for at least eight subjects
    for code, (name, units) in seed.AKTU_CATALOG.items():
        assert name and units, code
        titles = [t for _, topics in units for t in topics]
        assert all(topics for _, topics in units), code
        assert len(titles) == len(set(titles)), f"duplicate topic in {code}"  # topic mapping needs distinct titles
        assert all(len(t) <= 120 for t in titles)
    assert all(len(units) == 5 for code, (_, units) in seed.AKTU_CATALOG.items() if code in SAMPLED)  # five-unit theory


def test_every_sample_file_belongs_to_a_catalog_subject():
    notes = {p.stem for p in seed.SAMPLE_NOTES.glob("*.txt")}
    papers = {p.stem.split("-")[0] for p in seed.SAMPLE_PAPERS.glob("*.txt")}
    assert notes == papers == SAMPLED
    for path in [*seed.SAMPLE_NOTES.glob("*.txt"), *seed.SAMPLE_PAPERS.glob("*.txt")]:
        assert path.read_text().startswith("SAMPLE")  # nobody should mistake these for official material


def test_seeding_the_real_catalog_is_idempotent_and_leaves_the_sample_alone(db):
    seed.seed_catalog(db, seed.AKTU_CATALOG)
    seed.seed_catalog(db, seed.AKTU_CATALOG)
    codes = {s.code for s in db.query(Subject)}
    assert {"KCS301", "KCS302", "KCS303", "KCS-301"} <= codes  # conftest already seeded the invented outline
    assert db.query(Subject).filter_by(code="KCS301").count() == 1
    expected = sum(len(topics) for _, topics in seed.AKTU_CATALOG["KCS301"][1])
    count = db.query(Topic).join(Unit, Unit.id == Topic.unit_id).join(Subject, Subject.id == Unit.subject_id)
    assert count.filter(Subject.code == "KCS301").count() == expected  # no duplicates after two runs


def test_sample_notes_are_uploaded_once_indexed_and_searchable(client, db):
    seed.seed_catalog(db, seed.AKTU_CATALOG)
    teacher_client(db, "t@example.com", codes=("KCS301",))
    assert seed.load_sample_notes(db, "t@example.com") == 3
    assert seed.load_sample_notes(db, "t@example.com") == 0  # running it twice adds nothing
    run_worker(db)
    assert {r.status for r in db.query(Resource)} == {"ready"}
    student = student_client(db)
    hits = student.get("/search", params={"q": "Dijkstra shortest path non-negative weights"}).json()
    assert hits and hits[0]["title"] == "KCS301 sample notes"
    subject = next(s for s in student.get("/subjects").json() if s["code"] == "KCS301")
    assert subject["name"] == "Data Structure"


def test_only_a_teacher_can_own_the_sample_notes(client, db):
    seed.seed_catalog(db, seed.AKTU_CATALOG)
    register(client, "plain@example.com")
    with pytest.raises(SystemExit):
        seed.load_sample_notes(db, "plain@example.com")
    with pytest.raises(SystemExit):
        seed.load_sample_notes(db, "nobody@example.com")


def test_sample_papers_become_approved_questions_and_badges(client, db, monkeypatch):
    monkeypatch.setattr(pyq, "TOPIC_MIN_SIM", 0.0)  # the fake embedder is only a bag of words
    seed.seed_catalog(db, seed.AKTU_CATALOG)
    teacher_client(db, "t@example.com", codes=("KCS301", "KCS302", "KCS303"))
    assert seed.load_sample_papers(db, "t@example.com") == 6
    assert seed.load_sample_papers(db, "t@example.com") == 0  # idempotent
    run_worker(db)
    assert {r.status for r in db.query(Resource)} == {"ready"}
    for code in SAMPLED:
        questions = db.query(Question).join(Subject, Subject.id == Question.subject_id).filter(Subject.code == code)
        # every paper has 7 short answers, 5 long answers and 2 x 2 long questions; each paper is read separately
        assert questions.count() == 2 * 16, code
        assert {q.exam for q in questions} == {f"{code} sample paper 2023-24", f"{code} sample paper 2024-25"}
        assert {q.marks for q in questions} == {2, 7}
    detail = student_client(db).get(f"/subjects/{subject_id(db, 'KCS301')}").json()
    assert any(t["badge"] for u in detail["units"] for t in u["topics"])


def test_admin_can_list_and_review_everything_but_a_plain_user_cannot_become_one(client, db):
    seed.seed_catalog(db, seed.AKTU_CATALOG)
    admin = new_client(db)
    register(admin, "a@example.com")
    seed.make_admin(db, "a@example.com")
    me = admin.get("/auth/me").json()
    assert me["role"] == "admin"
    assert {s["code"] for s in admin.get("/teacher/subjects").json()} >= {"KCS301", "KCS302", "KCS303"}
    assert admin.get(f"/teacher/questions?subject_id={subject_id(db, 'KCS301')}&status=pending").status_code == 200
    with pytest.raises(SystemExit):
        seed.make_admin(db, "nobody@example.com")
