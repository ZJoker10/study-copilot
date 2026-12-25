"""Tests for the Groq provider and provider selection."""

import json

import httpx
import pytest

from app.config import Settings
from app.contracts import (
    BatchJudgeItem,
    Citation,
    GradeDraft,
    GroundedAnswer,
    JudgeVerdict,
    QuestionBatch,
    QuestionDraft,
    RubricCriterion,
    RubricResult,
)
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


def test_groq_429_retries_once_with_fallback_model():
    models = []

    def handler(req: httpx.Request) -> httpx.Response:
        model = json.loads(req.content)["model"]
        models.append(model)
        if model == "openai/gpt-oss-120b":
            return httpx.Response(429, headers={"Retry-After": "1"}, json={"error": "rate"})
        return _completion(json.dumps({"doc_id": "d", "page": 1, "quote": "q"}))

    provider = GroqProvider(
        _settings(),
        client=httpx.Client(transport=httpx.MockTransport(handler)),
        sleep=lambda _: None,
    )
    result = provider.generate_structured("test", "", "q", Citation)
    assert models == [
        "openai/gpt-oss-120b",
        "openai/gpt-oss-120b",
        "openai/gpt-oss-120b",
        "openai/gpt-oss-20b",
    ]
    assert result.model == "openai/gpt-oss-20b"
    meta = provider.last_call_meta
    assert meta and meta["fallback_used"] is True
    assert meta["primary_model"] == "openai/gpt-oss-120b"
    assert meta["models_used"] == ["openai/gpt-oss-120b", "openai/gpt-oss-20b"]


def test_groq_fallback_failure_raises_rate_limited():
    models = []

    def handler(req: httpx.Request) -> httpx.Response:
        models.append(json.loads(req.content)["model"])
        return httpx.Response(429)

    provider = GroqProvider(
        _settings(),
        client=httpx.Client(transport=httpx.MockTransport(handler)),
        sleep=lambda _: None,
    )
    with pytest.raises(LLMRateLimited):
        provider.generate_structured("test", "", "q", Citation)
    assert models.count("openai/gpt-oss-20b") == 1
    assert models[-1] == "openai/gpt-oss-20b"


def test_groq_500_does_not_switch_to_fallback_model():
    models = []

    def handler(req: httpx.Request) -> httpx.Response:
        models.append(json.loads(req.content)["model"])
        return httpx.Response(500)

    provider = GroqProvider(
        _settings(),
        client=httpx.Client(transport=httpx.MockTransport(handler)),
        sleep=lambda _: None,
    )
    with pytest.raises(LLMUnavailable):
        provider.generate_structured("test", "", "q", Citation)
    assert set(models) == {"openai/gpt-oss-120b"}


def test_service_ask_uses_fallback_model_and_keeps_verification(tmp_path):
    from app.services import Service

    seen = []

    def handler(req: httpx.Request) -> httpx.Response:
        body = json.loads(req.content)
        model = body["model"]
        schema_name = body["response_format"]["json_schema"]["name"]
        seen.append((model, schema_name))
        if model == "primary-model":
            return httpx.Response(429, json={"error": "rate"})
        if schema_name == "GroundedAnswer":
            return _completion(json.dumps({
                "answerable": True,
                "answer": "Dijkstra's algorithm requires non-negative edge weights.",
                "citations": [{
                    "doc_id": "doc_demo_graphs",
                    "page": 4,
                    "quote": "Dijkstra's algorithm requires all edge weights to be non-negative.",
                }],
            }))
        if schema_name == "JudgeVerdict":
            return _completion(json.dumps({"verdict": "supported", "issues": []}))
        raise AssertionError(f"Unexpected schema {schema_name}")

    settings = Settings(
        DATA_DIR=tmp_path / "data",
        SEED_DIR=Settings().SEED_DIR,
        LLM_PROVIDER="groq",
        GROQ_API_KEY="test-groq-key",
        GROQ_MODEL="primary-model",
        GROQ_FALLBACK_MODEL="fallback-model",
        LLM_MAX_RETRIES=1,
        RATE_RUNS_PER_MIN_WORKSPACE=100,
        RATE_RUNS_PER_MIN_IP=100,
    )
    provider = GroqProvider(
        settings,
        client=httpx.Client(transport=httpx.MockTransport(handler)),
        sleep=lambda _: None,
    )
    service = Service(settings, llm=provider)
    ws_id, _, _ = service.get_or_create_workspace(None)
    service.activate_demo(ws_id)
    result = service.ask(ws_id, "What weights does Dijkstra need?")
    assert result["answerable"] is True
    assert result["model"]["model"] == "fallback-model"
    assert result["model"]["fallback_used"] is True
    assert result["model"]["models_used"] == ["primary-model", "fallback-model"]
    run = service.get_run(ws_id, result["run_id"])
    actions = [(e["agent"], e["action"], e["status"]) for e in run["events"]]
    assert ("Verifier", "verify_answer", "ok") in actions
    model_event = next(e for e in run["events"] if e["action"] == "model_used")
    assert model_event["summary"] == "Model: fallback-model (fallback from primary-model)"
    # Generation and verification each retried on primary then fell back once.
    assert seen == [
        ("primary-model", "GroundedAnswer"),
        ("primary-model", "GroundedAnswer"),
        ("fallback-model", "GroundedAnswer"),
        ("primary-model", "JudgeVerdict"),
        ("primary-model", "JudgeVerdict"),
        ("fallback-model", "JudgeVerdict"),
    ]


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


