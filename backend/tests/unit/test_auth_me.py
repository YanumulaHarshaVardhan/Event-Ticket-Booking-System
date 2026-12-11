"""Unit tests for GET /api/auth/me current-user endpoint."""

from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.core.security import create_access_token, hash_password
from app.dependencies.auth import get_user_repository
from app.main import create_app
from app.models.user import UserRole
from tests.unit.test_auth_register import FakeUserRepository


def _make_client(repo: FakeUserRepository) -> Generator[TestClient, None, None]:
    app = create_app()
    app.dependency_overrides[get_user_repository] = lambda: repo
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.mark.unit
def test_get_me_returns_authenticated_user_profile_without_hash() -> None:
    """GET /api/auth/me returns authoritative user info including role."""
    repo = FakeUserRepository()
    user = repo.create(
        name="Current Customer",
        email="me@example.com",
        password_hash=hash_password("StrongPassword123!"),
        role=UserRole.CUSTOMER,
    )
    token = create_access_token(str(user.id), user.role.value, get_settings())

    for client in _make_client(repo):
        resp = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})

    assert resp.status_code == 200
    data = resp.json()
    assert data == {
        "id": str(user.id),
        "name": "Current Customer",
        "email": "me@example.com",
        "role": "CUSTOMER",
    }
    assert "password_hash" not in data


@pytest.mark.unit
def test_get_me_requires_authentication() -> None:
    """GET /api/auth/me returns 401 when no bearer token is provided."""
    repo = FakeUserRepository()
    for client in _make_client(repo):
        resp = client.get("/api/auth/me")

    assert resp.status_code == 401
    assert resp.headers.get("www-authenticate") == "Bearer"
