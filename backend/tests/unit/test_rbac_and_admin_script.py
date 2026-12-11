"""Unit tests for require_admin RBAC dependency and create_admin CLI script."""

from collections.abc import Generator
from typing import Annotated

import pytest
from fastapi import Depends
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.core.exceptions import ConflictError
from app.core.security import create_access_token, hash_password, verify_password
from app.dependencies.auth import get_user_repository, require_admin
from app.main import create_app
from app.models.user import User, UserRole
from scripts.create_admin import create_admin_user
from scripts.create_admin import main as create_admin_main
from tests.unit.test_auth_register import FakeUserRepository


def _create_admin_test_client(repo: FakeUserRepository) -> Generator[TestClient, None, None]:
    app = create_app()
    app.dependency_overrides[get_user_repository] = lambda: repo

    @app.get("/_test/admin")
    def admin_route(admin_user: Annotated[User, Depends(require_admin)]) -> dict:
        return {"id": str(admin_user.id), "role": admin_user.role.value}

    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.mark.unit
def test_require_admin_allows_admin_and_blocks_customer_and_unauthenticated() -> None:
    """Admin gets 200, customer gets 403, and unauthenticated gets 401."""
    repo = FakeUserRepository()
    admin = repo.create(
        name="Admin User",
        email="admin@example.com",
        password_hash=hash_password("AdminPass123!"),
        role=UserRole.ADMIN,
    )
    customer = repo.create(
        name="Customer User",
        email="customer@example.com",
        password_hash=hash_password("CustPass123!"),
        role=UserRole.CUSTOMER,
    )
    settings = get_settings()
    admin_token = create_access_token(str(admin.id), "ADMIN", settings)
    customer_token = create_access_token(str(customer.id), "CUSTOMER", settings)

    for client in _create_admin_test_client(repo):
        ok_resp = client.get("/_test/admin", headers={"Authorization": f"Bearer {admin_token}"})
        forbidden_resp = client.get(
            "/_test/admin", headers={"Authorization": f"Bearer {customer_token}"}
        )
        unauth_resp = client.get("/_test/admin")

    assert ok_resp.status_code == 200
    assert ok_resp.json() == {"id": str(admin.id), "role": "ADMIN"}
    assert forbidden_resp.status_code == 403
    assert forbidden_resp.json() == {"detail": "Insufficient permissions"}
    assert unauth_resp.status_code == 401
    assert unauth_resp.headers.get("www-authenticate") == "Bearer"


@pytest.mark.unit
def test_require_admin_uses_authoritative_database_role_over_jwt_claim() -> None:
    """Authorization relies on current database role rather than trusting JWT role claim."""
    repo = FakeUserRepository()
    demoted_user = repo.create(
        name="Demoted User",
        email="demoted@example.com",
        password_hash=hash_password("Pass123456!"),
        role=UserRole.CUSTOMER,
    )
    stale_admin_token = create_access_token(str(demoted_user.id), "ADMIN", get_settings())

    for client in _create_admin_test_client(repo):
        response = client.get(
            "/_test/admin",
            headers={"Authorization": f"Bearer {stale_admin_token}"},
        )

    assert response.status_code == 403


@pytest.mark.unit
def test_create_admin_user_hashes_password_and_rejects_duplicates() -> None:
    """create_admin_user stores an Argon2 hash and refuses duplicate or customer emails."""
    repo = FakeUserRepository()
    admin = create_admin_user(
        repo=repo,
        name="Site Admin",
        email="  Admin@Example.COM ",
        password="VeryStrongAdminPassword123!",
    )

    assert admin.role == UserRole.ADMIN
    assert admin.email == "admin@example.com"
    assert admin.password_hash != "VeryStrongAdminPassword123!"
    assert verify_password("VeryStrongAdminPassword123!", admin.password_hash) is True

    with pytest.raises(ConflictError, match="already registered"):
        create_admin_user(
            repo=repo,
            name="Duplicate Admin",
            email="admin@example.com",
            password="AnotherStrongPassword123!",
        )

    repo.create(
        name="Existing Customer",
        email="customer@example.com",
        password_hash=hash_password("CustPass123!"),
        role=UserRole.CUSTOMER,
    )
    with pytest.raises(ConflictError, match="already registered"):
        create_admin_user(
            repo=repo,
            name="Should Not Promote",
            email="customer@example.com",
            password="AnotherStrongPassword123!",
        )

    existing = repo.get_by_email("customer@example.com")
    assert existing is not None
    assert existing.role == UserRole.CUSTOMER


@pytest.mark.unit
def test_create_admin_cli_prompts_without_echo_and_validates(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """CLI main() uses getpass for password entry and validates input."""
    repo = FakeUserRepository()
    prompts: list[str] = []

    def fake_getpass(prompt: str = "Password: ") -> str:
        prompts.append(prompt)
        return "SecureCliPass123!"

    monkeypatch.setattr("scripts.create_admin.getpass.getpass", fake_getpass)
    exit_code = create_admin_main(
        argv=["--name", "CLI Admin", "--email", "cli.admin@example.com"],
        repo_override=repo,
    )

    assert exit_code == 0
    assert len(prompts) == 2
    created = repo.get_by_email("cli.admin@example.com")
    assert created is not None
    assert created.role == UserRole.ADMIN
    assert verify_password("SecureCliPass123!", created.password_hash) is True


@pytest.mark.unit
def test_create_admin_cli_rejects_mismatched_and_invalid_inputs(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """CLI main() returns non-zero on password mismatch, invalid email, or short password."""
    repo = FakeUserRepository()

    passwords = iter(["PasswordOne1!", "PasswordTwo2!"])
    monkeypatch.setattr("scripts.create_admin.getpass.getpass", lambda _="": next(passwords))
    assert (
        create_admin_main(
            argv=["--name", "Admin", "--email", "admin@example.com"],
            repo_override=repo,
        )
        == 1
    )

    monkeypatch.setattr("scripts.create_admin.getpass.getpass", lambda _="": "StrongPass123!")
    assert (
        create_admin_main(
            argv=["--name", "   ", "--email", "admin@example.com"],
            repo_override=repo,
        )
        == 1
    )
    assert (
        create_admin_main(
            argv=["--name", "Admin", "--email", "bad-email"],
            repo_override=repo,
        )
        == 1
    )

    monkeypatch.setattr("scripts.create_admin.getpass.getpass", lambda _="": "short")
    assert (
        create_admin_main(
            argv=["--name", "Admin", "--email", "admin@example.com"],
            repo_override=repo,
        )
        == 1
    )
