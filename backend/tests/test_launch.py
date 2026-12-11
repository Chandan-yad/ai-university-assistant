from datetime import UTC, datetime, timedelta

import sentry_sdk

from app import metrics
from app.core import config, sentry
from app.models import AiMessage, Attempt, Question, Topic, User
from tests.conftest import student_client, subject_id, teacher_client, upload


def user_id(db, email):
    return db.query(User).filter_by(email=email).one().id


def topic(db, title):
    return db.query(Topic).filter_by(title=title).one()


def question(db, title, text="Explain it"):
    t = topic(db, title)
    q = Question(subject_id=subject_id(db, "KCS-301"), topic_id=t.id, source="generated", text=text,
                 marks=5, status="approved")
    db.add(q)
    db.commit()
    return q


def attempt(db, uid, q, score, max_score=5, at=None):
    a = Attempt(user_id=uid, question_id=q.id, answer="x", score=score, max_score=max_score, feedback="f")
    if at:
        a.created_at = at
    db.add(a)
    db.commit()


# --- progress ---


def test_progress_requires_login_and_starts_empty(client, db):
    assert client.get("/progress").status_code == 401
    body = student_client(db).get("/progress").json()
    assert body["topics"] == [] and body["recent"] == [] and (body["asked"], body["attempts"]) == (0, 0)
    assert body["daily_token_limit"] == config.DAILY_TOKEN_LIMIT and body["tokens_used_today"] == 0


def test_progress_groups_by_topic_weakest_first_and_ignores_other_users(client, db):
    s = student_client(db)
    other = student_client(db, "o@example.com")
    uid, oid = user_id(db, "s@example.com"), user_id(db, "o@example.com")
    stack, tree = question(db, "Stack operations", "Q-stack"), question(db, "BST", "Q-bst")
    attempt(db, uid, stack, 2)
    attempt(db, uid, stack, 4)
    attempt(db, uid, tree, 5)
    attempt(db, oid, tree, 0)  # must not leak into s's numbers
    body = s.get("/progress").json()
    assert [(t["topic"], t["attempts"], t["average_percent"], t["best_percent"]) for t in body["topics"]] == [
        ("Stack operations", 2, 60.0, 80.0),
        ("BST", 1, 100.0, 100.0),
    ]
    assert body["topics"][0]["subject_code"] == "KCS-301" and body["attempts"] == 3
    assert other.get("/progress").json()["topics"][0]["average_percent"] == 0.0


def test_progress_counts_attempts_on_unmapped_questions_but_lists_no_topic(client, db):
    s = student_client(db)
    q = Question(subject_id=subject_id(db, "KCS-301"), topic_id=None, source="pyq", text="Unmapped one",
                 marks=2, status="approved")
    db.add(q)
    db.commit()
    attempt(db, user_id(db, "s@example.com"), q, 1, 2)
    body = s.get("/progress").json()
    assert body["attempts"] == 1 and body["topics"] == []
    assert [(r["question"], r["score"], r["max_score"]) for r in body["recent"]] == [("Unmapped one", 1, 2)]


def test_recent_is_newest_first_and_capped_at_five(client, db):
    s = student_client(db)
    uid = user_id(db, "s@example.com")
    base = datetime.now(UTC) - timedelta(hours=10)
    for i in range(7):
        attempt(db, uid, question(db, "BST", f"Q{i}"), 1, at=base + timedelta(hours=i))
    assert [r["question"] for r in s.get("/progress").json()["recent"]] == ["Q6", "Q5", "Q4", "Q3", "Q2"]


def test_asked_counts_assistant_questions_but_not_metering_rows(client, db):
    s = student_client(db)
    uid = user_id(db, "s@example.com")
    for text in ("What is a stack?", "[generate] Stack operations", "[grade] q1"):
        db.add(AiMessage(user_id=uid, question=text, answer="a", grounded=True, input_tokens=10, output_tokens=5))
    db.commit()
    body = s.get("/progress").json()
    assert body["asked"] == 1 and body["tokens_used_today"] == 45


