"""Unit tests for Argon2 password hashing and PyJWT token utilities."""

from datetime import UTC, datetime, timedelta

import jwt
import pytest

from app.core.config import Settings
from app.core.exceptions import AuthenticationError
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def _make_settings() -> Settings:
    return Settings(
        _env_file=None,
        database_url="postgresql+psycopg://postgres:postgres@localhost:5432/event_booking_dev",
        jwt_secret_key="unit-test-secret-key-with-at-least-thirty-two-characters",
        jwt_algorithm="HS256",
        access_token_expire_minutes=30,
    )


@pytest.mark.unit
def test_argon2_password_hashing_and_verification() -> None:
    """Passwords are hashed with Argon2id and verified securely."""
    raw = "StrongPassword123!"
    hashed = hash_password(raw)

    assert hashed != raw
    assert hashed.startswith("$argon2")
    assert verify_password(raw, hashed) is True
    assert verify_password("WrongPassword123!", hashed) is False
    assert verify_password(raw, "not-a-valid-argon2-hash") is False


@pytest.mark.unit
def test_create_and_decode_access_token_claims_and_expiry() -> None:
    """JWT contains sub, role, iat, and exp matching configured expiration."""
    settings = _make_settings()
    token = create_access_token(subject="user-123", role="CUSTOMER", settings=settings)

    payload = decode_access_token(token, settings=settings)
    assert payload["sub"] == "user-123"
    assert payload["role"] == "CUSTOMER"
    assert isinstance(payload["iat"], int)
    assert isinstance(payload["exp"], int)
    delta_seconds = payload["exp"] - payload["iat"]
    assert delta_seconds == 30 * 60


@pytest.mark.unit
def test_decode_access_token_rejects_expired_token() -> None:
    """Expired JWT tokens raise AuthenticationError."""
    settings = _make_settings()
    expired = create_access_token(
        subject="user-123",
        role="CUSTOMER",
        settings=settings,
        expires_delta=timedelta(minutes=-1),
    )

    with pytest.raises(AuthenticationError):
        decode_access_token(expired, settings=settings)


@pytest.mark.unit
def test_decode_access_token_rejects_bad_signature_and_algorithm() -> None:
    """Tokens signed with wrong key, unsupported algorithm, or malformed format are rejected."""
    settings = _make_settings()
    now = datetime.now(UTC)
    claims = {
        "sub": "user-123",
        "role": "CUSTOMER",
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=30)).timestamp()),
    }

    wrong_key_token = jwt.encode(
        claims, "wrong-secret-key-with-at-least-32-chars", algorithm="HS256"
    )
    with pytest.raises(AuthenticationError):
        decode_access_token(wrong_key_token, settings=settings)

    wrong_alg_token = jwt.encode(claims, settings.jwt_secret_key, algorithm="HS512")
    with pytest.raises(AuthenticationError):
        decode_access_token(wrong_alg_token, settings=settings)

    none_alg_token = jwt.encode(claims, key="", algorithm="none")
    with pytest.raises(AuthenticationError):
        decode_access_token(none_alg_token, settings=settings)

    with pytest.raises(AuthenticationError):
        decode_access_token("not.a.valid.jwt", settings=settings)


@pytest.mark.unit
def test_decode_access_token_rejects_missing_required_claims() -> None:
    """Tokens missing sub, iat, or exp claims are rejected."""
    settings = _make_settings()
    now = datetime.now(UTC)
    token_without_sub = jwt.encode(
        {"iat": int(now.timestamp()), "exp": int((now + timedelta(minutes=10)).timestamp())},
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )

    with pytest.raises(AuthenticationError):
        decode_access_token(token_without_sub, settings=settings)

    token_empty_sub = jwt.encode(
        {
            "sub": "   ",
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=10)).timestamp()),
        },
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )

    with pytest.raises(AuthenticationError):
        decode_access_token(token_empty_sub, settings=settings)
