"""GroqProvider: OpenAI-compatible REST gateway for GroqCloud."""

import json
import random
import threading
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
        self._fallback_model = getattr(settings, "GROQ_FALLBACK_MODEL", "") or ""
        self._base_url = getattr(settings, "GROQ_BASE_URL", GROQ_BASE_URL)
        self._client = client or httpx.Client(timeout=settings.LLM_TIMEOUT_S)
        self._sleep = sleep
        self._local = threading.local()

    @property
    def last_call_meta(self) -> dict[str, Any] | None:
        """Model metadata for this run on the current thread (for traces)."""
        meta = getattr(self._local, "meta", None)
        if not isinstance(meta, dict):
            return None
        out = dict(meta)
        used = getattr(self._local, "models_used", None)
        if isinstance(used, list):
            out["models_used"] = list(used)
        return out

    def reset_call_meta(self) -> None:
        self._local.meta = None
        self._local.models_used = []

    def _set_meta(self, model: str, fallback_used: bool) -> None:
        used = getattr(self._local, "models_used", None)
        if not isinstance(used, list):
            used = []
            self._local.models_used = used
        if model not in used:
            used.append(model)
        previous = getattr(self._local, "meta", None)
        ever_fell_back = bool(isinstance(previous, dict) and previous.get("fallback_used"))
        self._local.meta = {
            "model": model,
            "provider": "groq",
            "primary_model": self._model,
            # Sticky for the whole run so the trace reports a fallback even if a
            # later step in the same run succeeds on the primary model.
            "fallback_used": fallback_used or ever_fell_back,
        }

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

        # The primary model keeps the normal bounded retry behavior. Only if a
        # quota/rate-limit (429) persists do we retry once with the fallback model.
        models: list[tuple[str, bool]] = [(self._model, False)]
        if self._fallback_model and self._fallback_model != self._model:
            models.append((self._fallback_model, True))
        rate_limited: LLMRateLimited | None = None

        for model, is_fallback in models:
            payload["model"] = model
            attempts = 1 if is_fallback else (1 + max_retries)
            delay = base_delay
            for attempt in range(attempts):
                try:
                    self._set_meta(model, is_fallback)
                    resp = self._client.post(
                        url, json=payload, headers=headers, timeout=self._settings.LLM_TIMEOUT_S
                    )
                    if resp.status_code == 429:
                        ra = self._retry_after(resp)
                        if attempt < attempts - 1:
                            self._sleep(ra if ra is not None else delay)
                            delay = min(delay * 2 + random.random(), cap)
                            continue
                        rate_limited = LLMRateLimited(retry_after=ra)
                        break
                    if resp.status_code >= 500:
                        if attempt < attempts - 1:
                            self._sleep(delay)
                            delay = min(delay * 2 + random.random(), cap)
                            continue
                        raise LLMUnavailable(f"HTTP {resp.status_code} from Groq after retries")
                    if resp.status_code >= 400:
                        if resp.status_code == 400 and self._error_code(resp) == "json_validate_failed":
                            raise LLMInvalidOutput(
                                "Groq rejected malformed or truncated structured output (HTTP 400)."
                            )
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
                        model=model,
                        provider="groq",
                        usage=usage,
                    )
                except (httpx.TimeoutException, httpx.ConnectError, httpx.TransportError) as e:
                    if attempt < attempts - 1:
                        self._sleep(delay)
                        delay = min(delay * 2 + random.random(), cap)
                        continue
                    raise LLMTimeout("Groq call timed out after retries") from e
                except (LLMRateLimited, LLMInvalidOutput, LLMUnavailable):
                    raise
            if rate_limited is not None:
                continue

        if rate_limited is not None:
            raise rate_limited
        raise LLMUnavailable("Groq call failed after all retries.")

    @staticmethod
    def _error_code(resp: httpx.Response) -> str:
        """Extract the provider error code without exposing response bodies in messages."""
        try:
            payload = resp.json()
        except Exception:
            return ""
        error = payload.get("error") if isinstance(payload, dict) else None
        if isinstance(error, dict):
            return str(error.get("code") or "")
        return ""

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
