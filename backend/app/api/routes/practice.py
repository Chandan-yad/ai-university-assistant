from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import current_user, require_role
from app.db.session import get_db
from app.models import Question, Topic, Unit, User
from app.services import practice, rag
from app.services.access import can_see_subject
from app.services.llm import LLMUnavailable

router = APIRouter(tags=["practice"])


class QuestionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    source: str
    exam: str | None
    page: int | None
    number: str | None
    text: str
    marks: int | None
    status: str


class TeacherQuestionOut(QuestionOut):
    subject_id: int
    topic_id: int | None
    model_answer: str | None


class PracticeOut(BaseModel):
    topic_id: int
    subject_id: int
    topic: str
    unit: str
    questions: list[QuestionOut]


class AttemptIn(BaseModel):
    answer: str = Field(min_length=1, max_length=5000)


class AttemptOut(BaseModel):
    score: float
    max_score: int
    feedback: str
    model_answer: str | None


class ReviewIn(BaseModel):
    status: Literal["approved", "rejected"]


def _ai_errors(fn):
    try:
        return fn()
    except rag.QuotaExceeded:
        raise HTTPException(429, "You've reached today's AI limit. It resets at midnight UTC.") from None
    except LLMUnavailable:
        raise HTTPException(503, "The AI assistant is unavailable right now. Try again later.") from None


@router.post("/topics/{topic_id}/practice", response_model=PracticeOut)
def open_topic(topic_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    topic = db.get(Topic, topic_id)
    unit = db.get(Unit, topic.unit_id) if topic else None
    if unit is None or not can_see_subject(db, user, unit.subject_id):
        raise HTTPException(404, "Topic not found")  # 404, not 403: don't reveal other courses
    questions = _ai_errors(lambda: practice.ensure_questions(db, user, topic, unit))
    return PracticeOut(topic_id=topic.id, subject_id=unit.subject_id, topic=topic.title, unit=unit.title, questions=questions)


@router.post("/questions/{question_id}/attempts", response_model=AttemptOut)
def attempt(
    question_id: int, body: AttemptIn, user: User = Depends(current_user), db: Session = Depends(get_db)
):
    question = db.get(Question, question_id)
    if question is None or question.status == "rejected" or not can_see_subject(db, user, question.subject_id):
        raise HTTPException(404, "Question not found")
    made, model_answer = _ai_errors(lambda: practice.grade(db, user, question, body.answer))
    return AttemptOut(score=made.score, max_score=made.max_score, feedback=made.feedback,
                      model_answer=model_answer)


@router.get("/teacher/questions", response_model=list[TeacherQuestionOut])
def review_queue(
    subject_id: int = Query(...),
    status: Literal["pending", "approved", "rejected"] = "pending",
    user: User = Depends(require_role("teacher", "admin")),
    db: Session = Depends(get_db),
):
    if not can_see_subject(db, user, subject_id):
        raise HTTPException(404, "Subject not found")
    q = select(Question).where(Question.subject_id == subject_id, Question.status == status)
    return db.scalars(q.order_by(Question.id)).all()


@router.post("/questions/{question_id}/review", response_model=TeacherQuestionOut)
def review(
    question_id: int,
    body: ReviewIn,
    user: User = Depends(require_role("teacher", "admin")),
    db: Session = Depends(get_db),
):
    question = db.get(Question, question_id)
    if question is None or not can_see_subject(db, user, question.subject_id):
        raise HTTPException(404, "Question not found")
    question.status = body.status
    db.commit()
    return question
