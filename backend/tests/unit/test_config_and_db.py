"""Unit tests for configuration validation and database test-isolation safeguards."""

import pytest
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.session import get_db, verify_test_database_url


@pytest.mark.unit
def test_settings_accepts_cors_origins_alias(monkeypatch: pytest.MonkeyPatch) -> None:
    """Settings supports CORS_ORIGINS as well as ALLOWED_CORS_ORIGINS."""
    monkeypatch.delenv("ALLOWED_CORS_ORIGINS", raising=False)
    monkeypatch.setenv("CORS_ORIGINS", "http://localhost:5173,http://localhost:3000")

    settings = Settings(
        _env_file=None,
        database_url="postgresql+psycopg://postgres:postgres@localhost:5432/event_booking_dev",
        jwt_secret_key="x" * 40,
    )

    assert settings.allowed_cors_origins == ["http://localhost:5173", "http://localhost:3000"]


@pytest.mark.unit
def test_settings_rejects_placeholder_or_short_jwt_secret() -> None:
    """Settings refuses placeholder or too-short JWT secrets."""
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            database_url="postgresql+psycopg://postgres:postgres@localhost:5432/event_booking_dev",
            jwt_secret_key="replace-with-a-cryptographically-random-secret-key-at-least-32-chars",
        )

    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            database_url="postgresql+psycopg://postgres:postgres@localhost:5432/event_booking_dev",
            jwt_secret_key="too-short",
        )


@pytest.mark.unit
def test_settings_rejects_wildcard_cors_origin() -> None:
    """Settings rejects wildcard '*' CORS origin."""
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            database_url="postgresql+psycopg://postgres:postgres@localhost:5432/event_booking_dev",
            jwt_secret_key="x" * 40,
            allowed_cors_origins=["*"],
        )


@pytest.mark.unit
def test_verify_test_database_url_rejects_non_test_and_primary_dbs() -> None:
    """Test-DB safeguard prevents wiping development or production databases."""
    primary = "postgresql+psycopg://postgres:postgres@localhost:5432/event_booking_dev"

    with pytest.raises(ValueError, match="must be configured"):
        verify_test_database_url(None, primary)

    with pytest.raises(ValueError, match="must not match"):
        verify_test_database_url(primary, primary)

    with pytest.raises(ValueError, match="must include 'test'"):
        verify_test_database_url(
            "postgresql+psycopg://postgres:postgres@localhost:5432/event_booking_prod",
            primary,
        )

    verified = verify_test_database_url(
        "postgresql+psycopg://postgres:postgres@localhost:5432/event_booking_test",
        primary,
    )
    assert verified.endswith("/event_booking_test")


@pytest.mark.unit
def test_get_db_rolls_back_and_closes_on_exception(monkeypatch: pytest.MonkeyPatch) -> None:
    """get_db rolls back uncommitted work and always closes the session on error."""

    class DummySession(Session):
        def __init__(self) -> None:
            self.rolled_back = False
            self.closed = False

        def rollback(self) -> None:  # type: ignore[override]
            self.rolled_back = True

        def close(self) -> None:  # type: ignore[override]
            self.closed = True

    dummy = DummySession()
    monkeypatch.setattr("app.db.session.get_session_factory", lambda: lambda: dummy)

    gen = get_db()
    yielded = next(gen)
    assert yielded is dummy

    with pytest.raises(RuntimeError, match="boom"):
        gen.throw(RuntimeError("boom"))

    assert dummy.rolled_back is True
    assert dummy.closed is True


@pytest.mark.unit
def test_settings_rejects_non_postgres_and_matching_test_db_and_bad_cors() -> None:
    """Settings validates PostgreSQL schemes, distinct test DB URL, and CORS formats."""
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            database_url="sqlite:///./local.db",
            jwt_secret_key="x" * 40,
        )

    pg_url = "postgresql+psycopg://postgres:postgres@localhost:5432/event_booking_dev"
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            database_url=pg_url,
            test_database_url=pg_url,
            jwt_secret_key="x" * 40,
        )

    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            database_url=pg_url,
            jwt_secret_key="x" * 40,
            allowed_cors_origins='{"not": "a-list"}',
        )

    empty_cors = Settings(
        _env_file=None,
        database_url=pg_url,
        jwt_secret_key="x" * 40,
        allowed_cors_origins="",
    )
    assert empty_cors.allowed_cors_origins == []


@pytest.mark.unit
@pytest.mark.parametrize(
    "raw_url",
    [
        "postgres://user:pass@host:5432/db",
        "postgresql://user:pass@host:5432/db",
        "postgresql+psycopg://user:pass@host:5432/db",
    ],
)
def test_settings_normalizes_postgres_schemes_to_psycopg(raw_url: str) -> None:
    """Settings normalizes Render/Heroku postgres:// and postgresql:// URLs to psycopg v3."""
    settings = Settings(
        _env_file=None,
        database_url=raw_url,
        jwt_secret_key="x" * 40,
    )
    assert settings.database_url == "postgresql+psycopg://user:pass@host:5432/db"
