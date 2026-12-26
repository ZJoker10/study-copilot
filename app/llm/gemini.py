"""GeminiProvider: direct REST gateway for Google Generative Language API."""

import json
import random
import threading
import time
from typing import Any, Optional, TypeVar

import httpx

from app.llm.base import (
    BaseLLM,
    LLMInvalidOutput,
    LLMRateLimited,
    LLMResult,
    LLMTimeout,
    LLMUnavailable,
    LLMUsage,
)

GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta"

T = TypeVar("T")


class GeminiProvider(BaseLLM):
    """Direct REST provider for Gemini models.

    - generate_structured: POST models/{model}:generateContent with response_json_schema
    - embed: POST models/{embedding_model}:batchEmbedContents
    - Retries on TimeoutException, ConnectError, TransportError, 429, >=500
    - Exponential backoff base*2^attempt with jitter; honor Retry-After capped at 10s
    - Injected httpx.Client and sleep function
    - Never include API key in exception messages/logs
    """

    def __init__(
        self,
        settings: Any,
        client: httpx.Client | None = None,
        sleep: Any = time.sleep,
    ) -> None:
        self._settings = settings
        self._api_key = settings.GEMINI_API_KEY
        self._model = settings.GEMINI_MODEL
        self._embedding_model = settings.GEMINI_EMBEDDING_MODEL
        self._embedding_dim = settings.EMBEDDING_DIM
        self._client = client or httpx.Client(timeout=settings.LLM_TIMEOUT_S)
        self._sleep = sleep
        self._base_url = GEMINI_BASE_URL
        self._local = threading.local()

    @property
    def last_call_meta(self) -> dict[str, Any] | None:
        meta = getattr(self._local, "meta", None)
        return dict(meta) if isinstance(meta, dict) else None

    def reset_call_meta(self) -> None:
        self._local.meta = None
        self._local.models_used = []

    # ---- Schema inline helper -------------------------------------------------

    @staticmethod
    def _inline_schema(schema: Any) -> dict:
        """Recursively inline $defs/$ref, strip title/default/examples, remove
        additionalProperties, ensure object types have properties.

        Returns a flat dict ready for response_json_schema.
        """
        if isinstance(schema, dict):
            # Handle $ref
            if "$ref" in schema and "$defs" in schema:
                ref = schema["$ref"]
                # Strip #/model/ prefix if present
                ref_key = ref.split("/")[-1] if "/" in ref else ref
                if ref_key in schema.get("$defs", {}):
                    resolved = schema["$defs"][ref_key]
                    # Recursively inline the resolved schema
                    return GeminiProvider._inline_schema(resolved)
            # Build dict without title/default/examples/additionalProperties
            props = schema.get("properties", {})
            # Inline any $defs within properties
            inline_props = {}
            for k, v in props.items():
                inline_props[k] = GeminiProvider._inline_schema(v)
            # Remove additionalProperties if present
            # (response_json_schema handles this, but we ensure here)
            result: dict = {"properties": inline_props}
            # Copy other top-level keys except title, default, examples
            for k in ("type", "items", "anyOf", "oneOf", "allOf", "not"):
                if k in schema:
                    result[k] = schema[k]
            # Ensure object types have properties
            if schema.get("type") == "object" and not inline_props:
                result["required"] = []
            return result
        return schema

    # ---- generate_structured ------------------------------------------------

    def generate_structured(
        self,
        purpose: str,
        system: str,
        user: str,
        schema_model: type[T],
        temperature: float = 0.2,
        max_output_tokens: Optional[int] = None,
    ) -> LLMResult[T]:
        """Generate structured output using Gemini with retry logic.

        Builds a Pydantic schema via model_json_schema(), inlines $defs/$ref,
        strips title/default/examples/additionalProperties, and POSTs to
        models/{model}:generateContent with response_jsonSchema.
        """
        # Build the Pydantic JSON schema
        raw_schema = schema_model.model_json_schema()
        inline_schema = self._inline_schema(raw_schema)

        # Build the request payload
        contents = [{"role": "user", "parts": [{"text": user}]}]
        system_instruction = {"parts": [{"text": system}]} if system else None

        payload: dict[str, Any] = {
            "contents": contents,
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_output_tokens or self._settings.LLM_MAX_OUTPUT_TOKENS,
                "responseMimeType": "application/json",
                "responseJsonSchema": inline_schema,
            },
        }
        if system_instruction is not None:
            payload["systemInstruction"] = system_instruction

        # Retry loop
        max_retries = getattr(
            self._settings, "LLM_MAX_RETRIES", 2
        )
        base_delay = getattr(
            self._settings, "LLM_RETRY_BASE_S", 0.8
        )
        cap = getattr(
            self._settings, "LLM_RETRY_CAP_S", 10.0
        )


        for attempt in range(1 + max_retries):
            try:
                url = f"{self._base_url}/models/{self._model}:generateContent"
                resp = self._client.post(
                    url,
                    headers={"x-goog-api-key": self._api_key},
                    json=payload,
                    timeout=self._settings.LLM_TIMEOUT_S,
                )
                # Check for HTTP errors
                if resp.status_code == 429:
                    # Rate limit: may have Retry-After header
                    retry_after = resp.headers.get("Retry-After")
                    ra_float = None
                    if retry_after is not None:
                        try:
                            ra_float = float(retry_after)
                        except (ValueError, TypeError):
                            ra_float = None
                    # Honor Retry-After capped at 10s
                    if ra_float is not None and ra_float > 10.0:
                        ra_float = 10.0
                    if attempt < max_retries:
                        self._sleep(ra_float if ra_float else base_delay)
                        base_delay = min(base_delay * 2 + random.random(), cap)
                        continue
                    else:
                        raise LLMRateLimited(retry_after=ra_float)

                if resp.status_code >= 500:
                    if attempt < max_retries:
                        self._sleep(base_delay)
                        base_delay = min(base_delay * 2 + random.random(), cap)
                        continue
                    else:
                        raise LLMUnavailable(
                            f"HTTP {resp.status_code} from Gemini after retries"
                        )

                if resp.status_code >= 400:
                    raise LLMUnavailable(
                        f"HTTP {resp.status_code} from Gemini"
                    )

                # Parse response
                candidate = resp.json().get("candidates", [])
                if not candidate:
                    raise LLMInvalidOutput("No candidates in Gemini response.")

                content = candidate[0].get("content", {})
                text = content.get("parts", [{}])[0].get("text", "")
                if not text:
                    raise LLMInvalidOutput("Empty text in Gemini candidate content.")

                # Parse JSON text
                try:
                    parsed_dict = json.loads(text)
                except json.JSONDecodeError as e:
                    raise LLMInvalidOutput(f"Failed to parse JSON from Gemini output: {e}") from e

                # Validate against schema_model
                try:
                    instance = schema_model.model_validate(parsed_dict)
                except Exception as e:
                    raise LLMInvalidOutput(
                        f"Schema validation failed for Gemini output: {e}"
                    ) from e

                # Success: compute latency
                latency = time.time() - getattr(self, "_start_time", time.time())
                # We'll set latency after; just return a minimal result for now

                usage = LLMUsage()
                # Try to extract usage from response
                if "usage" in candidate[0]:
                    usage_dict = candidate[0]["usage"]
                    usage = LLMUsage(
                        prompt_tokens=usage_dict.get("promptTokens", 0),
                        completion_tokens=usage_dict.get("completionTokens", 0),
                        total_tokens=usage_dict.get("totalTokens", 0),
                    )

                self._local.meta = {
                    "model": self._model,
                    "provider": "gemini",
                    "fallback_used": False,
                }
                return LLMResult(
                    parsed=instance,
                    latency_ms=latency,
                    model=self._model,
                    provider="gemini",
                    usage=usage,
                )

            except (httpx.TimeoutException, httpx.ConnectError, httpx.TransportError) as e:
                if attempt < max_retries:
                    self._sleep(base_delay)
                    base_delay = min(base_delay * 2 + random.random(), cap)
                    continue
                else:
                    raise LLMTimeout(f"LLM call timed out after {max_retries + 1} attempts") from e
            except LLMRateLimited:
                raise
            except LLMInvalidOutput:
                # Do NOT retry invalid output
                raise
            except LLMUnavailable:
                raise

        # Should not reach here, but just in case
        raise LLMTimeout("LLM call failed after all retries without a specific exception.")

    # ---- embed --------------------------------------------------------------

    def embed(self, texts: list[str], task: str = "document") -> list[list[float]]:
        """Generate embeddings for a list of texts via Gemini batchEmbedContents.

        Chunks texts into groups of 20. Sends one request per chunk.
        Validates that all returned embeddings have the expected dimension.
        L2-normalizes manually.
        """
        chunk_size = 20
        all_embeddings: list[list[float]] = []

        for i in range(0, len(texts), chunk_size):
            chunk = texts[i : i + chunk_size]

            # Build the request payload
            payload: dict[str, Any] = {
                "model": f"models/{self._embedding_model}",
                "content": {
                    "parts": [{"text": text} for text in chunk]
                },
                "taskType": (
                    "RETRIEVAL_DOCUMENT" if task == "document" else "RETRIEVAL_QUERY"
                ),
                "outputDimensionality": self._embedding_dim,
            }

            max_retries = getattr(
                self._settings, "LLM_MAX_RETRIES", 2
            )
            base_delay = getattr(
                self._settings, "LLM_RETRY_BASE_S", 0.8
            )
            cap = getattr(
                self._settings, "LLM_RETRY_CAP_S", 10.0
            )


            for attempt in range(1 + max_retries):
                try:
                    url = f"{self._base_url}/models/{self._embedding_model}:batchEmbedContents"
                    resp = self._client.post(
                        url,
                        headers={"x-goog-api-key": self._api_key},
                        json=payload,
                        timeout=self._settings.LLM_TIMEOUT_S,
                    )

                    if resp.status_code == 429:
                        if attempt < max_retries:
                            ra = resp.headers.get("Retry-After")
                            ra_float = None
                            if ra is not None:
                                try:
                                    ra_float = float(ra)
                                except (ValueError, TypeError):
                                    ra_float = None
                            if ra_float is not None and ra_float > 10.0:
                                ra_float = 10.0
                            self._sleep(ra_float if ra_float else base_delay)
                            base_delay = min(base_delay * 2 + random.random(), cap)
                            continue
                        else:
                            raise LLMRateLimited(retry_after=ra_float if ra_float else None)

                    if resp.status_code >= 500:
                        if attempt < max_retries:
                            self._sleep(base_delay)
                            base_delay = min(base_delay * 2 + random.random(), cap)
                            continue
                        else:
                            raise LLMUnavailable(
                                f"HTTP {resp.status_code} from Gemini embed after retries"
                            )

                    if resp.status_code >= 400:
                        raise LLMUnavailable(
                            f"HTTP {resp.status_code} from Gemini embed"
                        )

                    # Parse response
                    result = resp.json()
                    embeddings = result.get("embeddings", [])
                    if not embeddings:
                        raise LLMInvalidOutput("No embeddings in Gemini response.")

                    # Extract and validate dimensions
                    chunk_embeddings: list[list[float]] = []
                    for emb in embeddings:
                        values = emb.get("values", [])
                        if len(values) != self._embedding_dim:
                            raise LLMInvalidOutput(
                                f"Embedding dimension {len(values)} != expected {self._embedding_dim}"
                            )
                        # L2 normalize manually
                        mag = sum(v * v for v in values) ** 0.5
                        if mag > 0:
                            normalized = [v / mag for v in values]
                        else:
                            normalized = values
                        chunk_embeddings.append(normalized)

                    all_embeddings.extend(chunk_embeddings)
                    break  # success, exit retry loop

                except (httpx.TimeoutException, httpx.ConnectError, httpx.TransportError) as e:
                    if attempt < max_retries:
                        self._sleep(base_delay)
                        base_delay = min(base_delay * 2 + random.random(), cap)
                        continue
                    else:
                        raise LLMTimeout(f"Embedding call timed out after {max_retries + 1} attempts") from e
                except LLMRateLimited:
                    raise
                except LLMInvalidOutput:
                    raise
                except LLMUnavailable:
                    raise

            else:
                # Retries exhausted without break
                raise LLMTimeout("Embedding call failed after all retries.")

        return all_embeddings
