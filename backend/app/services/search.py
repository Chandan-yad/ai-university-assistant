"""Hybrid search: keyword (Postgres full-text) + semantic (pgvector), merged by rank.

The access filter is part of both SQL queries, so a chunk the user may not see is never
fetched, never ranked and never passed on to an AI model.
"""

from dataclasses import dataclass

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Chunk, Resource, User
from app.services.access import visible_resources
from app.services.embeddings import embed_query

CANDIDATES = 30  # per method, before merging
RRF_K = 60  # standard reciprocal-rank-fusion constant


@dataclass
class Hit:
    chunk_id: int
    resource_id: int
    title: str
    page: int | None
    text: str
    score: float


def search(
    db: Session,
    user: User,
    query: str,
    subject_id: int | None = None,
    unit_id: int | None = None,
    limit: int = 8,
) -> list[Hit]:
    allowed = [Resource.status == "ready", visible_resources(user)]
    if subject_id is not None:
        allowed.append(Resource.subject_id == subject_id)
    if unit_id is not None:
        allowed.append(Chunk.unit_id == unit_id)

    base = select(Chunk.id).join(Resource, Resource.id == Chunk.resource_id).where(*allowed)

    tsq = func.websearch_to_tsquery("english", query)
    keyword_ids = db.scalars(
        base.where(Chunk.tsv.op("@@")(tsq))
        .order_by(func.ts_rank_cd(Chunk.tsv, tsq).desc(), Chunk.id)
        .limit(CANDIDATES)
    ).all()
    semantic_ids = db.scalars(
        base.order_by(Chunk.embedding.cosine_distance(embed_query(query)), Chunk.id).limit(
            CANDIDATES
        )
    ).all()

    scores: dict[int, float] = {}
    for ids in (keyword_ids, semantic_ids):
        for rank, chunk_id in enumerate(ids, start=1):
            scores[chunk_id] = scores.get(chunk_id, 0.0) + 1.0 / (RRF_K + rank)
    top = sorted(scores, key=lambda cid: (-scores[cid], cid))[:limit]
    if not top:
        return []

    rows = db.execute(
        select(Chunk, Resource.title)
        .join(Resource, Resource.id == Chunk.resource_id)
        .where(Chunk.id.in_(top))
    ).all()
    by_id = {chunk.id: (chunk, title) for chunk, title in rows}
    return [
        Hit(cid, by_id[cid][0].resource_id, by_id[cid][1], by_id[cid][0].page,
            by_id[cid][0].text, scores[cid])
        for cid in top
    ]
