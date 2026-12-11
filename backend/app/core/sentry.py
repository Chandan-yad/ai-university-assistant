"""Optional error tracking. Off unless SENTRY_DSN is set. Student questions, answers and emails
are personal data, so only the exception, stack trace and message leave the server."""

import sentry_sdk

from app.core import config


def scrub(event: dict, hint: dict) -> dict:
    event.pop("request", None)  # URL query strings, cookies, headers and bodies
    event.pop("user", None)
    for exc in event.get("exception", {}).get("values", []):
        for frame in (exc.get("stacktrace") or {}).get("frames", []):
            frame.pop("vars", None)  # local variables hold the same text
    return event


def init() -> bool:
    if not config.SENTRY_DSN:
        return False
    sentry_sdk.init(
        dsn=config.SENTRY_DSN,
        before_send=scrub,
        max_request_body_size="never",
        traces_sample_rate=0,
    )
    return True
