"""Past papers -> individual questions, each attached to the syllabus topic it is closest to."""

import logging
import math
import re

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models import Question, Resource, Topic, Unit
from app.services.embeddings import embed_passages, embed_query

log = logging.getLogger(__name__)

MIN_CHARS = 15
TOPIC_MIN_SIM = 0.5  # below this a question stays unmapped rather than guessed

# "1. text", "Q1. text", "Q.1) text", "a. text", "(a) text"
START = re.compile(r"^\s*(?:Q\.?\s*)?\(?(\d{1,2}|[a-z])[.)]\s+(\S.*)$", re.IGNORECASE)
INSTRUCTION = re.compile(r"^(attempt|answer|note|all questions|each question|assume|section)\b", re.IGNORECASE)
# "10 x 3 = 30" in an instruction line: every item below is worth the first number
EACH = re.compile(r"(\d{1,2})\s*[x×*]\s*\d{1,2}\s*=\s*\d{1,3}")
HEADER = re.compile(r"^\s*(section|part)\b", re.IGNORECASE)
MARKS = re.compile(r"[\(\[]\s*(\d{1,2})\s*(?:marks?|m)?\s*[\)\]]\s*$", re.IGNORECASE)


def split_questions(pages: list[tuple[int | None, str]]) -> list[dict]:
    """Rule-based: numbered items, lettered sub-items, marks from "(10)" or "10 x 3 = 30".

    shortcut: papers laid out in two columns or as scanned images come out garbled or empty;
    teachers can reject bad ones. Move to an LLM extractor if real papers need it.
    """
    items: list[dict] = []
    top = ""  # the current top-level number, e.g. "2"
    each = None  # marks per item announced by the last instruction line
    current: dict | None = None

    def close():
        nonlocal current
        if current:
            text = " ".join(current["parts"]).strip()
            m = MARKS.search(text)
            if m:
                text, current["marks"] = text[: m.start()].strip(), int(m.group(1))
            if len(text) >= MIN_CHARS:
                items.append({**current, "text": text, "marks": current["marks"] or each})
        current = None

    for page, body in pages:
        for line in body.splitlines():
            m = START.match(line)
            if m:
                close()
                label, text = m.group(1), m.group(2)
                is_sub = label.isalpha()
                if not is_sub:
                    top, each = label, None
                if INSTRUCTION.match(text):
                    found = EACH.search(text)
                    each = int(found.group(1)) if found else None
                    continue
                number = f"{top}{label}" if is_sub else label
                current = {"page": page, "number": number, "parts": [text], "marks": None}
            elif HEADER.match(line) or (current and MARKS.search(" ".join(current["parts"]))):
                close()  # a section header, or anything after the marks, is not part of the question
            elif current and line.strip():
                current["parts"].append(line.strip())
    close()
    return items


def _cos(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    norm = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return dot / norm if norm else 0.0


def map_to_topics(db: Session, subject_id: int, texts: list[str]) -> list[int | None]:
    rows = db.execute(
        select(Topic.id, Topic.title).join(Unit).where(Unit.subject_id == subject_id)
    ).all()
    if not rows or not texts:
        return [None] * len(texts)
    # Topic title alone: adding the unit title pulled "quick sort" to a topic of the same unit
    # (measured with the real model: 12/14 hand-written questions right, vs 11/14 with it).
    topic_vecs = embed_passages([title for _, title in rows])
    out: list[int | None] = []
    for text in texts:
        qvec = embed_query(text)
        sim, topic_id = max((_cos(qvec, v), row[0]) for v, row in zip(topic_vecs, rows, strict=True))
        out.append(topic_id if sim >= TOPIC_MIN_SIM else None)
    return out


def extract(db: Session, resource: Resource, pages: list[tuple[int | None, str]]) -> int:
    """Replace this paper's questions. Only official papers: a student's private upload must
    never become questions other students are shown."""
    db.execute(delete(Question).where(Question.resource_id == resource.id))
    if resource.kind != "pyq" or resource.visibility != "official" or resource.subject_id is None:
        return 0
    found = split_questions(pages)
    topics = map_to_topics(db, resource.subject_id, [q["text"] for q in found])
    db.add_all(
        Question(
            subject_id=resource.subject_id, topic_id=topic_id, resource_id=resource.id,
            source="pyq", exam=resource.title, page=q["page"], number=q["number"],
            text=q["text"], marks=q["marks"], status="approved",
        )
        for q, topic_id in zip(found, topics, strict=True)
    )
    return len(found)
