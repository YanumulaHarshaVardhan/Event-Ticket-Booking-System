"""Shared test fixtures and PostgreSQL test database safeguards."""

import os
from collections.abc import Generator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, text
from sqlalchemy.orm import Session, sessionmaker

# Provide deterministic, non-production test defaults before importing app modules
# when environment variables are not already provided.
os.environ.setdefault("APP_ENV", "testing")
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+psycopg://postgres:postgres@localhost:5432/event_booking_dev",
)
os.environ.setdefault(
    "TEST_DATABASE_URL",
    "postgresql+psycopg://postgres:postgres@localhost:5432/event_booking_test",
)
os.environ.setdefault(
    "JWT_SECRET_KEY",
    "test-only-jwt-secret-key-with-more-than-32-characters-0123456789",
)
os.environ.setdefault("JWT_ALGORITHM", "HS256")
os.environ.setdefault("ACCESS_TOKEN_EXPIRE_MINUTES", "30")
os.environ.setdefault("ALLOWED_CORS_ORIGINS", '["http://localhost:5173"]')

from app.core.config import Settings, get_settings  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.db.session import (  # noqa: E402
    create_db_engine,
    create_session_factory,
    verify_test_database_url,
)


@pytest.fixture(scope="session")
def test_settings() -> Settings:
    """Return validated settings for the test suite."""
    get_settings.cache_clear()
    return get_settings()


@pytest.fixture(scope="session")
def pg_engine(test_settings: Settings) -> Generator[Engine, None, None]:
    """Create a PostgreSQL engine after verifying the target is a dedicated test DB."""
    test_db_url = verify_test_database_url(
        test_settings.test_database_url,
        test_settings.database_url,
    )
    engine = create_db_engine(test_db_url)

    backend_dir = Path(__file__).resolve().parent.parent
    alembic_cfg = Config(str(backend_dir / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(backend_dir / "migrations"))
    alembic_cfg.set_main_option("sqlalchemy.url", test_db_url)
    command.upgrade(alembic_cfg, "head")

    yield engine
    engine.dispose()


@pytest.fixture()
def pg_session_factory(pg_engine: Engine) -> Generator[sessionmaker[Session], None, None]:
    """Provide a session factory and isolate test data via table truncation."""
    factory = create_session_factory(pg_engine)
    yield factory

    table_names = [table.name for table in reversed(Base.metadata.sorted_tables)]
    if table_names:
        joined = ", ".join(f'"{name}"' for name in table_names)
        with pg_engine.begin() as conn:
            conn.execute(text(f"TRUNCATE TABLE {joined} RESTART IDENTITY CASCADE"))


@pytest.fixture()
def db_session(pg_session_factory: sessionmaker[Session]) -> Generator[Session, None, None]:
    """Yield an isolated PostgreSQL session for integration tests."""
    session = pg_session_factory()
    try:
        yield session
    finally:
        session.close()
