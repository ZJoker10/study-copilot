"""SQLite database module for the study copilot (FTS5-only retrieval)."""

import secrets
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

SCHEMA = """
CREATE TABLE IF NOT EXISTS workspaces (
    id INTEGER PRIMARY KEY,
    token TEXT UNIQUE,
    created_at TEXT NOT NULL,
    last_seen_at TEXT NOT NULL,
    active_course_id INTEGER
);

CREATE TABLE IF NOT EXISTS courses (
    id INTEGER PRIMARY KEY,
    workspace_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    exam_date TEXT,
    is_demo INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    FOREIGN KEY (workspace_id) REFERENCES workspaces(id)
);

CREATE TABLE IF NOT EXISTS documents (
    id TEXT PRIMARY KEY,
    workspace_id INTEGER,
    title TEXT NOT NULL,
    filename TEXT NOT NULL,
    storage_path TEXT NOT NULL,
    sha256 TEXT,
    page_count INTEGER,
    size_bytes INTEGER,
    is_demo INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    FOREIGN KEY (workspace_id) REFERENCES workspaces(id)
);

CREATE TABLE IF NOT EXISTS course_documents (
    course_id INTEGER NOT NULL,
    document_id TEXT NOT NULL,
    PRIMARY KEY (course_id, document_id),
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE,
    FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS pages (
    document_id TEXT NOT NULL,
    page_number INTEGER NOT NULL,
    text TEXT NOT NULL,
    PRIMARY KEY (document_id, page_number),
    FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS chunks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    chunk_key TEXT UNIQUE NOT NULL,
    document_id TEXT NOT NULL,
    page_number INTEGER NOT NULL,
    chunk_index INTEGER NOT NULL,
    text TEXT NOT NULL,
    FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE
);

CREATE UNIQUE INDEX IF NOT EXISTS chunks_doc_page_idx
    ON chunks(document_id, page_number, chunk_index);

CREATE TABLE IF NOT EXISTS topics (
    id INTEGER PRIMARY KEY,
    course_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    position INTEGER NOT NULL,
    pages_hint INTEGER,
    UNIQUE(course_id, name),
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS quizzes (
    id INTEGER PRIMARY KEY,
    course_id INTEGER NOT NULL,
    run_id TEXT,
    requested_count INTEGER NOT NULL,
    focus_weak INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS questions (
    id INTEGER PRIMARY KEY,
    quiz_id INTEGER NOT NULL,
    position INTEGER NOT NULL,
    topic INTEGER,
    prompt TEXT NOT NULL,
    expected_answer TEXT NOT NULL,
    rubric_json TEXT,
    citations_json TEXT,
    verification_json TEXT,
    attempts INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    FOREIGN KEY (quiz_id) REFERENCES quizzes(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS answers (
    id INTEGER PRIMARY KEY,
    question_id INTEGER NOT NULL,
    quiz_id INTEGER NOT NULL,
    run_id TEXT NOT NULL,
    student_answer TEXT NOT NULL,
    awarded_points INTEGER NOT NULL DEFAULT 0,
    max_points INTEGER NOT NULL DEFAULT 0,
    feedback TEXT,
    rubric_results_json TEXT,
    missing_points_json TEXT,
    citations_json TEXT,
    verification_json TEXT,
    submission_key TEXT,
    result_json TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY (question_id) REFERENCES questions(id) ON DELETE CASCADE,
    FOREIGN KEY (quiz_id) REFERENCES quizzes(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS mastery (
    course_id INTEGER NOT NULL,
    topic INTEGER NOT NULL,
    attempts INTEGER NOT NULL DEFAULT 0,
    points_earned INTEGER NOT NULL DEFAULT 0,
    points_possible INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (course_id, topic),
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE,
    FOREIGN KEY (topic) REFERENCES topics(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS course_summaries (
    course_id INTEGER PRIMARY KEY,
    summary TEXT NOT NULL,
    citations_json TEXT NOT NULL,
    doc_signature TEXT NOT NULL,
    verified INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS plan_versions (
    id INTEGER PRIMARY KEY,
    course_id INTEGER NOT NULL,
    version TEXT NOT NULL,
    exam_date TEXT,
    schedule_json TEXT,
    summary TEXT,
    trigger TEXT NOT NULL,
    created_at TEXT NOT NULL,
    UNIQUE(course_id, version),
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS plan_changes (
    id INTEGER PRIMARY KEY,
    course_id INTEGER NOT NULL,
    from_version INTEGER,
    to_version TEXT NOT NULL,
    trigger TEXT NOT NULL,
    quiz_id INTEGER,
    changes_json TEXT,
    reason_text TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE,
    FOREIGN KEY (quiz_id) REFERENCES quizzes(id)
);

CREATE TABLE IF NOT EXISTS runs (
    id TEXT PRIMARY KEY,
    workspace_id INTEGER NOT NULL,
    course_id INTEGER,
    kind TEXT NOT NULL,
    status TEXT NOT NULL,
    result_json TEXT,
    error_code TEXT,
    error_message TEXT,
    created_at TEXT NOT NULL,
    started_at TEXT,
    finished_at TEXT,
    FOREIGN KEY (workspace_id) REFERENCES workspaces(id) ON DELETE CASCADE,
    FOREIGN KEY (course_id) REFERENCES courses(id)
);

CREATE TABLE IF NOT EXISTS trace_events (
    id INTEGER PRIMARY KEY,
    run_id TEXT NOT NULL,
    seq INTEGER NOT NULL,
    agent TEXT NOT NULL,
    from_agent TEXT,
    action TEXT NOT NULL,
    kind TEXT,
    attempt INTEGER NOT NULL DEFAULT 1,
    event_version INTEGER NOT NULL DEFAULT 1,
    status TEXT NOT NULL,
    latency_ms REAL,
    summary TEXT,
    details_json TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY (run_id) REFERENCES runs(id) ON DELETE CASCADE
);
"""


