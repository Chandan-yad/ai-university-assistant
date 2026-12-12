import pytest

from app import seed
from app.models import Resource, Subject, Topic, Unit
from tests.conftest import register, run_worker, student_client, teacher_client


def test_aktu_catalog_is_well_formed():
    for code, (name, units) in seed.AKTU_CATALOG.items():
        assert code.startswith("KCS") and name and len(units) == 5  # every AKTU theory subject has five units
        titles = [t for _, topics in units for t in topics]
        assert all(topics for _, topics in units), code
        assert len(titles) == len(set(titles)), f"duplicate topic in {code}"  # topic mapping needs distinct titles
        assert all(len(t) <= 120 for t in titles)


def test_every_sample_note_belongs_to_a_catalog_subject():
    files = {p.stem for p in seed.SAMPLE_NOTES.glob("*.txt")}
    assert files == set(seed.AKTU_CATALOG)
    for path in seed.SAMPLE_NOTES.glob("*.txt"):
        assert path.read_text().startswith("SAMPLE NOTES")  # nobody should mistake these for official material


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
