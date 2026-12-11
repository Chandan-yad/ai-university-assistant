"""Who may see what. Every read path (API and search) goes through here."""

from sqlalchemy import and_, or_, select
from sqlalchemy.sql import ColumnElement, Select

from app.models import Resource, Subject, TeacherSubject, User


def visible_subject_ids(user: User) -> Select:
    """Subquery of subject ids this user belongs to."""
    if user.role == "student":
        return select(Subject.id).where(
            Subject.program_id == user.program_id, Subject.semester == user.semester
        )
    if user.role == "teacher":
        return select(TeacherSubject.subject_id).where(TeacherSubject.teacher_id == user.id)
    return select(Subject.id)  # admin


def can_see_subject(db, user: User, subject_id: int) -> bool:
    return subject_id in set(db.scalars(visible_subject_ids(user)))


def visible_resources(user: User) -> ColumnElement[bool]:
    """Official files of the user's subjects (once ready) plus everything they own."""
    official = and_(
        Resource.visibility == "official",
        Resource.subject_id.in_(visible_subject_ids(user)),
        Resource.status == "ready",
    )
    return or_(official, Resource.owner_id == user.id)
