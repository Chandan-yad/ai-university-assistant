from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import current_user, require_role
from app.db.session import get_db
from app.models import Program, Subject, TeacherSubject, User

router = APIRouter(tags=["catalog"])


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class ProgramOut(ORM):
    id: int
    university: str
    name: str


class SubjectOut(ORM):
    id: int
    code: str
    name: str
    semester: int


class TopicOut(ORM):
    id: int
    title: str


class UnitOut(ORM):
    id: int
    number: int
    title: str
    topics: list[TopicOut]


class SubjectDetail(SubjectOut):
    units: list[UnitOut]


def _can_view(db: Session, user: User, subject: Subject) -> bool:
    if user.role == "student":
        return (user.program_id, user.semester) == (subject.program_id, subject.semester)
    if user.role == "teacher":
        return db.get(TeacherSubject, (user.id, subject.id)) is not None
    return user.role == "admin"


@router.get("/programs", response_model=list[ProgramOut])
def programs(db: Session = Depends(get_db)):
    # Public: the registration form needs it before the user has an account.
    return db.scalars(select(Program).order_by(Program.university, Program.name)).all()


@router.get("/subjects", response_model=list[SubjectOut])
def my_subjects(user: User = Depends(require_role("student")), db: Session = Depends(get_db)):
    q = select(Subject).where(
        Subject.program_id == user.program_id, Subject.semester == user.semester
    )
    return db.scalars(q.order_by(Subject.code)).all()


@router.get("/subjects/{subject_id}", response_model=SubjectDetail)
def subject_detail(
    subject_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)
):
    subject = db.get(Subject, subject_id)
    # 404 (not 403) when not allowed, so ids of other courses aren't revealed.
    if subject is None or not _can_view(db, user, subject):
        raise HTTPException(404, "Subject not found")
    return subject


@router.get("/teacher/subjects", response_model=list[SubjectOut])
def teacher_subjects(
    user: User = Depends(require_role("teacher")), db: Session = Depends(get_db)
):
    q = select(Subject).join(TeacherSubject).where(TeacherSubject.teacher_id == user.id)
    return db.scalars(q.order_by(Subject.code)).all()
