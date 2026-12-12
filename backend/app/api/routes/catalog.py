from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import current_user, require_role
from app.db.session import get_db
from app.models import Program, Question, Subject, TeacherSubject, User
from app.services.access import can_see_subject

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
    pyq_count: int = 0  # past-paper questions that map to this topic
    badge: str | None = None  # "frequent" (3+ questions) or "asked" (1-2)


class UnitOut(ORM):
    id: int
    number: int
    title: str
    topics: list[TopicOut]


class SubjectDetail(SubjectOut):
    units: list[UnitOut]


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
    if subject is None or not can_see_subject(db, user, subject.id):
        raise HTTPException(404, "Subject not found")
    counts = dict(db.execute(
        select(Question.topic_id, func.count()).where(
            Question.subject_id == subject.id, Question.source == "pyq", Question.status == "approved"
        ).group_by(Question.topic_id)
    ).all())
    for unit in subject.units:
        for topic in unit.topics:  # plain attributes on the loaded objects, not columns
            topic.pyq_count = counts.get(topic.id, 0)
            topic.badge = "frequent" if topic.pyq_count >= 3 else "asked" if topic.pyq_count else None
    return subject


@router.get("/teacher/subjects", response_model=list[SubjectOut])
def teacher_subjects(
    user: User = Depends(require_role("teacher", "admin")), db: Session = Depends(get_db)
):
    q = select(Subject)
    if user.role == "teacher":  # an admin sees every subject
        q = q.join(TeacherSubject).where(TeacherSubject.teacher_id == user.id)
    return db.scalars(q.order_by(Subject.code)).all()
