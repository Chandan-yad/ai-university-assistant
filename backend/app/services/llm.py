"""LLM adapter: one function, `complete`. Provider is chosen by LLM_PROVIDER.

anthropic (default): Claude via the official SDK; credentials come from the environment
(`ant auth login` or ANTHROPIC_API_KEY). fake: deterministic, for tests and offline dev.
"""

import logging
import re
from dataclasses import dataclass
from functools import lru_cache

import anthropic

from app.core import config

log = logging.getLogger(__name__)


class LLMUnavailable(Exception):
    """The model could not be reached or is not configured."""


@dataclass
class LLMResult:
    text: str
    input_tokens: int
    output_tokens: int


@lru_cache
def _client() -> anthropic.Anthropic:
    return anthropic.Anthropic(timeout=60.0)  # the SDK already retries transient errors


def _anthropic(system: str, user: str) -> LLMResult:
    try:
        response = _client().messages.create(
            model=config.LLM_MODEL,
            max_tokens=1500,
            system=system,
            messages=[{"role": "user", "content": user}],
            output_config={"effort": "low"},  # grounded Q&A needs little deliberation
        )
    except (anthropic.AnthropicError, TypeError) as exc:
        # TypeError: the SDK raises it when no credentials are configured at all.
        log.warning("LLM call failed: %s", exc)
        raise LLMUnavailable(str(exc)) from exc
    text = "".join(block.text for block in response.content if block.type == "text")
    if response.stop_reason == "refusal":
        text = ""
    return LLMResult(text, response.usage.input_tokens, response.usage.output_tokens)


def _fake(system: str, user: str) -> LLMResult:
    """Quotes the first source and cites it, so the whole pipeline can run without a model."""
    match = re.search(r'<source id="1"[^>]*>(.*?)</source>', user, re.DOTALL)
    text = f"According to the notes: {match.group(1).strip()[:150]} [1]" if match else "I don't know."
    return LLMResult(text, (len(system) + len(user)) // 4, len(text) // 4)


def complete(system: str, user: str) -> LLMResult:
    if config.LLM_PROVIDER == "fake":
        return _fake(system, user)
    return _anthropic(system, user)
