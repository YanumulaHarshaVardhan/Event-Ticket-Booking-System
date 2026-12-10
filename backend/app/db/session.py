"""Database engine, session management, and test-database safety guards."""

from collections.abc import Generator
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings


def create_db_engine(database_url: str) -> Engine:
    """Create a configured SQLAlchemy engine for PostgreSQL."""
    return create_engine(
        database_url,
        pool_pre_ping=True,
    )


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    """Create a session factory bound to the given engine."""
    return sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
        class_=Session,
    )


@lru_cache(maxsize=1)
def get_engine() -> Engine:
    """Return the cached application SQLAlchemy engine."""
    settings = get_settings()
    return create_db_engine(settings.database_url)


@lru_cache(maxsize=1)
def get_session_factory() -> sessionmaker[Session]:
    """Return the cached application session factory."""
    return create_session_factory(get_engine())


def get_db() -> Generator[Session, None, None]:
    """Yield a database session and ensure rollback on failure and closure after request."""
    session_factory = get_session_factory()
    db = session_factory()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def verify_test_database_url(
    test_database_url: str | None,
    primary_database_url: str | None = None,
) -> str:
    """Safeguard against running destructive tests on non-test databases."""
    if not test_database_url or not test_database_url.strip():
        raise ValueError("TEST_DATABASE_URL must be configured to run database integration tests.")

    cleaned = test_database_url.strip()
    if primary_database_url and cleaned == primary_database_url.strip():
        raise ValueError("TEST_DATABASE_URL must not match DATABASE_URL.")

    parsed = make_url(cleaned)
    db_name = (parsed.database or "").lower()
    if "test" not in db_name:
        raise ValueError(
            f"Refusing to run destructive test setup against database '{parsed.database}': "
            "database name must include 'test'."
        )
    return cleaned
