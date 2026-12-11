"""Turn an uploaded file into searchable chunks (extract -> chunk -> embed -> store)."""

import logging
import re
from datetime import UTC, datetime, timedelta

import pymupdf
from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.models import Chunk, Resource
from app.services import pyq, storage
from app.services.embeddings import embed_passages

log = logging.getLogger(__name__)

CHUNK_CHARS = 900  # about 200 tokens: small enough to cite precisely
MIN_CHARS = 20
STALE_AFTER = timedelta(minutes=15)
MAX_ATTEMPTS = 3


def extract_pages(filename: str, data: bytes) -> list[tuple[int | None, str]]:
    """Return (page number, text). Plain text has no pages, so its number is None."""
    if filename.lower().endswith(".pdf"):
        with pymupdf.open(stream=data, filetype="pdf") as doc:
            return [(i, page.get_text()) for i, page in enumerate(doc, start=1)]
    return [(None, data.decode("utf-8"))]


def chunk_pages(pages: list[tuple[int | None, str]]) -> list[tuple[int | None, str]]:
    """Split each page on paragraph breaks into ~CHUNK_CHARS pieces. Never crosses pages,
    so a citation always points at one page.

    shortcut: no overlap between chunks and a single oversized paragraph is hard-cut;
    revisit if the RAG eval set (M3) shows answers split across chunk boundaries.
    """
    out: list[tuple[int | None, str]] = []
    for page, text in pages:
        buf = ""
        for para in re.split(r"\n\s*\n", text):
            para = " ".join(para.split())
            while len(para) > CHUNK_CHARS:
                if buf:
                    out.append((page, buf))
                    buf = ""
                out.append((page, para[:CHUNK_CHARS]))
                para = para[CHUNK_CHARS:]
            if buf and len(buf) + len(para) + 1 > CHUNK_CHARS:
                out.append((page, buf))
                buf = ""
            buf = f"{buf} {para}".strip()
        if buf:
            out.append((page, buf))
    return [(p, t) for p, t in out if len(t) >= MIN_CHARS]


def claim_next(db: Session) -> Resource | None:
    """Take one pending resource. SKIP LOCKED lets several workers run side by side."""
    now = datetime.now(UTC)
    # A worker that died mid-job leaves 'processing' behind: retry it, or give up after a few tries.
    stale = (Resource.status == "processing") & (Resource.claimed_at < now - STALE_AFTER)
    db.execute(
        update(Resource)
        .where(stale, Resource.attempts >= MAX_ATTEMPTS)
        .values(status="failed", error="Processing kept failing or timed out")
    )
    db.execute(update(Resource).where(stale).values(status="pending"))
    resource = db.scalar(
        select(Resource)
        .where(Resource.status == "pending")
        .order_by(Resource.id)
        .limit(1)
        .with_for_update(skip_locked=True)
    )
    if resource:
        resource.status, resource.claimed_at = "processing", now
        resource.attempts += 1
    db.commit()
    return resource


def process(db: Session, resource_id: int) -> None:
    """Run one claimed resource to 'ready' or 'failed'. Failures are recorded, not raised."""
    resource = db.get(Resource, resource_id)
    if resource is None:  # deleted while queued
        return
    try:
        pages = extract_pages(resource.filename, storage.read(resource.object_key))
        chunks = chunk_pages(pages)
        if not chunks:
            raise ValueError("No extractable text (scanned PDF? OCR is not supported yet)")
        vectors = embed_passages([text for _, text in chunks])
        db.execute(delete(Chunk).where(Chunk.resource_id == resource.id))
        db.add_all(
            Chunk(
                resource_id=resource.id,
                unit_id=resource.unit_id,
                page=page,
                text=text,
                embedding=vec,
            )
            for (page, text), vec in zip(chunks, vectors, strict=True)
        )
        resource.status, resource.error = "ready", None
        try:
            with db.begin_nested():  # a question-extraction bug must not make the paper unsearchable
                pyq.extract(db, resource, pages)
        except Exception:
            log.exception("Question extraction failed for resource %s", resource.id)
    except Exception as exc:  # noqa: BLE001 - one bad file must not stop the worker
        db.rollback()
        resource = db.get(Resource, resource_id)
        if resource is None:
            return
        resource.status, resource.error = "failed", str(exc)[:500] or type(exc).__name__
    db.commit()
