"""FakeLLMProvider: queue-based fake for testing."""

import hashlib
import threading
from typing import Any, List, Optional

from pydantic import BaseModel

from app.llm.base import (
    BaseLLM,
    LLMResult,
    LLMUnavailable,
    LLMUsage,
)


class FakeLLMProvider(BaseLLM):
    """Queue-based fake LLM provider for testing and development.

    - generation_items: list of items popped in order; each item can be a BaseModel
      instance or a dict (validated into schema_model)
    - embeddings: optional list of float lists (one per generation item, or auto-generated)
    - embed_dim: dimension for deterministic embeddings (default 8)
    """

    def __init__(
        self,
        generation_items: List[Any] = None,
        embeddings: List[list[float]] = None,
        embed_dim: int = 8,
    ) -> None:
        self._queue: List[Any] = list(generation_items) if generation_items else []
        self._embeddings = embeddings
        self._embed_dim = embed_dim
        self._call_count = 0
        self._calls: list[dict[str, Any]] = []
        self._local = threading.local()

    @property
    def last_call_meta(self) -> dict[str, Any] | None:
        meta = getattr(self._local, "meta", None)
        return dict(meta) if isinstance(meta, dict) else None

    def reset_call_meta(self) -> None:
        self._local.meta = None
        self._local.models_used = []

    # ---- generate_structured ------------------------------------------------

    def generate_structured(
        self,
        purpose: str,
        system: str,
        user: str,
        schema_model: type[BaseModel],
        temperature: float = 0.2,
        max_output_tokens: Optional[int] = None,
    ) -> LLMResult[BaseModel]:
        """Pop the next item from the queue and validate it into schema_model.

        Raises LLMUnavailable if the queue is empty.
        """
        if not self._queue:
            raise LLMUnavailable("FakeLLMProvider queue is empty.")

        item = self._queue.pop(0)

        # Callables let tests derive a response from the prompt (for example, the doc_id).
        if callable(item):
            item = item(purpose, system, user, schema_model)
        if isinstance(item, BaseModel):
            validated = schema_model.model_validate(item.model_dump())
        elif isinstance(item, dict):
            validated = schema_model.model_validate(item)
        else:
            validated = item

        self._call_count += 1
        self._calls.append({"purpose": purpose, "system": system, "user": user, "schema": schema_model})

        latency = 0.01 * self._call_count  # tiny artificial latency
        usage = LLMUsage(prompt_tokens=0, completion_tokens=0, total_tokens=0)
        self._local.meta = {
            "model": "fake",
            "provider": "fake",
            "fallback_used": False,
        }
        self._local.models_used = ["fake"]

        return LLMResult(
            parsed=validated,
            latency_ms=latency,
            model="fake",
            provider="fake",
            usage=usage,
        )

    # ---- embed --------------------------------------------------------------

    def embed(self, texts: list[str], task: str = "document") -> list[list[float]]:
        """Generate embeddings: return configured vectors or deterministic hash-based vectors.

        If embeddings was provided in init, cycle through them.
        Otherwise, generate deterministic normalized vectors from text hashes.
        """
        results: list[list[float]] = []

        if self._embeddings is not None:
            # Cycle through provided embeddings
            for idx, text in enumerate(texts):
                if self._embeddings:
                    emb = self._embeddings.pop(0) if self._embeddings else None
                    if emb is not None:
                        # Ensure correct dimension
                        if len(emb) != self._embed_dim:
                            # Pad or trim
                            emb = emb[: self._embed_dim] + [0.0] * (self._embed_dim - len(emb))
                        results.append(emb)
                        continue
                # Fall through to deterministic
                h = int(hashlib.md5(text.encode()).hexdigest()[:8], 16)
                rng = __import__("random").Random(h)
                vec = [rng.random() for _ in range(self._embed_dim)]
                mag = (sum(v * v for v in vec)) ** 0.5
                if mag > 0:
                    vec = [v / mag for v in vec]
                results.append(vec)
        else:
            # Deterministic hash-based vectors
            for text in texts:
                h = int(hashlib.md5(text.encode()).hexdigest()[:8], 16)
                rng = __import__("random").Random(h)
                vec = [rng.random() for _ in range(self._embed_dim)]
                mag = (sum(v * v for v in vec)) ** 0.5
                if mag > 0:
                    vec = [v / mag for v in vec]
                results.append(vec)

        self._call_count += len(texts)
        return results

    # --- Helper to inject items ---

    def add_item(self, item: Any) -> None:
        """Add a generation item to the queue (for test setup)."""
        self._queue.append(item)

    @property
    def embed_calls(self) -> int:
        """Number of embed calls made."""  # noqa: D401
        return self._call_count
