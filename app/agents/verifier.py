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


def _extend_unique(target: list[str], items: list[str]) -> None:
    for item in items:
        if item not in target:
            target.append(item)


def doc_in_course(db: Database, doc_id: str, course_id: int) -> bool:
    conn = db.connect()
    try:
        row = conn.execute(
            "SELECT 1 FROM course_documents WHERE course_id = ? AND document_id = ?",
            (course_id, doc_id),
        ).fetchone()
        return row is not None
    finally:
        conn.close()


def get_page_text(
    db: Database, doc_id: str, page: int, course_id: int | None = None
) -> str | None:
    conn = db.connect()
    try:
        if course_id is None:
            row = conn.execute(
                "SELECT text FROM pages WHERE document_id = ? AND page_number = ?",
                (doc_id, page),
            ).fetchone()
        else:
            row = conn.execute(
                "SELECT p.text FROM pages p "
                "JOIN course_documents cd ON cd.document_id = p.document_id "
                "WHERE p.document_id = ? AND p.page_number = ? AND cd.course_id = ?",
                (doc_id, page, course_id),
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


def quote_on_page(db: Database, citation: Citation, course_id: int | None = None) -> bool:
    """Check that the quote appears verbatim (after normalization) on the cited page."""
    page_text = get_page_text(db, citation.doc_id, citation.page, course_id=course_id)
    if page_text is None or not citation.quote.strip():
        return False
    return normalize_text(citation.quote) in normalize_text(page_text)


def check_citations(
    db: Database, citations: list[Citation], course_id: int | None = None
) -> list[str]:
    """Return human-readable issues for any citation failing the deterministic check."""
    issues: list[str] = []
    if not citations:
        return ["No citations provided."]
    for c in citations:
        if course_id is not None and not doc_in_course(db, c.doc_id, course_id):
            issues.append(f"Cited source is not part of this course (page {c.page}).")
            continue
        if not quote_on_page(db, c, course_id=course_id):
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
    *,
    course_id: int | None = None,
) -> tuple[bool, list[str]]:
    """Deterministic summary check: non-trivial text plus verbatim quote-on-page citations."""
    issues: list[str] = []
    text = " ".join(str(summary or "").split()).strip()
    if not (15 <= len(text) <= 600):
        issues.append("Summary is empty or too long.")
    if not citations:
        issues.append("Summary has no citations.")
    else:
        issues.extend(check_citations(db, citations, course_id=course_id))
    return not issues, issues


def _judge(llm: BaseLLM, system: str, user: str) -> tuple[str, list[str]]:
    result = llm.generate_structured(
        "verify", system, user, JudgeVerdict, temperature=0.0, max_output_tokens=512
    )
    return result.parsed.verdict, result.parsed.issues


