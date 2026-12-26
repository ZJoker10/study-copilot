"""Application services: workspace, demo seed, rate limits, and agent workflows."""

import hashlib
import json
import logging
import re
import secrets
import time
from collections import OrderedDict, defaultdict, deque
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Callable

from app.agents import planner, retrieval, verifier
from app.agents import quiz as quiz_agent
from app.config import Settings
from app.contracts import Citation, GroundedAnswer, QuestionDraft, RubricCriterion, UploadOverview
from app.db import Database
from app.export import build_study_guide_pdf
from app.llm.base import (
    BaseLLM,
    LLMError,
    LLMInvalidOutput,
    LLMRateLimited,
    LLMTimeout,
    LLMUnavailable,
)
from app.llm.groq import create_provider
from app.pdfutil import (
    PDFEncrypted,
    PDFNotPDF,
    PDFScanned,
    PDFTooLarge,
    PDFTooManyPages,
    PDFUnreadable,
    extract_pdf,
)
from app.prompts import SYSTEM_OVERVIEW
from app.textutil import chunk_page_text, document_display_label, wrap_source

logger = logging.getLogger(__name__)

QUOTA_MESSAGE = (
    "The LLM provider's free quota or rate limit has been reached. "
    "Cached demo answers remain available; please try again later or switch providers."
)

_TOPIC_EXAMPLE_TEMPLATES = (
    "Explain {topic} in your own words.",
    "What are the key ideas in {topic}?",
    "What are the most important details in {topic}?",
)

# Stable structured event kinds for the trace timeline. Unknown actions fall back
# to the action string so older/custom events still have a machine-readable kind.
_ACTION_KINDS = {
    "run_started": "run_started",
    "run_finished": "run_finished",
    "fts5_search": "retrieval",
    "draft_answer": "draft",
    "verify_answer": "verify",
    "repair_answer": "repair",
    "draft_questions": "draft",
    "verify_questions": "verify",
    "repair_question": "repair",
    "grade_answer": "grade",
    "verify_grade": "verify",
    "repair_grade": "repair",
    "replan": "replan",
    "reuse_grade": "grade",
    "model_used": "model",
    "check_citation": "verify",
    "integrity_probe": "verify",
    "withhold_answer": "withheld",
}


def example_questions_from_topics(topics: list[str]) -> list[str]:
    """Build deterministic example questions from course topics without an LLM call."""
    names = [name.strip() for name in topics if name and name.strip()]
    if not names:
        return []
    return [
        template.format(topic=names[index % len(names)])
        for index, template in enumerate(_TOPIC_EXAMPLE_TEMPLATES)
    ]


class AppError(Exception):
    def __init__(self, status_code: int, code: str, message: str, retry_after: int | None = None):
        self.status_code = status_code
        self.code = code
        self.message = message
        self.retry_after = retry_after
        super().__init__(message)


def _friendly_llm_error(exc: LLMError) -> AppError:
    if isinstance(exc, LLMRateLimited):
        return AppError(429, "QUOTA_EXCEEDED", QUOTA_MESSAGE, retry_after=int(exc.retry_after or 5))
    if isinstance(exc, LLMTimeout):
        return AppError(504, "LLM_TIMEOUT", "The LLM provider timed out. Please retry.")
    if isinstance(exc, LLMInvalidOutput):
        return AppError(502, "LLM_INVALID_OUTPUT", "The LLM returned invalid structured output.")
    return AppError(
        503,
        "LLM_UNAVAILABLE",
        "The LLM provider is unavailable or rejected the request. "
        "Check the provider status and API key (GROQ_API_KEY, or GEMINI_API_KEY "
        "with LLM_PROVIDER=gemini), then retry.",
    )


_TOPIC_PREFIX_RE = re.compile(
    r"^(?:(?:chapter|lecture|unit|module|section|lesson)\s+\d+\s*[:.\-–—]?|"
    r"\d+[.):]\s*)",
    re.IGNORECASE,
)
_EXPLICIT_HEADING_RE = re.compile(
    r"^(?:chapter|lecture|unit|module|section|lesson)\s+\d+\b|^\d+[.):]\s+\S",
    re.IGNORECASE,
)
_TOPIC_REJECT_RE = re.compile(
    r"\b(?:prof(?:essor)?\.?|dr\.?|department|university|universit[a-z]*|email|"
    r"http|www\.|slides?|page\s+\d+)\b|@",
    re.IGNORECASE,
)
_MINOR_WORDS = {
    "a", "an", "the", "and", "or", "of", "in", "on", "for", "to", "with", "from", "by",
}


def _clean_topic_name(raw: str) -> str | None:
    text = " ".join(raw.split()).strip()
    if not (4 <= len(text) <= 90):
        return None
    if text[-1] in ".?!,;":
        return None
    if _TOPIC_REJECT_RE.search(text):
        return None
    text = _TOPIC_PREFIX_RE.sub("", text, count=1).strip(" -:–—")
    if not (3 <= len(text) <= 80) or len(text.split()) > 10:
        return None
    if text.isupper():
        text = text.title()
    return text


def _looks_like_heading(text: str) -> bool:
    if not text or not text[0].isupper():
        return False
    words = [
        w for w in re.findall(r"[A-Za-z][A-Za-z'-]*", text)
        if w.casefold() not in _MINOR_WORDS
    ]
    if not words:
        return False
    capitalized = sum(1 for w in words if w[0].isupper())
    return capitalized / len(words) >= 0.6


def _explicit_section_headings(pages: list[str]) -> list[str]:
    """Return cleaned section headings only (Chapter/Lecture/Unit/Module/Section/Lesson or numbered)."""
    explicit: list[str] = []
    seen: set[str] = set()
    for page in pages:
        for line in page.splitlines()[:160]:
            raw = " ".join(line.split()).strip()
            if not raw or not _EXPLICIT_HEADING_RE.match(raw):
                continue
            candidate = _clean_topic_name(raw)
            if candidate and _looks_like_heading(candidate):
                key = candidate.casefold()
                if key not in seen:
                    seen.add(key)
                    explicit.append(candidate)
                    if len(explicit) == 8:
                        return explicit
    return explicit


def extract_topics_from_pages(pages: list[str]) -> list[str]:
    """Derive topic names from explicit headings, or title-like lines on page 1."""
    explicit = _explicit_section_headings(pages)
    if explicit:
        return explicit[:8]
    seen: set[str] = set()

    def add(target: list[str], name: str) -> None:
        key = name.casefold()
        if key not in seen:
            seen.add(key)
            target.append(name)

    titled: list[tuple[float, str]] = []
    for page_index, page in enumerate(pages[:2]):
        for line_index, line in enumerate(page.splitlines()[:30]):
            raw = " ".join(line.split()).strip()
            if not raw or len(raw) > 90:
                continue
            candidate = _clean_topic_name(raw)
            if not candidate or not _looks_like_heading(candidate):
                continue
            score = (-line_index * 0.05) + (2.0 if len(candidate.split()) >= 2 else 0.0)
            if page_index > 0:
                score -= 1.0
            titled.append((score, candidate))
    titled.sort(key=lambda item: item[0], reverse=True)
    topics: list[str] = []
    for _, candidate in titled:
        add(topics, candidate)
        if len(topics) == 3:
            break
    return topics


def topic_from_filename(filename: str) -> str:
    stem = Path(filename).stem
    stem = re.sub(r"^\d+[\s._-]+", "", stem)
    stem = re.sub(r"[_\-.]+", " ", stem)
    stem = " ".join(stem.split()).strip(" -:;")
    return (stem or "Course material")[:80]


