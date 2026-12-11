"""Unit and API tests for user registration (POST /api/auth/register)."""

import uuid
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError

from app.core.security import verify_password
from app.main import create_app
from app.models.user import User, UserRole, normalize_email
from app.repositories.user_repository import UserRepository
from app.routers.auth import get_auth_service
from app.services.auth_service import AuthService


class FakeUserRepository(UserRepository):
    """In-memory repository double for fast unit tests of AuthService and auth routes."""

    def __init__(self, raise_integrity_on_create: bool = False) -> None:
        self._users_by_id: dict[uuid.UUID, User] = {}
        self._users_by_email: dict[str, User] = {}
        self._raise_integrity_on_create = raise_integrity_on_create

    def get_by_email(self, email: str) -> User | None:
        return self._users_by_email.get(normalize_email(email))

    def get_by_id(self, user_id: uuid.UUID) -> User | None:
        return self._users_by_id.get(user_id)

    def create(self, *, name: str, email: str, password_hash: str, role: UserRole) -> User:
        if self._raise_integrity_on_create:
            raise IntegrityError("INSERT", {}, Exception("duplicate key value"))
        normalized = normalize_email(email)
        if normalized in self._users_by_email:
            raise IntegrityError("INSERT", {}, Exception("duplicate key value"))
        user = User(
            id=uuid.uuid4(),
            name=name,
            email=normalized,
            password_hash=password_hash,
            role=role,
        )
        self._users_by_id[user.id] = user
        self._users_by_email[normalized] = user
        return user


def _make_client(repo: FakeUserRepository) -> Generator[TestClient, None, None]:
    app = create_app()
    service = AuthService(user_repository=repo)
    app.dependency_overrides[get_auth_service] = lambda: service
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.mark.unit
def test_register_customer_success_persists_hashed_password() -> None:
    """POST /api/auth/register creates a CUSTOMER with normalized email and Argon2 hash."""
    repo = FakeUserRepository()
    for client in _make_client(repo):
        response = client.post(
            "/api/auth/register",
            json={
                "name": "  Test Customer  ",
                "email": "  Customer@Example.COM ",
                "password": "StrongPassword123!",
            },
        )

    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Test Customer"
    assert data["email"] == "customer@example.com"
    assert data["role"] == "CUSTOMER"
    assert "id" in data and uuid.UUID(data["id"])
    assert "password" not in data
    assert "password_hash" not in data

    stored = repo.get_by_email("customer@example.com")
    assert stored is not None
    assert stored.password_hash != "StrongPassword123!"
    assert verify_password("StrongPassword123!", stored.password_hash) is True


@pytest.mark.unit
@pytest.mark.parametrize(
    "second_email",
    ["customer@example.com", "CUSTOMER@EXAMPLE.COM", "  Customer@Example.Com  "],
)
def test_register_duplicate_and_case_insensitive_email_returns_409(second_email: str) -> None:
    """Duplicate and case-insensitive duplicate emails are rejected with 409 Conflict."""
    repo = FakeUserRepository()
    for client in _make_client(repo):
        first = client.post(
            "/api/auth/register",
            json={
                "name": "First User",
                "email": "customer@example.com",
                "password": "StrongPassword123!",
            },
        )
        assert first.status_code == 201

        second = client.post(
            "/api/auth/register",
            json={
                "name": "Second User",
                "email": second_email,
                "password": "StrongPassword123!",
            },
        )

    assert second.status_code == 409
    assert second.json() == {"detail": "Email is already registered"}


@pytest.mark.unit
def test_register_concurrent_integrity_error_returns_409() -> None:
    """Database IntegrityError during concurrent insert is mapped to 409 Conflict."""
    repo = FakeUserRepository(raise_integrity_on_create=True)
    for client in _make_client(repo):
        response = client.post(
            "/api/auth/register",
            json={
                "name": "Race Customer",
                "email": "race@example.com",
                "password": "StrongPassword123!",
            },
        )

    assert response.status_code == 409
    assert response.json() == {"detail": "Email is already registered"}


@pytest.mark.unit
@pytest.mark.parametrize(
    "payload",
    [
        {"name": "", "email": "a@example.com", "password": "StrongPassword123!"},
        {"name": "   \t\n ", "email": "a@example.com", "password": "StrongPassword123!"},
        {"name": "Valid Name", "email": "not-an-email", "password": "StrongPassword123!"},
        {"name": "Valid Name", "email": 12345, "password": "StrongPassword123!"},
        {"name": "Valid Name", "email": "a@example.com", "password": "short"},
        {"name": "Valid Name", "email": "a@example.com", "password": "A" * 129},
        {"name": "Valid Name", "email": "a@example.com"},
        {"email": "a@example.com", "password": "StrongPassword123!"},
        {"name": 12345, "email": "a@example.com", "password": "StrongPassword123!"},
        {"name": "Valid Name", "email": "a@example.com", "password": True},
        {
            "name": "Sneaky Admin",
            "email": "admin@example.com",
            "password": "StrongPassword123!",
            "role": "ADMIN",
        },
    ],
)
def test_register_rejects_invalid_and_privileged_inputs_with_422(payload: dict) -> None:
    """Invalid types, empty names, bad emails/passwords, missing fields, and role fail 422."""
    repo = FakeUserRepository()
    for client in _make_client(repo):
        response = client.post("/api/auth/register", json=payload)

    assert response.status_code == 422
