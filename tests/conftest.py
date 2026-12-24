"""Pytest configuration and fixtures for the study copilot test suite."""


import pytest

from app.config import Settings
from app.db import Database
from app.llm.fake import FakeLLMProvider


@pytest.fixture
def settings(tmp_path) -> Settings:
    """Create Settings instance with tmp_path data_dir and seed_dir."""
    data_dir = tmp_path / "data"
    seed_dir = tmp_path / "seed"
    data_dir.mkdir(parents=True, exist_ok=True)
    seed_dir.mkdir(parents=True, exist_ok=True)
    # Override DATA_DIR and SEED_DIR via constructor
    s = Settings(
        DATA_DIR=str(data_dir),
        SEED_DIR=str(seed_dir),
    )
    # Ensure dirs exist
    s.data_dir.mkdir(parents=True, exist_ok=True)
    (s.data_dir / "uploads").mkdir(parents=True, exist_ok=True)
    return s


@pytest.fixture
def fake_llm() -> FakeLLMProvider:
    """Create a fresh FakeLLMProvider for each test."""
    return FakeLLMProvider()


@pytest.fixture
def db(tmp_path) -> Database:
    """Create a fresh Database instance with an in-memory path under tmp_path."""
    db_path = tmp_path / "test.db"
    db = Database(path=str(db_path))
    db.init()
    return db
