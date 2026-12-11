from app.core import config
from tests.conftest import PASSWORD, register


def test_register_logs_in_and_me_works(client):
    r = register(client, "Asha@Example.com")
    assert r.status_code == 201
    assert "httponly" in r.headers["set-cookie"].lower()
    me = client.get("/auth/me").json()
    assert me["email"] == "asha@example.com" and me["role"] == "student"


def test_password_is_not_stored_in_plain_text(client, db):
    from app.models import User

    register(client, "a@example.com")
    assert PASSWORD not in db.query(User).one().password_hash


def test_cannot_choose_teacher_role_at_registration(client):
    r = client.post(
        "/auth/register",
        json={"email": "t@example.com", "password": PASSWORD, "program_id": 1,
              "semester": 3, "role": "teacher"},
    )
    assert r.json()["role"] == "student"


def test_duplicate_email_rejected(client):
    register(client, "a@example.com")
    assert register(client, "A@example.com").status_code == 409


def test_short_password_and_unknown_program_rejected(client):
    short = client.post("/auth/register", json={"email": "a@example.com", "password": "short",
                                                 "program_id": 1, "semester": 3})
    assert short.status_code == 422
    assert register(client, "b@example.com", program_id=999).status_code == 422


def test_login_wrong_password_and_unknown_email_look_the_same(client):
    register(client, "a@example.com")
    client.post("/auth/logout")
    bad_pw = client.post("/auth/login", json={"email": "a@example.com", "password": "nope-nope-1"})
    no_user = client.post("/auth/login", json={"email": "x@example.com", "password": "nope-nope-1"})
    assert bad_pw.status_code == no_user.status_code == 401
    assert bad_pw.json() == no_user.json()


def test_login_then_logout(client):
    register(client, "a@example.com")
    client.post("/auth/logout")
    assert client.get("/auth/me").status_code == 401
    assert client.post("/auth/login", json={"email": "a@example.com", "password": PASSWORD}).status_code == 200
    assert client.get("/auth/me").status_code == 200
    client.post("/auth/logout")
    assert client.get("/auth/me").status_code == 401


def test_garbage_token_is_unauthenticated(client):
    client.cookies.set("access_token", "not-a-jwt")
    assert client.get("/auth/me").status_code == 401


def test_email_domain_restriction(client, monkeypatch):
    monkeypatch.setattr(config, "ALLOWED_EMAIL_DOMAIN", "kiet.edu")
    from app.api.routes import auth

    monkeypatch.setattr(auth, "ALLOWED_EMAIL_DOMAIN", "kiet.edu")
    assert register(client, "a@gmail.com").status_code == 403
    assert register(client, "a@kiet.edu").status_code == 201
