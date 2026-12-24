"""Settings dataclass — env-driven with all defaults."""

import os
from dataclasses import dataclass, field
from pathlib import Path


def _env_str(name: str, default: str) -> str:
    return os.environ.get(name, default)


def _env_float(name: str, default: float) -> float:
    val = os.environ.get(name)
    if val is None:
        return default
    return float(val)


def _env_int(name: str, default: int) -> int:
    val = os.environ.get(name)
    if val is None:
        return default
    return int(val)


def _env_bool(name: str, default: bool) -> bool:
    val = os.environ.get(name)
    if val is None:
        return default
    return val.lower() in ("1", "true", "yes", "y")


def _path_env(name: str, default: str) -> Path:
    p = os.environ.get(name, default)
    return Path(p)


@dataclass
class Settings:
    """Environment-driven settings for the study copilot."""

    # LLM settings
    LLM_PROVIDER: str = "gemini"
    GEMINI_API_KEY: str = _env_str("GEMINI_API_KEY", "")
    GEMINI_MODEL: str = "gemini-3.5-flash-lite"
    GEMINI_EMBEDDING_MODEL: str = "gemini-embedding-001"
    EMBEDDING_DIM: int = 768
    VERIFY_MAX_ATTEMPTS: int = 2
    LLM_MAX_RETRIES: int = 2
    LLM_TIMEOUT_S: float = 30.0
    LLM_CONNECT_TIMEOUT_S: float = 5.0
    LLM_RETRY_BASE_S: float = 0.8
    LLM_RETRY_CAP_S: float = 10.0
    RUN_DEADLINE_S: float = 120.0
    LLM_MAX_OUTPUT_TOKENS: int = 4096
    MAX_UPLOAD_BYTES: int = 10485760
    MAX_PDF_PAGES: int = 40
    MAX_DOCS_PER_COURSE: int = 5
    MAX_QUESTION_CHARS: int = 500
    MAX_ANSWER_CHARS: int = 2000
    MAX_WORKERS: int = 2
    QUIZ_DEFAULT_QUESTIONS: int = 4
    QUIZ_MIN_QUESTIONS: int = 2
    RATE_RUNS_PER_MIN_WORKSPACE: int = 8
    RATE_RUNS_PER_MIN_IP: int = 20
    RATE_UPLOADS_PER_10MIN_IP: int = 3

    # Path settings
    DATA_DIR: Path = field(default_factory=lambda: Path(__file__).resolve().parent.parent / "data")
    SEED_DIR: Path = field(default_factory=lambda: Path(__file__).resolve().parent.parent / "seed")
    COOKIE_SECURE: bool = False
    TRUST_PROXY: bool = True
    LOG_LEVEL: str = "INFO"
    DEMO_DAYS_UNTIL_EXAM: float = 10.0

    # Version
    APP_VERSION: str = "1.0.0"

    def __post_init__(self) -> None:
        try:
            self.DATA_DIR.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass
        try:
            (self.DATA_DIR / "uploads").mkdir(parents=True, exist_ok=True)
        except OSError:
            pass

    # Derived properties
    @property
    def db_path(self) -> Path:
        return self.DATA_DIR / "db.sqlite3"

    @property
    def demo_bundle_path(self) -> Path:
        return self.SEED_DIR / "demo_bundle.zip" if self.SEED_DIR.exists() else Path()

    @property
    def llm_configured(self) -> bool:
        return bool(self.GEMINI_API_KEY) and self.LLM_PROVIDER == "gemini"

    # Constructor overrides for tests
    def override(self, **kwargs) -> "Settings":
        """Return a new Settings instance with the given overrides."""
        new_kwargs = dict(kwargs)
        # Ensure paths are re-created
        if "DATA_DIR" in new_kwargs:
            new_kwargs["DATA_DIR"] = Path(new_kwargs["DATA_DIR"])
        if "SEED_DIR" in new_kwargs:
            new_kwargs["SEED_DIR"] = Path(new_kwargs["SEED_DIR"])
        merged = {k: v for k, v in self.__dict__.items() if k not in new_kwargs}
        merged.update(new_kwargs)
        return Settings(**merged)
