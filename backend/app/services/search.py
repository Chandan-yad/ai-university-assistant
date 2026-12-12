"""Hybrid search: keyword (Postgres full-text) + semantic (pgvector), merged by rank.

The access filter is part of both SQL queries, so a chunk the user may not see is never
fetched, never ranked and never passed on to an AI model.
"""

from dataclasses import dataclass

from sqlalchemy import Text, cast, func, select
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
    similarity: float  # cosine similarity to the query, 0..1 (higher is closer)
    keyword: bool  # every query word occurs in this chunk (a strong match on its own)


def keyword_matches(db: Session, base, query: str) -> tuple[list[int], set[int]]:
    """Chunk ids by full-text match, and the subset where every query word occurs."""
    tsq = func.websearch_to_tsquery("english", query)
    ids = list(db.scalars(
        base.where(Chunk.tsv.op("@@")(tsq))
        .order_by(func.ts_rank_cd(Chunk.tsv, tsq).desc(), Chunk.id)
        .limit(CANDIDATES)
    ).all())
    exact = set(ids)
    # websearch ANDs every word, so one word missing from a chunk drops it ("what is a stack and how does push
    # work" matches nothing). Fill the remaining slots with chunks that have ANY of the words, ranked below.
    if len(ids) < CANDIDATES:
        any_word = func.to_tsquery(
            "english", func.replace(cast(func.plainto_tsquery("english", query), Text), "&", "|"))
        ids += db.scalars(
            base.where(Chunk.tsv.op("@@")(any_word), Chunk.id.not_in(exact))
            .order_by(func.ts_rank_cd(Chunk.tsv, any_word).desc(), Chunk.id)
            .limit(CANDIDATES - len(ids))
        ).all()
    return ids, exact


def search(
    db: Session,
    user: User,
    query: str,
    subject_id: int | None = None,
    unit_id: int | None = None,
    limit: int = 8,
    resource_id: int | None = None,
    official_only: bool = False,
) -> list[Hit]:
    allowed = [Resource.status == "ready", visible_resources(user)]
    if subject_id is not None:
        allowed.append(Resource.subject_id == subject_id)
    if unit_id is not None:
        allowed.append(Chunk.unit_id == unit_id)
    if resource_id is not None:
        allowed.append(Chunk.resource_id == resource_id)
    if official_only:  # for content stored and shown to everyone, never a student's private file
        allowed.append(Resource.visibility == "official")

    base = select(Chunk.id).join(Resource, Resource.id == Chunk.resource_id).where(*allowed)

    keyword_ids, exact = keyword_matches(db, base, query)
    qvec = embed_query(query)
    semantic_ids = db.scalars(
        base.order_by(Chunk.embedding.cosine_distance(qvec), Chunk.id).limit(CANDIDATES)
    ).all()

    scores: dict[int, float] = {}
    for ids in (keyword_ids, semantic_ids):
        for rank, chunk_id in enumerate(ids, start=1):
            scores[chunk_id] = scores.get(chunk_id, 0.0) + 1.0 / (RRF_K + rank)
    top = sorted(scores, key=lambda cid: (-scores[cid], cid))[:limit]
    if not top:
        return []

    rows = db.execute(
        select(Chunk, Resource.title, Chunk.embedding.cosine_distance(qvec))
        .join(Resource, Resource.id == Chunk.resource_id)
        .where(Chunk.id.in_(top))
    ).all()
    by_id = {chunk.id: (chunk, title, dist) for chunk, title, dist in rows}
    keyword_set = exact  # `keyword` means every word matched, not just some
    return [
        Hit(
            chunk_id=cid,
            resource_id=by_id[cid][0].resource_id,
            title=by_id[cid][1],
            page=by_id[cid][0].page,
            text=by_id[cid][0].text,
            score=scores[cid],
            similarity=1.0 - float(by_id[cid][2]),
            keyword=cid in keyword_set,
        )
        for cid in top
    ]


def page_chunks(db: Session, user: User, resource_id: int, page: int) -> list[Hit]:
    """Chunks of one page of a file the user can see (the reader's "current page" context)."""
    rows = db.execute(
        select(Chunk, Resource.title)
        .join(Resource, Resource.id == Chunk.resource_id)
        .where(
            Resource.status == "ready",
            visible_resources(user),
            Chunk.resource_id == resource_id,
            Chunk.page == page,
        )
        .order_by(Chunk.id)
    ).all()
    return [
        Hit(c.id, c.resource_id, title, c.page, c.text, score=0.0, similarity=1.0, keyword=True)
        for c, title in rows
    ]
