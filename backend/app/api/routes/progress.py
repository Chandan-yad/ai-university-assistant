from datetime import datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import current_user
from app.core import config
from app.db.session import get_db
from app.models import AiMessage, Attempt, Question, Subject, Topic, Unit, User
from app.services import rag

router = APIRouter(tags=["progress"])


class TopicProgress(BaseModel):
    topic_id: int
    topic: str
    subject_code: str
    attempts: int
    average_percent: float
    best_percent: float
    last_attempt: datetime


class RecentAttempt(BaseModel):
    question: str
    score: float
    max_score: int
    created_at: datetime


class ProgressOut(BaseModel):
    asked: int  # questions put to the assistant
    attempts: int
    tokens_used_today: int
    daily_token_limit: int
    topics: list[TopicProgress]  # weakest first
    recent: list[RecentAttempt]


@router.get("/progress", response_model=ProgressOut)
def progress(user: User = Depends(current_user), db: Session = Depends(get_db)):
    pct = Attempt.score * 100.0 / Attempt.max_score
    topics = db.execute(
        select(Topic.id, Topic.title, Subject.code, func.count(Attempt.id), func.avg(pct),
               func.max(pct), func.max(Attempt.created_at))
        .select_from(Attempt)
        .join(Question, Question.id == Attempt.question_id)
        .join(Topic, Topic.id == Question.topic_id)
        .join(Unit, Unit.id == Topic.unit_id)
        .join(Subject, Subject.id == Unit.subject_id)
        .where(Attempt.user_id == user.id)
        .group_by(Topic.id, Topic.title, Subject.code)
        .order_by(func.avg(pct), Topic.id)
    ).all()
    recent = db.execute(
        select(Question.text, Attempt.score, Attempt.max_score, Attempt.created_at)
        .join(Question, Question.id == Attempt.question_id)
        .where(Attempt.user_id == user.id)
        .order_by(Attempt.created_at.desc(), Attempt.id.desc())
        .limit(5)
    ).all()
    return ProgressOut(
        # "[generate] ..." and "[grade] ..." rows exist only to meter tokens
        asked=db.scalar(select(func.count()).where(
            AiMessage.user_id == user.id, ~AiMessage.question.startswith("["))),
        attempts=db.scalar(select(func.count()).where(Attempt.user_id == user.id)),
        tokens_used_today=rag.tokens_used_today(db, user),
        daily_token_limit=config.DAILY_TOKEN_LIMIT,
        topics=[
            TopicProgress(topic_id=t, topic=title, subject_code=code, attempts=n,
                          average_percent=round(avg, 1), best_percent=round(best, 1), last_attempt=last)
            for t, title, code, n, avg, best, last in topics
        ],
        recent=[RecentAttempt(question=q, score=s, max_score=m, created_at=at) for q, s, m, at in recent],
    )
