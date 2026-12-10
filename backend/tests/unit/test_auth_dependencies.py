"""Unit and API tests for get_current_user JWT authentication dependency."""

import uuid
from collections.abc import Generator
from datetime import UTC, datetime, timedelta
from typing import Annotated

import jwt
import pytest
from fastapi import Depends
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.core.security import create_access_token, hash_password
from app.dependencies.auth import get_current_user, get_user_repository
from app.main import create_app
from app.models.user import User, UserRole
from tests.unit.test_auth_register import FakeUserRepository


def _create_protected_test_client(
    repo: FakeUserRepository,
) -> Generator[TestClient, None, None]:
    app = create_app()
    app.dependency_overrides[get_user_repository] = lambda: repo

    @app.get("/_test/protected")
    def protected_route(current_user: Annotated[User, Depends(get_current_user)]) -> dict:
        return {
            "id": str(current_user.id),
            "email": current_user.email,
            "role": current_user.role.value,
        }

    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.mark.unit
def test_protected_route_accepts_valid_bearer_jwt() -> None:
    """Valid JWT Bearer token authenticates and loads the DB user."""
    repo = FakeUserRepository()
    user = repo.create(
        name="Protected User",
        email="protected@example.com",
        password_hash=hash_password("StrongPassword123!"),
        role=UserRole.CUSTOMER,
    )
    token = create_access_token(
        subject=str(user.id),
        role=user.role.value,
        settings=get_settings(),
    )

    for client in _create_protected_test_client(repo):
        response = client.get(
            "/_test/protected",
            headers={"Authorization": f"Bearer {token}"},
        )

    assert response.status_code == 200
    assert response.json() == {
        "id": str(user.id),
        "email": "protected@example.com",
        "role": "CUSTOMER",
    }


@pytest.mark.unit
def test_protected_route_rejects_missing_or_wrong_scheme_token() -> None:
    """Missing Authorization header or non-Bearer scheme returns 401 with WWW-Authenticate."""
    repo = FakeUserRepository()
    for client in _create_protected_test_client(repo):
        missing = client.get("/_test/protected")
        basic = client.get("/_test/protected", headers={"Authorization": "Basic abc123"})

    for resp in (missing, basic):
        assert resp.status_code == 401
        assert resp.headers.get("www-authenticate") == "Bearer"


@pytest.mark.unit
def test_protected_route_rejects_expired_invalid_malformed_and_unsupported_tokens() -> None:
    """Expired, tampered, unsupported-alg, malformed, and missing-claim JWTs return 401."""
    repo = FakeUserRepository()
    user = repo.create(
        name="User",
        email="user@example.com",
        password_hash=hash_password("StrongPassword123!"),
        role=UserRole.CUSTOMER,
    )
    settings = get_settings()
    now = datetime.now(UTC)

    expired_token = create_access_token(
        subject=str(user.id),
        role=user.role.value,
        settings=settings,
        expires_delta=timedelta(minutes=-5),
    )
    bad_sig_token = jwt.encode(
        {
            "sub": str(user.id),
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=15)).timestamp()),
        },
        "a-completely-different-secret-key-at-least-32-chars",
        algorithm="HS256",
    )
    wrong_alg_token = jwt.encode(
        {
            "sub": str(user.id),
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=15)).timestamp()),
        },
        settings.jwt_secret_key,
        algorithm="HS512",
    )
    missing_sub_token = jwt.encode(
        {
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=15)).timestamp()),
        },
        settings.jwt_secret_key,
        algorithm="HS256",
    )
    non_uuid_sub_token = create_access_token(
        subject="not-a-uuid",
        role="CUSTOMER",
        settings=settings,
    )

    tokens = [
        expired_token,
        bad_sig_token,
        wrong_alg_token,
        "malformed.token",
        missing_sub_token,
        non_uuid_sub_token,
    ]

    for client in _create_protected_test_client(repo):
        for token in tokens:
            resp = client.get(
                "/_test/protected",
                headers={"Authorization": f"Bearer {token}"},
            )
            assert resp.status_code == 401
            assert resp.headers.get("www-authenticate") == "Bearer"


@pytest.mark.unit
def test_protected_route_rejects_token_for_nonexistent_user() -> None:
    """Validly signed JWT for a deleted/nonexistent user is rejected with 401."""
    repo = FakeUserRepository()
    token = create_access_token(
        subject=str(uuid.uuid4()),
        role="CUSTOMER",
        settings=get_settings(),
    )

    for client in _create_protected_test_client(repo):
        response = client.get(
            "/_test/protected",
            headers={"Authorization": f"Bearer {token}"},
        )

    assert response.status_code == 401
    assert response.headers.get("www-authenticate") == "Bearer"
