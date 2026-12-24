"""Tests for the Groq provider and provider selection."""

import json

import httpx
import pytest

from app.config import Settings
from app.contracts import BatchJudgeItem, Citation, JudgeVerdict
from app.llm.base import LLMInvalidOutput, LLMRateLimited, LLMTimeout, LLMUnavailable
from app.llm.groq import GroqProvider, create_provider
from app.llm.schema import prepare_schema


def _settings(**kwargs):
    base = Settings(GROQ_API_KEY="test-groq-key", LLM_PROVIDER="groq", LLM_MAX_RETRIES=2)
    return base.override(**kwargs)


def _completion(text: str) -> httpx.Response:
    return httpx.Response(
        200,
        json={
            "id": "chatcmpl-test",
            "choices": [{"message": {"role": "assistant", "content": text}}],
            "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
        },
    )


def test_create_provider_selection():
    assert isinstance(create_provider(_settings()), GroqProvider)
    assert create_provider(Settings(LLM_PROVIDER="gemini")).__class__.__name__ == "GeminiProvider"
    assert create_provider(Settings(LLM_PROVIDER="fake")).__class__.__name__ == "FakeLLMProvider"
    with pytest.raises(ValueError, match="Unknown LLM_PROVIDER"):
        create_provider(Settings(LLM_PROVIDER="bogus"))


def test_groq_strict_schema_prepared():
    schema = prepare_schema(Citation, strict=True)
    assert "$defs" not in schema
    assert "$ref" not in json.dumps(schema)
    assert schema["additionalProperties"] is False
    assert set(schema["required"]) == {"doc_id", "page", "quote"}


def test_groq_judge_schema_constrains_verdict_enum():
    schema = prepare_schema(JudgeVerdict, strict=True)
    assert schema["properties"]["verdict"]["enum"] == ["supported", "unsupported"]
    batch_schema = prepare_schema(BatchJudgeItem, strict=True)
    assert batch_schema["properties"]["verdict"]["enum"] == ["supported", "unsupported"]


def test_groq_generate_structured():
    payload = json.dumps({"doc_id": "doc1", "page": 4, "quote": "some quote"})
    captured = {}

    def handler(req: httpx.Request) -> httpx.Response:
        captured["url"] = str(req.url)
        captured["headers"] = dict(req.headers)
        captured["body"] = json.loads(req.content)
        return _completion(payload)

    provider = GroqProvider(
        _settings(), client=httpx.Client(transport=httpx.MockTransport(handler)), sleep=lambda _: None
    )
    result = provider.generate_structured("test", "sys", "usr", Citation)
    assert result.parsed == Citation(doc_id="doc1", page=4, quote="some quote")
    assert result.provider == "groq"
    assert result.usage.total_tokens == 15
    assert captured["headers"]["authorization"] == "Bearer test-groq-key"
    assert captured["body"]["response_format"]["json_schema"]["strict"] is True
    assert captured["body"]["model"] == "openai/gpt-oss-120b"


def test_groq_429_then_success():
    calls = {"n": 0}

    def handler(req: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        if calls["n"] == 1:
            return httpx.Response(429, headers={"Retry-After": "1"}, json={"error": "rate"})
        return _completion(json.dumps({"doc_id": "d", "page": 1, "quote": "q"}))

    provider = GroqProvider(
        _settings(), client=httpx.Client(transport=httpx.MockTransport(handler)), sleep=lambda _: None
    )
    result = provider.generate_structured("test", "", "q", Citation)
    assert calls["n"] == 2
    assert result.parsed.doc_id == "d"


def test_groq_exhausted_429():
    provider = GroqProvider(
        _settings(),
        client=httpx.Client(transport=httpx.MockTransport(lambda _: httpx.Response(429))),
        sleep=lambda _: None,
    )
    with pytest.raises(LLMRateLimited):
        provider.generate_structured("test", "", "q", Citation)


def test_groq_500_unavailable():
    provider = GroqProvider(
        _settings(),
        client=httpx.Client(transport=httpx.MockTransport(lambda _: httpx.Response(500))),
        sleep=lambda _: None,
    )
    with pytest.raises(LLMUnavailable):
        provider.generate_structured("test", "", "q", Citation)


def test_groq_timeout():
    def handler(_: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timed out")

    provider = GroqProvider(
        _settings(),
        client=httpx.Client(transport=httpx.MockTransport(handler)),
        sleep=lambda _: None,
    )
    with pytest.raises(LLMTimeout):
        provider.generate_structured("test", "", "q", Citation)


def test_groq_invalid_output():
    provider = GroqProvider(
        _settings(),
        client=httpx.Client(transport=httpx.MockTransport(lambda _: _completion("not json"))),
        sleep=lambda _: None,
    )
    with pytest.raises(LLMInvalidOutput):
        provider.generate_structured("test", "", "q", Citation)


def test_groq_embed_unavailable():
    provider = GroqProvider(_settings(), client=httpx.Client())
    with pytest.raises(LLMUnavailable):
        provider.embed(["x"])
