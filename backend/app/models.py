from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class Program(Base):
    __tablename__ = "programs"

    id: Mapped[int] = mapped_column(primary_key=True)
    university: Mapped[str] = mapped_column(String(120))
    name: Mapped[str] = mapped_column(String(120))
    __table_args__ = (UniqueConstraint("university", "name"),)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    # "student" | "teacher" | "admin"; only students can self-register.
    role: Mapped[str] = mapped_column(String(20), default="student")
    program_id: Mapped[int | None] = mapped_column(ForeignKey("programs.id"))
    semester: Mapped[int | None]


class Subject(Base):
    __tablename__ = "subjects"

    id: Mapped[int] = mapped_column(primary_key=True)
    program_id: Mapped[int] = mapped_column(ForeignKey("programs.id"), index=True)
    semester: Mapped[int]
    code: Mapped[str] = mapped_column(String(20))
    name: Mapped[str] = mapped_column(String(160))
    units: Mapped[list["Unit"]] = relationship(order_by="Unit.number")
    __table_args__ = (UniqueConstraint("program_id", "code"),)


class Unit(Base):
    __tablename__ = "units"

    id: Mapped[int] = mapped_column(primary_key=True)
    subject_id: Mapped[int] = mapped_column(ForeignKey("subjects.id"), index=True)
    number: Mapped[int]
    title: Mapped[str] = mapped_column(String(200))
    topics: Mapped[list["Topic"]] = relationship(order_by="Topic.position")
    __table_args__ = (UniqueConstraint("subject_id", "number"),)


class Topic(Base):
    __tablename__ = "topics"

    id: Mapped[int] = mapped_column(primary_key=True)
    unit_id: Mapped[int] = mapped_column(ForeignKey("units.id"), index=True)
    position: Mapped[int]
    title: Mapped[str] = mapped_column(String(200))


class TeacherSubject(Base):
    """Which subjects a teacher may publish to."""

    __tablename__ = "teacher_subjects"

    teacher_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    subject_id: Mapped[int] = mapped_column(ForeignKey("subjects.id"), primary_key=True)