def check_claims(
    db: Database,
    answer: GroundedAnswer,
    course_id: int | None = None,
) -> dict[str, Any]:
    """Deterministically validate citations and each answer claim's citation mapping.

    Answers without explicit claims are checked as one claim backed by all citations,
    which preserves earlier behavior for callers and fixtures that predate claims.
    """
    issues: list[str] = []
    citation_checks: list[dict[str, Any]] = []
    citation_ok: dict[int, tuple[bool, list[str]]] = {}

    if not answer.citations:
        _extend_unique(issues, ["No citations provided."])
    for index, citation in enumerate(answer.citations):
        c_issues = check_citations(db, [citation], course_id=course_id)
        citation_ok[index] = (not c_issues, c_issues)
        citation_checks.append(
            {
                "index": index,
                "page": citation.page,
                "ok": not c_issues,
                "issues": c_issues,
            }
        )
        if c_issues:
            _extend_unique(issues, c_issues)

    def check_indexes(indexes: list[int]) -> list[str]:
        claim_issues: list[str] = []
        for idx in indexes:
            if idx not in citation_ok:
                _extend_unique(claim_issues, [f"Citation index {idx} is out of range."])
                continue
            ok, c_issues = citation_ok[idx]
            if not ok:
                _extend_unique(claim_issues, c_issues)
        return claim_issues

    claim_checks: list[dict[str, Any]] = []
    if not answer.claims:
        text = " ".join(str(answer.answer or "").split())
        indexes = [i for i in range(len(answer.citations))]
        claim_issues: list[str] = []
        if answer.answerable and len(text) < 3:
            claim_issues.append("Claim is empty or too short.")
        if not indexes:
            claim_issues.append("Claim has no supporting citation.")
        _extend_unique(claim_issues, check_indexes(indexes))
        claim_checks.append(
            {
                "index": 0,
                "citation_indexes": indexes,
                "ok": not claim_issues,
                "issues": claim_issues,
            }
        )
        _extend_unique(issues, claim_issues)
    else:
        for position, claim in enumerate(answer.claims):
            text = " ".join(str(claim.claim or "").split())
            claim_issues = []
            if len(text) < 3:
                claim_issues.append(f"Claim {position + 1} is empty or too short.")
            if len(text) > 600:
                claim_issues.append(f"Claim {position + 1} is too long.")
            indexes = []
            for raw_idx in claim.citation_indexes:
                idx = int(raw_idx)
                if idx not in indexes:
                    indexes.append(idx)
            if not indexes:
                claim_issues.append(f"Claim {position + 1} has no supporting citation.")
            _extend_unique(claim_issues, check_indexes(indexes))
            claim_checks.append(
                {
                    "index": position,
                    "citation_indexes": indexes,
                    "ok": not claim_issues,
                    "issues": claim_issues,
                }
            )
            _extend_unique(issues, claim_issues)

    return {
        "claims": claim_checks,
        "citation_checks": citation_checks,
        "issues": issues,
        "deterministic_ok": not issues,
    }


def verify_answer_detailed(
    db: Database,
    llm: BaseLLM,
    answer: GroundedAnswer,
    source_context: str,
    *,
    course_id: int | None = None,
) -> tuple[bool, list[str], dict[str, Any]]:
    """Deterministic claim/citation checks first; LLM judge only if they pass."""
    report = check_claims(db, answer, course_id=course_id)
    report["judge_called"] = False
    report["verdict"] = "rejected"
    if not report["deterministic_ok"]:
        return False, list(report["issues"]), report
    verdict, judge_issues = _judge(
        llm,
        SYSTEM_JUDGE_ANSWER,
        f"SOURCES:\n{source_context}\n\nANSWER:\n{answer.model_dump_json()}",
    )
    report["judge_called"] = True
    report["verdict"] = verdict
    if verdict == "supported":
        return True, [], report
    issues = list(judge_issues or ["Judge marked the answer unsupported."])
    report["judge_issues"] = issues
    return False, issues, report


def verify_answer(
    db: Database,
    llm: BaseLLM,
    answer: GroundedAnswer,
    source_context: str,
    *,
    course_id: int | None = None,
) -> tuple[bool, list[str]]:
    """Deterministic claim/citation check first; LLM judge only if it passes."""
    ok, issues, _ = verify_answer_detailed(
        db, llm, answer, source_context, course_id=course_id
    )
    return ok, issues


def verify_questions_batch(
    db: Database,
    llm: BaseLLM,
    drafts: list[QuestionDraft],
    source_context: str,
    *,
    course_id: int | None = None,
) -> dict[int, list[str]]:
    """Return index -> issues for rejected drafts; skips LLM when deterministic checks fail."""
    rejected: dict[int, list[str]] = {}
    call_indices = []
    for idx, draft in enumerate(drafts):
        issues = check_citations(db, draft.citations, course_id=course_id)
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


