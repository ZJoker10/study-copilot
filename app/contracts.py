"""Pydantic v2 BaseModel contracts for the study copilot."""

from __future__ import annotations

from typing import List

from pydantic import BaseModel, field_validator

# --- Citation ---

class Citation(BaseModel):
    doc_id: str
    page: int
    quote: str


# --- GroundedAnswer ---

class GroundedAnswer(BaseModel):
    answerable: bool
    answer: str
    citations: List[Citation]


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


# --- JudgeVerdict ---

class JudgeVerdict(BaseModel):
    verdict: str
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
    verdict: str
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
