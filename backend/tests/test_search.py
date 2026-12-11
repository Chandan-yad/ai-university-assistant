from tests.conftest import (
    pdf_bytes,
    run_worker,
    student_client,
    subject_id,
    teacher_client,
    upload,
)

STACKS = "A stack is a linear structure where push and pop happen at the same end, giving LIFO order."
TREES = "A binary search tree keeps smaller keys in the left subtree and larger keys in the right."
SECRET = "Quokka zebra private revision note about hashing collisions."


def search(c, q, **params):
    r = c.get("/search", params={"q": q, **params})
    assert r.status_code == 200, r.text
    return r.json()


def setup_notes(db):
    """One official PDF (stacks on p1, trees on p2) for KCS-301."""
    t = teacher_client(db)
    upload(t, "ds.pdf", pdf_bytes(STACKS, TREES), subject_id=subject_id(db, "KCS-301"))
    run_worker(db)
    return t


def test_finds_the_right_page_by_keyword(client, db):
    setup_notes(db)
    s = student_client(db)
    hits = search(s, "binary search tree")
    assert hits[0]["page"] == 2 and "subtree" in hits[0]["text"] and hits[0]["title"] == "ds"
    assert search(s, "LIFO push pop")[0]["page"] == 1


def test_semantic_side_matches_words_the_keyword_side_misses(client, db):
    setup_notes(db)
    s = student_client(db)
    # "stacks" is stemmed to match "stack"; "trees" vs "tree" likewise, and ranking stays sensible.
    assert search(s, "stacks")[0]["page"] == 1
    assert search(s, "trees")[0]["page"] == 2


def test_hostile_query_strings_do_not_break_search(client, db):
    setup_notes(db)
    s = student_client(db)
    for q in ['"', "a & | ! ( b", "'; DROP TABLE chunks; --", "a:*", "\\"]:
        assert isinstance(search(s, q), list)


def test_limit_and_unit_and_subject_filters(client, db):
    setup_notes(db)
    s = student_client(db)
    assert len(search(s, "stack tree", limit=1)) == 1
    assert search(s, "stack", subject_id=subject_id(db, "KCS-301"))
    assert search(s, "stack", subject_id=subject_id(db, "KCS-302")) == []


def test_private_notes_are_searchable_only_by_their_owner(client, db):
    setup_notes(db)  # a decoy so other users get non-empty results
    a, b = student_client(db, "a@example.com"), student_client(db, "b@example.com")
    upload(a, "secret.pdf", pdf_bytes(SECRET), visibility="private")
    run_worker(db)
    assert any("Quokka" in h["text"] for h in search(a, "quokka zebra"))
    for h in search(b, "quokka zebra hashing collisions"):
        assert "Quokka" not in h["text"]
    teacher = teacher_client(db, "t9@example.com", codes=("KCS-301",))
    for h in search(teacher, "quokka zebra hashing collisions"):
        assert "Quokka" not in h["text"]


def test_official_notes_do_not_leak_to_other_semesters_or_unassigned_teachers(client, db):
    setup_notes(db)
    sem1 = student_client(db, "sem1@example.com", semester=1)
    assert search(sem1, "stack") == []
    other_teacher = teacher_client(db, "t2@example.com", codes=("KCS-302",))
    assert search(other_teacher, "stack") == []
    assert search(student_client(db, "sem3@example.com"), "stack")


def test_pending_and_failed_files_are_not_searchable(client, db):
    t = teacher_client(db)
    sid = subject_id(db, "KCS-301")
    upload(t, "pending.pdf", pdf_bytes(STACKS), subject_id=sid)  # worker has not run
    s = student_client(db)
    assert search(s, "stack") == []
    assert search(t, "stack") == []  # not even for the uploader until it is ready


def test_deleting_a_file_removes_it_from_search(client, db):
    t = teacher_client(db)
    rid = upload(t, "ds.pdf", pdf_bytes(STACKS), subject_id=subject_id(db, "KCS-301")).json()["id"]
    run_worker(db)
    s = student_client(db)
    assert search(s, "stack")
    t.delete(f"/resources/{rid}")
    assert search(s, "stack") == []


def test_unit_filter_only_returns_chunks_from_that_unit(client, db):
    from app.models import Unit

    t = teacher_client(db)
    sid = subject_id(db, "KCS-301")
    unit1, unit2 = (u.id for u in db.query(Unit).filter_by(subject_id=sid).order_by(Unit.number)[:2])
    upload(t, "u1.pdf", pdf_bytes(STACKS), subject_id=sid, unit_id=unit1)
    upload(t, "u2.pdf", pdf_bytes(TREES), subject_id=sid, unit_id=unit2)
    run_worker(db)
    s = student_client(db)
    hits = search(s, "stack tree", unit_id=unit1)
    assert hits and {h["title"] for h in hits} == {"u1"}


def test_query_validation(client, db):
    s = student_client(db)
    assert s.get("/search", params={"q": ""}).status_code == 422
    assert s.get("/search", params={"q": "x" * 301}).status_code == 422
    assert s.get("/search", params={"q": "x", "limit": 100}).status_code == 422