def grade_traceability(grade: GradeDraft, rubric: list[Any]) -> dict[str, Any]:
    """Build a per-criterion rubric audit trail plus arithmetic summary."""
    max_points = sum(int(r.points) for r in rubric) if rubric else 0
    seen_indices: set[int] = set()
    total = 0
    criteria: list[dict[str, Any]] = []
    for result in grade.rubric_results:
        idx = result.criterion_index
        valid_index = 0 <= idx < len(rubric)
        duplicate = idx in seen_indices
        criterion_name = str(rubric[idx].criterion) if valid_index else None
        criterion_max = int(rubric[idx].points) if valid_index else None
        in_range = bool(
            valid_index
            and not duplicate
            and criterion_max is not None
            and 0 <= result.points <= criterion_max
        )
        if valid_index:
            seen_indices.add(idx)
            if not duplicate and criterion_max is not None:
                total += min(max(0, result.points), criterion_max)
        criteria.append(
            {
                "criterion_index": idx,
                "criterion": criterion_name,
                "points": result.points,
                "max_points": criterion_max,
                "explanation": result.explanation,
                "in_range": in_range,
                "duplicate": duplicate,
            }
        )
    return {
        "criteria": criteria,
        "awarded_points": grade.awarded_points,
        "rubric_sum": total,
        "rubric_max": max_points,
        "arithmetic_matches": (
            total == grade.awarded_points
            and grade.awarded_points <= max_points
            and bool(rubric)
            and all(int(r.points) > 0 for r in rubric)
        ),
    }


def verify_grade_detailed(
    db: Database,
    llm: BaseLLM,
    grade: GradeDraft,
    rubric: list[Any],
    source_context: str,
    *,
    question: str = "",
    student_answer: str = "",
    course_id: int | None = None,
) -> tuple[bool, list[str], dict[str, Any]]:
    """Deterministic rubric/citation checks first; LLM judge only if they pass."""
    det_issues: list[str] = []
    _extend_unique(det_issues, validate_grade(grade, rubric))
    _extend_unique(det_issues, check_citations(db, grade.citations, course_id=course_id))
    trace = grade_traceability(grade, rubric)
    report: dict[str, Any] = {
        "judge_called": False,
        "verdict": "rejected",
        "deterministic_ok": not det_issues,
        "issues": det_issues,
        "judge_issues": [],
        "rubric_checks": trace["criteria"],
        "arithmetic": {k: v for k, v in trace.items() if k != "criteria"},
    }
    if det_issues:
        return False, det_issues, report
    verdict, judge_issues = _judge(
        llm,
        SYSTEM_JUDGE_GRADE,
        f"SOURCES:\n{source_context}\n\nQUESTION:\n{question}\n\n"
        f"STUDENT ANSWER:\n{student_answer}\n\nRUBRIC:\n"
        f"{json.dumps([r.model_dump() for r in rubric])}\n\nGRADE:\n{grade.model_dump_json()}",
    )
    report["judge_called"] = True
    report["verdict"] = verdict
    if verdict == "supported":
        return True, [], report
    issues = list(judge_issues or ["Judge marked the grade unsupported."])
    report["judge_issues"] = issues
    report["issues"] = issues
    return False, issues, report


def verify_grade(
    db: Database,
    llm: BaseLLM,
    grade: GradeDraft,
    rubric: list[Any],
    source_context: str,
    *,
    question: str = "",
    student_answer: str = "",
    course_id: int | None = None,
) -> tuple[bool, list[str]]:
    ok, issues, _ = verify_grade_detailed(
        db,
        llm,
        grade,
        rubric,
        source_context,
        question=question,
        student_answer=student_answer,
        course_id=course_id,
    )
    return ok, issues


def verify_probe(
    db: Database,
    llm: BaseLLM,
    claim: str,
    citation: Citation,
    source_context: str,
    *,
    course_id: int | None = None,
) -> tuple[bool, list[str]]:
    """Honest integrity probe: deterministic citation check, then LLM judge."""
    issues = check_citations(db, [citation], course_id=course_id)
    if issues:
        return False, issues
    verdict, judge_issues = _judge(
        llm,
        SYSTEM_JUDGE_PROBE,
        f"SOURCES:\n{source_context}\n\nCLAIM:\n{claim}\n\nCITED QUOTE:\n{citation.quote}",
    )
    return verdict == "supported", judge_issues
