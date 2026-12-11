from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import current_user
from app.db.session import get_db
from app.models import AiMessage, Resource, User
from app.services import rag
from app.services.access import visible_resources
from app.services.llm import LLMUnavailable

router = APIRouter(prefix="/ai", tags=["ai"])


class AskIn(BaseModel):
    question: str = Field(min_length=1, max_length=1000)
    subject_id: int | None = None
    unit_id: int | None = None
    document_id: int | None = None  # the file open in the reader
    page: int | None = Field(None, ge=1)  # the page the student is looking at


class CitationOut(BaseModel):
    n: int
    resource_id: int
    title: str
    page: int | None
    text: str


class AskOut(BaseModel):
    message_id: int
    answer: str
    grounded: bool
    citations: list[CitationOut]
    suggestions: list[str]


class FeedbackIn(BaseModel):
    rating: int = Field(ge=-1, le=1)


@router.post("/ask", response_model=AskOut)
def ask(body: AskIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if body.document_id is not None:
        visible = db.scalar(
            select(Resource.id).where(Resource.id == body.document_id, visible_resources(user))
        )
        if visible is None:
            raise HTTPException(404, "Document not found")
    try:
        return rag.ask(db, user, body.question, body.subject_id, body.unit_id,
                       body.document_id, body.page)
    except rag.QuotaExceeded:
        raise HTTPException(429, "You've reached today's AI limit. It resets at midnight UTC.") from None
    except LLMUnavailable:
        raise HTTPException(503, "The AI assistant is unavailable right now. Try again later.") from None


@router.post("/messages/{message_id}/feedback", status_code=204)
def feedback(
    message_id: int, body: FeedbackIn, user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    message = db.get(AiMessage, message_id)
    if message is None or message.user_id != user.id:
        raise HTTPException(404, "Message not found")
    message.rating = body.rating or None  # 0 clears a rating
    db.commit()

