"""Centralized application configuration loaded from environment variables."""

import json
from functools import lru_cache
from typing import Annotated, Literal

from pydantic import AliasChoices, Field, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

_PLACEHOLDER_PREFIX = "replace-with-"
_MIN_JWT_SECRET_LENGTH = 32


class Settings(BaseSettings):
    """Validated application settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = Field(default="Event Ticket Booking System", min_length=1)
    app_env: Literal["development", "testing", "staging", "production"] = "development"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"

    database_url: str = Field(..., min_length=1)
    test_database_url: str | None = None

    jwt_secret_key: str = Field(..., min_length=_MIN_JWT_SECRET_LENGTH)
    jwt_algorithm: Literal["HS256", "HS384", "HS512"] = "HS256"
    access_token_expire_minutes: int = Field(default=30, gt=0, le=1440)

    allowed_cors_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:5173"],
        validation_alias=AliasChoices("ALLOWED_CORS_ORIGINS", "CORS_ORIGINS"),
    )
    frontend_dist_dir: str | None = None

    @field_validator("database_url", "test_database_url")
    @classmethod
    def validate_postgres_url(cls, value: str | None) -> str | None:
        """Ensure configured database URLs target PostgreSQL and use psycopg v3."""
        if value is None:
            return None
        cleaned = value.strip()
        if cleaned.startswith("postgres://"):
            return "postgresql+psycopg://" + cleaned[len("postgres://") :]
        if cleaned.startswith("postgresql://"):
            return "postgresql+psycopg://" + cleaned[len("postgresql://") :]
        if not cleaned.startswith("postgresql+psycopg://"):
            raise ValueError("Database URL must use a PostgreSQL scheme (postgresql+psycopg://).")
        return cleaned

    @field_validator("jwt_secret_key")
    @classmethod
    def validate_jwt_secret(cls, value: str) -> str:
        """Reject empty or placeholder JWT secrets."""
        cleaned = value.strip()
        if len(cleaned) < _MIN_JWT_SECRET_LENGTH:
            raise ValueError(
                f"JWT_SECRET_KEY must be at least {_MIN_JWT_SECRET_LENGTH} characters long."
            )
        if cleaned.lower().startswith(_PLACEHOLDER_PREFIX):
            raise ValueError("JWT_SECRET_KEY must not use the example placeholder value.")
        return cleaned

    @field_validator("allowed_cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: object) -> list[str]:
        """Support both JSON arrays and comma-separated CORS origin strings."""
        if isinstance(value, str):
            stripped = value.strip()
            if not stripped:
                return []
            if stripped.startswith(("[", "{")):
                parsed = json.loads(stripped)
                if not isinstance(parsed, list):
                    raise ValueError("ALLOWED_CORS_ORIGINS JSON value must be a list.")
                origins = [str(item).strip() for item in parsed if str(item).strip()]
            else:
                origins = [origin.strip() for origin in stripped.split(",") if origin.strip()]
        elif isinstance(value, list):
            origins = [str(item).strip() for item in value if str(item).strip()]
        else:
            raise ValueError("ALLOWED_CORS_ORIGINS must be a list or comma-separated string.")

        if "*" in origins:
            raise ValueError("Wildcard '*' is not permitted in ALLOWED_CORS_ORIGINS.")
        return origins

    @model_validator(mode="after")
    def validate_distinct_test_database(self) -> "Settings":
        """Ensure test database URL never points to the primary database."""
        if self.test_database_url and self.test_database_url == self.database_url:
            raise ValueError("TEST_DATABASE_URL must be distinct from DATABASE_URL.")
        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings validated at startup."""
    return Settings()
