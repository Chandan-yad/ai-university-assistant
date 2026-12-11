"""File storage on local disk (a shared volume). Swap for S3 here when deploying beyond one box."""

from pathlib import Path

from app.core import config


def _path(key: str) -> Path:
    root = Path(config.STORAGE_DIR).resolve()
    path = (root / key).resolve()
    if root not in path.parents:  # keys are server-generated; this is a belt-and-braces check
        raise ValueError("bad storage key")
    return path


def save(key: str, data: bytes) -> None:
    path = _path(key)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def read(key: str) -> bytes:
    return _path(key).read_bytes()


def delete(key: str) -> None:
    _path(key).unlink(missing_ok=True)