def _utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class Database:
    """Database wrapper with WAL mode, row_factory, foreign keys, and FTS5 index."""

    def __init__(self, path: Path | str = None) -> None:
        if path is None:
            from app.config import Settings
            settings = Settings()
            path = settings.db_path
        self._path = Path(path)
        self._fts_available = False
        self.init()

    @property
    def fts_available(self) -> bool:
        return self._fts_available

    def connect(self) -> sqlite3.Connection:
        """Return a connected sqlite3.Row factory connection."""
        conn = sqlite3.connect(str(self._path))
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA busy_timeout=5000")
        return conn

    def init(self) -> None:
        """Execute full schema and set up FTS5 (or LIKE fallback)."""
        conn = self.connect()
        try:
            conn.executescript(SCHEMA)
            # Migrate databases created before active_course_id was added.
            workspace_cols = {
                row["name"] for row in conn.execute("PRAGMA table_info(workspaces)").fetchall()
            }
            if "active_course_id" not in workspace_cols:
                conn.execute("ALTER TABLE workspaces ADD COLUMN active_course_id INTEGER")
            # Additive trace schema migration: structured kind, attempt, and event version.
            trace_cols = {
                row["name"] for row in conn.execute("PRAGMA table_info(trace_events)").fetchall()
            }
            if "kind" not in trace_cols:
                conn.execute("ALTER TABLE trace_events ADD COLUMN kind TEXT")
            if "attempt" not in trace_cols:
                conn.execute(
                    "ALTER TABLE trace_events ADD COLUMN attempt INTEGER NOT NULL DEFAULT 1"
                )
            if "event_version" not in trace_cols:
                conn.execute(
                    "ALTER TABLE trace_events ADD COLUMN event_version INTEGER NOT NULL DEFAULT 1"
                )
            conn.execute("UPDATE trace_events SET kind = action WHERE kind IS NULL")
            answer_cols = {
                row["name"] for row in conn.execute("PRAGMA table_info(answers)").fetchall()
            }
            if "verification_json" not in answer_cols:
                conn.execute("ALTER TABLE answers ADD COLUMN verification_json TEXT")
            if "submission_key" not in answer_cols:
                conn.execute("ALTER TABLE answers ADD COLUMN submission_key TEXT")
            if "result_json" not in answer_cols:
                conn.execute("ALTER TABLE answers ADD COLUMN result_json TEXT")
            conn.execute(
                "CREATE UNIQUE INDEX IF NOT EXISTS answers_submission_key_idx "
                "ON answers(question_id, submission_key) "
                "WHERE submission_key IS NOT NULL"
            )
            try:
                conn.execute(
                    "CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts "
                    "USING fts5(text, content_rowid=id, content='chunks')"
                )
                conn.execute("INSERT INTO chunks_fts(chunks_fts) VALUES('rebuild')")
                conn.execute(
                    "CREATE TRIGGER IF NOT EXISTS chunks_fts_ai AFTER INSERT ON chunks BEGIN "
                    "INSERT INTO chunks_fts(rowid, text) VALUES(new.id, new.text); END"
                )
                conn.execute(
                    "CREATE TRIGGER IF NOT EXISTS chunks_fts_ad AFTER DELETE ON chunks BEGIN "
                    "DELETE FROM chunks_fts WHERE rowid=old.id; END"
                )
                conn.execute(
                    "CREATE TRIGGER IF NOT EXISTS chunks_fts_au AFTER UPDATE ON chunks BEGIN "
                    "DELETE FROM chunks_fts WHERE rowid=old.id; "
                    "INSERT INTO chunks_fts(rowid, text) VALUES(new.id, new.text); END"
                )
                self._fts_available = True
            except sqlite3.OperationalError:
                self._fts_available = False
                conn.execute(
                    "CREATE TABLE IF NOT EXISTS chunks_fts_fallback "
                    "(rowid INTEGER PRIMARY KEY, text TEXT NOT NULL)"
                )
            conn.commit()
        finally:
            conn.close()

    def tx(self, immediate: bool = False):
        """Context manager for transactions. immediate=True takes a write lock up front."""

        class _Tx:
            def __init__(self, db: "Database", use_immediate: bool):
                self.db = db
                self.use_immediate = use_immediate
                self._conn: Optional[sqlite3.Connection] = None

            def __enter__(self) -> sqlite3.Connection:
                self._conn = self.db.connect()
                self._conn.execute("BEGIN IMMEDIATE" if self.use_immediate else "BEGIN")
                return self._conn

            def __exit__(self, exc_type, exc_val, exc_tb) -> None:
                if exc_type is not None:
                    self._conn.rollback()
                else:
                    self._conn.commit()
                self._conn.close()
                self._conn = None

        return _Tx(self, immediate)

    @staticmethod
    def utcnow() -> str:
        return _utcnow_iso()

    @staticmethod
    def new_id() -> str:
        return secrets.token_hex(16)


def new_id() -> str:
    return secrets.token_hex(16)
