"""Settings dataclass — env-driven with all defaults."""

import os
import re
from dataclasses import dataclass, field
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
_ENV_KEY_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def load_env_file(path: Path | None = None) -> None:
    """Load KEY=value pairs from a local env file without overriding existing env vars."""
    env_path = path or (BASE_DIR / ".env")
    try:
        lines = env_path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return
    for raw_line in lines:
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].lstrip()
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        if not _ENV_KEY_RE.match(key) or key in os.environ:
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        os.environ[key] = value


load_env_file()


def env_str(name: str, default: str) -> str:
    return os.environ.get(name, default)


def env_int(name: str, default: int) -> int:
    return int(os.environ.get(name, str(default)))


def env_float(name: str, default: float) -> float:
    return float(os.environ.get(name, str(default)))


def env_bool(name: str, default: bool) -> bool:
    val = os.environ.get(name)
    if val is None:
        return default
    return val.lower() in ("1", "true", "yes", "y")


@dataclass
class Settings:
    """Environment-driven settings for the study copilot."""

    # LLM settings
    LLM_PROVIDER: str = field(default_factory=lambda: env_str("LLM_PROVIDER", "groq"))
    GROQ_API_KEY: str = field(default_factory=lambda: env_str("GROQ_API_KEY", ""))
    GROQ_MODEL: str = field(default_factory=lambda: env_str("GROQ_MODEL", "openai/gpt-oss-120b"))
    GROQ_FALLBACK_MODEL: str = field(
        default_factory=lambda: env_str("GROQ_FALLBACK_MODEL", "openai/gpt-oss-20b")
    )
    GROQ_BASE_URL: str = field(
        default_factory=lambda: env_str("GROQ_BASE_URL", "https://api.groq.com/openai/v1")
    )
    GEMINI_API_KEY: str = field(default_factory=lambda: env_str("GEMINI_API_KEY", ""))
    GEMINI_MODEL: str = field(
        default_factory=lambda: env_str("GEMINI_MODEL", "gemini-3.5-flash-lite")
    )
    GEMINI_EMBEDDING_MODEL: str = field(
        default_factory=lambda: env_str("GEMINI_EMBEDDING_MODEL", "gemini-embedding-001")
    )
    EMBEDDING_DIM: int = field(default_factory=lambda: env_int("EMBEDDING_DIM", 768))
    VERIFY_MAX_ATTEMPTS: int = field(default_factory=lambda: env_int("VERIFY_MAX_ATTEMPTS", 2))
    LLM_MAX_RETRIES: int = field(default_factory=lambda: env_int("LLM_MAX_RETRIES", 2))
    LLM_TIMEOUT_S: float = field(default_factory=lambda: env_float("LLM_TIMEOUT_S", 30.0))
    LLM_CONNECT_TIMEOUT_S: float = field(
        default_factory=lambda: env_float("LLM_CONNECT_TIMEOUT_S", 5.0)
    )
    LLM_RETRY_BASE_S: float = field(default_factory=lambda: env_float("LLM_RETRY_BASE_S", 0.8))
    LLM_RETRY_CAP_S: float = field(default_factory=lambda: env_float("LLM_RETRY_CAP_S", 10.0))
    RUN_DEADLINE_S: float = field(default_factory=lambda: env_float("RUN_DEADLINE_S", 120.0))
    DEMO_CACHE_MAX_ENTRIES: int = field(
        default_factory=lambda: env_int("DEMO_CACHE_MAX_ENTRIES", 128)
    )
    LLM_MAX_OUTPUT_TOKENS: int = field(
        default_factory=lambda: env_int("LLM_MAX_OUTPUT_TOKENS", 4096)
    )
    MAX_UPLOAD_BYTES: int = field(default_factory=lambda: env_int("MAX_UPLOAD_BYTES", 52428800))
    MAX_PDF_PAGES: int = field(default_factory=lambda: env_int("MAX_PDF_PAGES", 100))
    MAX_DOCS_PER_COURSE: int = field(default_factory=lambda: env_int("MAX_DOCS_PER_COURSE", 5))
    MAX_QUESTION_CHARS: int = field(default_factory=lambda: env_int("MAX_QUESTION_CHARS", 500))
    MAX_ANSWER_CHARS: int = field(default_factory=lambda: env_int("MAX_ANSWER_CHARS", 2000))
    MAX_WORKERS: int = field(default_factory=lambda: env_int("MAX_WORKERS", 2))
    QUIZ_DEFAULT_QUESTIONS: int = field(
        default_factory=lambda: env_int("QUIZ_DEFAULT_QUESTIONS", 4)
    )
    QUIZ_MIN_QUESTIONS: int = field(default_factory=lambda: env_int("QUIZ_MIN_QUESTIONS", 2))
    RATE_RUNS_PER_MIN_WORKSPACE: int = field(
        default_factory=lambda: env_int("RATE_RUNS_PER_MIN_WORKSPACE", 8)
    )
    RATE_RUNS_PER_MIN_IP: int = field(default_factory=lambda: env_int("RATE_RUNS_PER_MIN_IP", 20))
    RATE_UPLOADS_PER_10MIN_IP: int = field(
        default_factory=lambda: env_int("RATE_UPLOADS_PER_10MIN_IP", 3)
    )

    # Path settings
    DATA_DIR: Path = field(default_factory=lambda: Path(env_str("DATA_DIR", str(BASE_DIR / "data"))))
    SEED_DIR: Path = field(default_factory=lambda: Path(env_str("SEED_DIR", str(BASE_DIR / "seed"))))
    COOKIE_SECURE: bool = field(default_factory=lambda: env_bool("COOKIE_SECURE", False))
    TRUST_PROXY: bool = field(default_factory=lambda: env_bool("TRUST_PROXY", True))
    ALLOWED_ORIGINS: str = field(default_factory=lambda: env_str("ALLOWED_ORIGINS", ""))
    LOG_LEVEL: str = field(default_factory=lambda: env_str("LOG_LEVEL", "INFO"))
    DEMO_DAYS_UNTIL_EXAM: float = field(
        default_factory=lambda: env_float("DEMO_DAYS_UNTIL_EXAM", 10.0)
    )

    # Version / safe build identifier (Render sets RENDER_GIT_COMMIT)
    APP_VERSION: str = "1.0.0"
    BUILD_COMMIT: str = field(
        default_factory=lambda: (
            env_str("RENDER_GIT_COMMIT", "")
            or env_str("GIT_COMMIT", "")
            or env_str("BUILD_COMMIT", "")
        ).strip()
    )

    def __post_init__(self) -> None:
        self.DATA_DIR = Path(self.DATA_DIR)
        self.SEED_DIR = Path(self.SEED_DIR)
        try:
            self.DATA_DIR.mkdir(parents=True, exist_ok=True)
            (self.DATA_DIR / "uploads").mkdir(parents=True, exist_ok=True)
        except OSError:
            pass

    @property
    def db_path(self) -> Path:
        return self.DATA_DIR / "db.sqlite3"

    @property
    def demo_bundle_path(self) -> Path:
        return self.SEED_DIR / "demo_course.json"

    @property
    def llm_configured(self) -> bool:
        provider = self.LLM_PROVIDER.lower().strip()
        if provider == "groq":
            return bool(self.GROQ_API_KEY)
        if provider == "gemini":
            return bool(self.GEMINI_API_KEY)
        return provider == "fake"

    def override(self, **kwargs) -> "Settings":
        """Return a new Settings instance with the given overrides."""
        merged = {k: v for k, v in self.__dict__.items() if k not in kwargs}
        merged.update(kwargs)
        return Settings(**merged)
