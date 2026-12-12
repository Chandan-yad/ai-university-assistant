from app import seed
from app.api.routes.admin import SYSTEM_EMAIL
from tests.conftest import (
    PASSWORD,
    new_client,
    register,
    run_worker,
    student_client,
    subject_id,
    teacher_client,
    upload,
)


def admin_client(db, email="boss@example.com"):
    c = new_client(db)
    register(c, email)
    seed.make_admin(db, email)
    return c


def test_only_admins_reach_the_admin_api(client, db):
    for c in (student_client(db), teacher_client(db), new_client(db)):
        assert c.get("/admin/users").status_code in {401, 403}
        assert c.get("/admin/overview").status_code in {401, 403}
        assert c.post("/admin/users", json={"email": "x@example.com", "password": PASSWORD}).status_code in {401, 403}
    assert admin_client(db).get("/admin/users").status_code == 200


def test_admin_creates_faculty_who_log_in_to_their_own_portal_and_only_see_their_subjects(client, db):
    admin = admin_client(db)
    kcs301 = subject_id(db, "KCS-301")
    made = admin.post("/admin/users", json={"email": "Prof@Example.com", "password": PASSWORD,
                                            "role": "teacher", "subject_ids": [kcs301]})
    assert made.status_code == 201
    assert made.json()["email"] == "prof@example.com" and made.json()["subjects"] == ["KCS-301"]
    assert admin.post("/admin/users", json={"email": "prof@example.com", "password": PASSWORD}).status_code == 409
    assert admin.post("/admin/users", json={"email": "p2@example.com", "password": PASSWORD,
                                            "subject_ids": [99999]}).status_code == 422

    prof = new_client(db)
    assert prof.post("/auth/login", json={"email": "prof@example.com", "password": PASSWORD,
                                          "portal": "student"}).status_code == 403
    assert prof.post("/auth/login", json={"email": "prof@example.com", "password": PASSWORD,
                                          "portal": "teacher"}).status_code == 200
    assert [s["code"] for s in prof.get("/teacher/subjects").json()] == ["KCS-301"]
    assert prof.get("/admin/users").status_code == 403
    other = subject_id(db, "KCS-302")
    assert upload(prof, "n.txt", b"hello world", subject_id=other).status_code == 403  # not their subject
    assert upload(prof, "n.txt", b"hello world", subject_id=kcs301).status_code == 201


def test_admin_changes_subjects_resets_a_password_and_cannot_demote_themselves(client, db):
    admin = admin_client(db)
    teacher = teacher_client(db, "t@example.com", codes=("KCS-301",))
    row = next(u for u in admin.get("/admin/users", params={"role": "teacher"}).json() if u["email"] == "t@example.com")
    k302 = subject_id(db, "KCS-302")
    changed = admin.post(f"/admin/users/{row['id']}", json={"subject_ids": [k302], "password": "brand-new-pass-1"})
    assert changed.status_code == 200 and changed.json()["subjects"] == ["KCS-302"]
    assert [s["code"] for s in teacher.get("/teacher/subjects").json()] == ["KCS-302"]
    fresh = new_client(db)
    assert fresh.post("/auth/login", json={"email": "t@example.com", "password": "brand-new-pass-1",
                                           "portal": "teacher"}).status_code == 200
    me = admin.get("/auth/me").json()
    assert admin.post(f"/admin/users/{me['id']}", json={"role": "teacher"}).status_code == 400
    assert admin.post("/admin/users/9999", json={"role": "admin"}).status_code == 404


def test_overview_counts_people_and_hides_the_system_account(client, db):
    seed.seed_catalog(db, seed.AKTU_CATALOG)
    seed.load_samples_as_system(db)
    admin = admin_client(db)
    student_client(db)
    teacher_client(db, "t@example.com")
    data = admin.get("/admin/overview").json()
    assert (data["students"], data["teachers"], data["admins"]) == (1, 1, 1)
    assert data["files"] == 27 and data["subjects"] >= 9
    assert SYSTEM_EMAIL not in {u["email"] for u in admin.get("/admin/users").json()}


def test_admin_can_delete_the_system_owned_sample_files_but_a_teacher_cannot(client, db):
    seed.seed_catalog(db, seed.AKTU_CATALOG)
    seed.load_samples_as_system(db)
    run_worker(db)  # official files are visible once indexed
    resource = admin_client(db).get("/resources").json()[0]
    teacher = teacher_client(db, "t@example.com", codes=("KCS301", "KCS302", "KCS303", "KCS351", "KCS352", "KCS353",
                                                          "KNC302", "KAS301", "KAS302"))
    rid = resource["id"]
    listed = {r["id"]: r for r in teacher.get("/resources").json()}
    assert rid not in listed or not listed[rid]["mine"]
    assert teacher.delete(f"/resources/{rid}").status_code in {403, 404}
    admin = admin_client(db, "boss2@example.com")
    assert {r["id"]: r for r in admin.get("/resources").json()}[rid]["mine"] is True
    assert admin.delete(f"/resources/{rid}").status_code == 204
