"""Pydantic request and response schemas for authentication."""

import uuid

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StrictStr, field_validator

from app.models.user import UserRole, normalize_email

MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 128


class RegisterRequest(BaseModel):
    """Payload for public customer registration."""

    model_config = ConfigDict(extra="forbid")

    name: StrictStr = Field(..., min_length=1, max_length=120)
    email: EmailStr
    password: StrictStr = Field(..., min_length=MIN_PASSWORD_LENGTH, max_length=MAX_PASSWORD_LENGTH)

    @field_validator("name")
    @classmethod
    def validate_non_blank_name(cls, value: str) -> str:
        """Trim surrounding whitespace and reject blank names."""
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Name must not be empty or whitespace-only.")
        return cleaned

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email_input(cls, value: object) -> object:
        """Trim and lowercase email strings before validation."""
        if isinstance(value, str):
            return normalize_email(value)
        return value


class UserResponse(BaseModel):
    """Public user representation omitting sensitive credentials."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    email: str
    role: UserRole


class LoginRequest(BaseModel):
    """Payload for user authentication."""

    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    password: StrictStr = Field(..., min_length=1, max_length=MAX_PASSWORD_LENGTH)

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email_input(cls, value: object) -> object:
        """Trim and lowercase email strings before validation."""
        if isinstance(value, str):
            return normalize_email(value)
        return value


class TokenResponse(BaseModel):
    """Bearer access token response."""

    access_token: str
    token_type: str = "bearer"  # noqa: S105 - OAuth2 token type literal, not a secret
