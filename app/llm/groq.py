"""GroqProvider: OpenAI-compatible REST gateway for GroqCloud."""

import json
import random
import time
from typing import Any, Optional, TypeVar

import httpx
from pydantic import ValidationError

from app.llm.base import (
    BaseLLM,
    LLMInvalidOutput,
    LLMRateLimited,
    LLMResult,
    LLMTimeout,
    LLMUnavailable,
    LLMUsage,
)
from app.llm.schema import prepare_schema

GROQ_BASE_URL = "https://api.groq.com/openai/v1"

T = TypeVar("T")


class GroqProvider(BaseLLM):
    """Direct REST provider for Groq chat completions with strict JSON schema output.

    Supports retries with bounded exponential backoff and jitter on 429, 5xx,
    timeouts and transport errors. Never puts the API key in exception messages.
    Embeddings are intentionally unsupported: retrieval is FTS5-only.
    """

    def __init__(
        self,
        settings: Any,
        client: httpx.Client | None = None,
        sleep: Any = time.sleep,
    ) -> None:
        self._settings = settings
        self._api_key = settings.GROQ_API_KEY
        self._model = settings.GROQ_MODEL
        self._base_url = getattr(settings, "GROQ_BASE_URL", GROQ_BASE_URL)
        self._client = client or httpx.Client(timeout=settings.LLM_TIMEOUT_S)
        self._sleep = sleep

    def generate_structured(
        self,
        purpose: str,
        system: str,
        user: str,
        schema_model: type[T],
        temperature: float = 0.2,
        max_output_tokens: Optional[int] = None,
    ) -> LLMResult[T]:
        schema = prepare_schema(schema_model, strict=True)
        payload: dict[str, Any] = {
            "model": self._model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "temperature": temperature,
            "max_tokens": max_output_tokens or self._settings.LLM_MAX_OUTPUT_TOKENS,
            "response_format": {
                "type": "json_schema",
                "json_schema": {
                    "name": schema_model.__name__,
                    "strict": True,
                    "schema": schema,
                },
            },
        }
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }
        url = f"{self._base_url}/chat/completions"
        max_retries = self._settings.LLM_MAX_RETRIES
        base_delay = self._settings.LLM_RETRY_BASE_S
        cap = self._settings.LLM_RETRY_CAP_S
        started = time.monotonic()

        for attempt in range(1 + max_retries):
            try:
                resp = self._client.post(
                    url, json=payload, headers=headers, timeout=self._settings.LLM_TIMEOUT_S
                )
                if resp.status_code == 429:
                    ra = self._retry_after(resp)
                    if attempt < max_retries:
                        self._sleep(ra if ra is not None else base_delay)
                        base_delay = min(base_delay * 2 + random.random(), cap)
                        continue
                    raise LLMRateLimited(retry_after=ra)
                if resp.status_code >= 500:
                    if attempt < max_retries:
                        self._sleep(base_delay)
                        base_delay = min(base_delay * 2 + random.random(), cap)
                        continue
                    raise LLMUnavailable(f"HTTP {resp.status_code} from Groq after retries")
                if resp.status_code >= 400:
                    raise LLMUnavailable(f"HTTP {resp.status_code} from Groq")

                data = resp.json()
                choices = data.get("choices", [])
                if not choices:
                    raise LLMInvalidOutput("No choices in Groq response.")
                content = choices[0].get("message", {}).get("content")
                if not content:
                    raise LLMInvalidOutput("Empty content in Groq response.")
                try:
                    parsed_dict = json.loads(content)
                    instance = schema_model.model_validate(parsed_dict)
                except (json.JSONDecodeError, ValidationError) as e:
                    raise LLMInvalidOutput(f"Invalid Groq structured output: {e}") from e

                usage_data = data.get("usage") or {}
                usage = LLMUsage(
                    prompt_tokens=int(usage_data.get("prompt_tokens", 0)),
                    completion_tokens=int(usage_data.get("completion_tokens", 0)),
                    total_tokens=int(usage_data.get("total_tokens", 0)),
                )
                return LLMResult(
                    parsed=instance,
                    latency_ms=(time.monotonic() - started) * 1000.0,
                    model=self._model,
                    provider="groq",
                    usage=usage,
                )
            except (httpx.TimeoutException, httpx.ConnectError, httpx.TransportError) as e:
                if attempt < max_retries:
                    self._sleep(base_delay)
                    base_delay = min(base_delay * 2 + random.random(), cap)
                    continue
                raise LLMTimeout("Groq call timed out after retries") from e
            except (LLMRateLimited, LLMInvalidOutput, LLMUnavailable):
                raise

        raise LLMUnavailable("Groq call failed after all retries.")

    @staticmethod
    def _retry_after(resp: httpx.Response) -> float | None:
        header = resp.headers.get("Retry-After")
        if header is None:
            return None
        try:
            return min(max(0.0, float(header)), 10.0)
        except (ValueError, TypeError):
            return None

    def embed(self, texts: list[str], task: str = "document") -> list[list[float]]:
        raise LLMUnavailable("Groq provider does not support embeddings; retrieval is FTS5-only.")


def create_provider(settings: Any, client: httpx.Client | None = None) -> BaseLLM:
    """Create an LLM provider from the LLM_PROVIDER environment setting."""
    from app.llm.fake import FakeLLMProvider
    from app.llm.gemini import GeminiProvider

    provider = settings.LLM_PROVIDER.lower().strip()
    if provider == "groq":
        return GroqProvider(settings, client=client)
    if provider == "gemini":
        return GeminiProvider(settings, client=client)
    if provider == "fake":
        return FakeLLMProvider()
    raise ValueError(f"Unknown LLM_PROVIDER: {provider!r} (expected groq, gemini, or fake)")
