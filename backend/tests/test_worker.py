from datetime import UTC, datetime, timedelta

from app.core import config
from app.models import Chunk, Resource, User
from app.services import storage
from app.services.embeddings import _fake, embed_passages
from app.services.ingest import (
    CHUNK_CHARS,
    MAX_ATTEMPTS,
    STALE_AFTER,
    chunk_pages,
    claim_next,
    process,
)
from tests.conftest import pdf_bytes, run_worker, subject_id, teacher_client, upload


def make_resource(db, name, data):
    owner = db.query(User).first() or User(email="o@example.com", password_hash="x")
    db.add(owner)
    db.flush()
    key = f"k-{name}"
    storage.save(key, data)
    r = Resource(owner_id=owner.id, visibility="private", kind="notes", title=name,
                 filename=name, object_key=key)
    db.add(r)
    db.commit()
    return r


def test_chunks_never_cross_pages():
    chunks = chunk_pages([(1, "First page text is here."), (2, "Second page text is here.")])
    assert [p for p, _ in chunks] == [1, 2]


def test_long_paragraphs_are_split_and_tiny_ones_dropped():
    chunks = chunk_pages([(1, "word " * 1000), (2, "tiny")])
    assert len(chunks) > 1 and all(len(t) <= CHUNK_CHARS for _, t in chunks)
    assert all(p == 1 for p, _ in chunks)


def test_paragraphs_are_grouped_up_to_the_limit():
    text = "\n\n".join(f"Paragraph number {i} has some words in it." for i in range(5))
    assert len(chunk_pages([(1, text)])) == 1


def test_fake_embedder_is_unit_length_and_word_sensitive():
    a, b, c = _fake("binary tree traversal"), _fake("tree traversal order"), _fake("cache memory")
    dot = lambda x, y: sum(p * q for p, q in zip(x, y, strict=True))
    assert abs(dot(a, a) - 1) < 1e-9
    assert dot(a, b) > dot(a, c)
    assert len(embed_passages(["x"])[0]) == config.EMBEDDING_DIM


def test_pdf_becomes_ready_with_page_numbers(db):
    r = make_resource(db, "n.pdf", pdf_bytes("Alpha page one has enough text.", "Beta page two has enough text."))
    process(db, r.id)
    db.refresh(r)
    assert r.status == "ready" and r.error is None
    assert sorted(c.page for c in db.query(Chunk).filter_by(resource_id=r.id)) == [1, 2]


def test_text_file_has_no_pages(db):
    r = make_resource(db, "n.txt", b"A short plain text note about queues.")
    process(db, r.id)
    assert db.query(Chunk).filter_by(resource_id=r.id).one().page is None


def test_reprocessing_replaces_chunks(db):
    r = make_resource(db, "n.txt", b"A short plain text note about queues.")
    process(db, r.id)
    process(db, r.id)
    assert db.query(Chunk).filter_by(resource_id=r.id).count() == 1


def test_blank_pdf_fails_with_a_clear_message(db):
    r = make_resource(db, "blank.pdf", pdf_bytes(""))
    process(db, r.id)
    db.refresh(r)
    assert r.status == "failed" and "No extractable text" in r.error


def test_corrupt_pdf_fails_instead_of_crashing_the_worker(db):
    r = make_resource(db, "bad.pdf", b"%PDF-1.4 this is garbage")
    process(db, r.id)
    db.refresh(r)
    assert r.status == "failed" and r.error
    assert db.query(Chunk).count() == 0


def test_missing_file_fails_cleanly(db):
    r = make_resource(db, "n.txt", b"A short plain text note about queues.")
    storage.delete(r.object_key)
    process(db, r.id)
    db.refresh(r)
    assert r.status == "failed"


def test_resource_deleted_while_queued_is_ignored(db):
    r = make_resource(db, "n.txt", b"A short plain text note about queues.")
    rid = r.id
    db.delete(r)
    db.commit()
    process(db, rid)  # must not raise


def test_claim_takes_each_resource_once_in_order(db):
    a = make_resource(db, "a.txt", b"First note about stacks and queues.")
    b = make_resource(db, "b.txt", b"Second note about trees and graphs.")
    first, second = claim_next(db), claim_next(db)
    assert (first.id, second.id) == (a.id, b.id)
    assert first.status == "processing" and first.attempts == 1
    assert claim_next(db) is None


def test_stale_processing_is_retried_then_given_up(db):
    r = make_resource(db, "a.txt", b"A note about stacks and queues here.")
    old = datetime.now(UTC) - STALE_AFTER - timedelta(minutes=1)
    r.status, r.claimed_at, r.attempts = "processing", old, 1
    db.commit()
    assert claim_next(db).id == r.id  # a crashed worker's job is picked up again

    r.status, r.claimed_at, r.attempts = "processing", old, MAX_ATTEMPTS
    db.commit()
    assert claim_next(db) is None
    db.refresh(r)
    assert r.status == "failed"


def test_fresh_processing_is_left_alone(db):
    r = make_resource(db, "a.txt", b"A note about stacks and queues here.")
    r.status, r.claimed_at, r.attempts = "processing", datetime.now(UTC), 1
    db.commit()
    assert claim_next(db) is None


def test_end_to_end_upload_then_worker(client, db):
    t = teacher_client(db)
    rid = upload(t, "n.pdf", pdf_bytes("Queues are first in first out."),
                 subject_id=subject_id(db, "KCS-301")).json()["id"]
    run_worker(db)
    assert t.get(f"/resources/{rid}").json()["status"] == "ready"
