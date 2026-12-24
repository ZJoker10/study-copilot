"""Base LLM classes and protocols for the study copilot."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Generic, Optional, Protocol, TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


class LLMError(Exception):
    """Base LLM error."""


class LLMTimeout(LLMError):
    """Raised when an LLM call times out."""


class LLMRateLimited(LLMError):
    """Raised when rate limit is hit; carries optional retry_after seconds."""

    def __init__(self, retry_after: float | None = None) -> None:
        self.retry_after = retry_after
        super().__init__(f"Rate limited; retry_after={retry_after}")


class LLMUnavailable(LLMError):
    """Raised when the LLM is unavailable (e.g., fake queue empty)."""


class LLMInvalidOutput(LLMError):
    """Raised when the LLM output is invalid (e.g., failed schema validation)."""


@dataclass
class LLMUsage:
    """Optional usage metadata returned by an LLM call."""

    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


@dataclass
class LLMResult(Generic[T]):
    """Result of an LLM call: parsed output, metadata, and usage."""

    parsed: T
    latency_ms: float
    model: str
    provider: str
    usage: Optional[LLMUsage] = None


class BaseLLM(Protocol[T]):
    """Protocol for LMM implementations."""

    def generate_structured(
        self,
        purpose: str,
        system: str,
        user: str,
        schema_model: type[T],
        temperature: float = 0.2,
        max_output_tokens: Optional[int] = None,
    ) -> LLMResult[T]:
        ...

    def embed(self, texts: list[str], task: str = "document") -> list[list[float]]:
        ...
