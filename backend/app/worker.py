"""Background worker: python -m app.worker  (add --once to drain the queue and exit)."""

import logging
import sys
import time

from app.core import sentry
from app.db.session import SessionLocal
from app.services.ingest import claim_next, process

log = logging.getLogger("worker")


def run(once: bool = False, poll_seconds: float = 2.0) -> None:
    while True:
        with SessionLocal() as db:
            resource = claim_next(db)
            if resource:
                log.info("processing resource %s", resource.id)
                process(db, resource.id)
                continue
        if once:
            return
        time.sleep(poll_seconds)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    sentry.init()
    run(once="--once" in sys.argv)
