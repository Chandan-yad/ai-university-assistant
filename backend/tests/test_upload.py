from pathlib import Path

from app.core import config
from app.models import Chunk, Resource, Unit
from tests.conftest import (
    pdf_bytes,
    run_worker,
    student_client,
    subject_id,
    teacher_client,
    upload,
)

PDF = pdf_bytes("Stacks are last in first out.")


def test_teacher_uploads_official_pdf(client, db):
    t = teacher_client(db)
    r = upload(t, "stacks.pdf", PDF, subject_id=subject_id(db, "KCS-301"))
    assert r.status_code == 201
    assert r.json()["status"] == "pending" and r.json()["title"] == "stacks"
    assert len(list(Path(config.STORAGE_DIR).iterdir())) == 1


def test_student_cannot_upload_official_but_can_upload_private(client, db):
    s = student_client(db)
    sid = subject_id(db, "KCS-301")
    assert upload(s, "a.pdf", PDF, subject_id=sid).status_code == 403
    assert upload(s, "a.pdf", PDF, visibility="private", subject_id=sid).status_code == 201
    assert upload(s, "b.pdf", PDF, visibility="private").status_code == 201  # no subject is fine


def test_teacher_cannot_upload_to_unassigned_subject(client, db):
    t = teacher_client(db, codes=("KCS-301",))
    assert upload(t, "a.pdf", PDF, subject_id=subject_id(db, "KCS-302")).status_code == 403


def test_student_cannot_upload_to_other_semester_subject(client, db):
    s = student_client(db, semester=1)
    r = upload(s, "a.pdf", PDF, visibility="private", subject_id=subject_id(db, "KCS-301"))
    assert r.status_code == 403


def test_anonymous_is_rejected(client, db):
    assert upload(client, "a.pdf", PDF, visibility="private").status_code == 401
    assert client.get("/resources").status_code == 401
    assert client.get("/search", params={"q": "x"}).status_code == 401


def test_rejects_bad_files(client, db, monkeypatch):
    t = teacher_client(db)
    sid = subject_id(db, "KCS-301")
    assert upload(t, "x.exe", b"MZ", subject_id=sid).status_code == 415
    assert upload(t, "fake.pdf", b"<html>not a pdf</html>", subject_id=sid).status_code == 415
    assert upload(t, "bad.txt", b"\xff\xfe\x00bad", subject_id=sid).status_code == 415
    monkeypatch.setattr(config, "MAX_UPLOAD_BYTES", 10)
    assert upload(t, "big.txt", b"x" * 11, subject_id=sid).status_code == 413
    assert db.query(Resource).count() == 0
    assert not list(Path(config.STORAGE_DIR).glob("*"))  # nothing stored for rejected files


def test_rejects_bad_metadata(client, db):
    t = teacher_client(db)
    sid = subject_id(db, "KCS-301")
    other_unit = db.query(Unit).filter(Unit.subject_id != sid).first().id
    assert upload(t, "a.pdf", PDF, kind="memes", subject_id=sid).status_code == 422
    assert upload(t, "a.pdf", PDF).status_code == 422  # official needs a subject
    assert upload(t, "a.pdf", PDF, subject_id=sid, unit_id=other_unit).status_code == 422


def test_filename_cannot_escape_storage(client, db):
    t = teacher_client(db)
    r = upload(t, "../../evil.pdf", PDF, subject_id=subject_id(db, "KCS-301"))
    assert r.status_code == 201 and r.json()["title"] == "evil"
    stored = list(Path(config.STORAGE_DIR).iterdir())
    assert len(stored) == 1 and stored[0].parent == Path(config.STORAGE_DIR)


def test_listing_shows_only_what_the_user_may_see(client, db):
    t = teacher_client(db)
    sid = subject_id(db, "KCS-301")
    upload(t, "official.pdf", PDF, subject_id=sid)
    s1, s2 = student_client(db, "a@example.com"), student_client(db, "b@example.com")
    upload(s1, "mine.pdf", PDF, visibility="private")

    assert [r["title"] for r in s1.get("/resources").json()] == ["mine"]  # official still pending
    run_worker(db)
    assert {r["title"] for r in s1.get("/resources").json()} == {"mine", "official"}
    assert {r["title"] for r in s2.get("/resources").json()} == {"official"}
    assert {r["title"]: r["mine"] for r in s1.get("/resources").json()} == {"mine": True, "official": False}


def test_failure_details_only_for_the_uploader(client, db):
    t = teacher_client(db)
    sid = subject_id(db, "KCS-301")
    rid = upload(t, "blank.pdf", pdf_bytes(""), subject_id=sid).json()["id"]
    run_worker(db)
    assert t.get(f"/resources/{rid}").json()["status"] == "failed"
    assert "No extractable text" in t.get(f"/resources/{rid}").json()["error"]
    other = teacher_client(db, "t2@example.com", codes=("KCS-301",))
    assert other.get(f"/resources/{rid}").status_code == 404  # failed official is not visible


def test_retry_only_by_owner_and_only_when_failed(client, db):
    t = teacher_client(db)
    rid = upload(t, "blank.pdf", pdf_bytes(""), subject_id=subject_id(db, "KCS-301")).json()["id"]
    assert t.post(f"/resources/{rid}/retry").status_code == 409  # still pending
    run_worker(db)
    stranger = student_client(db)
    assert stranger.post(f"/resources/{rid}/retry").status_code == 404
    r = t.post(f"/resources/{rid}/retry")
    assert r.status_code == 200 and r.json()["status"] == "pending" and r.json()["error"] is None


def test_delete_removes_row_chunks_and_file(client, db):
    t = teacher_client(db)
    rid = upload(t, "a.pdf", PDF, subject_id=subject_id(db, "KCS-301")).json()["id"]
    run_worker(db)
    assert db.query(Chunk).count() > 0
    assert t.delete(f"/resources/{rid}").status_code == 204
    assert db.query(Resource).count() == 0 and db.query(Chunk).count() == 0
    assert not list(Path(config.STORAGE_DIR).glob("*"))


def test_only_the_uploader_can_delete(client, db):
    t = teacher_client(db)
    rid = upload(t, "a.pdf", PDF, subject_id=subject_id(db, "KCS-301")).json()["id"]
    run_worker(db)
    s = student_client(db)
    assert s.get(f"/resources/{rid}").status_code == 200
    assert s.delete(f"/resources/{rid}").status_code == 403
    assert db.get(Resource, rid) is not None
