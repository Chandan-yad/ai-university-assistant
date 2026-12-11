"""LLM adapter: one function, `complete`. Provider is chosen by LLM_PROVIDER.

anthropic (default): Claude via the official SDK; credentials come from the environment
(`ant auth login` or ANTHROPIC_API_KEY). fake: deterministic, for tests and offline dev.
"""

import json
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
    """Deterministic stand-in. Quotes the first source; answers each TASK the way the real model would."""
    match = re.search(r'<source id="1"[^>]*>(.*?)</source>', user, re.DOTALL)
    quote = match.group(1).strip()[:150] if match else ""
    if "TASK: GENERATE" in system:
        text = json.dumps([
            {"question": f"Explain with an example: {quote[:60]}", "marks": 5, "model_answer": quote or "n/a"}
            for _ in range(3)
        ])
    elif "TASK: GRADE" in system:
        marks = int(re.search(r"Marks: (\d+)", user).group(1))
        words = len(re.search(r"<student_answer>(.*?)</student_answer>", user, re.DOTALL).group(1).split())
        text = json.dumps({"score": marks if words >= 10 else marks / 2, "feedback": "Fake grader feedback."})
    elif "TASK: MODEL_ANSWER" in system:
        text = f"Model answer: {quote}"
    else:
        text = f"According to the notes: {quote} [1]" if match else "I don't know."
    return LLMResult(text, (len(system) + len(user)) // 4, len(text) // 4)


def complete(system: str, user: str) -> LLMResult:
    if config.LLM_PROVIDER == "fake":
        return _fake(system, user)
    return _anthropic(system, user)