class Service:
    def __init__(self, settings: Settings, llm: BaseLLM | None = None):
        self.settings = settings
        self.db = Database(path=settings.db_path)
        self.llm = llm or create_provider(settings)
        self._runs: dict[str, deque[float]] = defaultdict(deque)
        self._uploads: dict[str, deque[float]] = defaultdict(deque)
        self._demo_cache: OrderedDict[tuple, dict[str, Any]] = OrderedDict()
        self._executor: ThreadPoolExecutor | None = None
        self._ensure_demo_documents()

    # ---- Rate limits ---------------------------------------------------------

    def check_rate(self, scope: str, key: str, limit: int, window_s: float, bucket: dict) -> None:
        now = time.monotonic()
        q = bucket[f"{scope}:{key}"]
        while q and now - q[0] > window_s:
            q.popleft()
        if len(q) >= limit:
            retry = max(1, int(window_s - (now - q[0])) + 1)
            raise AppError(429, "RATE_LIMITED", f"Too many requests. Retry in {retry}s.", retry_after=retry)
        q.append(now)

    def check_run_rate(self, workspace_id: int, ip: str) -> None:
        self.check_rate("ws", str(workspace_id), self.settings.RATE_RUNS_PER_MIN_WORKSPACE, 60, self._runs)
        self.check_rate("ip", ip, self.settings.RATE_RUNS_PER_MIN_IP, 60, self._runs)

    def check_upload_rate(self, ip: str) -> None:
        self.check_rate("upload", ip, self.settings.RATE_UPLOADS_PER_10MIN_IP, 600, self._uploads)

    # ---- Workspace & seed ----------------------------------------------------

    def get_or_create_workspace(self, token: str | None) -> tuple[int, str, bool]:
        conn = self.db.connect()
        try:
            if token:
                row = conn.execute("SELECT id, token FROM workspaces WHERE token = ?", (token,)).fetchone()
                if row:
                    conn.execute("UPDATE workspaces SET last_seen_at = ? WHERE id = ?", (self.db.utcnow(), row["id"]))
                    conn.commit()
                    return row["id"], row["token"], False
            new_token = secrets.token_hex(16)
            cur = conn.execute(
                "INSERT INTO workspaces (token, created_at, last_seen_at) VALUES (?, ?, ?)",
                (new_token, self.db.utcnow(), self.db.utcnow()),
            )
            conn.commit()
            return cur.lastrowid, new_token, True
        finally:
            conn.close()

    def lookup_workspace(self, token: str | None) -> int | None:
        """Return the workspace id for an existing cookie token without creating one."""
        if not token:
            return None
        conn = self.db.connect()
        try:
            row = conn.execute("SELECT id FROM workspaces WHERE token = ?", (token,)).fetchone()
            return int(row["id"]) if row else None
        finally:
            conn.close()

    def _ensure_demo_documents(self) -> None:
        """Load shared read-only demo documents once at startup."""
        bundle_path = self.settings.SEED_DIR / "demo_course.json"
        if not bundle_path.exists():
            return
        bundle = json.loads(bundle_path.read_text(encoding="utf-8"))
        conn = self.db.connect()
        try:
            for doc in bundle["documents"]:
                exists = conn.execute("SELECT 1 FROM documents WHERE id = ?", (doc["id"],)).fetchone()
                if exists:
                    continue
                conn.execute(
                    "INSERT INTO documents (id, title, filename, storage_path, sha256, page_count, "
                    "size_bytes, is_demo, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?)",
                    (
                        doc["id"], doc["title"], doc["filename"],
                        str(self.settings.SEED_DIR / doc["pdf_path"]),
                        doc["sha256"], doc["page_count"], doc["size_bytes"], self.db.utcnow(),
                    ),
                )
                for page in doc["pages"]:
                    conn.execute(
                        "INSERT INTO pages (document_id, page_number, text) VALUES (?, ?, ?)",
                        (doc["id"], page["page_number"], page["text"]),
                    )
                for chunk in doc["chunks"]:
                    conn.execute(
                        "INSERT INTO chunks (chunk_key, document_id, page_number, chunk_index, text) "
                        "VALUES (?, ?, ?, ?, ?)",
                        (
                            chunk["chunk_key"], doc["id"], chunk["page_number"],
                            chunk["chunk_index"], chunk["text"],
                        ),
                    )
            conn.commit()
        finally:
            conn.close()

    def demo_bundle(self) -> dict[str, Any] | None:
        path = self.settings.SEED_DIR / "demo_course.json"
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None

    def clone_demo_course(self, workspace_id: int) -> int:
        bundle = self.demo_bundle()
        if bundle is None:
            raise AppError(500, "SEED_MISSING", "Demo course seed bundle is missing.")
        exam = (date.today() + timedelta(days=self.settings.DEMO_DAYS_UNTIL_EXAM)).isoformat()
        conn = self.db.connect()
        try:
            existing = conn.execute(
                "SELECT id FROM courses WHERE workspace_id = ? AND is_demo = 1 ORDER BY id LIMIT 1",
                (workspace_id,),
            ).fetchone()
            if existing:
                self._ensure_demo_summary(int(existing["id"]), bundle)
                return existing["id"]
            conn.execute("BEGIN IMMEDIATE")
            cur = conn.execute(
                "INSERT INTO courses (workspace_id, title, exam_date, is_demo, created_at) "
                "VALUES (?, ?, ?, 1, ?)",
                (workspace_id, bundle["course"]["title"], exam, self.db.utcnow()),
            )
            course_id = cur.lastrowid
            for topic in bundle["topics"]:
                conn.execute(
                    "INSERT INTO topics (course_id, name, position, pages_hint) VALUES (?, ?, ?, ?)",
                    (course_id, topic["name"], topic["position"], topic["pages_hint"]),
                )
            for doc in bundle["documents"]:
                conn.execute(
                    "INSERT OR IGNORE INTO course_documents (course_id, document_id) VALUES (?, ?)",
                    (course_id, doc["id"]),
                )
            conn.commit()
        finally:
            conn.close()
        planner.replan(self.db, course_id, "initial", exam)
        self._ensure_demo_summary(course_id, bundle)
        return course_id

    def activate_demo(self, workspace_id: int) -> int:
        """Create or reactivate the demo course for a workspace on explicit request."""
        course_id = self.clone_demo_course(workspace_id)
        self._set_active_course(workspace_id, course_id)
        return course_id

    def reset_workspace(self, workspace_id: int) -> None:
        """Delete all courses, uploads, plans, quizzes, runs and caches for a workspace."""
        conn = self.db.connect()
        try:
            doc_rows = conn.execute(
                "SELECT id, storage_path FROM documents WHERE workspace_id = ? AND is_demo = 0",
                (workspace_id,),
            ).fetchall()
            course_ids = [
                int(r["id"]) for r in conn.execute(
                    "SELECT id FROM courses WHERE workspace_id = ?", (workspace_id,)
                ).fetchall()
            ]
            conn.execute("BEGIN IMMEDIATE")
            conn.execute(
                "DELETE FROM trace_events WHERE run_id IN "
                "(SELECT id FROM runs WHERE workspace_id = ?)",
                (workspace_id,),
            )
            conn.execute("DELETE FROM runs WHERE workspace_id = ?", (workspace_id,))
            if course_ids:
                placeholders = ",".join("?" for _ in course_ids)
                conn.execute(
                    f"DELETE FROM answers WHERE quiz_id IN (SELECT id FROM quizzes "
                    f"WHERE course_id IN ({placeholders}))",
                    course_ids,
                )
                conn.execute(
                    f"DELETE FROM questions WHERE quiz_id IN (SELECT id FROM quizzes "
                    f"WHERE course_id IN ({placeholders}))",
                    course_ids,
                )
                conn.execute(
                    f"DELETE FROM plan_changes WHERE course_id IN ({placeholders})",
                    course_ids,
                )
                conn.execute(
                    f"DELETE FROM plan_versions WHERE course_id IN ({placeholders})",
                    course_ids,
                )
                conn.execute(
                    f"DELETE FROM mastery WHERE course_id IN ({placeholders})",
                    course_ids,
                )
                conn.execute(
                    f"DELETE FROM course_summaries WHERE course_id IN ({placeholders})",
                    course_ids,
                )
                conn.execute(
                    f"DELETE FROM quizzes WHERE course_id IN ({placeholders})",
                    course_ids,
                )
                conn.execute(
                    f"DELETE FROM course_documents WHERE course_id IN ({placeholders})",
                    course_ids,
                )
                conn.execute(
                    f"DELETE FROM topics WHERE course_id IN ({placeholders})",
                    course_ids,
                )
            conn.execute("DELETE FROM courses WHERE workspace_id = ?", (workspace_id,))
            for row in doc_rows:
                conn.execute("DELETE FROM documents WHERE id = ? AND is_demo = 0", (row["id"],))
            conn.execute(
                "UPDATE workspaces SET active_course_id = NULL WHERE id = ?", (workspace_id,)
            )
            conn.commit()
        finally:
            conn.close()
        for row in doc_rows:
            try:
                Path(row["storage_path"]).unlink(missing_ok=True)
            except OSError:
                pass
        self._demo_cache.clear()

    def _set_active_course(self, workspace_id: int, course_id: int) -> None:
        conn = self.db.connect()
        try:
            conn.execute(
                "UPDATE workspaces SET active_course_id = ? WHERE id = ?",
                (course_id, workspace_id),
            )
            conn.commit()
        finally:
            conn.close()

    def create_course(self, workspace_id: int, title: str, exam_date: str | None) -> int:
        if exam_date is not None:
            exam_date = str(exam_date).strip() or None
        if exam_date:
            try:
                parsed_exam = date.fromisoformat(exam_date[:10])
            except ValueError as exc:
                raise AppError(
                    400, "BAD_EXAM_DATE", "Exam date must use the YYYY-MM-DD format."
                ) from exc
            exam_date = parsed_exam.isoformat()
        conn = self.db.connect()
        try:
            conn.execute("BEGIN IMMEDIATE")
            cur = conn.execute(
                "INSERT INTO courses (workspace_id, title, exam_date, is_demo, created_at) "
                "VALUES (?, ?, ?, 0, ?)",
                (workspace_id, title[:120], exam_date, self.db.utcnow()),
            )
            course_id = cur.lastrowid
            conn.execute(
                "UPDATE workspaces SET active_course_id = ? WHERE id = ?",
                (course_id, workspace_id),
            )
            conn.commit()
        finally:
            conn.close()
        return course_id

    def list_courses(self, workspace_id: int) -> list[dict[str, Any]]:
        conn = self.db.connect()
        try:
            rows = conn.execute(
                "SELECT c.id, c.title, c.exam_date, c.is_demo, c.created_at, "
                "(SELECT COUNT(*) FROM course_documents cd WHERE cd.course_id = c.id) AS document_count "
                "FROM courses c WHERE c.workspace_id = ? ORDER BY c.is_demo ASC, c.id DESC",
                (workspace_id,),
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def set_active_course(self, workspace_id: int, course_id: int) -> dict[str, Any]:
        conn = self.db.connect()
        try:
            row = conn.execute(
                "SELECT id, title FROM courses WHERE id = ? AND workspace_id = ?",
                (course_id, workspace_id),
            ).fetchone()
            if not row:
                raise AppError(404, "COURSE_NOT_FOUND", "Course not found.")
            conn.execute(
                "UPDATE workspaces SET active_course_id = ? WHERE id = ?",
                (course_id, workspace_id),
            )
            conn.commit()
            return {"course_id": row["id"], "title": row["title"]}
        finally:
            conn.close()

    def default_course(self, workspace_id: int) -> int | None:
        """Return the active course, or None when the workspace is still empty.

        Never auto-loads or clones the demo course: that only happens when the user
        explicitly chooses the demo (Try the demo course / Test the fact-checker).
        """
        conn = self.db.connect()
        try:
            row = conn.execute(
                "SELECT active_course_id FROM workspaces WHERE id = ?",
                (workspace_id,),
            ).fetchone()
            if row and row["active_course_id"]:
                course = conn.execute(
                    "SELECT id FROM courses WHERE id = ? AND workspace_id = ?",
                    (row["active_course_id"], workspace_id),
                ).fetchone()
                if course:
                    return int(course["id"])
            first = conn.execute(
                "SELECT id FROM courses WHERE workspace_id = ? ORDER BY is_demo ASC, id DESC LIMIT 1",
                (workspace_id,),
            ).fetchone()
            if first:
                course_id = int(first["id"])
                conn.execute(
                    "UPDATE workspaces SET active_course_id = ? WHERE id = ?",
                    (course_id, workspace_id),
                )
                conn.commit()
                return course_id
            return None
        finally:
            conn.close()

    def _require_course(self, workspace_id: int) -> int:
        course_id = self.default_course(workspace_id)
        if course_id is None:
            raise AppError(400, "NEEDS_UPLOAD", "Upload a PDF to this course before studying.")
        return course_id

    def _course_has_documents(self, course_id: int) -> bool:
        conn = self.db.connect()
        try:
            row = conn.execute(
                "SELECT 1 FROM course_documents WHERE course_id = ? LIMIT 1", (course_id,)
            ).fetchone()
            return row is not None
        finally:
            conn.close()

    def _document_labels(self, course_id: int | None) -> dict[str, str]:
        """Map internal document IDs to the lecture name or uploaded filename."""
        if course_id is None:
            return {}
        conn = self.db.connect()
        try:
            rows = conn.execute(
                "SELECT d.id, d.title, d.filename, d.is_demo FROM documents d "
                "JOIN course_documents cd ON cd.document_id = d.id WHERE cd.course_id = ?",
                (course_id,),
            ).fetchall()
            return {
                row["id"]: document_display_label(row["title"], row["filename"], bool(row["is_demo"]))
                for row in rows
            }
        finally:
            conn.close()

    def _require_documents(self, course_id: int) -> None:
        if not self._course_has_documents(course_id):
            raise AppError(400, "NEEDS_UPLOAD", "Upload a PDF to this course before studying.")

    def _state_limits(self) -> dict[str, int]:
        return {
            "max_upload_bytes": self.settings.MAX_UPLOAD_BYTES,
            "max_pdf_pages": self.settings.MAX_PDF_PAGES,
            "max_docs_per_course": self.settings.MAX_DOCS_PER_COURSE,
        }

    def state(self, workspace_id: int) -> dict[str, Any]:
        course_id = self.default_course(workspace_id)
        if course_id is None:
            return {
                "empty": True,
                "course": None,
                "documents": [],
                "topics": [],
                "examples": [],
                "summary": None,
                "mastery": [],
                "plan": None,
                "questions": [],
                "quiz_id": None,
                "quiz_requested_count": None,
                "courses": self.list_courses(workspace_id),
                "active_course_id": None,
                "needs_upload": True,
                "probe": None,
                "limits": self._state_limits(),
            }
        conn = self.db.connect()
        try:
            course = dict(conn.execute("SELECT * FROM courses WHERE id = ?", (course_id,)).fetchone())
            docs = [
                dict(r) for r in conn.execute(
                    "SELECT d.id, d.title, d.filename, d.page_count, d.is_demo, d.created_at "
                    "FROM documents d JOIN course_documents cd ON cd.document_id = d.id "
                    "WHERE cd.course_id = ?", (course_id,)
                ).fetchall()
            ]

            def _doc_sort(d: dict[str, Any]) -> tuple[int, int, str]:
                m = re.search(r"Lecture\s+(\d+)", d["title"], re.IGNORECASE)
                if m:
                    return (0, int(m.group(1)), d["title"])
                m = re.search(r"(\d+)", d["filename"])
                return (1, int(m.group(1)) if m else 0, d["created_at"])

            docs.sort(key=_doc_sort)
            topics = [dict(r) for r in conn.execute(
                "SELECT id, name, position, pages_hint FROM topics WHERE course_id = ? ORDER BY position",
                (course_id,),
            ).fetchall()]
            plan = conn.execute(
                "SELECT pv.version, pv.exam_date, pv.schedule_json, pv.summary, pv.trigger, "
                "pc.reason_text, pc.changes_json, pv.created_at "
                "FROM plan_versions pv LEFT JOIN plan_changes pc ON pc.to_version = pv.version "
                "AND pc.course_id = pv.course_id WHERE pv.course_id = ? ORDER BY pv.id DESC LIMIT 1",
                (course_id,),
            ).fetchone()
            plan_data = None
            if plan:
                plan_data = dict(plan)
                plan_data["version"] = int(plan_data["version"])
                plan_data["schedule"] = json.loads(plan_data.pop("schedule_json") or "[]")
                plan_data["changes"] = json.loads(plan_data.pop("changes_json") or "[]")
                plan_data["daily_minutes"] = sum(
                    int(item.get("minutes", 0))
                    for item in (
                        plan_data["schedule"][0].get("items", [])
                        if plan_data["schedule"] else []
                    )
                )
            mastery_rows = conn.execute(
                "SELECT m.topic, t.name, m.attempts, m.points_earned, m.points_possible "
                "FROM mastery m JOIN topics t ON t.id = m.topic "
                "WHERE m.course_id = ? ORDER BY t.position",
                (course_id,),
            ).fetchall()
            latest_quiz = conn.execute(
                "SELECT id, requested_count FROM quizzes WHERE course_id = ? "
                "ORDER BY id DESC LIMIT 1", (course_id,)
            ).fetchone()
            questions = []
            if latest_quiz:
                questions = [dict(r) for r in conn.execute(
                    "SELECT q.id, q.position, q.topic, q.prompt, q.expected_answer, q.rubric_json, "
                    "q.citations_json FROM questions q WHERE q.quiz_id = ? ORDER BY q.position",
                    (latest_quiz["id"],),
                ).fetchall()]
            for q in questions:
                q["rubric"] = json.loads(q.pop("rubric_json") or "[]")
                q["citations"] = json.loads(q.pop("citations_json") or "[]")
            if course["is_demo"]:
                bundle = self.demo_bundle() or {}
                demo_pages = [
                    str(page.get("text", ""))
                    for doc in bundle.get("documents", [])
                    for page in doc.get("pages", [])
                ]
                examples = example_questions_from_topics(
                    _explicit_section_headings(demo_pages)
                )
            elif docs:
                # Suggested questions come only from real section headings in the
                # uploaded pages, never from the PDF filename or invented topics.
                page_rows = conn.execute(
                    "SELECT p.text FROM pages p "
                    "JOIN course_documents cd ON cd.document_id = p.document_id "
                    "JOIN documents d ON d.id = p.document_id "
                    "WHERE cd.course_id = ? ORDER BY d.created_at, d.id, p.page_number",
                    (course_id,),
                ).fetchall()
                headings = _explicit_section_headings([r["text"] for r in page_rows])
                examples = example_questions_from_topics(headings)
            else:
                examples = []
            return {
                "empty": False,
                "course": course,
                "documents": docs,
                "topics": topics,
                "examples": examples,
                "summary": self._get_course_summary(course_id),
                "mastery": [dict(r) for r in mastery_rows],
                "plan": plan_data,
                "questions": questions,
                "quiz_id": latest_quiz["id"] if latest_quiz else None,
                "quiz_requested_count": (
                    latest_quiz["requested_count"] if latest_quiz else None
                ),
                "courses": self.list_courses(workspace_id),
                "active_course_id": course_id,
                "needs_upload": not docs,
                "probe": self.demo_bundle()["probe"] if course["is_demo"] and self.demo_bundle() else None,
                "limits": self._state_limits(),
            }
        finally:
            conn.close()

    # ---- Runs & traces -------------------------------------------------------

    def _new_run(self, workspace_id: int, course_id: int | None, kind: str) -> str:
        run_id = secrets.token_hex(8)
        conn = self.db.connect()
        try:
            conn.execute(
                "INSERT INTO runs (id, workspace_id, course_id, kind, status, created_at, started_at) "
                "VALUES (?, ?, ?, ?, 'running', ?, ?)",
                (run_id, workspace_id, course_id, kind, self.db.utcnow(), self.db.utcnow()),
            )
            conn.commit()
        finally:
            conn.close()
        return run_id

    def _trace(
        self, run_id: str, seq: int, agent: str, from_agent: str | None,
        action: str, status: str, latency_ms: float | None,
        summary: str, details: dict[str, Any] | None = None,
        *, kind: str | None = None, attempt: int = 1, event_version: int = 1,
    ) -> int:
        conn = self.db.connect()
        try:
            cur = conn.execute(
                "INSERT INTO trace_events (run_id, seq, agent, from_agent, action, kind, attempt, "
                "event_version, status, latency_ms, summary, details_json, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (run_id, seq, agent, from_agent, action,
                 kind or _ACTION_KINDS.get(action, action), int(attempt), int(event_version),
                 status, latency_ms, summary,
                 json.dumps(details) if details is not None else None, self.db.utcnow()),
            )
            conn.commit()
            return int(cur.lastrowid)
        finally:
            conn.close()

    def _update_trace(
        self, event_id: int, status: str, latency_ms: float | None,
        summary: str, details: dict[str, Any] | None = None,
    ) -> None:
        conn = self.db.connect()
        try:
            conn.execute(
                "UPDATE trace_events SET status = ?, latency_ms = ?, summary = ?, "
                "details_json = ? WHERE id = ?",
                (status, latency_ms, summary,
                 json.dumps(details) if details is not None else None, event_id),
            )
            conn.commit()
        finally:
            conn.close()

    def _finish_run(
        self, run_id: str, status: str, result: dict[str, Any] | None = None,
        error_code: str | None = None, error_message: str | None = None,
    ) -> None:
        conn = self.db.connect()
        try:
            conn.execute(
                "UPDATE runs SET status = ?, result_json = ?, error_code = ?, error_message = ?, "
                "finished_at = ? WHERE id = ?",
                (status, json.dumps(result) if result is not None else None,
                 error_code, error_message, self.db.utcnow(), run_id),
            )
            conn.commit()
        finally:
            conn.close()

    def get_run(self, workspace_id: int, run_id: str) -> dict[str, Any]:
        conn = self.db.connect()
        try:
            row = conn.execute(
                "SELECT * FROM runs WHERE id = ? AND workspace_id = ?", (run_id, workspace_id)
            ).fetchone()
            if not row:
                raise AppError(404, "NOT_FOUND", "Run not found.")
            events = [dict(r) for r in conn.execute(
                "SELECT * FROM trace_events WHERE run_id = ? ORDER BY seq", (run_id,)
            ).fetchall()]
            for e in events:
                e["details"] = json.loads(e.pop("details_json") or "null")
            result = dict(row)
            result["result"] = json.loads(result.pop("result_json") or "null")
            result["events"] = events
            return result
        finally:
            conn.close()

    def latest_run(self, workspace_id: int) -> dict[str, Any] | None:
        conn = self.db.connect()
        try:
            row = conn.execute(
                "SELECT id FROM runs WHERE workspace_id = ? ORDER BY rowid DESC LIMIT 1",
                (workspace_id,),
            ).fetchone()
        finally:
            conn.close()
        return self.get_run(workspace_id, row["id"]) if row else None

    def page_text(self, workspace_id: int, doc_id: str, page: int) -> dict[str, Any]:
        conn = self.db.connect()
        try:
            row = conn.execute(
                "SELECT d.title, d.filename, d.is_demo, d.page_count, p.text "
                "FROM documents d JOIN pages p ON p.document_id = d.id "
                "WHERE d.id = ? AND p.page_number = ? AND EXISTS ("
                "SELECT 1 FROM course_documents cd JOIN courses c ON c.id = cd.course_id "
                "WHERE cd.document_id = d.id AND c.workspace_id = ?)",
                (doc_id, page, workspace_id),
            ).fetchone()
        finally:
            conn.close()
        if not row:
            raise AppError(404, "NOT_FOUND", "Source page not found.")
        return {
            "doc_id": doc_id,
            "page": page,
            "page_count": row["page_count"],
            "label": document_display_label(row["title"], row["filename"], bool(row["is_demo"])),
            "text": row["text"],
        }

    def _get_executor(self) -> ThreadPoolExecutor:
        if self._executor is None:
            self._executor = ThreadPoolExecutor(
                max_workers=max(1, self.settings.MAX_WORKERS),
                thread_name_prefix="sc-run",
            )
        return self._executor

    @staticmethod
    def _demo_cache_key(cache_key: tuple, course_id: int) -> tuple:
        """Share demo results across workspaces: cloned demo courses are identical."""
        if len(cache_key) > 1 and cache_key[1] == course_id:
            return (cache_key[0], "demo", *cache_key[2:])
        return cache_key

    def study_guide_data(self, workspace_id: int) -> dict[str, Any]:
        state_data = self.state(workspace_id)
        if not state_data.get("course"):
            raise AppError(
                400, "NEEDS_UPLOAD", "Upload a PDF or open the demo course before exporting a study guide."
            )
        course_id = state_data["course"]["id"]
        documents: list[dict[str, Any]] = []
        labels: dict[str, str] = {}
        for doc in state_data["documents"]:
            label = document_display_label(doc["title"], doc["filename"], bool(doc["is_demo"]))
            labels[doc["id"]] = label
            documents.append({**doc, "label": label})
        conn = self.db.connect()
        try:
            rows = conn.execute(
                "SELECT p.document_id, p.page_number, p.text FROM pages p "
                "JOIN course_documents cd ON cd.document_id = p.document_id "
                "WHERE cd.course_id = ? ORDER BY p.document_id, p.page_number",
                (course_id,),
            ).fetchall()
        finally:
            conn.close()
        pages = [
            {
                "doc_id": row["document_id"],
                "page": int(row["page_number"]),
                "text": row["text"],
                "label": labels.get(row["document_id"], row["document_id"]),
            }
            for row in rows
        ]
        return {**state_data, "documents": documents, "pages": pages}

    def study_guide_pdf(self, workspace_id: int) -> tuple[str, bytes]:
        data = self.study_guide_data(workspace_id)
        title = str(data["course"].get("title") or "course")
        slug = re.sub(r"[^a-z0-9]+", "-", title.casefold()).strip("-")[:50] or "course"
        return f"study-guide-{slug}.pdf", build_study_guide_pdf(data)

    def _execute(
        self, workspace_id: int, course_id: int, kind: str,
        work: Callable[..., dict[str, Any]],
        cache_key: tuple | None = None,
        async_mode: bool = False,
    ) -> dict[str, Any]:
        is_demo = course_id in self._demo_course_ids()
        effective_key = (
            (self._demo_cache_key(cache_key, course_id), self._doc_signature(course_id))
            if cache_key and is_demo
            else None
        )
        if effective_key and effective_key in self._demo_cache:
            self._demo_cache.move_to_end(effective_key)
            cached = dict(self._demo_cache[effective_key])
            cached["cached"] = True
            if async_mode:
                return {"status": "succeeded", "run_id": None, "result": cached}
            return cached
        if async_mode:
            run_id = self._new_run(workspace_id, course_id, kind)
            self._get_executor().submit(
                self._async_job, run_id, workspace_id, course_id, kind, work, effective_key
            )
            return {"status": "running", "run_id": run_id}
        return self._run_execute(
            None, workspace_id, course_id, kind, work, effective_key
        )

    def _async_job(
        self, run_id: str, workspace_id: int, course_id: int, kind: str,
        work: Callable[[str, Callable], dict[str, Any]],
        effective_key: tuple | None,
    ) -> None:
        try:
            self._run_execute(run_id, workspace_id, course_id, kind, work, effective_key)
        except Exception:
            # The failure is already persisted on the run record for the client to read.
            pass

    def _run_execute(
        self, run_id: str | None, workspace_id: int, course_id: int, kind: str,
        work: Callable[[str, Callable], dict[str, Any]],
        effective_key: tuple | None,
    ) -> dict[str, Any]:
        started_async = run_id is not None
        if run_id is None:
            run_id = self._new_run(workspace_id, course_id, kind)
        run_t0 = time.monotonic()
        deadline_s = max(0.0, float(self.settings.RUN_DEADLINE_S))
        deadline_at = run_t0 + deadline_s
        seq = 0
        doc_labels = self._document_labels(course_id)

        def deadline_error() -> AppError:
            return AppError(
                504,
                "RUN_DEADLINE",
                "This run exceeded its time limit. Please retry.",
            )

        def check_deadline() -> None:
            if time.monotonic() > deadline_at:
                raise deadline_error()

        def humanize(value: Any) -> Any:
            if isinstance(value, str):
                for doc_id, label in doc_labels.items():
                    value = value.replace(doc_id, label)
                return value
            if isinstance(value, dict):
                return {key: humanize(item) for key, item in value.items()}
            if isinstance(value, list):
                return [humanize(item) for item in value]
            return value

        def emit(
            agent: str, from_agent: str | None, action: str, status: str,
            latency_ms: float | None, summary: str, details: dict | None = None,
            *, kind: str | None = None, attempt: int = 1, enforce_deadline: bool = True,
        ) -> int:
            nonlocal seq
            if enforce_deadline and action not in ("run_started", "run_finished"):
                check_deadline()
            seq += 1
            return self._trace(
                run_id, seq, agent, from_agent, action, status, latency_ms,
                humanize(summary), humanize(details) if details is not None else None,
                kind=kind or _ACTION_KINDS.get(action, action), attempt=attempt,
            )

        def finish_event(event_id: int, status: str, latency_ms: float | None,
                         summary: str, details: dict | None = None) -> None:
            if time.monotonic() > deadline_at:
                self._update_trace(
                    event_id, "failed", latency_ms, "run deadline exceeded",
                    {"error_code": "RUN_DEADLINE", "deadline_s": deadline_s},
                )
                raise deadline_error()
            self._update_trace(
                event_id, status, latency_ms, humanize(summary),
                humanize(details) if details is not None else None,
            )

        def finish_run_event(status: str, error_code: str | None = None) -> None:
            elapsed = (time.monotonic() - run_t0) * 1000.0
            details: dict[str, Any] = {
                "status": status,
                "duration_ms": round(elapsed, 3),
                "event_count": seq + 1,
            }
            if error_code:
                details["error_code"] = error_code
            emit(
                "Orchestrator", None, "run_finished",
                "ok" if status == "succeeded" else "failed", elapsed,
                "run finished" if status == "succeeded" else "run failed",
                details, kind="run_finished",
            )

        emit(
            "Orchestrator", None, "run_started", "ok", 0.0, f"{kind} run started",
            {"kind": kind, "course_id": course_id,
             "mode": "async" if started_async else "sync",
             "deadline_s": deadline_s},
            kind="run_started",
        )
        try:
            if not self.settings.llm_configured and kind in ("ask", "quiz", "grade", "probe"):
                raise _friendly_llm_error(
                    LLMUnavailable("LLM_PROVIDER has no API key configured.")
                )
            reset_meta = getattr(self.llm, "reset_call_meta", None)
            if callable(reset_meta):
                reset_meta()
            result = work(run_id, emit, finish_event)
            # Do not fail a run after work has returned: durable side effects
            # (saved grades, replans, persisted quizzes) are already committed.
            meta = getattr(self.llm, "last_call_meta", None)
            if isinstance(meta, dict) and meta.get("model"):
                model = str(meta["model"])
                if meta.get("fallback_used") and meta.get("primary_model"):
                    used = [str(m) for m in (meta.get("models_used") or [])]
                    fallback = next((m for m in reversed(used) if m != meta["primary_model"]), model)
                    summary = f"Model: {fallback} (fallback from {meta['primary_model']})"
                else:
                    summary = f"Model: {model}"
                emit("Orchestrator", None, "model_used", "ok", 0.0, summary, meta,
                     kind="model", enforce_deadline=False)
                if isinstance(result, dict):
                    result["model"] = meta
            if isinstance(result, dict) and isinstance(result.get("issues"), list):
                result["issues"] = humanize(result["issues"])
            result["run_id"] = run_id
            result["cached"] = False
            finish_run_event("succeeded")
            self._finish_run(run_id, "succeeded", result)
            if effective_key:
                self._demo_cache[effective_key] = {k: v for k, v in result.items() if k != "run_id"}
                self._demo_cache.move_to_end(effective_key)
                max_entries = max(1, int(self.settings.DEMO_CACHE_MAX_ENTRIES))
                while len(self._demo_cache) > max_entries:
                    self._demo_cache.popitem(last=False)
            return result
        except AppError as e:
            finish_run_event("failed", error_code=e.code)
            self._finish_run(run_id, "failed", error_code=e.code, error_message=e.message)
            raise
        except LLMError as e:
            friendly = _friendly_llm_error(e)
            finish_run_event("failed", error_code=friendly.code)
            self._finish_run(run_id, "failed", error_code=friendly.code, error_message=friendly.message)
            raise friendly
        except Exception as e:
            logger.exception("Unhandled error during %s run %s", kind, run_id)
            public_message = "An internal error occurred."
            finish_run_event("failed", error_code="INTERNAL")
            self._finish_run(
                run_id, "failed", error_code="INTERNAL", error_message=public_message
            )
            raise AppError(500, "INTERNAL", public_message) from e

    def _demo_course_ids(self) -> set[int]:
        conn = self.db.connect()
        try:
            return {r["id"] for r in conn.execute("SELECT id FROM courses WHERE is_demo = 1").fetchall()}
        finally:
            conn.close()

    def _evidence(self, course_id: int, query: str) -> tuple[list[dict[str, Any]], str]:
        chunks = retrieval.search_chunks(self.db, course_id, query, limit=6)
        return chunks, retrieval.build_source_context(chunks)

    def _course_context(self, course_id: int, limit: int = 6) -> tuple[list[dict[str, Any]], str]:
        """Deterministic course-scoped excerpts used when a topic query has no keyword hits."""
        conn = self.db.connect()
        try:
            rows = conn.execute(
                "SELECT c.id, c.document_id, c.page_number, c.chunk_index, c.text, "
                "d.title AS document_title FROM chunks c "
                "JOIN course_documents cd ON cd.document_id = c.document_id "
                "JOIN documents d ON d.id = c.document_id "
                "WHERE cd.course_id = ? ORDER BY c.document_id, c.page_number, c.chunk_index LIMIT ?",
                (course_id, limit),
            ).fetchall()
            chunks = [
                {
                    "chunk_id": r["id"],
                    "doc_id": r["document_id"],
                    "document_title": r["document_title"],
                    "page_number": r["page_number"],
                    "chunk_index": r["chunk_index"],
                    "text": r["text"],
                    "score": 0.0,
                }
                for r in rows
            ]
            return chunks, retrieval.build_source_context(chunks)
        finally:
            conn.close()

    def _choose_upload_topics(
        self, filename: str, pages: list[str], overview: UploadOverview | None
    ) -> tuple[list[str], str]:
        """Prefer several deterministic headings; fall back to one LLM overview or filename."""
        headings = extract_topics_from_pages(pages)
        if len(headings) >= 2:
            return headings, "headings"
        if overview and overview.topics:
            return list(overview.topics), "llm"
        if headings:
            return headings, "headings"
        return [topic_from_filename(filename)], "filename"

    def _clear_course_summary(self, course_id: int) -> None:
        conn = self.db.connect()
        try:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute("DELETE FROM course_summaries WHERE course_id = ?", (course_id,))
            conn.commit()
        finally:
            conn.close()

    def _doc_signature(self, course_id: int) -> tuple[str, ...]:
        conn = self.db.connect()
        try:
            rows = conn.execute(
                "SELECT cd.document_id, COALESCE(d.sha256, '') AS sha256 "
                "FROM course_documents cd JOIN documents d ON d.id = cd.document_id "
                "WHERE cd.course_id = ? ORDER BY cd.document_id",
                (course_id,),
            ).fetchall()
            return tuple(f"{r['document_id']}:{r['sha256']}" for r in rows)
        finally:
            conn.close()

    def _invalidate_course_cache(self, course_id: int) -> None:
        self._demo_cache.clear()

    # ---- Course summary cache ------------------------------------------------

    def _store_course_summary(
        self, course_id: int, text: str, citations: list[Citation], verified: bool
    ) -> None:
        conn = self.db.connect()
        try:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute(
                "INSERT INTO course_summaries (course_id, summary, citations_json, doc_signature, "
                "verified, created_at) VALUES (?, ?, ?, ?, ?, ?) "
                "ON CONFLICT(course_id) DO UPDATE SET summary = excluded.summary, "
                "citations_json = excluded.citations_json, doc_signature = excluded.doc_signature, "
                "verified = excluded.verified, created_at = excluded.created_at",
                (
                    course_id,
                    text,
                    json.dumps([c.model_dump() for c in citations]),
                    "|".join(self._doc_signature(course_id)),
                    int(verified),
                    self.db.utcnow(),
                ),
            )
            conn.commit()
        finally:
            conn.close()

    def _ensure_demo_summary(self, course_id: int, bundle: dict[str, Any]) -> None:
        summary = bundle.get("summary")
        if not isinstance(summary, dict):
            return
        conn = self.db.connect()
        try:
            row = conn.execute(
                "SELECT doc_signature, verified FROM course_summaries WHERE course_id = ?",
                (course_id,),
            ).fetchone()
        finally:
            conn.close()
        current_sig = "|".join(self._doc_signature(course_id))
        if row and row["doc_signature"] == current_sig and row["verified"]:
            return
        text = str(summary.get("text", ""))
        citations = [Citation(**c) for c in summary.get("citations", [])]
        ok, _ = verifier.verify_summary(self.db, text, citations, course_id=course_id)
        self._store_course_summary(course_id, text, citations, ok)

    def _get_course_summary(self, course_id: int) -> dict[str, Any] | None:
        conn = self.db.connect()
        try:
            row = conn.execute(
                "SELECT summary, citations_json, doc_signature, verified "
                "FROM course_summaries WHERE course_id = ?",
                (course_id,),
            ).fetchone()
        finally:
            conn.close()
        if not row or not row["verified"]:
            return None
        if row["doc_signature"] != "|".join(self._doc_signature(course_id)):
            return None
        return {
            "text": row["summary"],
            "citations": json.loads(row["citations_json"] or "[]"),
            "verified": True,
        }

    @staticmethod
    def _summary_sentences(page_text: str) -> list[str]:
        candidates: list[str] = []
        for raw in re.split(r"(?<=[.!?])\s+|\n+", page_text or ""):
            sentence = " ".join(raw.split()).strip()
            if 35 <= len(sentence) <= 260:
                candidates.append(sentence)
        return candidates

    def _fallback_summary(self, course_id: int) -> tuple[str, list[Citation]] | None:
        """Extract a deterministic verified summary when the LLM overview is unavailable."""
        conn = self.db.connect()
        try:
            rows = conn.execute(
                "SELECT p.document_id, p.page_number, p.text FROM pages p "
                "JOIN course_documents cd ON cd.document_id = p.document_id "
                "WHERE cd.course_id = ? ORDER BY p.document_id, p.page_number",
                (course_id,),
            ).fetchall()
        finally:
            conn.close()
        sentences: list[str] = []
        citations: list[Citation] = []
        seen: set[str] = set()
        for row in rows:
            for sentence in self._summary_sentences(row["text"]):
                key = sentence.casefold()
                if key in seen:
                    continue
                seen.add(key)
                sentences.append(sentence)
                citations.append(Citation(
                    doc_id=row["document_id"],
                    page=int(row["page_number"]),
                    quote=sentence,
                ))
                break
            if len(sentences) >= 2:
                break
        if not sentences:
            return None
        text = "Key points: " + " ".join(sentences)
        if len(text) > 600:
            text = text[:597].rstrip() + "..."
        if len(text) < 15:
            return None
        return text, citations

    def _generate_overview(
        self, filename: str, course_id: int, new_doc_id: str, new_pages: list[str]
    ) -> UploadOverview | None:
        """At most one LLM call per upload for a course summary and optional topics.

        Citations must use the real document IDs and page numbers so the summary can be
        verified deterministically against the stored pages.
        """
        if not self.settings.llm_configured:
            return None
        source_blocks = self._overview_source_blocks(course_id, new_doc_id, new_pages)
        if not source_blocks:
            return None
        user = f"FILENAME: {filename}\nSOURCES:\n" + "\n\n".join(source_blocks)
        try:
            result = self.llm.generate_structured(
                "overview", SYSTEM_OVERVIEW, user, UploadOverview
            )
            return result.parsed if isinstance(result.parsed, UploadOverview) else None
        except (LLMError, ValueError):
            return None

    def _overview_source_blocks(
        self, course_id: int, new_doc_id: str, new_pages: list[str], limit: int = 6000
    ) -> list[str]:
        blocks: list[str] = []
        used = 0
        conn = self.db.connect()
        try:
            rows = conn.execute(
                "SELECT p.document_id, p.page_number, p.text FROM pages p "
                "JOIN course_documents cd ON cd.document_id = p.document_id "
                "WHERE cd.course_id = ? ORDER BY cd.document_id, p.page_number",
                (course_id,),
            ).fetchall()
        finally:
            conn.close()
        for row in rows:
            text = row["text"][:2500]
            block = wrap_source(row["document_id"], row["page_number"], text)
            if used + len(block) > limit:
                break
            blocks.append(block)
            used += len(block)
        for page_number, page_text in enumerate(new_pages[:2], start=1):
            if not page_text.strip():
                continue
            text = page_text[:3000]
            block = wrap_source(new_doc_id, page_number, text)
            if used + len(block) > limit and blocks:
                break
            blocks.append(block)
            used += len(block)
        return blocks

    def _pages_to_read(self, chunks: list[dict[str, Any]], limit: int = 4) -> list[dict[str, Any]]:
        seen: set[tuple[str, int]] = set()
        pages: list[dict[str, Any]] = []
        for chunk in chunks:
            key = (str(chunk["doc_id"]), int(chunk["page_number"]))
            if key in seen:
                continue
            seen.add(key)
            pages.append({"doc_id": key[0], "page": key[1]})
            if len(pages) == limit:
                break
        return pages

    # ---- Workflows -----------------------------------------------------------

    def ask(
        self, workspace_id: int, question: str, async_mode: bool = False
    ) -> dict[str, Any]:
        course_id = self._require_course(workspace_id)
        self._require_documents(course_id)
        cache_key = ("ask", course_id, retrieval.normalize_text(question))

        def work(run_id: str, emit: Callable, finish: Callable) -> dict[str, Any]:
            def withhold(
                reason: str, issues: list[str], pages_to_read: list[dict[str, Any]],
                verification: dict[str, Any] | None = None,
            ) -> dict[str, Any]:
                payload: dict[str, Any] = {
                    "answerable": False,
                    "answer": None,
                    "withheld": True,
                    "reason": reason,
                    "issues": issues,
                    "pages_to_read": pages_to_read,
                }
                if verification is not None:
                    payload["verification"] = verification
                emit(
                    "Verifier", "Orchestrator", "withhold_answer", "rejected", 0.0,
                    f"withheld: {reason}", {"reason": reason, "issues": issues},
                    kind="withheld",
                )
                return payload

            t0 = time.monotonic()
            chunks, context = self._evidence(course_id, question)
            emit("Retrieval", "Orchestrator", "fts5_search", "ok",
                 (time.monotonic() - t0) * 1000, f"{len(chunks)} chunks",
                 {"sources": [c["doc_id"] for c in chunks], "chunk_count": len(chunks),
                  "pages": [[c["doc_id"], c["page_number"]] for c in chunks]},
                 kind="retrieval")
            if not context:
                return withhold("no_matching_notes", [], [])
            pages_to_read = self._pages_to_read(chunks)
            t1 = time.monotonic()
            event = emit("Retrieval", "Retrieval", "draft_answer", "running", None,
                         "writing a source-grounded answer", {"attempt": 1},
                         kind="draft", attempt=1)
            try:
                answer = retrieval.draft_answer(self.llm, question, context)
            except Exception:
                finish(event, "failed", (time.monotonic() - t1) * 1000,
                       "answer generation failed")
                raise
            if not answer.answerable:
                finish(event, "ok", (time.monotonic() - t1) * 1000,
                       "model marked the question not answerable from your notes",
                       {"answerable": False})
                return withhold("not_answerable", [], pages_to_read)
            finish(event, "ok", (time.monotonic() - t1) * 1000, "answer generated",
                   {"answerable": True, "citation_count": len(answer.citations),
                    "claim_count": len(answer.claims) or 1})

            def verify(answer_obj: GroundedAnswer, attempt: int):
                t = time.monotonic()
                ev = emit(
                    "Verifier", "Retrieval", "verify_answer", "running", None,
                    "checking quotes and claim" if attempt == 1
                    else "re-checking the repaired answer",
                    {"attempt": attempt}, kind="verify", attempt=attempt,
                )
                try:
                    ok, issues, detail = verifier.verify_answer_detailed(
                        self.db, self.llm, answer_obj, context, course_id=course_id
                    )
                except Exception:
                    finish(ev, "failed", (time.monotonic() - t) * 1000,
                           "verification failed to run")
                    raise
                finish(
                    ev, "ok" if ok else "rejected", (time.monotonic() - t) * 1000,
                    "; ".join(issues) if issues else "supported",
                    {
                        "issues": issues,
                        "claims": detail.get("claims", []),
                        "citation_checks": detail.get("citation_checks", []),
                        "judge_called": detail.get("judge_called", False),
                        "verdict": detail.get("verdict"),
                        "attempt": attempt,
                    },
                )
                return ok, issues, detail

            ok, issues, detail = verify(answer, 1)
            attempts = 1
            verification = {
                "attempts": attempts,
                "judge_called": bool(detail.get("judge_called")),
                "claims": detail.get("claims", []),
                "citation_checks": detail.get("citation_checks", []),
                "verdict": detail.get("verdict"),
            }
            if not ok and self.settings.VERIFY_MAX_ATTEMPTS >= 2:
                t3 = time.monotonic()
                event = emit("Retrieval", "Verifier", "repair_answer", "running", None,
                             "repairing the answer from your sources",
                             {"issues": issues, "attempt": 1},
                             kind="repair", attempt=1)
                try:
                    repaired = retrieval.repair_answer(self.llm, question, issues, context)
                except Exception:
                    finish(event, "failed", (time.monotonic() - t3) * 1000,
                           "repair failed")
                    raise
                finish(
                    event, "ok", (time.monotonic() - t3) * 1000, "repair attempted",
                    {"answerable": bool(repaired.answerable),
                     "citation_count": len(repaired.citations),
                     "claim_count": len(repaired.claims) or 1},
                )
                if not repaired.answerable:
                    return withhold("not_answerable", [], pages_to_read, verification)
                answer = repaired
                ok, issues, detail = verify(answer, 2)
                attempts = 2
                verification = {
                    "attempts": attempts,
                    "judge_called": bool(detail.get("judge_called")),
                    "claims": detail.get("claims", []),
                    "citation_checks": detail.get("citation_checks", []),
                    "verdict": detail.get("verdict"),
                }
            if not ok:
                return withhold("verification_failed", issues, pages_to_read, verification)
            return {
                "answerable": True,
                "answer": answer.answer,
                "withheld": False,
                "citations": [c.model_dump() for c in answer.citations],
                "claims": [claim.model_dump() for claim in answer.claims],
                "verification": verification,
            }

        return self._execute(
            workspace_id, course_id, "ask", work, cache_key, async_mode=async_mode
        )

    def quiz(
        self, workspace_id: int, count: int | None = None, focus_weak: bool = False,
        async_mode: bool = False,
    ) -> dict[str, Any]:
        course_id = self._require_course(workspace_id)
        self._require_documents(course_id)
        count = min(6, max(self.settings.QUIZ_MIN_QUESTIONS, count or self.settings.QUIZ_DEFAULT_QUESTIONS))

        def work(run_id: str, emit: Callable, finish: Callable) -> dict[str, Any]:
            conn = self.db.connect()
            try:
                topic_rows = conn.execute(
                    "SELECT t.id, t.name, COALESCE(m.points_earned, 0) AS earned, "
                    "COALESCE(m.points_possible, 0) AS possible FROM topics t "
                    "LEFT JOIN mastery m ON m.course_id = t.course_id AND m.topic = t.id "
                    "WHERE t.course_id = ? ORDER BY t.position", (course_id,)
                ).fetchall()
                topics = [r["name"] for r in topic_rows]
                topic_ids = {r["name"].casefold(): r["id"] for r in topic_rows}
                weak_topics = [
                    r["name"] for r in topic_rows
                    if r["possible"] > 0 and r["earned"] / r["possible"] < 0.7
                ]
            finally:
                conn.close()
            if not topics:
                raise AppError(400, "NO_TOPICS", "No topics could be derived from this course's PDFs.")
            query_topics = weak_topics if focus_weak and weak_topics else topics
            t0 = time.monotonic()
            chunks, context = self._evidence(
                course_id, " ".join(query_topics) + " " + " ".join(topics)
            )
            if not chunks:
                chunks, context = self._course_context(course_id)
            emit(
                "Retrieval", "Orchestrator", "fts5_search", "ok",
                (time.monotonic() - t0) * 1000, f"{len(chunks)} chunks",
                {"sources": [c["doc_id"] for c in chunks], "chunk_count": len(chunks),
                 "pages": [[c["doc_id"], c["page_number"]] for c in chunks]},
                kind="retrieval",
            )
            if not context:
                raise AppError(400, "NO_EVIDENCE", "Upload a PDF or restore the demo course first.")
            t1 = time.monotonic()
            event = emit(
                "Quiz", "Retrieval", "draft_questions", "running", None,
                "drafting quiz questions from your sources",
                {"count": count, "focus_weak": bool(focus_weak), "attempt": 1},
                kind="draft", attempt=1,
            )
            try:
                drafts = quiz_agent.draft_questions(
                    self.llm, topics, context, count, focus_weak,
                    weak_topics=weak_topics,
                )
            except Exception:
                finish(event, "failed", (time.monotonic() - t1) * 1000,
                       "quiz drafting failed")
                raise
            finish(event, "ok", (time.monotonic() - t1) * 1000, f"{len(drafts)} drafts",
                   {"draft_count": len(drafts), "attempt": 1})
            t2 = time.monotonic()
            event = emit("Verifier", "Quiz", "verify_questions", "running", None,
                         "checking each question against the cited pages",
                         {"draft_count": len(drafts), "attempt": 1},
                         kind="verify", attempt=1)
            try:
                rejected = verifier.verify_questions_batch(
                    self.db, self.llm, drafts, context, course_id=course_id
                )
            except Exception:
                finish(event, "failed", (time.monotonic() - t2) * 1000,
                       "question verification failed")
                raise
            finish(event, "ok" if not rejected else "partial",
                   (time.monotonic() - t2) * 1000, f"{len(rejected)} rejected",
                   {"rejected": {str(k): v for k, v in rejected.items()},
                    "accepted": len(drafts) - len(rejected), "attempt": 1})
            accepted = [d for i, d in enumerate(drafts) if i not in rejected]
            # Each rejected draft gets at most one repair attempt, so a single
            # bad quote does not drop the quiz below the minimum question count.
            for idx, issues in list(rejected.items()):
                if idx >= len(drafts):
                    continue
                t_rep = time.monotonic()
                ev = emit(
                    "Verifier", "Quiz", "repair_question", "running", None,
                    "repairing a flagged question", {"issues": issues, "attempt": 1},
                    kind="repair", attempt=1,
                )
                try:
                    repaired = quiz_agent.repair_question(
                        self.llm, drafts[idx], issues, context
                    )
                except Exception:
                    finish(ev, "failed", (time.monotonic() - t_rep) * 1000,
                           "question repair failed")
                    raise
                finish(
                    ev, "ok", (time.monotonic() - t_rep) * 1000, "question repair drafted",
                    {"citation_count": len(repaired.citations), "attempt": 1},
                )
                t_rv = time.monotonic()
                ev = emit(
                    "Verifier", "Quiz", "verify_questions", "running", None,
                    "re-checking the repaired question", {"attempt": 2},
                    kind="verify", attempt=2,
                )
                try:
                    # Re-judge the whole repaired question (citations + prompt/rubric
                    # support), not just its expected answer, so a repaired draft
                    # cannot slip past the same question gate as the first pass.
                    repaired_rejected = verifier.verify_questions_batch(
                        self.db, self.llm, [repaired], context, course_id=course_id
                    )
                except Exception:
                    finish(ev, "failed", (time.monotonic() - t_rv) * 1000,
                           "question verification failed")
                    raise
                rep_issues = repaired_rejected.get(0, [])
                ok = not rep_issues
                finish(
                    ev, "ok" if ok else "rejected", (time.monotonic() - t_rv) * 1000,
                    "; ".join(rep_issues) if rep_issues else "supported",
                    {"issues": rep_issues, "verified": ok,
                     "verdict": "supported" if ok else "unsupported", "attempt": 2},
                )
                if ok:
                    accepted.append(repaired)
            accepted = accepted[:count]
            if len(accepted) < self.settings.QUIZ_MIN_QUESTIONS:
                emit(
                    "Verifier", "Quiz", "withhold_quiz", "rejected", 0.0,
                    "not enough verified questions could be generated",
                    {"accepted": len(accepted), "rejected": len(rejected)},
                    kind="withheld",
                )
                raise AppError(502, "QUIET_VERIFIER", "Not enough verified questions could be generated.")
            conn = self.db.connect()
            try:
                conn.execute("BEGIN IMMEDIATE")
                cur = conn.execute(
                    "INSERT INTO quizzes (course_id, run_id, requested_count, focus_weak, created_at) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (course_id, run_id, count, int(focus_weak), self.db.utcnow()),
                )
                quiz_id = cur.lastrowid
                question_ids = []
                for pos, q in enumerate(accepted):
                    topic_id = topic_ids.get(q.topic.casefold(), topic_rows[0]["id"])
                    cur_q = conn.execute(
                        "INSERT INTO questions (quiz_id, position, topic, prompt, expected_answer, "
                        "rubric_json, citations_json, verification_json, created_at) "
                        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        (quiz_id, pos, topic_id, q.prompt, q.expected_answer,
                         json.dumps([r.model_dump() for r in q.rubric]),
                         json.dumps([c.model_dump() for c in q.citations]),
                         json.dumps({"verified": True}), self.db.utcnow()),
                    )
                    question_ids.append(cur_q.lastrowid)
                conn.commit()
            finally:
                conn.close()
            return {
                "quiz_id": quiz_id,
                "requested_count": count,
                "questions": [
                    {"id": question_ids[i], "topic": q.topic, "prompt": q.prompt,
                     "rubric": [r.model_dump() for r in q.rubric],
                     "citations": [c.model_dump() for c in q.citations]}
                    for i, q in enumerate(accepted)
                ],
                "dropped": len(rejected),
            }

        # Quizzes intentionally bypass the shared demo cache: each quiz persists
        # workspace-owned question IDs and must reflect current mastery for
        # focus_weak requests, so cached drafts from another workspace cannot be reused.
        return self._execute(
            workspace_id, course_id, "quiz", work, async_mode=async_mode
        )

    def grade(
        self, workspace_id: int, question_id: int, student_answer: str,
        async_mode: bool = False, idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        conn = self.db.connect()
        try:
            row = conn.execute(
                "SELECT q.*, z.course_id FROM questions q JOIN quizzes z ON z.id = q.quiz_id "
                "WHERE q.id = ? AND z.course_id IN (SELECT id FROM courses WHERE workspace_id = ?)",
                (question_id, workspace_id),
            ).fetchone()
            if not row:
                raise AppError(404, "NOT_FOUND", "Question not found.")
            course_id = row["course_id"]
            topic_row = conn.execute("SELECT name FROM topics WHERE id = ?", (row["topic"],)).fetchone()
            topic_name = topic_row["name"] if topic_row else str(row["topic"])
            rubric = [r for r in json.loads(row["rubric_json"] or "[]")]
            rubric_models = [RubricCriterion(**r) for r in rubric]
        finally:
            conn.close()
        _, context = self._evidence(course_id, row["prompt"] + " " + row["expected_answer"])
        q_draft = QuestionDraft(
            topic=topic_name, prompt=row["prompt"], expected_answer=row["expected_answer"],
            rubric=rubric_models,
            citations=[Citation(**c) for c in json.loads(row["citations_json"] or "[]")],
        )
        max_points = sum(r.points for r in rubric_models)

        def stored_result(row_data: Any) -> dict[str, Any]:
            if row_data["result_json"]:
                data = json.loads(row_data["result_json"])
            else:
                data = {
                    "saved": True,
                    "awarded_points": row_data["awarded_points"],
                    "max_points": row_data["max_points"],
                    "feedback": row_data["feedback"] or "",
                    "missing_points": json.loads(row_data["missing_points_json"] or "[]"),
                    "citations": json.loads(row_data["citations_json"] or "[]"),
                    "verification": json.loads(row_data["verification_json"] or "{}"),
                }
            data["saved"] = True
            data["duplicate"] = True
            return data

        def lookup_stored(key: str | None, conn_arg: Any = None) -> dict[str, Any] | None:
            if not key:
                return None
            owns = conn_arg is None
            lookup_conn = conn_arg or self.db.connect()
            try:
                existing = lookup_conn.execute(
                    "SELECT * FROM answers WHERE question_id = ? AND submission_key = ?",
                    (question_id, key),
                ).fetchone()
            finally:
                if owns:
                    lookup_conn.close()
            return stored_result(existing) if existing else None

        def work(run_id: str, emit: Callable, finish: Callable) -> dict[str, Any]:
            prior = lookup_stored(idempotency_key)
            if prior is not None:
                emit(
                    "Orchestrator", "Quiz", "reuse_grade", "ok", 0.0,
                    "Existing verified grade reused; no new model call or mastery update.",
                    {"plan_version": prior.get("plan_version"), "duplicate": True},
                    kind="grade", enforce_deadline=False,
                )
                return prior

            def verify_attempt(grade_obj, attempt: int):
                ev = emit(
                    "Verifier", "Quiz", "verify_grade", "running", None,
                    "checking the grade against the rubric and sources",
                    {"attempt": attempt}, kind="verify", attempt=attempt,
                )
                t = time.monotonic()
                try:
                    ok, issues, detail = verifier.verify_grade_detailed(
                        self.db, self.llm, grade_obj, rubric_models, context,
                        question=q_draft.prompt, student_answer=student_answer,
                        course_id=course_id,
                    )
                except Exception:
                    finish(ev, "failed", (time.monotonic() - t) * 1000,
                           "grade verification failed")
                    raise
                finish(
                    ev, "ok" if ok else "rejected", (time.monotonic() - t) * 1000,
                    "; ".join(issues) if issues else "supported",
                    {"issues": issues,
                     "judge_issues": detail.get("judge_issues", []),
                     "rubric_checks": detail.get("rubric_checks", []),
                     "arithmetic": detail.get("arithmetic", {}),
                     "judge_called": detail.get("judge_called", False),
                     "verdict": detail.get("verdict"), "attempt": attempt},
                )
                return ok, issues, detail

            t1 = time.monotonic()
            event = emit("Quiz", "Orchestrator", "grade_answer", "running", None,
                         "grading your answer against the rubric",
                         {"question_id": question_id, "max_points": max_points, "attempt": 1},
                         kind="grade", attempt=1)
            try:
                grade_draft = quiz_agent.grade_answer(self.llm, q_draft, student_answer, context)
            except Exception:
                finish(event, "failed", (time.monotonic() - t1) * 1000,
                       "grading failed")
                raise
            finish(event, "ok", (time.monotonic() - t1) * 1000, "grade drafted",
                   {"awarded_points": grade_draft.awarded_points,
                    "max_points": max_points, "attempt": 1})
            ok, issues, detail = verify_attempt(grade_draft, 1)
            attempts = 1
            verification = {
                "attempts": attempts,
                "judge_called": bool(detail.get("judge_called")),
                "verdict": detail.get("verdict"),
                "issues": issues,
                "judge_issues": detail.get("judge_issues", []),
                "rubric_checks": detail.get("rubric_checks", []),
                "arithmetic": detail.get("arithmetic", {}),
            }
            if not ok and self.settings.VERIFY_MAX_ATTEMPTS >= 2:
                t_rep = time.monotonic()
                ev = emit(
                    "Verifier", "Quiz", "repair_grade", "running", None,
                    "repairing the grade against the rubric", {"issues": issues, "attempt": 1},
                    kind="repair", attempt=1,
                )
                try:
                    grade_draft = quiz_agent.repair_grade(
                        self.llm, grade_draft, issues, q_draft, student_answer, context
                    )
                except Exception:
                    finish(ev, "failed", (time.monotonic() - t_rep) * 1000,
                           "grade repair failed")
                    raise
                finish(ev, "ok", (time.monotonic() - t_rep) * 1000, "grade repair drafted",
                       {"awarded_points": grade_draft.awarded_points,
                        "max_points": max_points, "attempt": 1})
                ok, issues, detail = verify_attempt(grade_draft, 2)
                attempts = 2
                verification = {
                    "attempts": attempts,
                    "judge_called": bool(detail.get("judge_called")),
                    "verdict": detail.get("verdict"),
                    "issues": issues,
                    "judge_issues": detail.get("judge_issues", []),
                    "rubric_checks": detail.get("rubric_checks", []),
                    "arithmetic": detail.get("arithmetic", {}),
                }
            if not ok:
                emit(
                    "Verifier", "Quiz", "withhold_grade", "rejected", 0.0,
                    "grade withheld: not verified", {"issues": issues, "attempts": attempts},
                    kind="withheld",
                )
                return {
                    "saved": False, "withheld": True, "issues": issues,
                    "verification": verification,
                }
            # One transaction covers the saved answer, the mastery update, the
            # new plan version/change row, and the stored response used to make
            # retries with the same submission key idempotent.
            t_plan = time.monotonic()
            replay: dict[str, Any] | None = None
            result: dict[str, Any] | None = None
            write_conn = self.db.connect()
            try:
                write_conn.execute("BEGIN IMMEDIATE")
                if idempotency_key:
                    replay = lookup_stored(idempotency_key, write_conn)
                if replay is None:
                    write_conn.execute(
                        "INSERT INTO mastery (course_id, topic, attempts, points_earned, "
                        "points_possible, updated_at) VALUES (?, ?, 1, ?, ?, ?) "
                        "ON CONFLICT(course_id, topic) DO UPDATE SET "
                        "attempts = attempts + 1, "
                        "points_earned = points_earned + excluded.points_earned, "
                        "points_possible = points_possible + excluded.points_possible, "
                        "updated_at = excluded.updated_at",
                        (course_id, row["topic"] or 1, grade_draft.awarded_points,
                         max_points, self.db.utcnow()),
                    )
                    plan_result = planner.replan(
                        self.db, course_id, "quiz_graded",
                        quiz_id=row["quiz_id"], conn=write_conn,
                    )
                    result = {
                        "saved": True,
                        "awarded_points": grade_draft.awarded_points,
                        "max_points": max_points,
                        "feedback": grade_draft.feedback,
                        "missing_points": grade_draft.missing_points,
                        "citations": [c.model_dump() for c in grade_draft.citations],
                        "plan_version": plan_result["version"],
                        "reason_text": plan_result["reason_text"],
                        "changes": plan_result["changes"],
                        "verification": verification,
                    }
                    write_conn.execute(
                        "INSERT INTO answers (question_id, quiz_id, run_id, student_answer, "
                        "awarded_points, max_points, feedback, rubric_results_json, "
                        "missing_points_json, citations_json, verification_json, "
                        "submission_key, result_json, created_at) "
                        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        (question_id, row["quiz_id"], run_id, student_answer,
                         grade_draft.awarded_points, max_points, grade_draft.feedback,
                         json.dumps([r.model_dump() for r in grade_draft.rubric_results]),
                         json.dumps(grade_draft.missing_points),
                         json.dumps([c.model_dump() for c in grade_draft.citations]),
                         json.dumps(verification), idempotency_key,
                         json.dumps(result), self.db.utcnow()),
                    )
                    write_conn.commit()
                else:
                    write_conn.rollback()
            except Exception:
                write_conn.rollback()
                raise
            finally:
                write_conn.close()

            if replay is not None:
                emit(
                    "Orchestrator", "Quiz", "reuse_grade", "ok", 0.0,
                    "Existing verified grade reused; no new model call or mastery update.",
                    {"plan_version": replay.get("plan_version"), "duplicate": True},
                    kind="grade", enforce_deadline=False,
                )
                return replay
            assert result is not None
            emit(
                "Planner", "Verifier", "replan", "ok",
                (time.monotonic() - t_plan) * 1000, result["reason_text"],
                {"version": result["plan_version"], "changes": result["changes"]},
                kind="replan", enforce_deadline=False,
            )
            return result

        return self._execute(
            workspace_id, course_id, "grade", work, async_mode=async_mode
        )

    def plan(
        self, workspace_id: int, exam_date: str | None = None,
        async_mode: bool = False,
    ) -> dict[str, Any]:
        course_id = self._require_course(workspace_id)

        def work(run_id: str, emit: Callable, finish: Callable) -> dict[str, Any]:
            t0 = time.monotonic()
            result = planner.replan(self.db, course_id, "manual", exam_date)
            emit(
                "Planner", "Orchestrator", "replan", "ok",
                (time.monotonic() - t0) * 1000, result["reason_text"],
                {"version": result["version"], "changes": result["changes"]},
                kind="replan",
            )
            return result

        return self._execute(
            workspace_id, course_id, "plan", work, async_mode=async_mode
        )

    def probe(self, workspace_id: int, async_mode: bool = False) -> dict[str, Any]:
        bundle = self.demo_bundle()
        if not bundle:
            raise AppError(404, "SEED_MISSING", "Demo probe data is missing.")
        course_id = self.default_course(workspace_id)
        is_demo = False
        if course_id is not None:
            conn = self.db.connect()
            try:
                course = conn.execute(
                    "SELECT is_demo FROM courses WHERE id = ?", (course_id,)
                ).fetchone()
            finally:
                conn.close()
            is_demo = bool(course and course["is_demo"])
        if not is_demo:
            # Test the fact-checker always switches to the demo course.
            course_id = self.activate_demo(workspace_id)
        probe = bundle["probe"]
        citation = Citation(**probe["citation"])
        _, context = self._evidence(course_id, probe["claim"] + " " + citation.quote)

        def work(run_id: str, emit: Callable, finish: Callable) -> dict[str, Any]:
            t0 = time.monotonic()
            event = emit(
                "Verifier", "Orchestrator", "check_citation", "running", None,
                "checking the quoted sentence on the page", {"attempt": 1},
                kind="verify", attempt=1,
            )
            det_issues = verifier.check_citations(self.db, [citation], course_id=course_id)
            finish(
                event, "ok" if not det_issues else "rejected",
                (time.monotonic() - t0) * 1000,
                "quote found on the cited page" if not det_issues else "; ".join(det_issues),
                {"ok": not det_issues, "issues": det_issues, "attempt": 1},
            )
            t1 = time.monotonic()
            event = emit(
                "Verifier", "Orchestrator", "integrity_probe", "running", None,
                "judging whether the claim is supported by the quote", {"attempt": 1},
                kind="verify", attempt=1,
            )
            try:
                ok, issues = verifier.verify_probe(
                    self.db, self.llm, probe["claim"], citation, context,
                    course_id=course_id,
                )
            except Exception:
                finish(event, "failed", (time.monotonic() - t1) * 1000,
                       "fact-checker provider failed")
                raise
            finish(
                event, "rejected" if not ok else "supported",
                (time.monotonic() - t1) * 1000, "; ".join(issues),
                {"issues": issues, "verdict": "supported" if ok else "unsupported",
                 "attempt": 1},
            )
            return {
                "probe": True, "claim": probe["claim"], "citation": probe["citation"],
                "verdict": "supported" if ok else "unsupported", "issues": issues,
            }

        return self._execute(
            workspace_id, course_id, "probe", work,
            cache_key=("probe", course_id, probe["claim"]),
            async_mode=async_mode,
        )

    def upload(self, workspace_id: int, filename: str, data: bytes) -> dict[str, Any]:
        course_id = self.default_course(workspace_id)
        conn = self.db.connect()
        try:
            course = None
            n_docs = 0
            if course_id is not None:
                course = conn.execute(
                    "SELECT id, is_demo FROM courses WHERE id = ? AND workspace_id = ?",
                    (course_id, workspace_id),
                ).fetchone()
                if course:
                    n_docs = conn.execute(
                        "SELECT COUNT(*) FROM course_documents WHERE course_id = ?", (course_id,)
                    ).fetchone()[0]
        finally:
            conn.close()
        if course and not course["is_demo"] and n_docs >= self.settings.MAX_DOCS_PER_COURSE:
            raise AppError(400, "DOC_LIMIT", f"Maximum {self.settings.MAX_DOCS_PER_COURSE} documents per course.")
        try:
            pages = extract_pdf(
                data, filename,
                max_bytes=self.settings.MAX_UPLOAD_BYTES,
                max_pages=self.settings.MAX_PDF_PAGES,
            )
        except PDFTooLarge as e:
            raise AppError(413, "PDF_TOO_LARGE", str(e)) from e
        except PDFNotPDF as e:
            raise AppError(400, "PDF_NOT_PDF", str(e)) from e
        except PDFEncrypted as e:
            raise AppError(400, "PDF_ENCRYPTED", str(e)) from e
        except PDFTooManyPages as e:
            raise AppError(400, "PDF_TOO_MANY_PAGES", str(e)) from e
        except PDFScanned as e:
            raise AppError(400, "PDF_SCANNED", str(e)) from e
        except PDFUnreadable as e:
            raise AppError(400, "PDF_UNREADABLE", str(e)) from e

        created_course = False
        if course is None or course["is_demo"]:
            # Uploading with no course, or while the read-only demo is active,
            # starts the user's own course and leaves the demo untouched.
            title = Path(filename).stem.replace("_", " ").strip()[:120] or "My course"
            course_id = self.create_course(workspace_id, title, None)
            created_course = True

        doc_id = "doc_" + secrets.token_hex(8)
        overview = self._generate_overview(filename, course_id, doc_id, pages)
        topics, topics_source = self._choose_upload_topics(filename, pages, overview)
        storage = self.settings.DATA_DIR / "uploads" / f"{doc_id}.pdf"
        storage.write_bytes(data)
        conn = self.db.connect()
        try:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute(
                "INSERT INTO documents (id, workspace_id, title, filename, storage_path, sha256, "
                "page_count, size_bytes, is_demo, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, ?)",
                (doc_id, workspace_id, Path(filename).stem[:120], filename, str(storage),
                 hashlib.sha256(data).hexdigest(), len(pages), len(data), self.db.utcnow()),
            )
            for page_number, text in enumerate(pages, start=1):
                conn.execute(
                    "INSERT INTO pages (document_id, page_number, text) VALUES (?, ?, ?)",
                    (doc_id, page_number, text),
                )
                for idx, chunk_text in enumerate(chunk_page_text(text)):
                    conn.execute(
                        "INSERT INTO chunks (chunk_key, document_id, page_number, chunk_index, text) "
                        "VALUES (?, ?, ?, ?, ?)",
                        (f"{doc_id}:{page_number}:{idx}", doc_id, page_number, idx, chunk_text),
                    )
            conn.execute(
                "INSERT INTO course_documents (course_id, document_id) VALUES (?, ?)",
                (course_id, doc_id),
            )
            existing_topics = conn.execute(
                "SELECT name, position FROM topics WHERE course_id = ? ORDER BY position",
                (course_id,),
            ).fetchall()
            existing_names = {r["name"].casefold() for r in existing_topics}
            next_position = (max((r["position"] for r in existing_topics), default=-1) + 1)
            added_topics: list[str] = []
            for topic in topics:
                key = topic.casefold()
                if key in existing_names:
                    continue
                conn.execute(
                    "INSERT INTO topics (course_id, name, position) VALUES (?, ?, ?)",
                    (course_id, topic, next_position),
                )
                existing_names.add(key)
                added_topics.append(topic)
                next_position += 1
            conn.commit()
        finally:
            conn.close()
        self._invalidate_course_cache(course_id)
        self._clear_course_summary(course_id)
        summary_verified = False
        if overview is not None:
            summary_verified, _ = verifier.verify_summary(
                self.db, overview.summary, overview.citations, course_id=course_id
            )
            self._store_course_summary(
                course_id, overview.summary, overview.citations, summary_verified
            )
        else:
            fallback = self._fallback_summary(course_id)
            if fallback is not None:
                summary_text, summary_citations = fallback
                summary_verified, _ = verifier.verify_summary(
                    self.db, summary_text, summary_citations, course_id=course_id
                )
                if summary_verified:
                    self._store_course_summary(
                        course_id, summary_text, summary_citations, True
                    )
        plan_result = planner.replan(self.db, course_id, "upload")
        return {
            "document_id": doc_id,
            "title": Path(filename).stem,
            "page_count": len(pages),
            "course_id": course_id,
            "created_course": created_course,
            "topics": added_topics,
            "topics_source": topics_source,
            "summary_verified": summary_verified,
            "plan_version": plan_result["version"],
        }
