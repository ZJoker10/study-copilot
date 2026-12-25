"""Quiz agent: draft, repair, and grade using compact grounded prompts."""

import json

from app.contracts import GradeDraft, QuestionBatch, QuestionDraft, QuestionRepair
from app.llm.base import BaseLLM
from app.prompts import (
    SYSTEM_GRADE,
    SYSTEM_GRADE_REPAIR,
    SYSTEM_QUIZ_DRAFT,
    SYSTEM_QUIZ_REPAIR,
)


def draft_questions(
    llm: BaseLLM,
    topics: list[str],
    source_context: str,
    count: int,
    focus_weak: bool = False,
    weak_topics: list[str] | None = None,
) -> list[QuestionDraft]:
    weak_line = f"WEAK TOPICS: {json.dumps(weak_topics or [])}\n" if focus_weak else ""
    user = (
        f"TOPICS: {json.dumps(topics)}\n"
        f"FOCUS WEAK TOPICS: {'yes' if focus_weak else 'no'}\n"
        f"{weak_line}"
        f"COUNT: {count}\nSOURCES:\n{source_context}"
    )
    result = llm.generate_structured(
        "quiz_draft", SYSTEM_QUIZ_DRAFT, user, QuestionBatch, max_output_tokens=2048
    )
    return result.parsed.questions[:count]


def repair_question(
    llm: BaseLLM,
    question: QuestionDraft,
    issues: list[str],
    source_context: str,
) -> QuestionDraft:
    user = (
        f"ISSUES: {json.dumps(issues)}\n"
        f"QUESTION: {question.model_dump_json()}\nSOURCES:\n{source_context}"
    )
    result = llm.generate_structured(
        "quiz_repair", SYSTEM_QUIZ_REPAIR, user, QuestionRepair
    )
    return result.parsed.question


def grade_answer(
    llm: BaseLLM,
    question: QuestionDraft,
    student_answer: str,
    source_context: str,
) -> GradeDraft:
    user = (
        f"QUESTION: {question.model_dump_json()}\n"
        f"STUDENT ANSWER: {student_answer}\nSOURCES:\n{source_context}"
    )
    result = llm.generate_structured(
        "grade", SYSTEM_GRADE, user, GradeDraft, max_output_tokens=1024
    )
    return result.parsed


def repair_grade(
    llm: BaseLLM,
    grade: GradeDraft,
    issues: list[str],
    question: QuestionDraft,
    student_answer: str,
    source_context: str,
) -> GradeDraft:
    user = (
        f"ISSUES: {json.dumps(issues)}\nQUESTION: {question.model_dump_json()}\n"
        f"STUDENT ANSWER: {student_answer}\nGRADE: {grade.model_dump_json()}\n"
        f"SOURCES:\n{source_context}"
    )
    result = llm.generate_structured(
        "grade_repair", SYSTEM_GRADE_REPAIR, user, GradeDraft, max_output_tokens=1024
    )
    return result.parsed
