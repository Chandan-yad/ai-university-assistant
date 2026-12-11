"""Embedding adapter. Default is a small local model (no API key, no per-call cost).

EMBEDDING_PROVIDER=fastembed (default) | fake (deterministic, for tests and offline dev).
To use a hosted API later, add a branch here and keep EMBEDDING_DIM in config in sync.
"""

import math
import os
import re
import zlib
from functools import lru_cache

from app.core.config import EMBEDDING_DIM

MODEL = "BAAI/bge-small-en-v1.5"  # 384 dims


@lru_cache
def _model():
    from fastembed import TextEmbedding  # imported lazily: it is heavy

    return TextEmbedding(MODEL)


def _fake(text: str) -> list[float]:
    """Hashed bag of words: texts that share words get similar vectors."""
    vec = [0.0] * EMBEDDING_DIM
    for word in re.findall(r"\w+", text.lower()):
        h = zlib.crc32(word.encode())
        vec[h % EMBEDDING_DIM] += 1.0 if h & 1 else -1.0
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def _use_fake() -> bool:
    return os.getenv("EMBEDDING_PROVIDER", "fastembed") == "fake"


def embed_passages(texts: list[str]) -> list[list[float]]:
    if _use_fake():
        return [_fake(t) for t in texts]
    return [v.tolist() for v in _model().passage_embed(texts)]


def embed_query(text: str) -> list[float]:
    if _use_fake():
        return _fake(text)
    return next(iter(_model().query_embed(text))).tolist()
