"""Pydantic v2 BaseModel contracts for the study copilot."""

from __future__ import annotations

from typing import List

from pydantic import BaseModel, Field, field_validator

# --- Citation ---

class Citation(BaseModel):
    doc_id: str
    page: int
    quote: str


# --- GroundedAnswer ---

class AnswerClaim(BaseModel):
    """One answer claim mapped to the citations that support it."""

    claim: str
    citation_indexes: List[int]


class GroundedAnswer(BaseModel):
    answerable: bool
    answer: str
    citations: List[Citation]
    claims: List[AnswerClaim] = Field(default_factory=list)


# --- RubricCriterion ---

class RubricCriterion(BaseModel):
    criterion: str
    points: int


# --- QuestionDraft ---

class QuestionDraft(BaseModel):
    topic: str
    prompt: str
    expected_answer: str
    rubric: List[RubricCriterion]
    citations: List[Citation]


# --- QuestionBatch ---

class QuestionBatch(BaseModel):
    questions: List[QuestionDraft]


class QuestionRepair(BaseModel):
    question: QuestionDraft


def _validate_topic_names(v: List[str]) -> List[str]:
    cleaned: List[str] = []
    seen: set[str] = set()
    for raw in v:
        name = " ".join(str(raw).split()).strip(" -:;")
        if not (2 <= len(name) <= 80):
            raise ValueError("each topic must be between 2 and 80 characters")
        key = name.casefold()
        if key not in seen:
            seen.add(key)
            cleaned.append(name)
    if not (1 <= len(cleaned) <= 8):
        raise ValueError("between 1 and 8 topics are required")
    return cleaned


class TopicList(BaseModel):
    """Validated topic names extracted from uploaded course material."""

    topics: List[str]

    @field_validator("topics")
    @classmethod
    def _validate_topics(cls, v: List[str]) -> List[str]:
        return _validate_topic_names(v)


class UploadOverview(BaseModel):
    """One-call course overview: short summary, supporting quotes, and topics."""

    summary: str
    citations: List[Citation]
    topics: List[str]

    @field_validator("summary")
    @classmethod
    def _validate_summary(cls, v: str) -> str:
        text = " ".join(str(v).split()).strip()
        if not (15 <= len(text) <= 600):
            raise ValueError("summary must be between 15 and 600 characters")
        return text

    @field_validator("topics")
    @classmethod
    def _validate_topics(cls, v: List[str]) -> List[str]:
        return _validate_topic_names(v)


# --- JudgeVerdict ---

class JudgeVerdict(BaseModel):
    verdict: str = Field(json_schema_extra={"enum": ["supported", "unsupported"]})
    issues: List[str]

    @field_validator("verdict")
    @classmethod
    def _validate_verdict(cls, v: str) -> str:
        if v not in ("supported", "unsupported"):
            raise ValueError("verdict must be 'supported' or 'unsupported'")
        return v


# --- BatchJudgeItem ---

class BatchJudgeItem(BaseModel):
    index: int
    verdict: str = Field(json_schema_extra={"enum": ["supported", "unsupported"]})
    issues: List[str]

    @field_validator("verdict")
    @classmethod
    def _validate_verdict(cls, v: str) -> str:
        if v not in ("supported", "unsupported"):
            raise ValueError("verdict must be 'supported' or 'unsupported'")
        return v


# --- BatchJudgeVerdict ---

class BatchJudgeVerdict(BaseModel):
    verdicts: List[BatchJudgeItem]


# --- RubricResult ---

class RubricResult(BaseModel):
    criterion_index: int
    points: int
    explanation: str


# --- GradeDraft ---

class GradeDraft(BaseModel):
    rubric_results: List[RubricResult]
    awarded_points: int
    feedback: str
    missing_points: List[str]
    citations: List[Citation]

    @field_validator("awarded_points")
    @classmethod
    def _validate_awarded_points(cls, v: int) -> int:
        if v < 0:
            raise ValueError("awarded_points must be non-negative")
        return v
