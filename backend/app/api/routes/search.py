from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import current_user
from app.db.session import get_db
from app.models import User
from app.services.search import search

router = APIRouter(tags=["search"])


class HitOut(BaseModel):
    chunk_id: int
    resource_id: int
    title: str
    page: int | None
    text: str
    score: float


@router.get("/search", response_model=list[HitOut])
def search_route(
    q: str = Query(min_length=1, max_length=300),
    subject_id: int | None = None,
    unit_id: int | None = None,
    limit: int = Query(8, ge=1, le=20),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    return search(db, user, q, subject_id, unit_id, limit)
