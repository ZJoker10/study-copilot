"""SQLite database module for the study copilot."""

import secrets
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

SCHEMA = """
-- Workspaces
CREATE TABLE IF NOT EXISTS workspaces (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    last_seen_at TEXT NOT NULL
);

-- Courses
CREATE TABLE IF NOT EXISTS courses (
    id INTEGER PRIMARY KEY,
    workspace_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    exam_date TEXT,
    is_demo INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    FOREIGN KEY (workspace_id) REFERENCES workspaces(id)
);

-- Documents
CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY,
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

-- Course-documents many-to-many
CREATE TABLE IF NOT EXISTS course_documents (
    course_id INTEGER NOT NULL,
    document_id INTEGER NOT NULL,
    PRIMARY KEY (course_id, document_id),
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE,
    FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE
);

-- Pages
CREATE TABLE IF NOT EXISTS pages (
    document_id INTEGER NOT NULL,
    page_number INTEGER NOT NULL,
    text TEXT NOT NULL,
    PRIMARY KEY (document_id, page_number),
    FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE
);

-- Chunks
CREATE TABLE IF NOT EXISTS chunks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    chunk_key UNIQUE,
    document_id INTEGER NOT NULL,
    page_number INTEGER NOT NULL,
    chunk_index INTEGER NOT NULL,
    text TEXT NOT NULL,
    embedding BLOB,
    embedding_model TEXT NOT NULL
);

-- Unique constraint on (document_id, page_number, chunk_index)
CREATE UNIQUE INDEX IF NOT EXISTS chunks_doc_page_idx
    ON chunks(document_id, page_number, chunk_index);

-- Topics
CREATE TABLE IF NOT EXISTS topics (
    id INTEGER PRIMARY KEY,
    course_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    position INTEGER NOT NULL,
    pages_hint INTEGER,
    UNIQUE(course_id, name),
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
);

-- Quizzes
CREATE TABLE IF NOT EXISTS quizzes (
    id INTEGER PRIMARY KEY,
    course_id INTEGER NOT NULL,
    run_id TEXT,
    requested_count INTEGER NOT NULL,
    focus_weak INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
);

-- Questions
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

-- Answers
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
    created_at TEXT NOT NULL,
    started_at TEXT,
    finished_at TEXT,
    FOREIGN KEY (question_id) REFERENCES questions(id) ON DELETE CASCADE,
    FOREIGN KEY (quiz_id) REFERENCES quizzes(id) ON DELETE CASCADE
);

-- Mastery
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

-- Plan versions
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

-- Plan changes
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

-- Runs
CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY,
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

-- Trace events
CREATE TABLE IF NOT EXISTS trace_events (
    id INTEGER PRIMARY KEY,
    run_id INTEGER NOT NULL,
    seq INTEGER NOT NULL,
    agent TEXT NOT NULL,
    from_agent TEXT,
    action TEXT NOT NULL,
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
    """Database wrapper with WAL mode, row_factory, foreign keys, and tx context manager."""

    def __init__(self, path: Path | str = None) -> None:
        if path is None:
            from app.config import Settings
            settings = Settings()
            path = settings.db_path
        self._path = Path(path)
        self._conn: Optional[sqlite3.Connection] = None
        self._fts_available = False
        self._init_fts()

    def _init_fts(self) -> None:
        """Initialize FTS5 virtual table and triggers; set flag on failure."""
        try:
            self._conn = sqlite3.connect(str(self._path))
            self._conn.execute("PRAGMA journal_mode=WAL")
            self._conn.execute("PRAGMA foreign_keys=ON")
            self._conn.execute(
                "CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(content, content_rowid=id, content=chunks)"
            )
            self._conn.execute(
                "INSERT INTO chunks_fts(rowid, content) SELECT id, text FROM chunks"
            )
            self._conn.execute(
                "CREATE TRIGGER chunks_fts_ad AFTER INSERT ON chunks BEGIN "
                "INSERT INTO chunks_fts(rowid, content) VALUES(new.rowid, new.text) END"
            )
            self._conn.execute(
                "CREATE TRIGGER chunks_fts_au AFTER UPDATE ON chunks BEGIN "
                "INSERT INTO chunks_fts(rowid, content) VALUES(new.rowid, new.text) "
                "DELETE FROM chunks_fts WHERE rowid=old.rowid END"
            )
            self._conn.execute(
                "CREATE TRIGGER chunks_fts_ad AFTER DELETE ON chunks BEGIN "
                "INSERT INTO chunks_fts(rowid, content) VALUES(old.rowid, old.text) END"
            )
            self._fts_available = True
        except sqlite3.OperationalError:
            self._fts_available = False
        finally:
            if self._conn:
                self._conn.close()
                self._conn = None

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
        """Execute the full schema; ensure WAL mode and FTS."""
        conn = self.connect()
        try:
            conn.executescript(SCHEMA)
        finally:
            conn.close()

    def tx(self, immediate: bool = False):
        """Context manager for transactions. By default (immediate=False) uses deferred."""

        class _Tx:
            def __init__(self, db: "Database", immediate: bool):
                self.db = db
                self.immediate = immediate
                self._conn: Optional[sqlite3.Connection] = None
                self._autocommit: Optional[bool] = None

            def __enter__(self) -> sqlite3.Connection:
                self._conn = self.db.connect()
                # If immediate, begin explicitly; otherwise deferred is default
                if self.immediate:
                    self._conn.execute("BEGIN IMMEDIATE")
                else:
                    self._conn.execute("BEGIN")
                return self._conn

            def __exit__(self, exc_type, exc_val, exc_tb) -> None:
                if exc_type is not None:
                    self._conn.rollback()
                else:
                    self._conn.commit()
                self._conn.close()
                self._conn = None

        return _Tx(self, immediate)

    # Helper functions

    @staticmethod
    def utcnow() -> str:
        return _utcnow_iso()

    @staticmethod
    def load_embedding(data: bytes) -> list[float]:
        import struct
        if len(data) % 4 != 0:
            raise ValueError("Embedding BLOB length must be a multiple of 4")
        n = len(data) // 4
        return list(struct.unpack(f"<{n}f", data))

    @staticmethod
    def dump_embedding(values: list[float]) -> bytes:
        import struct
        return struct.pack(f"<{len(values)}f", *values)

    @staticmethod
    def new_id() -> str:
        return secrets.token_hex(16)


def new_id() -> str:
    return secrets.token_hex(16)
