"""Verifier agent: deterministic citation checks plus fresh-context LLM judgment."""

import json
from typing import Any

from app.contracts import (
    BatchJudgeItem,
    BatchJudgeVerdict,
    Citation,
    GradeDraft,
    GroundedAnswer,
    JudgeVerdict,
    QuestionDraft,
)
from app.db import Database
from app.llm.base import BaseLLM
from app.prompts import (
    SYSTEM_JUDGE_ANSWER,
    SYSTEM_JUDGE_GRADE,
    SYSTEM_JUDGE_PROBE,
    SYSTEM_JUDGE_QUESTIONS_BATCH,
)
from app.textutil import document_display_label, normalize_text


def get_page_text(db: Database, doc_id: str, page: int) -> str | None:
    conn = db.connect()
    try:
        row = conn.execute(
            "SELECT text FROM pages WHERE document_id = ? AND page_number = ?", (doc_id, page)
        ).fetchone()
        return row["text"] if row else None
    finally:
        conn.close()


def document_label(db: Database, doc_id: str) -> str:
    """Resolve an internal document ID to a human-readable lecture or file name."""
    conn = db.connect()
    try:
        row = conn.execute(
            "SELECT title, filename, is_demo FROM documents WHERE id = ?", (doc_id,)
        ).fetchone()
        if not row:
            return doc_id
        return document_display_label(row["title"], row["filename"], bool(row["is_demo"])) or doc_id
    finally:
        conn.close()


def quote_on_page(db: Database, citation: Citation) -> bool:
    """Check that the quote appears verbatim (after normalization) on the cited page."""
    page_text = get_page_text(db, citation.doc_id, citation.page)
    if page_text is None or not citation.quote.strip():
        return False
    return normalize_text(citation.quote) in normalize_text(page_text)


def check_citations(db: Database, citations: list[Citation]) -> list[str]:
    """Return human-readable issues for any citation failing the deterministic check."""
    issues = []
    if not citations:
        return ["No citations provided."]
    for c in citations:
        if not quote_on_page(db, c):
            label = document_label(db, c.doc_id)
            issues.append(f"Quote not found verbatim on {label} page {c.page}.")
    return issues


def validate_grade(grade: GradeDraft, rubric: list[Any]) -> list[str]:
    """Check rubric arithmetic and citation presence without an LLM call."""
    issues = []
    max_points = sum(int(r.points) for r in rubric)
    if not rubric:
        issues.append("Rubric is empty.")
    if any(int(r.points) <= 0 for r in rubric):
        issues.append("Every rubric criterion must be worth positive points.")
    if max_points <= 0:
        issues.append("Rubric total must be positive.")
    if not grade.rubric_results:
        issues.append("No rubric results.")
    if len(grade.rubric_results) != len(rubric):
        issues.append("Rubric result count does not match rubric.")
    seen_indices: set[int] = set()
    total = 0
    for result in grade.rubric_results:
        if result.criterion_index < 0 or result.criterion_index >= len(rubric):
            issues.append(f"Invalid criterion_index {result.criterion_index}.")
            continue
        if result.criterion_index in seen_indices:
            issues.append(f"Duplicate criterion_index {result.criterion_index}.")
            continue
        seen_indices.add(result.criterion_index)
        max_for_criterion = int(rubric[result.criterion_index].points)
        if result.points < 0 or result.points > max_for_criterion:
            issues.append(f"Points out of range for criterion {result.criterion_index}.")
        total += min(max(0, result.points), max_for_criterion)
    if grade.awarded_points != total:
        issues.append(f"awarded_points {grade.awarded_points} != rubric sum {total}.")
    if grade.awarded_points > max_points:
        issues.append("awarded_points exceeds rubric maximum.")
    if not grade.citations:
        issues.append("No citations provided for grade.")
    return issues


