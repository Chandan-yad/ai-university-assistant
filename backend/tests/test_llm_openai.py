import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import ClassVar

import pytest

from app.core import config
from app.services import llm


class Handler(BaseHTTPRequestHandler):
    reply: ClassVar[tuple[int, bytes]] = (200, b"")
    seen: ClassVar[dict] = {}

    def do_POST(self):
        Handler.seen = {
            "path": self.path,
            "auth": self.headers.get("Authorization"),
            "body": json.loads(self.rfile.read(int(self.headers["Content-Length"]))),
        }
        status, body = Handler.reply
        self.send_response(status)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


@pytest.fixture
def server(monkeypatch):
    srv = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    monkeypatch.setattr(config, "LLM_PROVIDER", "openai")
    monkeypatch.setattr(config, "LLM_BASE_URL", f"http://127.0.0.1:{srv.server_port}/v1/")
    monkeypatch.setattr(config, "LLM_MODEL", "tiny-model")
    monkeypatch.setattr(config, "LLM_API_KEY", "")
    yield
    srv.shutdown()


def reply(content, usage=None, status=200):
    body = {"choices": [{"message": {"content": content}}]}
    if usage:
        body["usage"] = usage
    Handler.reply = (status, json.dumps(body).encode())


def test_request_shape_and_reported_usage(server, monkeypatch):
    monkeypatch.setattr(config, "LLM_API_KEY", "secret")
    reply("Stacks are LIFO [1].", {"prompt_tokens": 120, "completion_tokens": 9})
    r = llm.complete("be brief", "what is a stack?")
    assert (r.text, r.input_tokens, r.output_tokens) == ("Stacks are LIFO [1].", 120, 9)
    assert Handler.seen["path"] == "/v1/chat/completions" and Handler.seen["auth"] == "Bearer secret"
    assert Handler.seen["body"]["model"] == "tiny-model"
    assert [m["role"] for m in Handler.seen["body"]["messages"]] == ["system", "user"]


def test_no_auth_header_without_a_key_and_usage_is_estimated_when_missing(server):
    reply("ok answer here")
    r = llm.complete("s" * 40, "u" * 40)
    assert Handler.seen["auth"] is None
    assert r.input_tokens == 20 and r.output_tokens == len("ok answer here") // 4  # metering still works


def test_reasoning_notes_are_removed(server):
    reply("<think>let me think\nabout it</think>\nThe answer [1].")
    assert llm.complete("s", "u").text == "The answer [1]."


@pytest.mark.parametrize("status,body", [(500, b"oops"), (200, b"not json"), (200, b'{"choices": []}'), (200, b"{}")])
def test_bad_replies_are_llm_unavailable(server, status, body):
    Handler.reply = (status, body)
    with pytest.raises(llm.LLMUnavailable):
        llm.complete("s", "u")


def test_unreachable_server_and_missing_url_are_llm_unavailable(server, monkeypatch):
    monkeypatch.setattr(config, "LLM_BASE_URL", "http://127.0.0.1:1/v1")  # nothing listens on port 1
    with pytest.raises(llm.LLMUnavailable):
        llm.complete("s", "u")
    monkeypatch.setattr(config, "LLM_BASE_URL", "")
    with pytest.raises(llm.LLMUnavailable, match="LLM_BASE_URL"):
        llm.complete("s", "u")
