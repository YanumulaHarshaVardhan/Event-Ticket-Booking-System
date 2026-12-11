"""Unit and API tests for user login (POST /api/auth/login)."""

import uuid
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.core.security import decode_access_token
from app.main import create_app
from app.routers.auth import get_auth_service
from app.services.auth_service import AuthService
from tests.unit.test_auth_register import FakeUserRepository


def _make_client(repo: FakeUserRepository) -> Generator[TestClient, None, None]:
    app = create_app()
    service = AuthService(user_repository=repo, settings=get_settings())
    app.dependency_overrides[get_auth_service] = lambda: service
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.mark.unit
def test_login_success_returns_jwt_with_expected_claims_and_expiry() -> None:
    """POST /api/auth/login authenticates valid credentials and returns a signed JWT."""
    repo = FakeUserRepository()
    for client in _make_client(repo):
        reg = client.post(
            "/api/auth/register",
            json={
                "name": "Login Customer",
                "email": "login@example.com",
                "password": "StrongPassword123!",
            },
        )
        assert reg.status_code == 201
        user_id = reg.json()["id"]

        response = client.post(
            "/api/auth/login",
            json={
                "email": "  LOGIN@Example.COM ",
                "password": "StrongPassword123!",
            },
        )

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert "password" not in body
    assert "password_hash" not in body

    settings = get_settings()
    claims = decode_access_token(body["access_token"], settings=settings)
    assert claims["sub"] == user_id
    assert uuid.UUID(claims["sub"])
    assert claims["role"] == "CUSTOMER"
    assert claims["exp"] - claims["iat"] == settings.access_token_expire_minutes * 60


@pytest.mark.unit
def test_login_unknown_email_and_wrong_password_return_identical_401() -> None:
    """Unknown email and incorrect password return identical generic 401 responses."""
    repo = FakeUserRepository()
    for client in _make_client(repo):
        client.post(
            "/api/auth/register",
            json={
                "name": "Login Customer",
                "email": "known@example.com",
                "password": "StrongPassword123!",
            },
        )

        unknown_resp = client.post(
            "/api/auth/login",
            json={"email": "unknown@example.com", "password": "StrongPassword123!"},
        )
        wrong_pw_resp = client.post(
            "/api/auth/login",
            json={"email": "known@example.com", "password": "WrongPassword999!"},
        )

    assert unknown_resp.status_code == 401
    assert wrong_pw_resp.status_code == 401
    assert unknown_resp.headers.get("www-authenticate") == "Bearer"
    assert wrong_pw_resp.headers.get("www-authenticate") == "Bearer"
    assert unknown_resp.json() == wrong_pw_resp.json()
    assert unknown_resp.json() == {"detail": "Invalid email or password"}


@pytest.mark.unit
@pytest.mark.parametrize(
    "payload",
    [
        {"email": "user@example.com"},
        {"password": "StrongPassword123!"},
        {"email": "invalid-email", "password": "StrongPassword123!"},
        {"email": 12345, "password": "StrongPassword123!"},
        {"email": "user@example.com", "password": ""},
        {"email": "user@example.com", "password": 12345678},
    ],
)
def test_login_missing_or_invalid_fields_return_422(payload: dict) -> None:
    """Missing or malformed login payloads fail validation with HTTP 422."""
    repo = FakeUserRepository()
    for client in _make_client(repo):
        response = client.post("/api/auth/login", json=payload)

    assert response.status_code == 422
