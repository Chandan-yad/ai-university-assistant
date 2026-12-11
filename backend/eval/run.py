"""Retrieval eval: does search() put the right passage in the top results, and does the
assistant correctly refuse questions the notes cannot answer?

    TEST_DATABASE_URL=postgresql+psycopg://postgres:test@localhost:5433/aiua_test \
        python -m eval.run [--check] [--write-baseline]

Uses the real embedding model (EMBEDDING_PROVIDER=fastembed) and rebuilds the database named by
EVAL_DATABASE_URL / TEST_DATABASE_URL. It drops all tables first, so it refuses any database whose
name does not end in _test or _eval. Retrieval only: no LLM call, no cost.
"""

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
BASELINE = HERE / "baseline.json"
TOLERANCE = 0.05  # with ~16 questions one miss is 0.06, so any lost question fails --check

url = os.getenv("EVAL_DATABASE_URL") or os.getenv(
    "TEST_DATABASE_URL", "postgresql+psycopg://postgres:test@localhost:5433/aiua_test"
)
if not url.rsplit("/", 1)[-1].split("?")[0].endswith(("_test", "_eval")):
    sys.exit(f"Refusing to wipe {url}: the database name must end in _test or _eval")
os.environ.setdefault("EMBEDDING_PROVIDER", "fastembed")

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.core import config
from app.core.security import hash_password
from app.db.session import Base
from app.models import Resource, Subject, User
from app.seed import seed_catalog
from app.services import storage
from app.services.ingest import claim_next, process
from app.services.rag import evidence_is_sufficient
from app.services.search import search

SUBJECT_OF = {
    "data-structures": "KCS-301",
    "computer-organization": "KCS-302",
    "discrete-structures": "KCS-303",
}


def build(db) -> int:
    seed_catalog(db)
    teacher = User(email="eval-teacher@example.com", password_hash=hash_password("x" * 12),
                   role="teacher", program_id=1, semester=3)
    db.add(teacher)
    db.commit()
    for path in sorted((HERE / "corpus").glob("*.txt")):
        key = f"eval-{path.name}"
        storage.save(key, path.read_bytes())
        subject = db.query(Subject).filter_by(code=SUBJECT_OF[path.stem]).one()
        db.add(Resource(owner_id=teacher.id, visibility="official", subject_id=subject.id,
                        kind="notes", title=path.stem, filename=path.name, object_key=key))
    db.commit()
    while (resource := claim_next(db)) is not None:
        process(db, resource.id)
    failed = db.query(Resource).filter(Resource.status != "ready").count()
    if failed:
        sys.exit(f"{failed} corpus file(s) failed to ingest")
    return db.execute(text("SELECT count(*) FROM chunks")).scalar()


def evaluate(db) -> dict:
    student = User(email="eval-student@example.com", password_hash="-", role="student",
                   program_id=1, semester=3)
    db.add(student)
    db.commit()
    questions = json.loads((HERE / "questions.json").read_text())
    ranks, false_abstain, misses = [], 0, []
    for item in questions["answerable"]:
        hits = search(db, student, item["q"], limit=5)
        rank = next(
            (i for i, h in enumerate(hits, 1)
             if h.title == item["doc"] and item["contains"].lower() in h.text.lower()),
            None,
        )
        ranks.append(rank)
        false_abstain += not evidence_is_sufficient(hits)
        if rank is None or rank > 1:
            misses.append((item["q"], rank, hits[0].title if hits else None, round(hits[0].similarity, 2) if hits else None))
    abstained = sum(not evidence_is_sufficient(search(db, student, q, limit=5))
                    for q in questions["off_topic"])
    n = len(ranks)
    return {
        "questions": n,
        "hit@1": round(sum(r == 1 for r in ranks) / n, 3),
        "hit@5": round(sum(r is not None for r in ranks) / n, 3),
        "false_abstain": round(false_abstain / n, 3),  # answerable but we'd say "not found"
        "abstain": round(abstained / len(questions["off_topic"]), 3),  # off-topic correctly refused
        "_misses": misses,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="fail if worse than baseline.json")
    parser.add_argument("--write-baseline", action="store_true")
    args = parser.parse_args()

    config.STORAGE_DIR = tempfile.mkdtemp(prefix="eval-storage-")
    engine = create_engine(url)
    with engine.begin() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with sessionmaker(engine, expire_on_commit=False)() as db:
        chunks = build(db)
        result = evaluate(db)

    misses = result.pop("_misses")
    print(f"embedder={os.environ['EMBEDDING_PROVIDER']}  chunks={chunks}  min_similarity={config.MIN_SIMILARITY}")
    print(json.dumps(result, indent=2))
    for q, rank, top, sim in misses:
        print(f"  not top-1: {q!r} -> right passage at rank {rank}; top hit was {top} (sim {sim})")

    if args.write_baseline:
        BASELINE.write_text(json.dumps(result, indent=2) + "\n")
        print(f"wrote {BASELINE.name}")
    if args.check:
        base = json.loads(BASELINE.read_text())
        worse = [k for k in ("hit@1", "hit@5", "abstain") if result[k] < base[k] - TOLERANCE]
        worse += [k for k in ("false_abstain",) if result[k] > base[k] + TOLERANCE]
        if worse:
            sys.exit(f"Regression vs baseline in: {', '.join(worse)}  (baseline {base})")
        print("OK: no regression vs baseline")


if __name__ == "__main__":
    main()
