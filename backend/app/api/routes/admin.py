from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import require_role
from app.core.security import hash_password
from app.db.session import get_db
from app.models import Question, Resource, Subject, TeacherSubject, User

# Everything here is for admins only. Admins create faculty accounts and decide which subjects each may publish to.
router = APIRouter(prefix="/admin", tags=["admin"])

SYSTEM_EMAIL = "samples@aiua.local"  # owns the sample material; nobody can log in as it (see app.seed)


class UserRow(BaseModel):
    id: int
    email: str
    role: str
    semester: int | None
    subjects: list[str]  # codes; faculty only


class NewUser(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role: Literal["teacher", "admin"] = "teacher"
    subject_ids: list[int] = []


class UserUpdate(BaseModel):
    role: Literal["teacher", "admin"] | None = None
    subject_ids: list[int] | None = None  # replaces the faculty's subjects
    password: str | None = Field(None, min_length=8, max_length=128)  # a reset for someone who forgot it


def _rows(db: Session, users: list[User]) -> list[UserRow]:
    codes: dict[int, list[str]] = {}
    for teacher_id, code in db.execute(
        select(TeacherSubject.teacher_id, Subject.code)
        .join(Subject, Subject.id == TeacherSubject.subject_id)
        .order_by(Subject.code)
    ):
        codes.setdefault(teacher_id, []).append(code)
    return [UserRow(id=u.id, email=u.email, role=u.role, semester=u.semester,
                    subjects=codes.get(u.id, []) if u.role == "teacher" else []) for u in users]


def _set_subjects(db: Session, user: User, subject_ids: list[int]) -> None:
    ids = set(subject_ids)
    if len(ids) != db.scalar(select(func.count()).where(Subject.id.in_(ids))):
        raise HTTPException(422, "Unknown subject")
    db.execute(delete(TeacherSubject).where(TeacherSubject.teacher_id == user.id))
    db.add_all(TeacherSubject(teacher_id=user.id, subject_id=i) for i in ids)


@router.get("/overview")
def overview(_: User = Depends(require_role("admin")), db: Session = Depends(get_db)):
    people = dict(db.execute(
        select(User.role, func.count()).where(User.email != SYSTEM_EMAIL).group_by(User.role)).all())
    files = dict(db.execute(select(Resource.status, func.count()).group_by(Resource.status)).all())
    return {
        "students": people.get("student", 0),
        "teachers": people.get("teacher", 0),
        "admins": people.get("admin", 0),
        "subjects": db.scalar(select(func.count()).select_from(Subject)),
        "files": sum(files.values()),
        "files_failed": files.get("failed", 0),
        "questions_pending": db.scalar(select(func.count()).where(Question.status == "pending")),
    }


@router.get("/users", response_model=list[UserRow])
def users(
    role: Literal["student", "teacher", "admin"] | None = None,
    _: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    q = select(User).where(User.email != SYSTEM_EMAIL).order_by(User.role, User.email)
    if role:
        q = q.where(User.role == role)
    return _rows(db, list(db.scalars(q)))


@router.post("/users", status_code=201, response_model=UserRow)
def create_user(body: NewUser, _: User = Depends(require_role("admin")), db: Session = Depends(get_db)):
    user = User(email=body.email.lower(), password_hash=hash_password(body.password), role=body.role)
    db.add(user)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Email already registered") from None
    if body.role == "teacher":
        _set_subjects(db, user, body.subject_ids)
    db.commit()
    return _rows(db, [user])[0]


@router.post("/users/{user_id}", response_model=UserRow)
def update_user(
    user_id: int, body: UserUpdate, me: User = Depends(require_role("admin")), db: Session = Depends(get_db)
):
    user = db.get(User, user_id)
    if user is None or user.email == SYSTEM_EMAIL:
        raise HTTPException(404, "User not found")
    if body.role and user.id == me.id and body.role != user.role:
        raise HTTPException(400, "You can't change your own role")  # would lock the last admin out
    if body.role:
        user.role = body.role
    if body.password:
        user.password_hash = hash_password(body.password)
    if body.subject_ids is not None and user.role == "teacher":
        _set_subjects(db, user, body.subject_ids)
    db.commit()
    return _rows(db, [user])[0]
