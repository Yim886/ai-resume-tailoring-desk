"""API tests with a fake LLM provider: no API key or network needed."""
import json

import pytest
from fastapi.testclient import TestClient

from app import main
from app.llm import Delta, Done, LLMError


class FakeProvider:
    name = "fake"

    def __init__(self, chunks=("{\"ok\": ", "true}"), truncated=False, error=None):
        self.chunks, self.truncated, self.error = chunks, truncated, error
        self.calls = []

    async def stream(self, prompt, tier):
        self.calls.append((prompt, tier))
        for c in self.chunks:
            yield Delta(c)
        if self.error:
            raise self.error
        yield Done(truncated=self.truncated, model="fake-model")


@pytest.fixture
def client(monkeypatch):
    main._hits.clear()
    monkeypatch.setattr(main, "ACCESS_CODE", "")
    provider = FakeProvider()
    main.set_provider(provider)
    with TestClient(main.app) as c:
        c.provider = provider
        yield c
    main.set_provider(None)


def events(res):
    return [json.loads(line) for line in res.text.splitlines() if line.strip()]


def test_healthz(client):
    assert client.get("/healthz").json() == {"status": "ok"}


def test_frontend_is_served(client):
    res = client.get("/")
    assert res.status_code == 200
    assert "Resume Tailoring Desk" in res.text
    assert '<script src="runtime.js">' in res.text
    # Without this rule, panels marked hidden (fallback panel, toast, job tab) show up on screen.
    assert "[hidden]:not([hidden=until-found i]){display:none!important}" in res.text
    assert client.get("/runtime.js").status_code == 200


def test_generate_streams_deltas_then_done(client):
    res = client.post("/api/generate", json={"prompt": "hi", "model_tier": "quick"})
    assert res.status_code == 200
    assert res.headers["content-type"].startswith("application/x-ndjson")
    ev = events(res)
    assert "".join(e["text"] for e in ev if e["type"] == "delta") == '{"ok": true}'
    assert ev[-1] == {"type": "done", "truncated": False, "model": "fake-model"}
    assert client.provider.calls == [("hi", "quick")]


def test_truncated_answer_is_reported(client):
    main.set_provider(FakeProvider(truncated=True))
    ev = events(client.post("/api/generate", json={"prompt": "hi"}))
    assert ev[-1]["truncated"] is True


def test_provider_error_becomes_error_event(client):
    main.set_provider(FakeProvider(chunks=(), error=LLMError("rate_limited", "busy", 429)))
    ev = events(client.post("/api/generate", json={"prompt": "hi"}))
    assert ev == [{"type": "error", "code": "rate_limited", "message": "busy"}]


def test_unknown_tier_is_rejected(client):
    assert client.post("/api/generate", json={"prompt": "hi", "model_tier": "turbo"}).status_code == 422


def test_empty_prompt_is_rejected(client):
    assert client.post("/api/generate", json={"prompt": ""}).status_code == 422


def test_oversized_prompt_is_rejected(client, monkeypatch):
    monkeypatch.setattr(main, "MAX_PROMPT_CHARS", 10)
    res = client.post("/api/generate", json={"prompt": "x" * 11})
    assert res.status_code == 413
    assert res.json()["code"] == "too_large"


def test_access_code_required_when_set(client, monkeypatch):
    monkeypatch.setattr(main, "ACCESS_CODE", "secret")
    assert client.post("/api/generate", json={"prompt": "hi"}).status_code == 401
    bad = client.post("/api/generate", json={"prompt": "hi"}, headers={"X-Access-Code": "nope"})
    assert bad.status_code == 401
    ok = client.post("/api/generate", json={"prompt": "hi"}, headers={"X-Access-Code": "secret"})
    assert ok.status_code == 200


def test_missing_api_key_gives_clear_error(client, monkeypatch):
    main.set_provider(None)
    monkeypatch.setenv("LLM_PROVIDER", "anthropic")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)
    res = client.post("/api/generate", json={"prompt": "hi"})
    assert res.status_code == 500
    assert "API key" in res.json()["message"]


def test_providers_can_be_created(monkeypatch):
    # Catches import or setup errors in provider modules the fake-provider tests never load.
    from app.llm import make_provider

    monkeypatch.setenv("OPENAI_API_KEY", "test")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    for name in ("openai", "anthropic"):
        monkeypatch.setenv("LLM_PROVIDER", name)
        assert make_provider().name == name


def test_rate_limit(client, monkeypatch):
    monkeypatch.setattr(main, "RATE_LIMIT_PER_MIN", 2)
    codes = [client.post("/api/generate", json={"prompt": "hi"}).status_code for _ in range(3)]
    assert codes == [200, 200, 429]