def test_groq_400_json_validate_failed_is_invalid_output():
    calls = {"n": 0}

    def handler(_: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        return httpx.Response(
            400,
            json={
                "error": {
                    "message": "max completion tokens reached before generating a valid document",
                    "type": "invalid_request_error",
                    "code": "json_validate_failed",
                }
            },
        )

    provider = GroqProvider(
        _settings(),
        client=httpx.Client(transport=httpx.MockTransport(handler)),
        sleep=lambda _: None,
    )
    with pytest.raises(LLMInvalidOutput, match="malformed or truncated"):
        provider.generate_structured("test", "", "q", Citation)
    assert calls["n"] == 1


def test_groq_400_other_error_is_unavailable():
    provider = GroqProvider(
        _settings(),
        client=httpx.Client(
            transport=httpx.MockTransport(
                lambda _: httpx.Response(400, json={"error": {"code": "invalid"}})
            )
        ),
        sleep=lambda _: None,
    )
    with pytest.raises(LLMUnavailable):
        provider.generate_structured("test", "", "q", Citation)


def test_quiz_draft_uses_configured_output_budget():
    from app.agents import quiz as quiz_agent

    question = QuestionDraft(
        topic="Graphs",
        prompt="What weights does Dijkstra require?",
        expected_answer="Non-negative edge weights.",
        rubric=[RubricCriterion(criterion="States non-negative weights", points=2)],
        citations=[Citation(doc_id="d", page=1, quote="q")],
    )
    payload = QuestionBatch(questions=[question]).model_dump_json()
    captured = {}

    def handler(req: httpx.Request) -> httpx.Response:
        captured["body"] = json.loads(req.content)
        return _completion(payload)

    settings = _settings(LLM_MAX_OUTPUT_TOKENS=4096)
    provider = GroqProvider(
        settings,
        client=httpx.Client(transport=httpx.MockTransport(handler)),
        sleep=lambda _: None,
    )
    drafts = quiz_agent.draft_questions(provider, ["Graphs"], "SOURCES", 4)
    assert len(drafts) == 1
    assert captured["body"]["max_tokens"] == 4096


def test_answer_and_grade_use_configured_output_budget():
    from app.agents import quiz as quiz_agent
    from app.agents import retrieval

    citation = Citation(doc_id="d", page=1, quote="q")
    saw = []

    def handler(req: httpx.Request) -> httpx.Response:
        body = json.loads(req.content)
        saw.append(body["max_tokens"])
        name = body["response_format"]["json_schema"]["name"]
        if name == "GroundedAnswer":
            payload = GroundedAnswer(
                answerable=True,
                answer="Non-negative weights.",
                citations=[citation],
                claims=[],
            ).model_dump_json()
        elif name == "GradeDraft":
            payload = GradeDraft(
                rubric_results=[RubricResult(criterion_index=0, points=0, explanation="No answer")],
                awarded_points=0,
                feedback="No answer given.",
                missing_points=["States non-negative weights"],
                citations=[citation],
            ).model_dump_json()
        else:
            raise AssertionError(f"Unexpected schema {name}")
        return _completion(payload)

    provider = GroqProvider(
        _settings(LLM_MAX_OUTPUT_TOKENS=4096),
        client=httpx.Client(transport=httpx.MockTransport(handler)),
        sleep=lambda _: None,
    )
    retrieval.draft_answer(provider, "Q?", "SOURCES")
    question = QuestionDraft(
        topic="Graphs",
        prompt="What weights?",
        expected_answer="Non-negative.",
        rubric=[RubricCriterion(criterion="States condition", points=2)],
        citations=[citation],
    )
    quiz_agent.grade_answer(provider, question, "I don't know.", "SOURCES")
    assert saw == [4096, 4096]


def test_friendly_llm_error_distinguishes_invalid_output():
    from app.services import _friendly_llm_error

    invalid = _friendly_llm_error(LLMInvalidOutput("truncated"))
    unavailable = _friendly_llm_error(LLMUnavailable("HTTP 503"))
    assert invalid.status_code == 502
    assert invalid.code == "LLM_INVALID_OUTPUT"
    assert unavailable.status_code == 503
    assert unavailable.code == "LLM_UNAVAILABLE"
    assert "no API key" not in unavailable.message


def test_groq_embed_unavailable():
    provider = GroqProvider(_settings(), client=httpx.Client())
    with pytest.raises(LLMUnavailable):
        provider.embed(["x"])