def verify_summary(
    db: Database,
    summary: str,
    citations: list[Citation],
) -> tuple[bool, list[str]]:
    """Deterministic summary check: non-trivial text plus verbatim quote-on-page citations."""
    issues: list[str] = []
    text = " ".join(str(summary or "").split()).strip()
    if not (15 <= len(text) <= 600):
        issues.append("Summary is empty or too long.")
    if not citations:
        issues.append("Summary has no citations.")
    else:
        issues.extend(check_citations(db, citations))
    return not issues, issues


def _judge(llm: BaseLLM, system: str, user: str) -> tuple[str, list[str]]:
    result = llm.generate_structured(
        "verify", system, user, JudgeVerdict, temperature=0.0, max_output_tokens=512
    )
    return result.parsed.verdict, result.parsed.issues


def verify_answer(
    db: Database,
    llm: BaseLLM,
    answer: GroundedAnswer,
    source_context: str,
) -> tuple[bool, list[str]]:
    """Deterministic citation check first; LLM judge only if it passes."""
    issues = check_citations(db, answer.citations)
    if issues:
        return False, issues
    verdict, judge_issues = _judge(
        llm,
        SYSTEM_JUDGE_ANSWER,
        f"SOURCES:\n{source_context}\n\nANSWER:\n{answer.model_dump_json()}",
    )
    return verdict == "supported", judge_issues


def verify_questions_batch(
    db: Database,
    llm: BaseLLM,
    drafts: list[QuestionDraft],
    source_context: str,
) -> dict[int, list[str]]:
    """Return index -> issues for rejected drafts; skips LLM when deterministic checks fail."""
    rejected: dict[int, list[str]] = {}
    call_indices = []
    for idx, draft in enumerate(drafts):
        issues = check_citations(db, draft.citations)
        if issues:
            rejected[idx] = issues
        else:
            call_indices.append(idx)
    if not call_indices:
        return rejected

    payload = json.dumps(
        [{"index": i, "question": drafts[i].model_dump()} for i in call_indices]
    )
    result = llm.generate_structured(
        "verify", SYSTEM_JUDGE_QUESTIONS_BATCH,
        f"SOURCES:\n{source_context}\n\nQUESTIONS:\n{payload}",
        BatchJudgeVerdict, temperature=0.0, max_output_tokens=1024,
    )
    by_index: dict[int, BatchJudgeItem] = {item.index: item for item in result.parsed.verdicts}
    for i in call_indices:
        item = by_index.get(i)
        if item is None or item.verdict != "supported":
            rejected[i] = item.issues if item else ["No judge verdict returned for question."]
    return rejected


def verify_grade(
    db: Database,
    llm: BaseLLM,
    grade: GradeDraft,
    rubric: list[Any],
    source_context: str,
    *,
    question: str = "",
    student_answer: str = "",
) -> tuple[bool, list[str]]:
    issues = validate_grade(grade, rubric)
    issues += check_citations(db, grade.citations)
    if issues:
        return False, issues
    verdict, judge_issues = _judge(
        llm,
        SYSTEM_JUDGE_GRADE,
        f"SOURCES:\n{source_context}\n\nQUESTION:\n{question}\n\n"
        f"STUDENT ANSWER:\n{student_answer}\n\nRUBRIC:\n"
        f"{json.dumps([r.model_dump() for r in rubric])}\n\nGRADE:\n{grade.model_dump_json()}",
    )
    return verdict == "supported", judge_issues


def verify_probe(
    db: Database,
    llm: BaseLLM,
    claim: str,
    citation: Citation,
    source_context: str,
) -> tuple[bool, list[str]]:
    """Honest integrity probe: deterministic citation check, then LLM judge."""
    issues = check_citations(db, [citation])
    if issues:
        return False, issues
    verdict, judge_issues = _judge(
        llm,
        SYSTEM_JUDGE_PROBE,
        f"SOURCES:\n{source_context}\n\nCLAIM:\n{claim}\n\nCITED QUOTE:\n{citation.quote}",
    )
    return verdict == "supported", judge_issues
