"""Weekly numbers for the launch: python -m app.metrics [--days 7]"""

import sys
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select, union
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models import AiMessage, Attempt, User


def weekly(db: Session, days: int = 7) -> dict:
    since = datetime.now(UTC) - timedelta(days=days)
    asked = (AiMessage.created_at >= since) & ~AiMessage.question.startswith("[")
    active = union(
        select(AiMessage.user_id).where(AiMessage.created_at >= since),
        select(Attempt.user_id).where(Attempt.created_at >= since),
    ).subquery()

    def count(*where):
        return db.scalar(select(func.count()).where(*where))

    questions = count(asked)
    pct = Attempt.score * 100.0 / Attempt.max_score
    return {
        "days": days,
        "students_total": count(User.role == "student"),
        "active_users": db.scalar(select(func.count()).select_from(active)),
        "assistant_questions": questions,
        "grounded_rate": round(count(asked, AiMessage.grounded) / questions, 2) if questions else None,
        "helpful": count(AiMessage.created_at >= since, AiMessage.rating == 1),
        "not_helpful": count(AiMessage.created_at >= since, AiMessage.rating == -1),
        "practice_attempts": count(Attempt.created_at >= since),
        "average_score_percent": round(
            db.scalar(select(func.avg(pct)).where(Attempt.created_at >= since)) or 0, 1),
        "tokens_in": db.scalar(select(func.coalesce(func.sum(AiMessage.input_tokens), 0)).where(
            AiMessage.created_at >= since)),
        "tokens_out": db.scalar(select(func.coalesce(func.sum(AiMessage.output_tokens), 0)).where(
            AiMessage.created_at >= since)),
    }


if __name__ == "__main__":
    days = int(sys.argv[sys.argv.index("--days") + 1]) if "--days" in sys.argv else 7
    with SessionLocal() as session:
        for key, value in weekly(session, days).items():
            print(f"{key:24} {value}")