# --- weekly metrics ---


def test_weekly_metrics(client, db):
    student_client(db)
    student_client(db, "o@example.com")
    s, o = user_id(db, "s@example.com"), user_id(db, "o@example.com")
    now, old = datetime.now(UTC), datetime.now(UTC) - timedelta(days=30)
    rows = [
        AiMessage(user_id=s, question="q1", answer="a", grounded=True, rating=1, input_tokens=100, output_tokens=10),
        AiMessage(user_id=s, question="q2", answer="a", grounded=False, rating=-1, input_tokens=0, output_tokens=0),
        AiMessage(user_id=s, question="[grade] q9", answer="a", grounded=True, input_tokens=50, output_tokens=5),
        AiMessage(user_id=o, question="ancient", answer="a", grounded=True, input_tokens=999, output_tokens=999,
                  created_at=old),
    ]
    db.add_all(rows)
    db.commit()
    attempt(db, o, question(db, "BST"), 4, at=now)
    m = metrics.weekly(db, 7)
    assert m["students_total"] == 2 and m["active_users"] == 2
    assert (m["assistant_questions"], m["grounded_rate"]) == (2, 0.5)
    assert (m["helpful"], m["not_helpful"]) == (1, 1)
    assert (m["practice_attempts"], m["average_score_percent"]) == (1, 80.0)
    assert (m["tokens_in"], m["tokens_out"]) == (150, 15)  # the 30-day-old row is outside the window
    assert metrics.weekly(db, 60)["tokens_in"] == 1149


def test_weekly_metrics_on_an_empty_database(client, db):
    m = metrics.weekly(db)
    assert m["assistant_questions"] == 0 and m["grounded_rate"] is None and m["active_users"] == 0


# --- Sentry ---


def test_sentry_is_off_without_a_dsn(monkeypatch):
    monkeypatch.setattr(config, "SENTRY_DSN", "")
    monkeypatch.setattr(sentry_sdk, "init", lambda **kw: (_ for _ in ()).throw(AssertionError("must not init")))
    assert sentry.init() is False


def test_sentry_init_scrubs_personal_data(monkeypatch):
    seen = {}
    monkeypatch.setattr(config, "SENTRY_DSN", "https://k@o0.ingest.sentry.io/1")
    monkeypatch.setattr(sentry_sdk, "init", lambda **kw: seen.update(kw))
    assert sentry.init() is True
    assert seen["max_request_body_size"] == "never" and seen["before_send"] is sentry.scrub
    event = {
        "message": "boom",
        "request": {"url": "/ai/ask", "data": {"question": "my private doubt"}, "cookies": {"access_token": "t"}},
        "user": {"email": "s@example.com"},
        "exception": {"values": [{"stacktrace": {"frames": [{"function": "ask", "vars": {"question": "secret"}}]}}]},
    }
    out = sentry.scrub(event, {})
    assert out["message"] == "boom" and "request" not in out and "user" not in out
    assert "vars" not in out["exception"]["values"][0]["stacktrace"]["frames"][0]


# --- upload cap ---


def test_private_file_cap_per_student_but_not_for_teachers(client, db, monkeypatch):
    monkeypatch.setattr(config, "MAX_PRIVATE_FILES", 2)
    s = student_client(db)
    ids = [upload(s, f"n{i}.txt", b"some private notes here", visibility="private").json().get("id") for i in range(2)]
    r = upload(s, "n3.txt", b"some private notes here", visibility="private")
    assert r.status_code == 429 and "2 private files" in r.json()["detail"]
    assert s.delete(f"/resources/{ids[0]}").status_code == 204  # deleting frees a slot
    assert upload(s, "n4.txt", b"some private notes here", visibility="private").status_code == 201
    assert upload(student_client(db, "o@example.com"), "x.txt", b"another student", visibility="private").status_code == 201
    t = teacher_client(db)
    for i in range(3):  # official uploads are not capped
        assert upload(t, f"o{i}.txt", b"official notes text", subject_id=subject_id(db, "KCS-301")).status_code == 201
